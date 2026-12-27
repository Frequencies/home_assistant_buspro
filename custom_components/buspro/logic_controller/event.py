"""Event entity for raw telegrams of HDL logic controllers."""

from homeassistant.components.event import EventEntity

from ..const import DOMAIN
from . import logic_controller_coordinator, logic_controller_definitions
from ..pybuspro.helpers.enums import OperateCode
from ..helpers.actions import (
    EVENT_CHANNEL_LEVEL,
    EVENT_CHANNEL_OFF,
    EVENT_CHANNEL_ON,
    EVENT_SCENE,
    EVENT_UNIVERSAL_SWITCH_OFF,
    EVENT_UNIVERSAL_SWITCH_ON,
    decode_action,
)


EVENT_LOGIC_TELEGRAM = "telegram"


class BusproLogicControllerEvent(EventEntity):
    """Commands and broadcasts transmitted by an HDL logic controller."""

    _attr_event_types = [
        EVENT_CHANNEL_ON,
        EVENT_CHANNEL_OFF,
        EVENT_CHANNEL_LEVEL,
        EVENT_SCENE,
        EVENT_UNIVERSAL_SWITCH_ON,
        EVENT_UNIVERSAL_SWITCH_OFF,
        EVENT_LOGIC_TELEGRAM,
    ]
    _attr_has_entity_name = True
    _attr_name = "Logic event"
    _attr_should_poll = False

    def __init__(self, hass, coordinator, address, device_info):
        self._hass = hass
        self._coordinator = coordinator
        self._telegram_cb = self._handle_telegram
        self._attr_unique_id = f"{DOMAIN}-{address}-logic-event"
        self._attr_device_info = device_info

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self._coordinator.register_telegram_cb(self._telegram_cb)

    async def async_will_remove_from_hass(self):
        self._coordinator.unregister_telegram_cb(self._telegram_cb)
        await super().async_will_remove_from_hass()

    def _handle_telegram(self, telegram):
        if telegram.operate_code in {
            OperateCode.IsDeviceOnlineResponse,
            OperateCode.ReadFirmwareVersionResponse,
        }:
            return

        decoded = decode_action(telegram, self._hass)
        if decoded is not None:
            event_type, attributes = decoded
        else:
            operate_code = telegram.operate_code
            value = getattr(operate_code, "value", b"")
            attributes = {
                "operate_code": getattr(operate_code, "name", str(operate_code)),
                "operate_code_hex": (
                    value.hex().upper() if isinstance(value, bytes) else str(value)
                ),
                "source_address": ".".join(
                    str(part) for part in (telegram.source_address or ())
                ),
                "target_address": ".".join(
                    str(part) for part in (telegram.target_address or ())
                ),
                "raw_payload": list(telegram.payload or ()),
            }
            event_type = EVENT_LOGIC_TELEGRAM

        self._trigger_event(event_type, attributes)
        self.async_write_ha_state()


def logic_controller_events(hass, module, config_entry):
    """Create one telegram event per registered logic controller."""
    return [
        BusproLogicControllerEvent(
            hass,
            logic_controller_coordinator(module, address),
            address,
            device_info,
        )
        for address, device_info in logic_controller_definitions(
            hass, config_entry
        ).items()
    ]
