"""Legacy YAML setup of Buspro binary sensors (``binary_sensor: - platform: buspro``)."""

import logging

import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from homeassistant.components.binary_sensor import PLATFORM_SCHEMA
from homeassistant.const import (
    CONF_NAME,
    CONF_DEVICES,
    CONF_ADDRESS,
    CONF_TYPE,
    CONF_DEVICE_CLASS,
    CONF_SCAN_INTERVAL,
)

from ..const import (
    BINARY_SENSOR_TYPES,
    CONF_DRY_CONTACT,
    CONF_SINGLE_CHANNEL,
    CONF_UNIVERSAL_SWITCH,
    DATA_BUSPRO,
    CONF_DEVICE,
    CONF_OBJECT_ID,
    CONF_UNIQUE_ID,
    DEFAULT_OBJECT_ID,
)

_LOGGER = logging.getLogger(__name__)

DEFAULT_CONF_DEVICE_CLASS = None
DEFAULT_CONF_SCAN_INTERVAL = 0


PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend({
    vol.Required(CONF_DEVICES):
        vol.All(cv.ensure_list, [
            vol.All({
                vol.Required(CONF_ADDRESS): cv.string,
                vol.Required(CONF_NAME): cv.string,
                vol.Required(CONF_TYPE): vol.In(BINARY_SENSOR_TYPES),
                vol.Optional(CONF_DEVICE_CLASS, default=DEFAULT_CONF_DEVICE_CLASS): vol.Any(None, cv.string),
                vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_CONF_SCAN_INTERVAL): cv.positive_int,
                vol.Optional(CONF_OBJECT_ID, default=DEFAULT_OBJECT_ID): cv.string,
                vol.Optional(CONF_UNIQUE_ID): cv.string,
                vol.Optional(CONF_DEVICE): cv.string,
            })
        ])
})


# noinspection PyUnusedLocal
async def async_setup_platform(hass, config, async_add_entites, discovery_info=None):
    """Set up Buspro switch devices."""
    from ..binary_sensor import BusproBinarySensor, _compound_binary_sensor_entities

    module = hass.data[DATA_BUSPRO]

    if discovery_info is not None:
        async_add_entites(_compound_binary_sensor_entities(hass, module))
        return

    devices = []

    for device_config in config[CONF_DEVICES]:
        address = device_config[CONF_ADDRESS]
        name = device_config[CONF_NAME]
        sensor_type = device_config[CONF_TYPE]
        device_class = device_config[CONF_DEVICE_CLASS]
        device = device_config.get(CONF_DEVICE)
        universal_switch_number = None
        channel_number = None
        switch_number = None

        scan_interval = device_config[CONF_SCAN_INTERVAL]
        interval = 0
        if scan_interval is not None:
            interval = int(scan_interval)
            

        address2 = address.split('.')
        device_address = (int(address2[0]), int(address2[1]))

        if sensor_type == CONF_UNIVERSAL_SWITCH:
            universal_switch_number = int(address2[2])
            _LOGGER.debug("Adding binary sensor '{}' with address {}, universal_switch_number {}, sensor type '{}' "
                            "and device class '{}'".format(name, device_address, universal_switch_number, sensor_type,
                            device_class))
        elif sensor_type == CONF_SINGLE_CHANNEL:
            channel_number = int(address2[2])
            _LOGGER.debug("Adding binary sensor '{}' with address {}, channel_number {}, sensor type '{}' and "
                            "device class '{}'".format(name, device_address, channel_number, sensor_type, device_class))
        elif sensor_type == CONF_DRY_CONTACT:
            switch_number = int(address2[2])
            _LOGGER.debug("Adding binary sensor '{}' with address {}, switch_number '{}' and "
                            "device class '{}'".format(name, device_address, switch_number, device_class))
        else:
            _LOGGER.debug("Adding binary sensor '{}' with address {}, sensor type '{}' and device class '{}'".
                            format(name, device_address, sensor_type, device_class))

        sensor = module.get_sensor(
            device_address,
            profile=device,
            universal_switch_number=universal_switch_number,
            channel_number=channel_number,
            switch_number=switch_number,
            name=name,
        )
        
        object_id = device_config[CONF_OBJECT_ID]
        if object_id == DEFAULT_OBJECT_ID:
            object_id = name
        unique_id = device_config.get(CONF_UNIQUE_ID)

        devices.append(
            BusproBinarySensor(
                hass,
                sensor,
                sensor_type,
                device_class,
                interval,
                object_id,
                unique_id,
                name=name,
            )
        )

    async_add_entites(devices)
