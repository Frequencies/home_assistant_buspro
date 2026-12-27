"""
This component provides sensor support for Buspro.

For more details about this platform, please refer to the documentation at
https://home-assistant.io/components/...
"""

import logging
from datetime import timedelta

from homeassistant.components.sensor import (
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import (
    CONF_NAME,
    CONF_ADDRESS,
    CONF_TYPE,
    CONF_UNIT_OF_MEASUREMENT,
    ILLUMINANCE,
    TEMPERATURE,
    CONF_DEVICE_CLASS,
    CONF_SCAN_INTERVAL,
)
from homeassistant.core import callback
from homeassistant.helpers.entity import generate_entity_id

from .const import (
    SENSOR_TYPES,
    DATA_BUSPRO,
    CONF_OFFSET,
    CONF_OBJECT_ID,
    CONF_UNIQUE_ID,
    CONF_CHANNELS,
    CONF_CHANNEL_NUMBER,
    CONF_DEVICE_TYPE,
    CONF_ENTITIES,
    CONF_PROFILE,
    DATA_BUSPRO_CONFIG,
    DEVICE_TYPE_MULTISENSOR,
)
from .entity import BusproDeviceEntity
from .helpers.entity import (
    catalog_sensor,
    build_device_info,
    device_info_for_address,
    parse_device_address,
)
from .managed import managed_device_info
from .dimmer.sensor import dimmer_diagnostic_sensors
from .logic_controller.sensor import logic_controller_diagnostic_sensors
from .panel.sensor import panel_sensors
from .managed import runtime_managed_devices
from .yaml_compat import is_device_centric
from .yaml_compat.sensor import PLATFORM_SCHEMA, async_setup_platform  # noqa: F401
from .helpers.entity import managed_channel_state
from homeassistant.helpers import entity_registry as er


SCAN_INTERVAL = timedelta(minutes=2)

_LOGGER = logging.getLogger(__name__)

# The catalog capability key is "illuminance"; YAML uses HA's ILLUMINANCE
# constant. BusproSensor maps both to ILLUMINANCE on construction.
ILLUMINANCE_TYPES = {ILLUMINANCE, "illuminance"}


async def async_setup_entry(hass, config_entry, async_add_entities):
    """Set up sensors generated from physical Buspro devices."""
    module = hass.data[DATA_BUSPRO_CONFIG]["entry_modules"][config_entry.entry_id]
    entities = _compound_sensor_entities(hass, module)
    entities.extend(_managed_sensor_entities(hass, module, config_entry))
    entities.extend(dimmer_diagnostic_sensors(hass, module, config_entry))
    entities.extend(logic_controller_diagnostic_sensors(hass, module, config_entry))
    entities.extend(panel_sensors(hass, module, config_entry))
    async_add_entities(entities)


def _compound_sensor_entities(hass, module):
    devices = []
    for device_config in hass.data[DATA_BUSPRO_CONFIG].get("configured_devices", []):
        if is_device_centric(device_config):
            continue  # set up through the managed-device path
        device_address = parse_device_address(device_config[CONF_ADDRESS])
        sensor = catalog_sensor(
            module, device_address, device_config, device_config.get(CONF_PROFILE)
        )
        device_info = build_device_info(device_config)

        for entity_config in device_config[CONF_ENTITIES]:
            sensor_type = entity_config[CONF_TYPE]
            if sensor_type not in SENSOR_TYPES:
                continue

            devices.append(
                BusproSensor(
                    hass,
                    sensor,
                    sensor_type,
                    entity_config[CONF_SCAN_INTERVAL],
                    entity_config[CONF_OFFSET],
                    entity_config[CONF_OBJECT_ID],
                    entity_config.get(CONF_UNIQUE_ID),
                    entity_config.get(CONF_UNIT_OF_MEASUREMENT),
                    entity_config.get(CONF_DEVICE_CLASS),
                    name=entity_config[CONF_NAME],
                    device_info=device_info,
                    module=module,
                )
            )
    return devices


def _managed_sensor_entities(hass, module, config_entry):
    """Create measurement entities for UI-managed multisensors."""
    entity_registry = er.async_get(hass)
    entities = []
    for device_config in runtime_managed_devices(hass, config_entry):
        if device_config[CONF_DEVICE_TYPE] != DEVICE_TYPE_MULTISENSOR:
            continue
        address = parse_device_address(device_config["address"])
        sensor = catalog_sensor(module, address, device_config)
        info = managed_device_info(device_config)
        for channel in device_config[CONF_CHANNELS]:
            sensor_type = channel[CONF_CHANNEL_NUMBER]
            if sensor_type not in SENSOR_TYPES:
                continue
            channel_enabled, create = managed_channel_state(
                entity_registry, "sensor", channel
            )
            if not create:
                continue
            # sensors-in-one lux/humidity only arrive in the polled 0x1605
            # response, so one entity has to keep asking. Bus telegrams are
            # dispatched to every device object at this address, so a single
            # illuminance poll refreshes temperature, humidity and motion on
            # all sibling entities too — only this channel needs to poll.
            scan_interval = 1 if sensor_type in ILLUMINANCE_TYPES else 0
            entities.append(
                BusproSensor(
                    hass,
                    sensor,
                    sensor_type,
                    scan_interval,
                    "0",
                    channel[CONF_OBJECT_ID],
                    channel[CONF_UNIQUE_ID],
                    name=channel[CONF_NAME],
                    device_info=info,
                    module=module,
                    channel_enabled=channel_enabled,
                )
            )
    return entities


# noinspection PyAbstractClass
class BusproSensor(BusproDeviceEntity, SensorEntity):
    """Representation of a Buspro sensor."""

    _owns_device = False

    def __init__(
        self,
        hass,
        device,
        sensor_type,
        scan_interval,
        offset,
        object_id,
        unique_id=None,
        configured_unit_of_measurement=None,
        configured_device_class=None,
        name=None,
        device_info=None,
        module=None,
        channel_enabled=True,
    ):
        self._hass = hass
        self._device = device
        self._module = module
        self._channel_enabled = channel_enabled
        self._attr_entity_registry_enabled_default = channel_enabled
        # Keep the configured key for the fallback unique_id so existing
        # entities keep their registry identity.
        self._configured_sensor_type = sensor_type
        self._sensor_type = (
            ILLUMINANCE if sensor_type in ILLUMINANCE_TYPES else sensor_type
        )
        self._configured_unique_id = unique_id
        self._configured_unit_of_measurement = configured_unit_of_measurement
        self._configured_device_class = configured_device_class
        self._configured_name = name
        self._attr_device_info = device_info or device_info_for_address(
            hass, device.device_address
        )
        self._offset = offset
        self._temperature = None
        self._brightness = None
        self._humidity = None

        self._should_poll = False
        if scan_interval > 0:
            self._should_poll = True
        self.entity_id = generate_entity_id("sensor.{}", object_id, None, hass)

    @callback
    def async_register_callbacks(self):
        """Register callbacks to update hass after device was changed."""

        # noinspection PyUnusedLocal
        async def after_update_callback(device):
            """Call after device was updated."""
            if self._hass is not None:
                self._temperature = self._device.temperature
                self._brightness = self._device.brightness
                self._humidity = self._device.humidity
                self.async_write_ha_state()

        self._device_update_cb = after_update_callback
        self._device.register_device_updated_cb(after_update_callback)

    @property
    def should_poll(self):
        """No polling needed within Buspro unless explicitly set."""
        return self._should_poll

    async def async_update(self):
        await self._device.read_sensor_status()

    @property
    def name(self):
        """Return the display name of this light."""
        return self._configured_name or self._device.name

    @property
    def available(self):
        """Return True if entity is available."""
        connected = bool(
            self._module.connected if self._module is not None
            else self._hass.data[DATA_BUSPRO].connected
        ) and self._channel_enabled

        if self._sensor_type == TEMPERATURE:
            return connected and self._current_temperature is not None

        if self._sensor_type == ILLUMINANCE:
            return connected and self._brightness is not None

        if self._sensor_type == "humidity":
            return connected and self._humidity is not None

        return connected

    @property
    def native_value(self):
        """Return the native value of the sensor."""
        if self._sensor_type == TEMPERATURE:
            return self._current_temperature

        if self._sensor_type == ILLUMINANCE:
            return self._brightness

        if self._sensor_type == "humidity":
            return self._humidity

    @property
    def _current_temperature(self):
        if self._temperature is None:
            return None

        temperature = self._temperature
        if self._offset is not None:
            temperature = temperature + int(self._offset)

        return temperature

    @property
    def device_class(self):
        """Return the class of this sensor."""
        if self._configured_device_class:
            return self._configured_device_class
        if self._sensor_type == TEMPERATURE:
            return "temperature"
        if self._sensor_type == ILLUMINANCE:
            return "illuminance"
        if self._sensor_type == "humidity":
            return "humidity"
        return None

    @property
    def native_unit_of_measurement(self):
        """Return the unit this state is expressed in."""
        if self._configured_unit_of_measurement:
            return self._configured_unit_of_measurement
        if self._sensor_type == TEMPERATURE:
            return "°C"
        if self._sensor_type == ILLUMINANCE:
            return "lx"
        if self._sensor_type == "humidity":
            return "%"
        return ""

    @property
    def state_class(self):
        """All Buspro sensor readings are point-in-time measurements."""
        if self._sensor_type in (TEMPERATURE, ILLUMINANCE, "humidity"):
            return SensorStateClass.MEASUREMENT
        return None

    @property
    def extra_state_attributes(self):
        """Return the state attributes."""
        attributes = {}
        if self._humidity is not None:
            attributes['humidity'] = self._humidity
        if self._device.movement is not None:
            attributes['movement'] = self._device.movement
        if self._device._sonic is not None:
            attributes['sonic'] = self._device._sonic
        if self._device._dry_contact_1_status is not None:
            attributes['dry_contact_1'] = self._device.dry_contact_1_is_on
        if self._device._dry_contact_2_status is not None:
            attributes['dry_contact_2'] = self._device.dry_contact_2_is_on
        return attributes

    @property
    def unique_id(self):
        """Return the unique id."""
        return self._configured_unique_id or f"{self._device.device_identifier}-{self._configured_sensor_type}"
