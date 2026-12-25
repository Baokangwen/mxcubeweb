"""Simulation collect adapter matching BL19U1 auto-processing call signature."""
import logging
from mxcubecore.HardwareObjects.mockup.CollectMockup import CollectMockup


class SimCollect(CollectMockup):
    """CollectMockup calls trigger_auto_processing with (event, params, frame),
    but defines it with only (event, frame). Match the real BL19U1Collect
    signature and skip autoprocessing in simulation."""

    def trigger_auto_processing(self, process_event, params_dict, frame_number):
        logging.getLogger("HWR").debug(
            "[SIM] trigger_auto_processing(%s, frame=%s) skipped",
            process_event,
            frame_number,
        )
