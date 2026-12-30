"""Pure helpers for Buspro managed-device configuration."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    # Only for type checkers: a real import here would break this module's
    # standalone loading (see the managed-device-logic tests).
    from ..catalog import DeviceSpec


def model_needs_channel_load_types(spec: "DeviceSpec") -> bool:
    """Return whether a catalog model's channels need their own load type.

    A generic mixed-output model has no fixed catalog channel_types map, so
    each channel must say whether it is a relay or a dimmer itself (only
    device-centric YAML can supply that today; such a model is left out of
    GUI model pickers until they can collect it too).

    The import is local so this module, like its siblings here, stays
    loadable standalone (see the managed-device-logic tests).
    """
    from ..const import DEVICE_TYPE_MIXED_OUTPUT

    return (
        spec.device_type == DEVICE_TYPE_MIXED_OUTPUT
        and spec.configurable_channels
        and spec.channel_types is None
    )


def managed_unique_ids(devices):
    """Return unique IDs owned by a collection of managed devices.

    A channel inside a colour group has no light of its own, so its ID is not
    owned; the group's light is.
    """
    owned = set()
    for device in devices:
        grouped = grouped_channels(device)
        owned.update(
            channel["unique_id"]
            for channel in device.get("channels", ())
            if channel.get("unique_id") and channel.get("number") not in grouped
        )
        owned.update(
            group["unique_id"]
            for group in device.get("color_groups", ())
            if group.get("unique_id")
        )
    return owned


# Colour groups: 3 channels are an RGB light, 4 an RGBW light.
COLOR_GROUP_SIZES = (3, 4)


def grouped_channels(device):
    """Channel numbers that belong to a colour group of ``device``."""
    return {
        int(channel)
        for group in device.get("color_groups", ())
        for channel in group.get("channels", ())
    }


def parse_color_groups(text, channel_count):
    """Parse "1,2,3; 4,5,6,7" into channel lists.

    Groups are separated by ";" (or new lines), channels by "," or spaces, in
    colour order: red, green, blue and, for RGBW, white. Raises ValueError for
    a wrong size, an unknown channel or a channel used twice.
    """
    groups = []
    used = set()
    for part in str(text or "").replace("\n", ";").split(";"):
        numbers = part.replace(",", " ").split()
        if not numbers:
            continue
        try:
            channels = [int(number) for number in numbers]
        except ValueError as err:
            raise ValueError(f"not a channel number in {part.strip()!r}") from err
        if len(channels) not in COLOR_GROUP_SIZES:
            raise ValueError(f"{part.strip()!r} needs 3 (RGB) or 4 (RGBW) channels")
        for channel in channels:
            if not 1 <= channel <= int(channel_count):
                raise ValueError(f"channel {channel} does not exist")
            if channel in used:
                raise ValueError(f"channel {channel} is used twice")
            used.add(channel)
        groups.append(channels)
    return groups


def format_color_groups(groups):
    """The text form of ``groups`` (the inverse of ``parse_color_groups``)."""
    return "; ".join(
        ", ".join(str(channel) for channel in group.get("channels", ()))
        for group in groups
    )


def build_color_groups(domain, address, device_name, channel_lists, existing=None):
    """Colour group records with stable identities.

    A group keeps its name and IDs while it uses the same channels; the IDs
    are derived from the channels so a YAML group matches the UI one.
    """
    existing = {
        tuple(group["channels"]): group for group in existing or ()
    }
    address_part = address.replace(".", "_")
    records = []
    for index, channels in enumerate(channel_lists, start=1):
        key = tuple(int(channel) for channel in channels)
        current = existing.get(key, {})
        channel_part = "_".join(str(channel) for channel in key)
        mode = "RGBW" if len(key) == 4 else "RGB"
        default_name = f"{device_name} {mode}"
        if len(channel_lists) > 1:
            default_name = f"{default_name} {index}"
        records.append({
            "channels": list(key),
            "name": current.get("name") or default_name,
            "object_id": current.get(
                "object_id", f"hdl_buspro_color_light_{address_part}_{channel_part}"
            ),
            "unique_id": current.get(
                "unique_id", f"{domain}-{address}-color-{channel_part}"
            ),
        })
    return records


def removed_managed_unique_ids(old_devices, new_devices):
    """Return only managed entity IDs removed by an options update."""
    return managed_unique_ids(old_devices) - managed_unique_ids(new_devices)


def fixed_channel_count(device_catalog, model):
    """Return a catalogued model's physical channel count, if fixed."""
    spec = device_catalog.get(model)
    if spec is None or spec.channels is None or spec.configurable_channels:
        return None
    return int(spec.channels)


def models_for_device_type(device_catalog, device_type):
    """Return catalog models exposed by one GUI device-type choice."""
    return [
        model
        for model, spec in device_catalog.items()
        if spec.device_type == device_type
        and not model_needs_channel_load_types(spec)
    ]


def is_channel_configured(name):
    """Return whether a channel name opts the channel into runtime setup."""
    return bool((name or "").strip())


def is_runtime_channel(channel):
    """Return whether a managed channel should create a protocol object."""
    return bool(channel.get("enabled", True))


def channel_device_type(device_type, channel):
    """Return a channel's platform type, falling back to its parent device."""
    return channel.get("device_type", device_type)


def channels_for_device_type(device, device_type):
    """Return channels routed to a Home Assistant platform type."""
    parent_type = device["device_type"]
    return [
        channel
        for channel in device.get("channels", ())
        if channel_device_type(parent_type, channel) == device_type
    ]


def build_channel_records(
    domain,
    address,
    device_type,
    channel_keys,
    names=None,
    existing_channels=None,
    channel_types=None,
):
    """Build channels while preserving existing registry identities."""
    names = names or {}
    existing_channels = existing_channels or {}
    channel_types = channel_types or {}
    address_part = address.replace(".", "_")
    records = []
    for channel in channel_keys:
        name = names.get(channel, "")
        channel_part = str(channel).replace("-", "_")
        existing = existing_channels.get(channel, {})
        effective_type = channel_types.get(channel, device_type)
        record = {
            "number": channel,
            "name": name,
            "enabled": is_channel_configured(name),
            "object_id": existing.get(
                "object_id",
                f"hdl_buspro_{effective_type}_{address_part}_{channel_part}",
            ),
            "unique_id": existing.get(
                "unique_id", f"{domain}-{address}-{effective_type}-{channel}"
            ),
        }
        if channel in channel_types:
            record["device_type"] = effective_type
        records.append(record)
    return records


def registry_disabled_update(channel_enabled, current_disabled_by):
    """Return whether and how integration-owned disabled state should change."""
    if not channel_enabled and current_disabled_by is None:
        return True, "integration"
    if channel_enabled and current_disabled_by == "integration":
        return True, None
    return False, current_disabled_by
