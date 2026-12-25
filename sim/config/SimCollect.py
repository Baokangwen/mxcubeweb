"""Simulation collect adapter matching BL19U1 collect hook signatures."""
import logging
from mxcubecore.HardwareObjects.mockup.CollectMockup import CollectMockup


class SimCollect(CollectMockup):
    """CollectMockup calls trigger_auto_processing and _store_image_in_lims with
    BL19U1-style signatures that its own base class does not implement.
    Bridge those two hooks for the simulation (ISPyBClientMockup is a no-op)."""

    def trigger_auto_processing(self, process_event, params_dict, frame_number):
        logging.getLogger("HWR").debug(
            "[SIM] trigger_auto_processing(%s, frame=%s) skipped",
            process_event,
            frame_number,
        )

    def _store_image_in_lims(self, frame_number, motor_position_id=None):
        logging.getLogger("HWR").debug(
            "[SIM] _store_image_in_lims(frame=%s) skipped", frame_number
        )
        return 1
