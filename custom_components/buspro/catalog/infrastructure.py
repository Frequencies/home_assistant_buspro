"""Infrastructure and controller device models."""

from .model_spec import DeviceSpec


INFRASTRUCTURE_MODELS = {
    "HDL-MBUS01IP.431": DeviceSpec(category="gateway"),
    "HDL-MCLog.431": DeviceSpec(category="logic_controller"),
}
