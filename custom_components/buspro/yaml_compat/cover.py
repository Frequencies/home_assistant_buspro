"""Legacy YAML setup of Buspro covers (``cover: - platform: buspro``)."""

import logging
import asyncio

import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from homeassistant.components.cover import PLATFORM_SCHEMA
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

DEFAULT_INVERT = False
CONF_INVERT = "invert"


DEVICE_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_NAME): cv.string,
        vol.Optional(CONF_INVERT, default=DEFAULT_INVERT): cv.boolean,
        vol.Optional(CONF_OBJECT_ID, default=DEFAULT_OBJECT_ID): cv.string,
        vol.Optional(CONF_UNIQUE_ID): cv.string,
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
        vol.Required(CONF_DEVICES): {cv.string: DEVICE_SCHEMA},
    }
)


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    """Set up Buspro cover devices."""
    from ..cover import BusproCover

    from ..pybuspro.devices import Cover

    hdl = hass.data[DATA_BUSPRO].hdl
    devices = []

    for address, device_config in config[CONF_DEVICES].items():
        name = device_config[CONF_NAME]
        invert = bool(device_config[CONF_INVERT])

        address2 = address.split(".")
        device_address = (int(address2[0]), int(address2[1]))
        channel_number = int(address2[2])
        _LOGGER.debug(
            "Adding cover '%s' with address %s and channel number %s (invert=%s)",
            name,
            device_address,
            channel_number,
            invert,
        )

        cover = Cover(hdl, device_address, channel_number, name)

        # Pass confirmation configuration to device
        cover.enable_confirmation = device_config.get(
            CONF_ENABLE_CONFIRMATION,
            DEFAULT_ENABLE_CONFIRMATION
        )
        cover.confirmation_timeout = device_config.get(
            CONF_CONFIRMATION_TIMEOUT,
            DEFAULT_CONFIRMATION_TIMEOUT
        )
        cover.confirmation_retries = device_config.get(
            CONF_CONFIRMATION_RETRIES,
            DEFAULT_CONFIRMATION_RETRIES
        )

        object_id = device_config[CONF_OBJECT_ID]
        if object_id == DEFAULT_OBJECT_ID:
            object_id = name
        unique_id = device_config.get(CONF_UNIQUE_ID)

        devices.append(BusproCover(hass, cover, invert, object_id, unique_id))

    async_add_entities(devices)
    if devices:
        sem = asyncio.Semaphore(5)

        async def _refresh(device):
            async with sem:
                await device.async_update()

        await asyncio.gather(*(_refresh(device) for device in devices))
