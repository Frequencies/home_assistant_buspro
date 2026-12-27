"""
This component provides binary sensor support for Buspro.

For more details about this platform, please refer to the documentation at
https://home-assistant.io/components/...
"""

import logging

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorDeviceClass,
)
from homeassistant.const import (
    CONF_NAME,
    CONF_ADDRESS,
    CONF_TYPE,
    CONF_DEVICE_CLASS,
    CONF_SCAN_INTERVAL,
)
from homeassistant.core import callback
from homeassistant.helpers.entity import generate_entity_id

from .const import (
    CONF_DRY_CONTACT,
    CONF_DRY_CONTACT_1,
    CONF_DRY_CONTACT_2,
    CONF_MOTION,
    CONF_SINGLE_CHANNEL,
    CONF_UNIVERSAL_SWITCH,
    CONF_OBJECT_ID,
    CONF_UNIQUE_ID,
    CONF_CHANNELS,
    CONF_CHANNEL_NUMBER,
    CONF_DEVICE_TYPE,
    CONF_ENTITIES,
    CONF_PROFILE,
    DATA_BUSPRO_CONFIG,
    DEVICE_TYPE_DRY_CONTACT,
    DEVICE_TYPE_MULTISENSOR,
    DEVICE_TYPE_UNIVERSAL_SWITCH,
)
from .entity import BusproDeviceEntity
from .helpers.entity import (
    catalog_sensor,
    build_device_info,
    device_info_for_address,
    parse_device_address,
)
from .managed import managed_device_info
from .dimmer.binary_sensor import dimmer_connectivity_sensors
from .logic_controller.binary_sensor import logic_controller_connectivity_sensors
from .managed import runtime_managed_devices
from .yaml_compat import is_device_centric
from .yaml_compat.binary_sensor import PLATFORM_SCHEMA, async_setup_platform  # noqa: F401
from .helpers.entity import managed_channel_state
from homeassistant.helpers import entity_registry as er

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, config_entry, async_add_entities):
    """Set up binary sensors generated from physical Buspro devices."""
    module = hass.data[DATA_BUSPRO_CONFIG]["entry_modules"][config_entry.entry_id]
    entities = _compound_binary_sensor_entities(hass, module)
    entities.extend(_managed_binary_sensor_entities(hass, module, config_entry))
    entities.extend(dimmer_connectivity_sensors(hass, module, config_entry))
    entities.extend(logic_controller_connectivity_sensors(hass, module, config_entry))
    async_add_entities(entities)


def _compound_binary_sensor_entities(hass, module):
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
            if sensor_type not in {CONF_MOTION, CONF_DRY_CONTACT_1, CONF_DRY_CONTACT_2}:
                continue

            devices.append(
                BusproBinarySensor(
                    hass,
                    sensor,
                    sensor_type,
                    entity_config.get(CONF_DEVICE_CLASS),
                    entity_config[CONF_SCAN_INTERVAL],
                    entity_config[CONF_OBJECT_ID],
                    entity_config.get(CONF_UNIQUE_ID),
                    name=entity_config[CONF_NAME],
                    device_info=device_info,
                    module=module,
                )
            )
    return devices


