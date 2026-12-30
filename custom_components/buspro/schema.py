"""YAML configuration schemas for the Buspro integration."""

import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from homeassistant.const import (
    CONF_ADDRESS,
    CONF_DEVICE_CLASS,
    CONF_NAME,
    CONF_SCAN_INTERVAL,
    CONF_TYPE,
    CONF_UNIT_OF_MEASUREMENT,
)

from .const import (
    COMPOUND_SENSOR_TYPES,
    CONF_AC_HVAC_MODES,
    CONF_CHANNEL_ENABLED,
    CONF_CHANNEL_LOAD_TYPE,
    CONF_CHANNEL_NUMBER,
    CONF_CHANNELS,
    CONF_COLOR_GROUPS,
    CONF_DEVICE_GROUP,
    CONF_DEVICE_TYPE,
    CONF_ENTITIES,
    CONF_MANUFACTURER,
    CONF_MAX_TEMP,
    CONF_MIN_TEMP,
    CONF_MODEL,
    CONF_OBJECT_ID,
    CONF_OFFSET,
    CONF_PROFILE,
    CONF_SUGGESTED_AREA,
    CONF_UNIQUE_ID,
    DEFAULT_MANUFACTURER,
    DEFAULT_SENSOR_MODEL,
    DEVICE_TYPE_DIMMER,
    DEVICE_TYPE_RELAY,
)
from .pybuspro.helpers.enums import PanelACMode


def parse_client_address(value):
    """Parse a Buspro subnet.device client identity."""
    parts = str(value).split(".")
    if len(parts) != 2:
        raise ValueError("Buspro client address must use subnet.device format")
    address = tuple(int(part) for part in parts)
    if any(part < 0 or part > 255 for part in address):
        raise ValueError("Buspro client address values must be between 0 and 255")
    return address


def validate_client_address(value):
    """Validate while preserving the serializable subnet.device string."""
    parse_client_address(value)
    return str(value)


COMPOUND_ENTITY_SCHEMA = vol.Schema({
    vol.Required(CONF_TYPE): vol.In(COMPOUND_SENSOR_TYPES),
    vol.Required(CONF_NAME): cv.string,
    vol.Required(CONF_OBJECT_ID): cv.string,
    vol.Optional(CONF_UNIQUE_ID): cv.string,
    vol.Optional(CONF_DEVICE_CLASS): vol.Any(None, cv.string),
    vol.Optional(CONF_UNIT_OF_MEASUREMENT): cv.string,
    vol.Optional(CONF_SCAN_INTERVAL, default=0): cv.positive_int,
    vol.Optional(CONF_OFFSET, default="0"): cv.string,
})

COMPOUND_DEVICE_SCHEMA = vol.Schema({
    vol.Required(CONF_ADDRESS): cv.string,
    vol.Required(CONF_NAME): cv.string,
    vol.Optional(CONF_MODEL, default=DEFAULT_SENSOR_MODEL): cv.string,
    vol.Optional(CONF_MANUFACTURER, default=DEFAULT_MANUFACTURER): cv.string,
    vol.Optional(CONF_PROFILE): cv.string,
    vol.Required(CONF_ENTITIES): vol.All(cv.ensure_list, [COMPOUND_ENTITY_SCHEMA]),
})

# Device-centric format: single file per device with all its channels
CHANNEL_SCHEMA = vol.Schema({
    vol.Required(CONF_CHANNEL_NUMBER): vol.Any(cv.positive_int, cv.string),
    vol.Required(CONF_NAME): cv.string,
    vol.Optional(CONF_CHANNEL_ENABLED, default=True): cv.boolean,
    vol.Optional(CONF_OBJECT_ID): cv.string,
    vol.Optional(CONF_UNIQUE_ID): cv.string,
    # Required only for a generic mixed-output model's channels; see
    # yaml_compat/devices.py.
    vol.Optional(CONF_CHANNEL_LOAD_TYPE): vol.In((DEVICE_TYPE_RELAY, DEVICE_TYPE_DIMMER)),
})

# Dimmers only: channels (red, green, blue[, white]) driven as one light.
COLOR_GROUP_SCHEMA = vol.Schema({
    vol.Required(CONF_CHANNELS): vol.All(
        cv.ensure_list, [cv.positive_int], vol.Length(min=3, max=4)
    ),
    vol.Optional(CONF_NAME): cv.string,
    vol.Optional(CONF_OBJECT_ID): cv.string,
    vol.Optional(CONF_UNIQUE_ID): cv.string,
})

MANAGED_YAML_DEVICE_SCHEMA = vol.Schema({
    vol.Required(CONF_ADDRESS): cv.string,
    vol.Required(CONF_NAME): cv.string,
    vol.Required(CONF_MODEL): cv.string,
    vol.Required(CONF_DEVICE_TYPE): cv.string,
    vol.Optional(CONF_CHANNELS): vol.All(cv.ensure_list, [CHANNEL_SCHEMA]),
    vol.Optional(CONF_COLOR_GROUPS): vol.All(cv.ensure_list, [COLOR_GROUP_SCHEMA]),
    vol.Optional(CONF_DEVICE_GROUP): cv.string,
    vol.Optional(CONF_SUGGESTED_AREA): cv.string,
    # AC only; a device of another type with these set has them ignored.
    vol.Optional(CONF_AC_HVAC_MODES): vol.All(
        cv.ensure_list, [vol.In([mode.name for mode in PanelACMode])]
    ),
    vol.Optional(CONF_MIN_TEMP): vol.Coerce(float),
    vol.Optional(CONF_MAX_TEMP): vol.Coerce(float),
})
