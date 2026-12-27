"""Legacy YAML setup of Buspro fans (``fan: - platform: buspro``)."""

import logging
import asyncio

import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from homeassistant.components.fan import PLATFORM_SCHEMA
from homeassistant.const import CONF_DEVICES, CONF_NAME

from ..const import (
    DATA_BUSPRO,
    CONF_OBJECT_ID,
    CONF_UNIQUE_ID,
    DEFAULT_OBJECT_ID,
    CONF_ENABLE_CONFIRMATION,
    CONF_CONFIRMATION_TIMEOUT,
    CONF_CONFIRMATION_RETRIES,
    DEFAULT_ENABLE_CONFIRMATION,
    DEFAULT_CONFIRMATION_TIMEOUT,
    DEFAULT_CONFIRMATION_RETRIES,
)

_LOGGER = logging.getLogger(__name__)

DEFAULT_DEVICE_RUNNING_TIME = 0
DEFAULT_PLATFORM_RUNNING_TIME = 0
DEFAULT_DIMMABLE = True
DEFAULT_ACK_RETRY = True
CONF_ACK_RETRY = "ack_retry_enabled"


DEVICE_SCHEMA = vol.Schema(
    {
        vol.Optional("running_time", default=DEFAULT_DEVICE_RUNNING_TIME): cv.positive_int,
        vol.Optional("dimmable", default=DEFAULT_DIMMABLE): cv.boolean,
        vol.Optional(CONF_ACK_RETRY, default=DEFAULT_ACK_RETRY): cv.boolean,
        vol.Optional(CONF_OBJECT_ID, default=DEFAULT_OBJECT_ID): cv.string,
        vol.Optional(CONF_UNIQUE_ID): cv.string,
        vol.Required(CONF_NAME): cv.string,
        vol.Optional(
            CONF_ENABLE_CONFIRMATION,
            default=DEFAULT_ENABLE_CONFIRMATION
        ): cv.boolean,
        vol.Optional(
            CONF_CONFIRMATION_TIMEOUT,
            default=DEFAULT_CONFIRMATION_TIMEOUT
        ): vol.All(cv.positive_float, vol.Range(min=0.1, max=60)),
        vol.Optional(
            CONF_CONFIRMATION_RETRIES,
            default=DEFAULT_CONFIRMATION_RETRIES
        ): vol.All(cv.positive_int, vol.Range(min=0, max=10)),
    }
)


PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend(
    {
        vol.Optional("running_time", default=DEFAULT_PLATFORM_RUNNING_TIME): cv.positive_int,
        vol.Optional(CONF_ACK_RETRY, default=DEFAULT_ACK_RETRY): cv.boolean,
        vol.Required(CONF_DEVICES): {cv.string: DEVICE_SCHEMA},
    }
)


async def async_setup_platform(hass, config, async_add_entites, discovery_info=None):
    """Set up Buspro fan devices."""
    from ..fan import BusproFan

    from ..pybuspro.devices import Light

    hdl = hass.data[DATA_BUSPRO].hdl
    devices = []
    platform_running_time = int(config["running_time"])
    platform_ack_retry = bool(config[CONF_ACK_RETRY])

    for address, device_config in config[CONF_DEVICES].items():
        name = device_config[CONF_NAME]
        device_running_time = int(device_config["running_time"])
        dimmable = bool(device_config["dimmable"])
        ack_retry_enabled = bool(device_config.get(CONF_ACK_RETRY, platform_ack_retry))

        if device_running_time == 0:
            device_running_time = platform_running_time
        if dimmable:
            device_running_time = 0

        address_parts = address.split(".")
        device_address = (int(address_parts[0]), int(address_parts[1]))
        channel_number = int(address_parts[2])
        _LOGGER.debug(
            "Adding fan '%s' with address %s and channel number %s",
            name,
            device_address,
            channel_number,
        )

        fan_device = Light(
            hdl,
            device_address,
            channel_number,
            name,
            ack_retry_enabled=ack_retry_enabled,
        )

        # Pass confirmation configuration to device
        fan_device.enable_confirmation = device_config.get(
            CONF_ENABLE_CONFIRMATION,
            DEFAULT_ENABLE_CONFIRMATION
        )
        fan_device.confirmation_timeout = device_config.get(
            CONF_CONFIRMATION_TIMEOUT,
            DEFAULT_CONFIRMATION_TIMEOUT
        )
        fan_device.confirmation_retries = device_config.get(
            CONF_CONFIRMATION_RETRIES,
            DEFAULT_CONFIRMATION_RETRIES
        )

        object_id = device_config[CONF_OBJECT_ID]
        if object_id == DEFAULT_OBJECT_ID:
            object_id = name
        unique_id = device_config.get(CONF_UNIQUE_ID)
        devices.append(BusproFan(hass, fan_device, device_running_time, dimmable, object_id, unique_id))

    async_add_entites(devices)
    if devices:
        sem = asyncio.Semaphore(5)

        async def _refresh(device):
            async with sem:
                await device.async_update()

        await asyncio.gather(*(_refresh(device) for device in devices))
