"""Device-centric YAML devices, turned into the records UI-managed devices use.

A device-centric entry describes a physical module the same way the options
flow stores it (address, name, model, device_type, channels), so the
platforms set it up through the same code as a device added in the UI.
"""

from __future__ import annotations

import logging

from homeassistant.const import CONF_ADDRESS, CONF_NAME

from ..const import (
    CONF_CHANNEL_COUNT,
    CONF_CHANNEL_ENABLED,
    CONF_CHANNEL_NUMBER,
    CONF_CHANNELS,
    CONF_COLOR_GROUPS,
    CONF_DEVICE_TYPE,
    CONF_MODEL,
    CONF_OBJECT_ID,
    CONF_UNIQUE_ID,
    DEVICE_TYPE_DIMMER,
    DOMAIN,
)
from ..managed.logic import (
    build_channel_records,
    build_color_groups,
    format_color_groups,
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


def device_record(device, device_catalog, logger=_LOGGER):
    """Return the managed-device record for one device-centric YAML entry,
    or None (with a warning) when it cannot be set up."""
    address = _validate_address(device.get(CONF_ADDRESS, ""))
    name = device.get(CONF_NAME)
    model = device.get(CONF_MODEL)
    device_type = device.get(CONF_DEVICE_TYPE)
    label = f"YAML device {device.get(CONF_ADDRESS)!r}"
    if address is None:
        logger.warning("%s: address must be subnet.device; skipped", label)
        return None
    spec = device_catalog.get(model)
    if spec is None or "device_type" not in spec:
        logger.warning("%s: unknown model %r; skipped", label, model)
        return None
    if spec["device_type"] != device_type:
        logger.warning(
            "%s: model %s is a %s device, not %s; skipped",
            label, model, spec["device_type"], device_type,
        )
        return None

    yaml_channels = device.get(CONF_CHANNELS)
    if "capabilities" in spec:
        keys = list(spec["capabilities"])
    elif spec.get("configurable_channels", False):
        # Only the listed outputs exist; their count is not fixed by the model.
        numbers = [c.get(CONF_CHANNEL_NUMBER) for c in yaml_channels or ()]
        try:
            keys = sorted({int(n) for n in numbers}) or [1]
        except (TypeError, ValueError):
            logger.warning("%s: channel numbers must be integers; skipped", label)
            return None
        if keys[0] < 1 or keys[-1] > int(spec["channels"]):
            logger.warning(
                "%s: channel numbers must be 1..%s; skipped", label, spec["channels"]
            )
            return None
    else:
        keys = list(range(1, int(spec["channels"]) + 1))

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
        DOMAIN, address, device_type, keys, names, existing, spec.get("channel_types")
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


def device_records(devices, device_catalog, logger=_LOGGER):
    """Managed-device records for the device-centric entries of ``devices``.

    A later entry for the same address replaces an earlier one.
    """
    from .dual_mode import is_device_centric

    records = {}
    for device in devices:
        if not is_device_centric(device):
            continue
        record = device_record(device, device_catalog, logger)
        if record is not None:
            records[record[CONF_ADDRESS]] = record
    return list(records.values())
