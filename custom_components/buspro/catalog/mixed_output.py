"""Actuator models with different output types on one physical address."""

from ..const import (
    DEVICE_TYPE_DIMMER,
    DEVICE_TYPE_MIXED_OUTPUT,
    DEVICE_TYPE_RELAY,
)
from .model_spec import DeviceSpec


_MHIOU_CHANNEL_TYPES = {
    1: DEVICE_TYPE_DIMMER,
    2: DEVICE_TYPE_DIMMER,
    **{channel: DEVICE_TYPE_RELAY for channel in range(3, 13)},
}


MIXED_OUTPUT_MODELS = {
    model: DeviceSpec(
        device_type=DEVICE_TYPE_MIXED_OUTPUT,
        channels=12,
        channel_types=dict(_MHIOU_CHANNEL_TYPES),
    )
    for model in ("HDL-MHIOU.432", "HDL-MHIOU-II.432")
}

# A physical module whose relay/dimmer split does not match any fixed SKU
# above; each YAML channel declares its own load_type instead of a catalog
# channel_types map (see yaml_compat/devices.py).
MIXED_OUTPUT_MODELS["HDL Buspro Mixed Output"] = DeviceSpec(
    device_type=DEVICE_TYPE_MIXED_OUTPUT,
    channels=64,
    configurable_channels=True,
    generic=True,
)
