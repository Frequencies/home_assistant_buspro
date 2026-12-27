"""
This component provides fan support for Buspro.
"""

import logging
import time
from datetime import timedelta
from typing import Any, Optional

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.const import CONF_NAME
from homeassistant.helpers.entity import generate_entity_id
from homeassistant.helpers.restore_state import (
    ExtraStoredData,
    RestoreEntity,
    RestoredExtraData,
)

from .entity import BusproDeviceEntity
from .helpers.entity import device_info_for_address
from .const import (
    CONF_OBJECT_ID,
    CONF_UNIQUE_ID,
    CONF_CHANNELS,
    CONF_CHANNEL_NUMBER,
    CONF_DEVICE_TYPE,
    DATA_BUSPRO_CONFIG,
    DEVICE_TYPE_FAN,
)
from .catalog import DEVICE_CATALOG
from .managed import managed_device_info
from .managed import runtime_managed_devices
from .yaml_compat.fan import PLATFORM_SCHEMA, async_setup_platform  # noqa: F401
from .helpers.entity import managed_channel_state
from homeassistant.helpers import entity_registry as er

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, config_entry, async_add_entities):
    """Set up UI-managed Buspro fan channels."""
    from .pybuspro.devices import Light

    module = hass.data[DATA_BUSPRO_CONFIG]["entry_modules"][config_entry.entry_id]
    entity_registry = er.async_get(hass)
    entities = []
    for device_config in runtime_managed_devices(hass, config_entry):
        if device_config[CONF_DEVICE_TYPE] != DEVICE_TYPE_FAN:
            continue
        address = tuple(int(part) for part in device_config["address"].split("."))
        info = managed_device_info(device_config)
        dimmable = bool(
            DEVICE_CATALOG[device_config["model"]].get("dimmable", True)
        )
        for channel in device_config[CONF_CHANNELS]:
            channel_enabled, create = managed_channel_state(
                entity_registry, "fan", channel
            )
            if not create:
                continue
            device = Light(
                module.hdl,
                address,
                int(channel[CONF_CHANNEL_NUMBER]),
                channel[CONF_NAME],
            )
            if not channel_enabled:
                # A disabled entity is never added, so nothing would close it.
                device.close()
            entities.append(
                BusproFan(
                    hass,
                    device,
                    0,
                    dimmable,
                    channel[CONF_OBJECT_ID],
                    channel[CONF_UNIQUE_ID],
                    device_info=info,
                    module=module,
                    channel_enabled=channel_enabled,
                )
            )
    async_add_entities(entities)


class BusproFan(BusproDeviceEntity, RestoreEntity, FanEntity):
    """Representation of a Buspro fan."""

    def __init__(
        self,
        hass,
        device,
        running_time,
        dimmable,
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
        self._running_time = running_time
        self._dimmable = dimmable
        self._configured_unique_id = unique_id
        self._attr_device_info = device_info or device_info_for_address(
            hass, device.device_address
        )
        self._optimistic_percentage = None
        self._optimistic_timeout = 0.0

        if self._dimmable:
            self._attr_supported_features = (
                FanEntityFeature.SET_SPEED
                | FanEntityFeature.TURN_ON
                | FanEntityFeature.TURN_OFF
            )
        else:
            self._attr_supported_features = (
                FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF
            )

        self._polling_interval = timedelta(minutes=60)
        self.entity_id = generate_entity_id("fan.{}", object_id, None, hass)

    async def async_update(self, *args):
        await self._device.read_status()

    def _command_not_confirmed(self):
        self._optimistic_percentage = None

    @property
    def percentage(self) -> Optional[int]:
        # Non-dimmable fans are on/off only; HA expects no percentage.
        if not self._dimmable:
            return None
        if self._optimistic_percentage is not None:
            if time.time() <= self._optimistic_timeout:
                return self._optimistic_percentage
            self._optimistic_percentage = None
        return self._device.current_brightness

    @property
    def is_on(self):
        if self._optimistic_percentage is not None:
            if time.time() <= self._optimistic_timeout:
                return self._optimistic_percentage > 0
            self._optimistic_percentage = None
        return self._device.is_on

    async def async_added_to_hass(self):
        """Restore last known percentage so turn_on after restart keeps previous level."""
        await super().async_added_to_hass()

        last_state = await self.async_get_last_state()
        if last_state:
            percentage = last_state.attributes.get("percentage")
            if percentage is not None:
                brightness_100 = max(1, min(100, int(percentage)))
                self._device.restore_previous_brightness(brightness_100)
                return

        extra_data = await self.async_get_last_extra_data()
        if extra_data:
            brightness_100 = int(extra_data.as_dict().get("previous_brightness") or 0)
            if brightness_100 > 0:
                self._device.restore_previous_brightness(brightness_100)

    @property
    def extra_restore_state_data(self) -> ExtraStoredData | None:
        """Persist previous non-zero percentage across off-state restarts."""
        if self._device.previous_brightness is None:
            return None
        return RestoredExtraData({"previous_brightness": self._device.previous_brightness})

    async def async_set_percentage(self, percentage: int) -> None:
        if not self._dimmable:
            return
        brightness = max(0, min(100, int(percentage)))
        self._optimistic_percentage = brightness
        self._optimistic_timeout = time.time() + 2.0
        await self._async_send(self._device.set_brightness(brightness, self._running_time))
        self.async_write_ha_state()

    async def async_turn_on(
        self,
        percentage: Optional[int] = None,
        preset_mode: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        has_explicit_percentage = percentage is not None
        if has_explicit_percentage:
            brightness = max(0, min(100, int(percentage)))
        elif self.is_on:
            brightness = max(1, self._device.current_brightness)
        elif self._device.previous_brightness is not None:
            brightness = self._device.previous_brightness
        else:
            brightness = 100

        self._optimistic_percentage = brightness
        self._optimistic_timeout = time.time() + 2.0
        await self._async_send(self._device.set_brightness(brightness, self._running_time))
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs):
        self._optimistic_percentage = 0
        self._optimistic_timeout = time.time() + 2.0
        await self._async_send(self._device.set_off(self._running_time))
        self.async_write_ha_state()
