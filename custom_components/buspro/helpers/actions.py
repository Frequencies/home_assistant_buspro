"""Decode bus telegrams into the actions Buspro events report (channel on/off/level, scene, universal switch)."""

from homeassistant.helpers import device_registry as dr, entity_registry as er

from ..const import DOMAIN
from ..pybuspro.helpers.enums import OperateCode
from .entity import registry_device_metadata


EVENT_ON = "on"


EVENT_OFF = "off"


EVENT_CHANNEL_ON = "channel_on"


EVENT_CHANNEL_OFF = "channel_off"


EVENT_CHANNEL_LEVEL = "channel_level"


EVENT_SCENE = "scene"


EVENT_UNIVERSAL_SWITCH_ON = "universal_switch_on"


EVENT_UNIVERSAL_SWITCH_OFF = "universal_switch_off"


def _channel_entity(hass, target_address, channel):
    """Resolve a physical Buspro output channel to its HA entity."""
    if hass is None or not target_address:
        return None
    device_registry = dr.async_get(hass)
    matches = device_registry.async_get_devices(
        identifiers={(DOMAIN, target_address)}, config_entry_id=None
    )
    device = matches[0] if matches else None
    if device is None:
        return None

    suffix = f"-{channel}"
    entity_registry = er.async_get(hass)
    # Look up only this device's entries instead of scanning the whole registry
    # on every decoded channel telegram.
    candidates = [
        entry
        for entry in er.async_entries_for_device(
            entity_registry, device.id, include_disabled_entities=True
        )
        if entry.platform == DOMAIN
        and entry.unique_id.endswith(suffix)
        and entry.entity_id.split(".", 1)[0] in {"cover", "fan", "light", "switch"}
    ]
    if len(candidates) != 1:
        return None
    entry = candidates[0]
    return {
        "entity_id": entry.entity_id,
        "name": entry.name or entry.original_name or entry.entity_id,
    }


def _button_attributes(panel_settings, target_address, channel):
    """Which panel button(s) own the target a command went to.

    ``button`` / ``button_name`` / ``button_action`` are set only when exactly
    one button matches; ``buttons`` lists every match otherwise.
    """
    if panel_settings is None or len(target_address) != 2:
        return {}
    matches = panel_settings.buttons_for_target(*target_address, channel)
    buttons = sorted({button for button, _action in matches})
    if not buttons:
        return {}
    if len(buttons) > 1:
        return {"buttons": buttons}
    attributes = {"button": buttons[0]}
    name = panel_settings.button_name(buttons[0])
    if name:
        attributes["button_name"] = name
    actions = {action for _button, action in matches if action}
    if len(actions) == 1:
        attributes["button_action"] = actions.pop()
    return attributes


def decode_action(telegram, hass=None, panel_settings=None):
    """Decode a panel command into an event type and readable attributes."""
    payload = list(telegram.payload or ())
    target_address = tuple(telegram.target_address or ())
    target_key = ".".join(str(part) for part in target_address)
    target = (
        registry_device_metadata(hass, target_key)
        if hass is not None and len(target_address) == 2
        else {}
    )
    attributes = {
        "target_address": target_key,
        "target_device": target.get("name", f"HDL Buspro {target_key}"),
        "target_model": target.get("model", "Buspro device"),
        "raw_payload": payload,
    }

    if telegram.operate_code == OperateCode.SingleChannelControl:
        if len(payload) < 2:
            return None
        channel = int(payload[0])
        level = int(payload[1])
        transition_seconds = (
            int(payload[2]) * 60 + int(payload[3]) if len(payload) >= 4 else 0
        )
        if level == 0:
            event_type = EVENT_CHANNEL_OFF
            action = "off"
        elif level == 100:
            event_type = EVENT_CHANNEL_ON
            action = "on"
        else:
            event_type = EVENT_CHANNEL_LEVEL
            action = f"{level}%"
        channel_entity = _channel_entity(hass, target_key, channel)
        output_name = (
            channel_entity["name"]
            if channel_entity is not None
            else f"{attributes['target_device']}, channel {channel}"
        )
        attributes.update(
            {
                "channel": channel,
                "level": level,
                "transition_seconds": transition_seconds,
                "summary": f"{output_name}: {action}",
            }
        )
        if channel_entity is not None:
            attributes["target_entity"] = channel_entity["entity_id"]
            attributes["target_entity_name"] = channel_entity["name"]
        attributes.update(_button_attributes(panel_settings, target_address, channel))
        return event_type, attributes

    if telegram.operate_code == OperateCode.SceneControl:
        if len(payload) < 2:
            return None
        attributes.update(
            {
                "area": int(payload[0]),
                "scene": int(payload[1]),
                "summary": (
                    f"{attributes['target_device']}: area {payload[0]}, "
                    f"scene {payload[1]}"
                ),
            }
        )
        return EVENT_SCENE, attributes

    if telegram.operate_code == OperateCode.UniversalSwitchControl:
        if len(payload) < 2:
            return None
        switch_number = int(payload[0])
        status = int(payload[1])
        action = "off" if status == 0 else "on"
        event_type = (
            EVENT_UNIVERSAL_SWITCH_OFF
            if status == 0
            else EVENT_UNIVERSAL_SWITCH_ON
        )
        attributes.update(
            {
                "switch_number": switch_number,
                "status": status,
                "summary": (
                    f"{attributes['target_device']}, universal switch "
                    f"{switch_number}: {action}"
                ),
            }
        )
        return event_type, attributes

    return None
