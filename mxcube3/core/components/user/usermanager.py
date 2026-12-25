import logging
import json
import uuid
import time
import datetime

import flask
import flask_security
from flask_login import current_user

from mxcube3.core.components.component_base import ComponentBase
from mxcube3.core.models.usermodels import User
from mxcube3.core.util.networkutils import is_local_host, remote_addr
from mxcube3.core.util.convertutils import convert_to_dict

from mxcubecore import HardwareRepository as HWR


class BaseUserManager(ComponentBase):
    def __init__(self, app, config):
        super().__init__(app, config)

    def get_observers(self):
        return [
            user
            for user in User.query.all()
            if ((not user.in_control) and user.is_authenticated and user.is_active)
        ]

    def get_operator(self):
        user = None
        for _u in User.query.all():
            if _u.in_control:
                user = _u
                break

        return user

    def is_operator(self):
        return getattr(current_user, "in_control", False)

    def active_logged_in_users(self):
        return [_u.username for _u in User.query.all() if _u.active]

    def get_user(self, username):
        user = None
        for _u in User.query.all():
            if _u.username == username:
                user = _u

        return user

    def set_operator(self, username):
        user = None

        for _u in User.query.all():
            if _u.username == username:
                self.db_set_in_control(_u, True)
                user = _u
            else:
                self.db_set_in_control(_u, False)

        return user

    def emit_observers_changed(self, message=""):
        operator = self.app.usermanager.get_operator()

        data = {
            "observers": [_u.todict() for _u in self.app.usermanager.get_observers()],
            "message": message,
            "operator": operator.todict() if operator else {},
        }

        self.app.server.emit("observersChanged", data, namespace="/hwr")
        
        
    def deactive_users(self, loginid):
        for _u in User.query.all():
            if (
                _u.username == loginid
                and _u.last_request_timestamp
                and (
                    datetime.datetime.now() - _u.last_request_timestamp
                ).total_seconds()
                > 60
            ):
                self.app.server.user_datastore.deactivate_user(_u)
                

    def update_active_users(self):
        for _u in User.query.all():
            if (
                _u.last_request_timestamp
                and (
                    datetime.datetime.now() - _u.last_request_timestamp
                ).total_seconds()
                > 60
            ):
                # logging.getLogger("HWR.MX3").info(
                #     f"Logged out inactive user {_u.username}"
                # )
                self.app.server.user_datastore.deactivate_user(_u)

        self.emit_observers_changed()

    def update_operator(self, new_login=False):
        active_in_control = False

        for _u in User.query.all():
            if _u.is_authenticated and _u.in_control:
                active_in_control = True
            else:
                self.db_set_in_control(_u, False)

        # If new login and new observer login, clear nickname
        # so that the user get an opertunity to set one
        if new_login:
            current_user.nickname = ""

        # If no user is currently in control set this user to be
        # in control
        if not active_in_control:
            if HWR.beamline.lims.loginType.lower() != "user":
                current_user.nickname = self.app.lims.get_proposal(current_user)
            else:
                current_user.nickname = current_user.username

            self.db_set_in_control(current_user, True)

        # Set active proposal to that of the active user
        current_prop = "%s%s" % (
            HWR.beamline.session.proposal_code or "",
            HWR.beamline.session.proposal_number or "",
        )
        for _u in User.query.all():
            if _u.is_authenticated and _u.in_control:
                if HWR.beamline.lims.loginType.lower() != "user":
                    target_prop = self.app.lims.get_proposal(_u)
                else:
                    target_prop = _u.selected_proposal

                if target_prop and (
                    new_login
                    or target_prop.lower() != current_prop.lower()
                    or not HWR.beamline.session.session_id
                ):
                    self.app.lims.select_proposal(target_prop)

    def is_inhouse_user(self, user_id):
        # user_id_list = [
        #     "%s%s" % (code, number)
        #     for (code, number) in HWR.beamline.session.in_house_users
        # ]

        # return user_id in user_id_list
        return True

    # Abstract method to be implemented by concrete implementation
    def _login(self, login_id, password):
        pass

    def login(self, login_id: str, password: str):
        try:
            login_res = self._login(login_id, password)
        except Exception:
            raise
        else:
            if not "sid" in flask.session:
                flask.session["sid"] = str(uuid.uuid4())

            user = self.db_create_user(login_id, password, login_res)
            self.app.server.user_datastore.activate_user(user)
            flask_security.login_user(user, remember=False)

            # Important to make flask_security user tracking work
            self.app.server.security.datastore.commit()

            address, barcode = self.app.sample_changer.get_loaded_sample()

            # If A sample is mounted (and not already marked as such),
            # get sample changer contents and add mounted sample to the queue
            if not self.app.sample_changer.get_current_sample() and address:
                self.app.sample_changer.get_sample_list()

            # For the moment not loading queue from persistent storage (redis),
            # uncomment to enable loading.
            # self.app.queue.load_queue(session)
            # logging.getLogger('MX3.HWR').info('Loaded queue')
            logging.getLogger("MX3.HWR").info(
                "[QUEUE] %s " % self.app.queue.queue_to_json()
            )

            self.update_operator(new_login=True)
            self.update_active_users()

            msg = "User %s signed in" % user.username
            logging.getLogger("MX3.HWR").info(msg)

            return login_res["status"]

    # Abstract method to be implemented by concrete implementation
    def _signout(self):
        pass

    def signout(self):
        self._signout()
        user = current_user

        # If operator logs out clear queue and sample list
        if self.is_operator():
            self.app.queue.save_queue(flask.session)
            self.app.queue.clear_queue()
            HWR.beamline.sample_view.clear_all()
            self.app.lims.init_sample_list()

            self.app.queue.init_queue_settings()

            if hasattr(HWR.beamline.session, "clear_session"):
                HWR.beamline.session.clear_session()

            self.app.CURRENTLY_MOUNTED_SAMPLE = ""

            self.db_set_in_control(current_user, False)

            msg = "User %s signed out" % user.username
            logging.getLogger("MX3.HWR").info(msg)

        self.app.server.user_datastore.deactivate_user(user)
        flask_security.logout_user()
        self.emit_observers_changed()

    def is_authenticated(self):
        return current_user.is_authenticated()

    def force_signout_user(self, username):
        user = self.get_user(username)

        if not user.in_control:
            self.app.server.emit(
                "forceSignoutObservers", room=user.socketio_session_id, namespace="/hwr"
            )

            self.app.server.user_datastore.deactivate_user(user)

    def login_info(self):
        res = {
            "synchrotronName": HWR.beamline.session.synchrotron_name,
            "beamlineName": HWR.beamline.session.beamline_name,
            "loggedIn": False,
            "loginType": HWR.beamline.lims.loginType.title(),
            "proposalList": [],
            "user": {
                "username": "",
                "email": "",
                "isstaff": "",
                "nickname": "",
                "inControl": "",
                "ip": "",
            },
        }

        if not current_user.is_anonymous:
            login_info = convert_to_dict(json.loads(current_user.limsdata))

            self.update_operator()

            proposal_list = [
                {
                    "code": prop["Proposal"]["code"],
                    "number": prop["Proposal"]["number"],
                    "proposalId": prop["Proposal"]["proposalId"],
                    "title": prop["Proposal"]["title"],
                    "person": prop["Person"].get("familyName", ""),
                }
                for prop in login_info.get("proposalList", [])
            ]

            res = {
                "synchrotronName": HWR.beamline.session.synchrotron_name,
                "beamlineName": HWR.beamline.session.beamline_name,
                "loggedIn": True,
                "loginType": HWR.beamline.lims.loginType.title(),
                "proposalList": proposal_list,
                "rootPath": HWR.beamline.session.get_base_image_directory(),
                "user": current_user.todict(),
            }

            res["selectedProposal"] = "%s%s" % (
                HWR.beamline.session.proposal_code,
                HWR.beamline.session.proposal_number,
            )

            res["selectedProposalID"] = HWR.beamline.session.proposal_id

        return current_user, res

    def update_user(self, user):
        self.app.server.user_datastore.put(user)
        self.app.server.user_datastore.commit()

    def _get_configured_roles(self, user):
        roles = set()

        _ihs = ["%s%s" % prop for prop in HWR.beamline.session.in_house_users]

        if self.config.inhouse_is_staff and user in _ihs:
            roles.add("staff")

        for _u in self.config.users:
            if _u.username == user:
                roles.add(_u.role)
                break

        return list(roles)

    def db_create_user(self, user: str, password: str, lims_data: dict):
        sid = flask.session["sid"]
        user_datastore = self.app.server.user_datastore
        username = f"{user}-{str(uuid.uuid4())}"
        # if HWR.beamline.lims.loginType.lower() == "user":
        #     username = f"{user}"

        # Make sure that the roles staff and incontrol always
        # exists
        if not user_datastore.find_role("staff"):
            user_datastore.create_role(name="staff")
            user_datastore.create_role(name="incontrol")
            self.app.server.user_datastore.commit()

        _u = user_datastore.find_user(username=username)

        if not _u:
            if HWR.beamline.lims.loginType.lower() != "user":
                selected_proposal = user
            else:
                selected_proposal = None

            user_datastore.create_user(
                username=username,
                password=flask_security.hash_password("password"),
                nickname=user,
                session_id=sid,
                selected_proposal=selected_proposal,
                limsdata=json.dumps(lims_data, default=str),
                roles=self._get_configured_roles(user),
            )
        else:
            _u.limsdata = json.dumps(lims_data, default=str)
            # _u.session_id = sid
            # _u.last_request_timestamp = datetime.datetime.now()
            user_datastore.append_roles(_u, self._get_configured_roles(user))

        self.app.server.user_datastore.commit()

        return user_datastore.find_user(username=username)

    def db_set_in_control(self, user, control):
        user_datastore = self.app.server.user_datastore

        if control:
            for _u in User.query.all():
                if _u.username == user.username:
                    _u.in_control = True
                else:
                    _u.in_control = False

                user_datastore.put(_u)
        else:
            _u = user_datastore.find_user(username=user.username)
            _u.in_control = control
            user_datastore.put(_u)

        self.app.server.user_datastore.commit()


