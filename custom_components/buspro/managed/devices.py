"""Definitions and helpers for UI-managed Buspro devices."""

from __future__ import annotations

import re
from copy import deepcopy

from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.helpers.device_registry import DeviceInfo

from ..const import (
    CONF_CHANNEL_COUNT,
    CONF_CHANNELS,
    CONF_DEVICE_GROUP,
    CONF_MANAGED_DEVICES,
    CONF_MODEL,
    CONF_SUGGESTED_AREA,
    DATA_BUSPRO_CONFIG,
    DEVICE_TYPE_AC,
    DEVICE_TYPE_COVER,
    DEVICE_TYPE_DIMMER,
    DEVICE_TYPE_DRY_CONTACT,
    DEVICE_TYPE_FAN,
    DEVICE_TYPE_FLOOR_HEATING,
    DEVICE_TYPE_MIXED_OUTPUT,
    DEVICE_TYPE_MULTISENSOR,
    DEVICE_TYPE_RELAY,
    DEVICE_TYPE_UNIVERSAL_SWITCH,
    DOMAIN,
)
from .logic import build_channel_records, models_for_device_type
from ..catalog import DEVICE_CATALOG


DEVICE_TYPE_LABELS = {
    DEVICE_TYPE_RELAY: "Relay",
    DEVICE_TYPE_DIMMER: "Dimmer",
    DEVICE_TYPE_MIXED_OUTPUT: "Mixed dimmer / relay module",
    DEVICE_TYPE_DRY_CONTACT: "Dry contact module",
    DEVICE_TYPE_MULTISENSOR: "Multisensor / panel sensor",
    DEVICE_TYPE_FLOOR_HEATING: "Floor heating module",
    DEVICE_TYPE_AC: "AC controller",
    DEVICE_TYPE_COVER: "Curtain / cover controller",
    DEVICE_TYPE_FAN: "Fan output",
    DEVICE_TYPE_UNIVERSAL_SWITCH: "Universal switch inputs",
}

def models_for_type(device_type: str) -> list[str]:
    """Return models supported by a UI device type."""
    return models_for_device_type(DEVICE_CATALOG, device_type)


def managed_devices(config_entry) -> list[dict]:
    """Return an isolated copy of UI-managed device definitions."""
    return deepcopy(config_entry.options.get(CONF_MANAGED_DEVICES, []))


def yaml_device_owner(hass):
    """Entry ID of the config entry that sets up device-centric YAML devices.

    YAML devices name no gateway, so they belong to the first HDL Buspro
    config entry that can be set up. A disabled or ignored entry never loads,
    so choosing it would silently drop every YAML device.
    """
    entries = [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if getattr(entry, "disabled_by", None) is None
        and getattr(entry, "source", None) != "ignore"
    ]
    return entries[0].entry_id if entries else None


def yaml_managed_devices(hass, config_entry) -> list[dict]:
    """Device-centric YAML devices set up by ``config_entry``, without the
    addresses that are also managed in the UI (the UI definition wins)."""
    data = getattr(hass, "data", None)
    if not isinstance(data, dict):
        return []
    devices = data.get(DATA_BUSPRO_CONFIG, {}).get("yaml_managed_devices", [])
    if not devices or yaml_device_owner(hass) != config_entry.entry_id:
        return []
    ui_addresses = {
        device[CONF_ADDRESS]
        for device in config_entry.options.get(CONF_MANAGED_DEVICES, [])
    }
    return [device for device in devices if device[CONF_ADDRESS] not in ui_addresses]


def runtime_managed_devices(hass, config_entry) -> list[dict]:
    """Devices the platforms set up for ``config_entry``: the ones managed in
    the UI plus device-centric YAML devices."""
    return list(config_entry.options.get(CONF_MANAGED_DEVICES, [])) + (
        yaml_managed_devices(hass, config_entry)
    )


def validate_physical_address(address: str) -> str | None:
    """Normalize a subnet.device address, or return None when invalid."""
    match = re.fullmatch(r"\s*(\d{1,3})\.(\d{1,3})\s*", address)
    if match is None:
        return None
    subnet, device = (int(part) for part in match.groups())
    if not 0 <= subnet <= 255 or not 0 <= device <= 255:
        return None
    return f"{subnet}.{device}"


def build_channels(
    address: str,
    device_type: str,
    device_name: str,
    channel_keys: list[int | str],
    names: dict[int | str, str] | None = None,
    existing_channels: dict[int | str, dict] | None = None,
    channel_types: dict[int | str, str] | None = None,
) -> list[dict]:
    """Build serializable channel definitions."""
    return build_channel_records(
        DOMAIN,
        address,
        device_type,
        channel_keys,
        names,
        existing_channels,
        channel_types,
    )


def managed_device_info(device_config: dict) -> DeviceInfo:
    """Build Device Registry metadata for a UI-managed device.

    A device-centric YAML entry that splits its physical address across
    several ``device_group`` entries gets one identity per group; an entry
    without one (every UI-managed device, and plain YAML devices) keeps the
    pre-existing identity of the bare address.
    """
    address = device_config[CONF_ADDRESS]
    group = device_config.get(CONF_DEVICE_GROUP)
    identifier = address if group is None else f"{address}-{group}"
    info = DeviceInfo(
        identifiers={(DOMAIN, identifier)},
        name=device_config[CONF_NAME],
        manufacturer="HDL",
        model=device_config[CONF_MODEL],
        serial_number=address,
    )
    suggested_area = device_config.get(CONF_SUGGESTED_AREA)
    if suggested_area:
        info["suggested_area"] = suggested_area
    return info


def channel_count(device_config: dict) -> int:
    """Return configured channel/capability count."""
    return int(device_config.get(CONF_CHANNEL_COUNT, len(device_config[CONF_CHANNELS])))
