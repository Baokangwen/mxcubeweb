"""BL19U1 sample changer subclass for isolated simulation.

Inherits the real FlexSampleChanger (Exporter commands, sample tree, mount/unmount
state machine), but forces Exporter to the local flex-server Docker container and
disables the MD2 hardware interlocks so the mockup diffractometer can be used.
"""
import gevent
from mxcubecore.HardwareObjects.SSRF.BL19U1.FlexSampleChanger import FlexSampleChanger


class SimFlexSampleChanger(FlexSampleChanger):
    @property
    def exporter_addr(self):
        return "127.0.0.1:9001"

    @exporter_addr.setter
    def exporter_addr(self, value):
        # Ignore the hardcoded real hardware address in FlexSampleChanger.init().
        pass

    def _do_getStatus(self):
        # flex-server reports an LN2 warning string; normalize to Ready so the
        # dual state+status readiness check in FlexSampleChanger passes.
        return "Ready"

    def wait_centring_ready_when_load(self, puck_num, pin_num, task_id, timeout=None):
        # Real version waits for MD2.get_state() == "Ready"; DiffractometerMockup
        # reports HardwareObjectState.UNKNOWN. Wait on Flex state only.
        with gevent.Timeout(
            timeout or 60, RuntimeError("Timeout waiting for FlexRobot to be ready")
        ):
            while not self._ready():
                gevent.sleep(0.3)
            self.checkTaskResult(task_id)
            res = self._do_getMountedSamplePosition()
            if res and len(res) >= 3 and res[1] == puck_num and res[2] == pin_num:
                print("sample is ready to centring")
            else:
                self.checkTaskResult(task_id)

    def checkTaskResult(self, task_id):
        # flex-server simulator returns ERR:null for checkTaskResult;
        # use LastTaskException (NULL = success) to match real Flex semantics.
        ex = self._cmdGetLastTaskException()
        if ex and str(ex).strip().upper() not in ("NULL", "NONE", ""):
            raise Exception("error in task: " + str(ex))
        return 0

    def MD2_Centring(self):
        pass

    def change_MD2_state(self, timeout=3):
        return True

    def check_MD2_state(self):
        pass

    def check_MD2_Magnet(self):
        pass

    def change_Cryo_state(self, timeout=1):
        pass
