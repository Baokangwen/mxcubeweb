"""Simulation beam compatible with BL19U1 mxcube3 JSON API."""
from mxcubecore.HardwareObjects.mockup.BeamMockup import BeamMockup


class SimBeam(BeamMockup):
    """Convert BeamShape enum to string so jsonify() works like real SSRFBeam."""

    def get_value(self):
        info = self.get_beam_info_dict()
        shape = info.get("shape")
        if hasattr(shape, "value"):
            info["shape"] = shape.value
        return list(info.values())