def _managed_binary_sensor_entities(hass, module, config_entry):
    """Create binary entities for UI-managed Buspro devices."""
    entity_registry = er.async_get(hass)
    entities = []
    for device_config in runtime_managed_devices(hass, config_entry):
        device_type = device_config[CONF_DEVICE_TYPE]
        address = parse_device_address(device_config["address"])
        info = managed_device_info(device_config)

        if device_type == DEVICE_TYPE_DRY_CONTACT:
            for channel in device_config[CONF_CHANNELS]:
                channel_enabled, create = managed_channel_state(
                    entity_registry, "binary_sensor", channel
                )
                if not create:
                    continue
                channel_number = int(channel[CONF_CHANNEL_NUMBER])
                sensor = module.get_sensor(
                    address,
                    switch_number=channel_number,
                    name=channel[CONF_NAME],
                )
                entities.append(
                    BusproBinarySensor(
                        hass,
                        sensor,
                        CONF_DRY_CONTACT,
                        None,
                        0,
                        channel[CONF_OBJECT_ID],
                        channel[CONF_UNIQUE_ID],
                        name=channel[CONF_NAME],
                        device_info=info,
                        module=module,
                        channel_enabled=channel_enabled,
                    )
                )
            continue

        if device_type == DEVICE_TYPE_UNIVERSAL_SWITCH:
            for channel in device_config[CONF_CHANNELS]:
                channel_enabled, create = managed_channel_state(
                    entity_registry, "binary_sensor", channel
                )
                if not create:
                    continue
                switch_number = int(channel[CONF_CHANNEL_NUMBER])
                sensor = module.get_sensor(
                    address,
                    universal_switch_number=switch_number,
                    name=channel[CONF_NAME],
                )
                entities.append(
                    BusproBinarySensor(
                        hass,
                        sensor,
                        CONF_UNIVERSAL_SWITCH,
                        None,
                        0,
                        channel[CONF_OBJECT_ID],
                        channel[CONF_UNIQUE_ID],
                        name=channel[CONF_NAME],
                        device_info=info,
                        module=module,
                        channel_enabled=channel_enabled,
                    )
                )
            continue

        if device_type != DEVICE_TYPE_MULTISENSOR:
            continue
        sensor = catalog_sensor(module, address, device_config)
        for channel in device_config[CONF_CHANNELS]:
            sensor_type = channel[CONF_CHANNEL_NUMBER]
            if sensor_type not in {
                CONF_MOTION,
                CONF_DRY_CONTACT_1,
                CONF_DRY_CONTACT_2,
            }:
                continue
            channel_enabled, create = managed_channel_state(
                entity_registry, "binary_sensor", channel
            )
            if not create:
                continue
            entities.append(
                BusproBinarySensor(
                    hass,
                    sensor,
                    sensor_type,
                    None,
                    0,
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
class BusproBinarySensor(BusproDeviceEntity, BinarySensorEntity):
    """Representation of a Buspro binary sensor."""

    _owns_device = False

    def __init__(
        self,
        hass,
        device,
        sensor_type,
        device_class,
        scan_interval,
        object_id,
        unique_id=None,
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
        self._sensor_type = sensor_type
        self._configured_unique_id = unique_id
        self._configured_name = name
        self._attr_device_info = device_info or device_info_for_address(
            hass, device.device_address
        )
        self._attr_device_class = self._resolve_device_class(device_class)
        
        self._should_poll = False
        if scan_interval > 0:
            self._should_poll = True

        self.entity_id = generate_entity_id("binary_sensor.{}", object_id, None, hass)

    @callback
    def async_register_callbacks(self):
        """Register callbacks to update hass after device was changed."""

        # noinspection PyUnusedLocal
        async def after_update_callback(device):
            """Call after device was updated."""
            self.async_write_ha_state()

        self._device_update_cb = after_update_callback
        self._device.register_device_updated_cb(after_update_callback)

    @staticmethod
    def _resolve_device_class(device_class):
        if not device_class:
            return None
        try:
            return BinarySensorDeviceClass(device_class)
        except ValueError:
            # Keep unknown values out of HA device_class enum.
            return None

    @property
    def should_poll(self):
        """No polling needed within Buspro."""
        return self._should_poll

    async def async_update(self):
        # Polling (when enabled by scan_interval) must refresh all binary sensor types.
        await self._device.read_sensor_status()

    @property
    def name(self):
        """Return the display name of this light."""
        return self._configured_name or self._device.name

    @property
    def device_class(self):
        """Return the class of this sensor."""
        return self._attr_device_class

    @property
    def unique_id(self):
        """Return the unique id."""
        if self._configured_unique_id:
            return self._configured_unique_id
        if self._sensor_type == CONF_MOTION:
            return self._device.device_identifier
        return f"{self._device.device_identifier}-{self._sensor_type}"

    @property
    def is_on(self):
        """Return true if the binary sensor is on."""
        if self._sensor_type == CONF_MOTION:
            # _LOGGER.info("----> {}".format(self._device.movement))
            return self._device.movement
        if self._sensor_type == CONF_DRY_CONTACT_1:
            # _LOGGER.info("----> {}".format(self._device.dry_contact_1_is_on))
            return self._device.dry_contact_1_is_on
        if self._sensor_type == CONF_DRY_CONTACT_2:
            return self._device.dry_contact_2_is_on
        if self._sensor_type == CONF_UNIVERSAL_SWITCH:
            return self._device.universal_switch_is_on
        if self._sensor_type == CONF_SINGLE_CHANNEL:
            return self._device.single_channel_is_on
        if self._sensor_type == CONF_DRY_CONTACT:
            return self._device.switch_status
        return None
