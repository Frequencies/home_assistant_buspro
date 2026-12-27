"""Event entities for HDL smart-panel buttons and actions."""

import time

from homeassistant.components.event import EventDeviceClass, EventEntity

from ..const import DOMAIN
from ..pybuspro.helpers.enums import OperateCode
from ..helpers.actions import (
    EVENT_CHANNEL_LEVEL,
    EVENT_CHANNEL_OFF,
    EVENT_CHANNEL_ON,
    EVENT_OFF,
    EVENT_ON,
    EVENT_SCENE,
    EVENT_UNIVERSAL_SWITCH_OFF,
    EVENT_UNIVERSAL_SWITCH_ON,
    decode_action,
)
from . import panel_definitions

# A press that controls several outputs sends one command per output; the
# button event is fired once for commands of one kind within this window.
BUTTON_COMMAND_DEBOUNCE_SECONDS = 0.5


class BusproPanelButtonEvent(EventEntity):
    """A panel key: a Universal Switch command, or a channel command to a target.

    Keys set up as single channel control (the Setup Tool default) send the
    command straight to the output. Such a command is attributed to this
    button when it is the only button with that output as a target, which
    needs the panel's button targets to have been read.
    """

    _attr_device_class = EventDeviceClass.BUTTON
    _attr_event_types = [EVENT_ON, EVENT_OFF]
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self,
        buspro,
        device_address,
        address,
        device_name,
        button_number,
        device_info,
        settings_lookup=None,
    ):
        self._buspro = buspro
        self._device_address = device_address
        self._settings_lookup = settings_lookup
        self._last_channel_event = (None, 0.0)
        self._button_number = button_number
        self._telegram_cb = self._handle_telegram
        self._attr_name = f"Button {button_number}"
        self._attr_unique_id = f"{DOMAIN}-{address}-button-{button_number}"
        self._attr_device_info = device_info
        self._attr_extra_state_attributes = {
            "button_number": button_number,
            "panel_name": device_name,
        }

    async def async_added_to_hass(self):
        """Subscribe to telegrams involving this physical panel."""
        await super().async_added_to_hass()
        self._buspro.register_telegram_received_device_cb(
            self._telegram_cb, self._device_address
        )

    async def async_will_remove_from_hass(self):
        """Unsubscribe from panel telegrams."""
        self._buspro.unregister_telegram_received_device_cb(
            self._telegram_cb, self._device_address
        )
        await super().async_will_remove_from_hass()

    def _handle_telegram(self, telegram):
        if tuple(telegram.source_address or ()) != self._device_address:
            return
        if telegram.operate_code == OperateCode.SingleChannelControl:
            self._handle_channel_command(telegram)
            return
        payload = telegram.payload or []
        if (
            telegram.operate_code != OperateCode.UniversalSwitchControl
            or len(payload) < 2
            or payload[0] != self._button_number
        ):
            return

        status = int(payload[1])
        event_type = EVENT_OFF if status == 0 else EVENT_ON
        self._trigger_event(
            event_type,
            {
                "button_number": self._button_number,
                "status": status,
                "target_address": list(telegram.target_address or ()),
            },
        )
        self.async_write_ha_state()

    def _handle_channel_command(self, telegram):
        payload = telegram.payload or []
        target_address = tuple(telegram.target_address or ())
        settings = (
            self._settings_lookup(self._device_address)
            if self._settings_lookup
            else None
        )
        if settings is None or len(payload) < 2 or len(target_address) != 2:
            return
        matches = settings.buttons_for_target(*target_address, int(payload[0]))
        if {button for button, _action in matches} != {self._button_number}:
            return  # not this button, or ambiguous (shared output)

        status = int(payload[1])
        event_type = EVENT_OFF if status == 0 else EVENT_ON
        now = time.monotonic()
        last_type, last_time = self._last_channel_event
        if (
            event_type == last_type
            and now - last_time < BUTTON_COMMAND_DEBOUNCE_SECONDS
        ):
            return
        self._last_channel_event = (event_type, now)
        attributes = {
            "button_number": self._button_number,
            "status": status,
            "target_address": list(target_address),
            "channel": int(payload[0]),
        }
        actions = {action for _button, action in matches if action}
        if len(actions) == 1:
            attributes["button_action"] = actions.pop()
        self._trigger_event(event_type, attributes)
        self.async_write_ha_state()


class BusproPanelActionEvent(EventEntity):
    """All identifiable commands transmitted by a supported panel."""

    _attr_event_types = [
        EVENT_CHANNEL_ON,
        EVENT_CHANNEL_OFF,
        EVENT_CHANNEL_LEVEL,
        EVENT_SCENE,
        EVENT_UNIVERSAL_SWITCH_ON,
        EVENT_UNIVERSAL_SWITCH_OFF,
    ]
    _attr_has_entity_name = True
    _attr_name = "Action"
    _attr_should_poll = False

    def __init__(
        self, hass, buspro, device_address, address, device_info, settings_lookup=None
    ):
        self._hass = hass
        self._buspro = buspro
        self._device_address = device_address
        self._settings_lookup = settings_lookup
        self._telegram_cb = self._handle_telegram
        self._attr_unique_id = f"{DOMAIN}-{address}-action"
        self._attr_device_info = device_info

    async def async_added_to_hass(self):
        """Subscribe to telegrams involving this physical panel."""
        await super().async_added_to_hass()
        self._buspro.register_telegram_received_device_cb(
            self._telegram_cb, self._device_address
        )

    async def async_will_remove_from_hass(self):
        """Unsubscribe from panel telegrams."""
        self._buspro.unregister_telegram_received_device_cb(
            self._telegram_cb, self._device_address
        )
        await super().async_will_remove_from_hass()

    def _handle_telegram(self, telegram):
        if tuple(telegram.source_address or ()) != self._device_address:
            return

        decoded = decode_action(
            telegram,
            self._hass,
            self._settings_lookup(self._device_address)
            if self._settings_lookup
            else None,
        )
        if decoded is None:
            return
        event_type, attributes = decoded
        self._trigger_event(event_type, attributes)
        self.async_write_ha_state()


def panel_events(hass, module, config_entry):
    """Create the button and action events of every supported panel."""
    entities = []
    for address, (name, button_count, device_info) in panel_definitions(
        hass, config_entry
    ).items():
        device_address = tuple(int(part) for part in address.split("."))
        entities.extend(
            BusproPanelButtonEvent(
                module.hdl,
                device_address,
                address,
                name,
                button_number,
                device_info,
                settings_lookup=module.find_panel_settings,
            )
            for button_number in range(1, button_count + 1)
        )
        entities.append(
            BusproPanelActionEvent(
                hass,
                module.hdl,
                device_address,
                address,
                device_info,
                settings_lookup=module.find_panel_settings,
            )
        )
    return entities
