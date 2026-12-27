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