class UserManager(BaseUserManager):
    def __init__(self, app, config):
        super().__init__(app, config)
        self._reset_stale_active_users()

    def _reset_stale_active_users(self):
        """Clear leftover active/in_control flags in user DB on server startup."""
        try:
            user_datastore = self.app.server.user_datastore
            changed = False
            for _u in User.query.all():
                if _u.active or _u.in_control:
                    _u.active = False
                    _u.in_control = False
                    user_datastore.put(_u)
                    changed = True
            if changed:
                user_datastore.commit()
                logging.getLogger("MX3.HWR").info(
                    "[LOGIN] Cleared stale active users from user DB on startup"
                )
        except Exception as ex:
            logging.getLogger("MX3.HWR").warning(
                "[LOGIN] Could not clear stale users on startup: %s", ex
            )

    def _is_queue_executing(self):
        try:
            return bool(HWR.beamline.queue_manager.is_executing())
        except Exception:
            return False

    def _force_signout_previous_users(self, new_login_id):
        """Sign out idle previous user(s) when a valid new user takes over."""
        if self._is_queue_executing():
            raise Exception(
                "Another user is running a data collection queue. Please stop the queue before switching users."
            )

        if not current_user.is_anonymous:
            logging.getLogger("MX3.HWR").info(
                "[LOGIN] Auto signing out previous user %s for new login %s",
                current_user.username,
                new_login_id,
            )
            self.signout()

        user_datastore = self.app.server.user_datastore
        changed = False
        for _u in User.query.all():
            if _u.active or _u.in_control:
                _u.active = False
                _u.in_control = False
                user_datastore.put(_u)
                changed = True
        if changed:
            user_datastore.commit()

    def _login(self, login_id: str, password: str):
        login_res = self.app.lims.lims_login(login_id, password, create_session=False)
        inhouse = self.is_inhouse_user(login_id)
        print(f"[DEBUG] 登录结果: {login_res}")
        print(f"[DEBUG] 是否为内部用户: {inhouse}")
        info = {
            "valid": self.app.lims.lims_valid_login(login_res),
            "local": is_local_host(),
            "existing_session": self.app.lims.lims_existing_session(login_res),
            "inhouse": inhouse,
        }

        # Only allow local login when remote is disabled
        if not self.app.ALLOW_REMOTE and not is_local_host():
            raise Exception("Remote access disabled")

        # Validate credentials BEFORE touching any existing session
        if not info["valid"]:
            logging.getLogger("MX3.HWR").info("Invalid login %s" % info)
            raise Exception(str(info))

        # Clean up inactive users first
        self.update_active_users()
        active_users = self.active_logged_in_users()

        # If a previous user forgot to sign out (same browser or another browser),
        # cleanly sign them out and hand over control as long as no queue is running.
        if (not current_user.is_anonymous) or active_users:
            self._force_signout_previous_users(login_id)

        if (self.app.lims.lims_valid_login(login_res) and not self.app.lims.lims_existing_session(login_res)):
            login_res = self.app.lims.create_lims_session(login_res)

            msg = "[LOGIN] Valid login from local host (%s)" % str(info)
            logging.getLogger("MX3.HWR").info(msg)
        elif self.app.lims.lims_valid_login(
            login_res
        ) and self.app.lims.lims_existing_session(login_res):
            msg = "[LOGIN] Valid remote login from %s with existing session (%s)" % (
                remote_addr(),
                str(info),
            )
            logging.getLogger("MX3.HWR").info(msg)
        else:
            logging.getLogger("MX3.HWR").info("Invalid login %s" % info)
            raise Exception(str(info))

        return login_res

    def _signout(self):
        pass
    def user_logout(self):
        user = current_user
        user_datastore = self.app.server.user_datastore

        _u = user_datastore.find_user(username=user.username)
        _u.active = False
        user_datastore.put(_u)

        self.app.server.user_datastore.commit()
