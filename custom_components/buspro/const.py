DOMAIN = "buspro"
DATA_BUSPRO = "buspro"
DATA_BUSPRO_CONFIG = "buspro_config"
CONF_HOST = "host"
CONF_PORT = "port"
CONF_SEND_PORT = "send_port"
CONF_RECEIVE_PORT = "receive_port"
CONF_CLIENT_ADDRESS = "client_address"
DEFAULT_CLIENT_ADDRESS = "200.200"

CONF_DEVICES = "devices"
CONF_ENTITIES = "entities"
CONF_PROFILE = "profile"
CONF_MODEL = "model"
CONF_MANUFACTURER = "manufacturer"
CONF_DEVICE = "device"
CONF_OBJECT_ID = "object_id"
DEFAULT_OBJECT_ID = ""
CONF_UNIQUE_ID = "unique_id"
CONF_OFFSET = "offset"
CONF_MANAGED_DEVICES = "managed_devices"
CONF_DEVICE_TYPE = "device_type"
CONF_CHANNEL_COUNT = "channel_count"
CONF_CHANNELS = "channels"
CONF_CHANNEL_NUMBER = "number"
CONF_CHANNEL_ENABLED = "enabled"
# A generic mixed-output channel's own relay/dimmer load type (see
# catalog "HDL Buspro Mixed Output").
CONF_CHANNEL_LOAD_TYPE = "load_type"
# Dimmer channels driven together as one RGB / RGBW light.
CONF_COLOR_GROUPS = "color_groups"
# Splits one physical address's channels across several HA devices/areas; a
# device-centric YAML entry omitting this belongs to the default device (the
# whole address), keeping pre-existing Device Registry identity unchanged.
CONF_DEVICE_GROUP = "device_group"
DEFAULT_DEVICE_GROUP = None
# HA's suggested starting Area for a device-centric YAML device/group.
CONF_SUGGESTED_AREA = "suggested_area"

DEFAULT_MANUFACTURER = "HDL"
DEFAULT_SENSOR_MODEL = "Buspro device"
DEFAULT_SENSOR_PROFILE = "sensor_status"

COMPOUND_SENSOR_TYPES = {
    "temperature",
    "illuminance",
    "humidity",
    "motion",
    "dry_contact_1",
    "dry_contact_2",
}

DEVICE_TYPE_RELAY = "relay"
DEVICE_TYPE_DIMMER = "dimmer"
DEVICE_TYPE_MIXED_OUTPUT = "mixed_output"
DEVICE_TYPE_DRY_CONTACT = "dry_contact"
DEVICE_TYPE_MULTISENSOR = "multisensor"
DEVICE_TYPE_FLOOR_HEATING = "floor_heating"
DEVICE_TYPE_AC = "ac"
DEVICE_TYPE_COVER = "cover"
DEVICE_TYPE_FAN = "fan"
DEVICE_TYPE_UNIVERSAL_SWITCH = "universal_switch"

# Confirmation state pattern configuration
CONF_ENABLE_CONFIRMATION = "enable_confirmation"
CONF_CONFIRMATION_TIMEOUT = "confirmation_timeout"
CONF_CONFIRMATION_RETRIES = "confirmation_retries"

DEFAULT_ENABLE_CONFIRMATION = False
DEFAULT_CONFIRMATION_TIMEOUT = 5.0
DEFAULT_CONFIRMATION_RETRIES = 3

# Periodic safety-net re-poll for push-based entities (light/switch/cover):
# user-configurable in the gateway options step; this is only the fallback
# used until the user sets (or before they ever set) their own value.
CONF_STATE_RECONCILE_INTERVAL = "state_reconcile_interval"
DEFAULT_STATE_RECONCILE_INTERVAL_SECONDS = 3600

# Sensor platform measurement types (YAML ``type`` and managed channels)
SENSOR_TYPES = {"illuminance", "temperature", "humidity"}

# Binary sensor types
CONF_MOTION = "motion"
CONF_DRY_CONTACT_1 = "dry_contact_1"
CONF_DRY_CONTACT_2 = "dry_contact_2"
CONF_UNIVERSAL_SWITCH = "universal_switch"
CONF_SINGLE_CHANNEL = "single_channel"
CONF_DRY_CONTACT = "dry_contact"
BINARY_SENSOR_TYPES = {
    CONF_MOTION,
    CONF_DRY_CONTACT_1,
    CONF_DRY_CONTACT_2,
    CONF_UNIVERSAL_SWITCH,
    CONF_SINGLE_CHANNEL,
    CONF_DRY_CONTACT,
}

# Climate presets and their HDL floor-heating mode numbers
PRESET_NONE = "none"
PRESET_AWAY = "away"
PRESET_HOME = "home"
PRESET_SLEEP = "sleep"
HA_PRESET_TO_HDL = {
    PRESET_NONE: 1,
    PRESET_HOME: 2,
    PRESET_SLEEP: 3,
    PRESET_AWAY: 4,
}
HDL_TO_HA_PRESET = {hdl: preset for preset, hdl in HA_PRESET_TO_HDL.items()}

# Per-device AC capability overrides (managed devices and device-centric
# YAML; the legacy ``climate:`` platform already has its own min/max temp
# keys in yaml_compat/climate.py). All optional: unset keeps every
# ``PanelACMode`` offered and the pre-existing 16-30 °C range, exactly as
# before these became configurable.
CONF_AC_HVAC_MODES = "hvac_modes"
CONF_MIN_TEMP = "min_temp"
CONF_MAX_TEMP = "max_temp"
DEFAULT_AC_MIN_TEMP = 16
DEFAULT_AC_MAX_TEMP = 30

# Periodic safety-net re-poll for push-based entities (light/switch/cover/
# climate): user-configurable in the gateway options step; this is only the
# fallback used until the user sets (or before they ever set) their own value.
CONF_STATE_RECONCILE_INTERVAL = "state_reconcile_interval"
DEFAULT_STATE_RECONCILE_INTERVAL_SECONDS = 3600
