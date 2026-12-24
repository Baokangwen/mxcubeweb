"""Beamline subclass exposing capillary role used by BL19U1 ui.yaml."""
from mxcubecore.HardwareObjects.Beamline import Beamline


class SimBeamline(Beamline):
    def __init__(self, name):
        super().__init__(name)
        self.capillary = None

    @property
    def all_roles(self):
        return super().all_roles + ("capillary",)
