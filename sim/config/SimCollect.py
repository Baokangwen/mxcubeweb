"""Simulation collect adapter matching BL19U1 collect hook signatures."""
import logging
from mxcubecore.HardwareObjects.mockup.CollectMockup import CollectMockup


class SimCollect(CollectMockup):
    """CollectMockup calls several BL19U1-style hooks that its own base class
    does not define (and uses both 3-arg and 2-arg trigger_auto_processing
    signatures). Bridge them for the simulation (mockup LIMS is a no-op)."""

    def trigger_auto_processing(
        self, process_event, params_dict=None, frame_number=None
    ):
        # AbstractCollect.collection_finished() calls ("after", 0) -> 2 args;
        # CollectMockup calls ("image", params, frame) -> 3 args.
        if isinstance(params_dict, (int, float)) and frame_number is None:
            frame_number = params_dict
            params_dict = None
        if frame_number is None:
            frame_number = 0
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

    def _update_data_collection_in_lims(self):
        logging.getLogger("HWR").debug("[SIM] _update_data_collection_in_lims skipped")
