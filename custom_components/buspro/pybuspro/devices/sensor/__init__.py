"""HDL sensors: live status (``Sensor``) and multisensor configuration."""

from .settings import (  # noqa: F401
    CONSTANT_LIGHTING,
    CONSTANT_LIGHTING_CYCLE,
    CONSTANT_LIGHTING_KI,
    CONSTANT_LIGHTING_KP,
    CONSTANT_LIGHTING_LUX,
    CONSTANT_LIGHTING_MIN_BRIGHTNESS,
    DRY_CONTACT_1,
    ILLUMINANCE_COMPENSATION,
    LOGIC_CONDITION,
    PIR_LED,
    PIR_SENSITIVITY,
    PIR_SENSOR,
    SENSOR_BROADCAST,
    STATUS_LED,
    TEMPERATURE_COMPENSATION,
    TEMPERATURE_SENSOR,
    UV_SWITCH_1,
    UV_SWITCH_2,
    SensorSettings,
    decode_sign_magnitude,
    encode_sign_magnitude,
)
from .status import Sensor  # noqa: F401
