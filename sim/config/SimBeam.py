"""Simulation beam compatible with BL19U1 mxcube3 BeamAdapter."""
from mxcubecore.HardwareObjects.mockup.BeamMockup import BeamMockup


class SimBeam(BeamMockup):
    """BeamAdapter unpacks get_value() as (size_x, size_y, shape, label)."""

    APERTURE_LIST = ["5", "20", "50", "100", "150"]

    def get_value(self):
        info = self.get_beam_info_dict()
        shape = info.get("shape")
        shape = shape.value if hasattr(shape, "value") else shape
        if shape not in ("ellipse", "rectangular"):
            shape = "ellipse"
        size_x = info.get("size_x") or 0.05
        size_y = info.get("size_y") or 0.05
        if size_x == 9999:
            size_x = 0.05
        if size_y == 9999:
            size_y = 0.05
        label = info.get("label") or 50
        return [float(size_x), float(size_y), shape, label]

    def get_available_size(self):
        return {"type": "enum", "values": self.APERTURE_LIST}
