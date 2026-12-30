"""Device-centric YAML devices, turned into the records UI-managed devices use.

A device-centric entry describes a physical module the same way the options
flow stores it (address, name, model, device_type, channels), so the
platforms set it up through the same code as a device added in the UI.
"""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.const import CONF_ADDRESS, CONF_NAME

from ..catalog import DeviceSpec
from ..const import (
    CONF_AC_HVAC_MODES,
    CONF_CHANNEL_COUNT,
    CONF_CHANNEL_ENABLED,
    CONF_CHANNEL_LOAD_TYPE,
    CONF_CHANNEL_NUMBER,
    CONF_CHANNELS,
    CONF_COLOR_GROUPS,
    CONF_DEVICE_GROUP,
    CONF_DEVICE_TYPE,
    CONF_MAX_TEMP,
    CONF_MIN_TEMP,
    CONF_MODEL,
    CONF_OBJECT_ID,
    CONF_SUGGESTED_AREA,
    CONF_UNIQUE_ID,
    DEVICE_TYPE_DIMMER,
    DEVICE_TYPE_RELAY,
    DOMAIN,
)
from ..managed.logic import (
    build_channel_records,
    build_color_groups,
    format_color_groups,
    model_needs_channel_load_types,
    parse_color_groups,
)

_LOGGER = logging.getLogger(__name__)


def _validate_address(address):
    parts = str(address).strip().split(".")
    if len(parts) != 2 or not all(part.isdigit() for part in parts):
        return None
    subnet, device = (int(part) for part in parts)
    if not (0 <= subnet <= 255 and 0 <= device <= 255):
        return None
    return f"{subnet}.{device}"


def _channel_key(number, keys):
    """Match a YAML channel number to a catalog channel key."""
    for key in keys:
        if str(key) == str(number).strip():
            return key
    return None


def _load_types(
    yaml_channels: list[dict] | None,
    keys: list,
    label: str,
    logger: logging.Logger,
) -> dict | None:
    """Per-channel load_type map for a generic mixed-output model.

    Such a model has no catalog channel_types, so every channel in ``keys``
    must declare its own load_type; returns None (with a warning) if any is
    missing or invalid rather than defaulting it.
    """
    by_key = {}
    for channel in yaml_channels or ():
        key = _channel_key(channel.get(CONF_CHANNEL_NUMBER), keys)
        if key is not None:
            by_key[key] = channel
    channel_types = {}
    for key in keys:
        load_type = by_key.get(key, {}).get(CONF_CHANNEL_LOAD_TYPE)
        if load_type not in (DEVICE_TYPE_RELAY, DEVICE_TYPE_DIMMER):
            logger.warning(
                "%s: channel %s needs load_type %s or %s; skipped",
                label, key, DEVICE_TYPE_RELAY, DEVICE_TYPE_DIMMER,
            )
            return None
        channel_types[key] = load_type
    return channel_types


def _group_channel_keys(
    yaml_channels: list[dict] | None,
    full_keys: list,
    group: str,
    label: str,
    logger: logging.Logger,
) -> list | None:
    """Restrict a ``device_group`` entry to only the channels it lists.

    Without this, a device-centric entry otherwise defaults to the model's
    full channel set, which would duplicate another group's channels (and
    their unique IDs) on this virtual device too. Returns ``None`` (with a
    warning) when the entry lists no channel the model actually has.
    """
    matched = []
    for channel in yaml_channels or ():
        key = _channel_key(channel.get(CONF_CHANNEL_NUMBER), full_keys)
        if key is not None and key not in matched:
            matched.append(key)
    if not matched:
        logger.warning(
            "%s: device_group %r needs its own channels listed; skipped",
            label, group,
        )
        return None
    return matched


