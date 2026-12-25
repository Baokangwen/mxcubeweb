"""Maintenance mockup compatible with the real FlexSampleChanger state machine."""
from mxcubecore.HardwareObjects.mockup.CatsMaintMockup import CatsMaintMockup


class SimFlexMaint(CatsMaintMockup):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._running = 0

    @property
    def running(self):
        return self._running

    @running.setter
    def running(self, state):
        self._running = state

    def change_running_state(self, state):
        self._running = state

    def change_message_error(self, msg):
        pass

    def change_message_sampleState(self, msg):
        pass
