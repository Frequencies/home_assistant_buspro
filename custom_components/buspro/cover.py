"""
This component provides cover support for Buspro.
"""

import logging
from datetime import timedelta

from homeassistant.components.cover import (
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.const import CONF_NAME
from homeassistant.helpers.entity import generate_entity_id

from .entity import BusproDeviceEntity
from .helpers.entity import device_info_for_address
from .const import (
    CONF_OBJECT_ID,
    CONF_UNIQUE_ID,
    CONF_CHANNELS,
    CONF_CHANNEL_NUMBER,
    CONF_DEVICE_TYPE,
    DATA_BUSPRO_CONFIG,
    DEVICE_TYPE_COVER,
)
from .managed import managed_device_info
from .managed import runtime_managed_devices
from .yaml_compat.cover import PLATFORM_SCHEMA, async_setup_platform  # noqa: F401
from .helpers.entity import managed_channel_state
from homeassistant.helpers import entity_registry as er

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, config_entry, async_add_entities):
    """Set up UI-managed Buspro curtain channels."""
    from .pybuspro.devices import Cover

    module = hass.data[DATA_BUSPRO_CONFIG]["entry_modules"][config_entry.entry_id]
    entity_registry = er.async_get(hass)
    entities = []
    for device_config in runtime_managed_devices(hass, config_entry):
        if device_config[CONF_DEVICE_TYPE] != DEVICE_TYPE_COVER:
            continue
        address = tuple(int(part) for part in device_config["address"].split("."))
        info = managed_device_info(device_config)
        for channel in device_config[CONF_CHANNELS]:
            channel_enabled, create = managed_channel_state(
                entity_registry, "cover", channel
            )
            if not create:
                continue
            device = Cover(
                module.hdl,
                address,
                int(channel[CONF_CHANNEL_NUMBER]),
                channel[CONF_NAME],
            )
            if not channel_enabled:
                # A disabled entity is never added, so nothing would close it.
                device.close()
            entities.append(
                BusproCover(
                    hass,
                    device,
                    False,
                    channel[CONF_OBJECT_ID],
                    channel[CONF_UNIQUE_ID],
                    device_info=info,
                    module=module,
                    channel_enabled=channel_enabled,
                )
            )
    async_add_entities(entities)


class BusproCover(BusproDeviceEntity, CoverEntity):
    """Representation of a Buspro curtain/cover."""

    def __init__(
        self,
        hass,
        device,
        invert,
        object_id,
        unique_id=None,
        device_info=None,
        module=None,
        channel_enabled=True,
    ):
        self._hass = hass
        self._device = device
        self._module = module
        self._channel_enabled = channel_enabled
        self._attr_entity_registry_enabled_default = channel_enabled
        self._invert = invert
        self._configured_unique_id = unique_id
        self._attr_device_info = device_info or device_info_for_address(
            hass, device.device_address
        )
        self._polling_interval = timedelta(minutes=60)
        self._attr_supported_features = (
            CoverEntityFeature.OPEN
            | CoverEntityFeature.CLOSE
            | CoverEntityFeature.STOP
        )
        self.entity_id = generate_entity_id("cover.{}", object_id, None, hass)

    async def async_update(self, *args):
        await self._device.read_status()

    @property
    def is_opening(self):
        return self._device.is_closing if self._invert else self._device.is_opening

    @property
    def is_closing(self):
        return self._device.is_opening if self._invert else self._device.is_closing

    @property
    def is_closed(self):
        # Buspro curtain status feedback does not expose absolute position/closed state.
        return None

    async def async_open_cover(self, **kwargs):
        if self._invert:
            await self._async_send(self._device.close_cover())
        else:
            await self._async_send(self._device.open_cover())
        self.async_write_ha_state()

    async def async_close_cover(self, **kwargs):
        if self._invert:
            await self._async_send(self._device.open_cover())
        else:
            await self._async_send(self._device.close_cover())
        self.async_write_ha_state()

    async def async_stop_cover(self, **kwargs):
        await self._async_send(self._device.stop_cover())
        self.async_write_ha_state()

    async def async_open_cover_tilt(self, **kwargs):
        if self._invert:
            await self._async_send(self._device.close_cover_tilt())
        else:
            await self._async_send(self._device.open_cover_tilt())
        self.async_write_ha_state()

    async def async_close_cover_tilt(self, **kwargs):
        if self._invert:
            await self._async_send(self._device.open_cover_tilt())
        else:
            await self._async_send(self._device.close_cover_tilt())
        self.async_write_ha_state()

    async def async_stop_cover_tilt(self, **kwargs):
        await self._async_send(self._device.stop_cover_tilt())
        self.async_write_ha_state()