def device_record(
    device: dict[str, Any],
    device_catalog: dict[str, DeviceSpec],
    logger: logging.Logger = _LOGGER,
) -> dict[str, Any] | None:
    """Return the managed-device record for one device-centric YAML entry,
    or None (with a warning) when it cannot be set up."""
    address = _validate_address(device.get(CONF_ADDRESS, ""))
    name = device.get(CONF_NAME)
    model = device.get(CONF_MODEL)
    device_type = device.get(CONF_DEVICE_TYPE)
    group = device.get(CONF_DEVICE_GROUP)
    suggested_area = device.get(CONF_SUGGESTED_AREA)
    label = f"YAML device {device.get(CONF_ADDRESS)!r}"
    if address is None:
        logger.warning("%s: address must be subnet.device; skipped", label)
        return None
    spec = device_catalog.get(model)
    if spec is None or spec.device_type is None:
        logger.warning("%s: unknown model %r; skipped", label, model)
        return None
    if spec.device_type != device_type:
        logger.warning(
            "%s: model %s is a %s device, not %s; skipped",
            label, model, spec.device_type, device_type,
        )
        return None

    yaml_channels = device.get(CONF_CHANNELS)
    if spec.capabilities:
        keys = list(spec.capabilities)
    elif spec.configurable_channels:
        # Only the listed outputs exist; their count is not fixed by the model.
        numbers = [c.get(CONF_CHANNEL_NUMBER) for c in yaml_channels or ()]
        try:
            keys = sorted({int(n) for n in numbers}) or [1]
        except (TypeError, ValueError):
            logger.warning("%s: channel numbers must be integers; skipped", label)
            return None
        if keys[0] < 1 or keys[-1] > int(spec.channels):
            logger.warning(
                "%s: channel numbers must be 1..%s; skipped", label, spec.channels
            )
            return None
    else:
        keys = list(range(1, int(spec.channels) + 1))

    if group is not None:
        # A virtual device owns only the channels it lists; the rest belong
        # to sibling groups of the same physical address (device_records()
        # rejects any that overlap). Narrow `keys` before load_type
        # validation below, so a grouped entry only has to declare
        # load_type for its own channels, not the whole address.
        keys = _group_channel_keys(yaml_channels, keys, group, label, logger)
        if keys is None:
            return None

    channel_types = spec.channel_types
    if channel_types is None and model_needs_channel_load_types(spec):
        channel_types = _load_types(yaml_channels, keys, label, logger)
        if channel_types is None:
            return None

    names, existing, disabled = {}, {}, set()
    if yaml_channels is None:
        # No channel list: every channel or capability, named after the device.
        # Same defaults as the options flow ("Hall AC Climate", "Relays 3").
        names = {
            key: f"{name} {str(key).replace('_', ' ').title()}" for key in keys
        }
    for channel in yaml_channels or ():
        key = _channel_key(channel.get(CONF_CHANNEL_NUMBER), keys)
        if key is None:
            logger.warning(
                "%s: model %s has no channel %r; ignored",
                label, model, channel.get(CONF_CHANNEL_NUMBER),
            )
            continue
        names[key] = channel.get(CONF_NAME) or ""
        if not channel.get(CONF_CHANNEL_ENABLED, True):
            disabled.add(key)
        identity = {
            field: channel[field]
            for field in (CONF_OBJECT_ID, CONF_UNIQUE_ID)
            if channel.get(field)
        }
        if identity:
            existing[key] = identity

    channels = build_channel_records(
        DOMAIN, address, device_type, keys, names, existing, channel_types
    )
    for record in channels:
        if record[CONF_CHANNEL_NUMBER] in disabled:
            record[CONF_CHANNEL_ENABLED] = False
    record = {
        CONF_ADDRESS: address,
        CONF_NAME: name,
        CONF_MODEL: model,
        CONF_DEVICE_TYPE: device_type,
        CONF_CHANNEL_COUNT: len(keys),
        CONF_CHANNELS: channels,
    }
    groups = _color_groups(device, device_type, address, name, keys, label, logger)
    if groups:
        record[CONF_COLOR_GROUPS] = groups
    if group is not None:
        record[CONF_DEVICE_GROUP] = group
    if suggested_area:
        record[CONF_SUGGESTED_AREA] = suggested_area
    hvac_modes = device.get(CONF_AC_HVAC_MODES)
    if hvac_modes:
        record[CONF_AC_HVAC_MODES] = list(hvac_modes)
    min_temp = device.get(CONF_MIN_TEMP)
    if min_temp is not None:
        record[CONF_MIN_TEMP] = min_temp
    max_temp = device.get(CONF_MAX_TEMP)
    if max_temp is not None:
        record[CONF_MAX_TEMP] = max_temp
    return record


def _color_groups(device, device_type, address, name, keys, label, logger):
    """Colour group records of a YAML dimmer; invalid groups are skipped."""
    yaml_groups = device.get(CONF_COLOR_GROUPS) or []
    if not yaml_groups:
        return []
    if device_type != DEVICE_TYPE_DIMMER:
        logger.warning("%s: color_groups need a dimmer; ignored", label)
        return []
    try:
        channel_lists = parse_color_groups(
            format_color_groups(yaml_groups), max(keys)
        )
    except (TypeError, ValueError) as err:
        logger.warning("%s: invalid color_groups (%s); ignored", label, err)
        return []
    # YAML may name a group and pin its IDs; the rest uses the UI defaults.
    existing = [
        {k: v for k, v in group.items() if k in ("name", "object_id", "unique_id")}
        | {"channels": [int(c) for c in group["channels"]]}
        for group in yaml_groups
    ]
    return build_color_groups(DOMAIN, address, name, channel_lists, existing)


def device_records(
    devices: list[dict[str, Any]],
    device_catalog: dict[str, DeviceSpec],
    logger: logging.Logger = _LOGGER,
) -> list[dict[str, Any]]:
    """Managed-device records for the device-centric entries of ``devices``.

    A later entry for the same address and ``device_group`` replaces an
    earlier one. Distinct groups at the same address become separate
    records (separate HA devices) as long as their channels don't overlap;
    an entry whose channels collide with another group already claiming
    them at that address is skipped.
    """
    from .dual_mode import is_device_centric

    records: dict[tuple[str, str | None], dict[str, Any]] = {}
    claimed_channels: dict[str, dict[Any, str | None]] = {}
    for device in devices:
        if not is_device_centric(device):
            continue
        record = device_record(device, device_catalog, logger)
        if record is None:
            continue
        address = record[CONF_ADDRESS]
        group = record.get(CONF_DEVICE_GROUP)
        owners = claimed_channels.setdefault(address, {})
        channel_numbers = [c[CONF_CHANNEL_NUMBER] for c in record[CONF_CHANNELS]]
        conflicts = {
            number for number in channel_numbers
            if number in owners and owners[number] != group
        }
        if conflicts:
            logger.warning(
                "YAML device %r: channel(s) %s already belong to another "
                "device_group at this address; skipped",
                device.get(CONF_ADDRESS), sorted(conflicts, key=str),
            )
            continue
        owners.update({number: group for number in channel_numbers})
        records[(address, group)] = record
    return list(records.values())
