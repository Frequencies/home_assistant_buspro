"""Shared helpers for Buspro entities."""

import logging
import re

from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo

from ..catalog import DEVICE_CATALOG, DeviceSpec
from ..managed.logic import registry_disabled_update
from ..const import (
    CONF_MANUFACTURER,
    CONF_MODEL,
    DEFAULT_MANUFACTURER,
    DEFAULT_SENSOR_MODEL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


def catalog_sensor(module, address, device_config, profile=None):
    """Return the shared Sensor for a multisensor, configured from the catalog.

    A ``profile`` the user chose explicitly wins, including ``sensor_status``.
    Only a missing profile (``None``) falls back to the catalog profile.
    """
    spec = DEVICE_CATALOG.get(device_config.get(CONF_MODEL, "")) or DeviceSpec()
    if profile is None:
        profile = spec.profile
    return module.get_sensor(
        address,
        profile=profile,
        motion_uv_switch=spec.motion_uv_switch,
        name=device_config["name"],
    )


def parse_device_address(address):
    """Parse a subnet.device address."""
    parts = address.split(".")
    if len(parts) != 2:
        raise ValueError(f"Expected subnet.device address, got {address!r}")
    return int(parts[0]), int(parts[1])


def physical_address_of(identifier: str) -> str:
    """The real subnet.device address from a Device Registry identifier.

    A plain device's identifier is just the address ("1.5"). A
    device_group entry's identifier has a "-{group}" suffix appended
    (see managed_device_info) - the address itself never contains "-",
    so splitting on the first one recovers it in both cases.
    """
    return identifier.split("-", 1)[0]


def address_key(address):
    """Return the normalized subnet.device key for an address."""
    if isinstance(address, str):
        parts = address.split(".")
    else:
        parts = list(address)
    if len(parts) != 2:
        raise ValueError(f"Expected subnet.device address, got {address!r}")
    return f"{int(parts[0])}.{int(parts[1])}"


def device_info_for_address(hass, address, name=None, model=None):
    """Build generic metadata, preserving existing registry information.

    Searches across every config entry (config_entry_id=None): a device
    here may predate the caller's own entry, or belong to a different one
    entirely, and this is only ever a best-effort "don't clobber an
    existing name" lookup, not an ownership check.
    """
    key = address_key(address)
    existing_matches = dr.async_get(hass).async_get_devices(
        identifiers={(DOMAIN, key)}, config_entry_id=None
    )
    existing = existing_matches[0] if existing_matches else None
    return DeviceInfo(
        identifiers={(DOMAIN, key)},
        name=(
            name
            or (existing.name_by_user if existing is not None else None)
            or (existing.name if existing is not None else None)
            or f"HDL Buspro {key}"
        ),
        manufacturer=(
            existing.manufacturer
            if existing is not None and existing.manufacturer
            else DEFAULT_MANUFACTURER
        ),
        model=(
            model
            or (existing.model if existing is not None else None)
            or "Buspro device"
        ),
        serial_number=key,
    )


def registry_device_metadata(hass, address):
    """Return user-visible metadata for a registered physical address."""
    key = address_key(address)
    matches = dr.async_get(hass).async_get_devices(
        identifiers={(DOMAIN, key)}, config_entry_id=None
    )
    device = matches[0] if matches else None
    if device is None:
        return {
            "address": key,
            "name": f"HDL Buspro {key}",
            "model": "Buspro device",
        }
    return {
        "address": key,
        "name": device.name_by_user or device.name or f"HDL Buspro {key}",
        "model": device.model or "Buspro device",
    }


def registry_device_definitions(hass, config_entry):
    """Return address/model metadata already known by the Device Registry.

    A device_group entry's identifier carries a "-{group}" suffix, but it's
    still the same physical address underneath - resolved via
    physical_address_of() so it's included here too (not silently skipped),
    and deduplicated so a module split into several groups is only
    processed once, not once per group.
    """
    definitions = []
    seen_addresses = set()
    registry = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(registry, config_entry.entry_id):
        address = None
        for identifier in device.identifiers:
            if len(identifier) >= 2 and identifier[0] == DOMAIN:
                try:
                    address = address_key(physical_address_of(identifier[1]))
                except (TypeError, ValueError):
                    pass
                break
        if address is None or address in seen_addresses:
            continue
        seen_addresses.add(address)
        definitions.append(
            {
                "address": address,
                "name": device.name_by_user or device.name or f"HDL Buspro {address}",
                "model": device.model,
                "device_info": device_info_for_address(hass, address),
            }
        )
    return definitions


def channel_number_from_unique_id(unique_id, address):
    """Extract a physical channel from legacy or managed unique IDs."""
    subnet, device = parse_device_address(address)
    patterns = (
        rf"^\(\s*{subnet}\s*,\s*{device}\s*\)-(\d+)$",
        rf"^{re.escape(DOMAIN)}-{re.escape(address)}-[^-]+-(\d+)$",
    )
    for pattern in patterns:
        match = re.fullmatch(pattern, unique_id or "")
        if match is not None:
            return int(match.group(1))
    return None


def build_device_info(device_config):
    """Build stable Device Registry metadata for a physical Buspro device."""
    address = address_key(device_config["address"])
    return DeviceInfo(
        identifiers={(DOMAIN, address)},
        name=device_config["name"],
        manufacturer=device_config.get(CONF_MANUFACTURER, DEFAULT_MANUFACTURER),
        model=device_config.get(CONF_MODEL, DEFAULT_SENSOR_MODEL),
        serial_number=address,
    )


def attach_entity_to_physical_device(hass, entity, address):
    """Attach an entity to its config-entry-owned physical device.

    Looks up the entity's own ``device_info`` identifiers when set (the
    correct device even for a device_group entry, whose identifier carries
    a "-{group}" suffix the bare address lookup would miss); falls back to
    the bare address for an entity with no device_info at all (true
    legacy YAML entities).
    """
    device_info = getattr(entity, "device_info", None)
    identifiers = device_info.identifiers if device_info is not None else None
    if identifiers:
        lookup_identifiers = identifiers
        label = next(iter(identifiers))[1]
    else:
        label = address_key(address)
        lookup_identifiers = {(DOMAIN, label)}
    # config_entry_id=None: searches every entry, matching the pre-existing
    # (ambiguity-tolerant) behaviour - this entity's own config entry isn't
    # threaded this far down, and a buspro identifier is only ever owned
    # by one entry in practice.
    matches = dr.async_get(hass).async_get_devices(
        identifiers=lookup_identifiers, config_entry_id=None
    )
    device = matches[0] if matches else None
    if device is None:
        _LOGGER.warning(
            "Cannot attach %s: Buspro physical device %s is not registered",
            entity.entity_id,
            label,
        )
        return

    entity_registry = er.async_get(hass)
    registry_entry = entity_registry.async_get(entity.entity_id)
    if registry_entry is None:
        _LOGGER.warning(
            "Cannot attach %s to Buspro device %s: entity is not registered",
            entity.entity_id,
            label,
        )
        return

    if registry_entry.device_id != device.id:
        try:
            entity_registry.async_update_entity(entity.entity_id, device_id=device.id)
        except Exception:  # pragma: no cover - HA registry guardrail
            _LOGGER.warning(
                "Failed to attach %s to Buspro device %s",
                entity.entity_id,
                label,
                exc_info=True,
            )


def sync_registry_enabled_state(entity_registry, domain, unique_id, channel_enabled):
    """Disable empty managed channels and re-enable configured ones.

    Only integration-owned disabled state is touched; a channel the user
    disabled stays disabled. Returns whether the entity should run.
    """
    entity_id = entity_registry.async_get_entity_id(domain, DOMAIN, unique_id)
    if entity_id is None:
        return channel_enabled

    entry = entity_registry.async_get(entity_id)
    should_update, disabled_by = registry_disabled_update(
        channel_enabled, entry.disabled_by
    )
    if should_update:
        entry = entity_registry.async_update_entity(
            entity_id,
            disabled_by=(
                er.RegistryEntryDisabler.INTEGRATION
                if disabled_by == "integration"
                else None
            ),
        )
    return channel_enabled and entry.disabled_by is None


def managed_channel_state(entity_registry, domain, channel):
    """Return ``(enabled, create)`` for a managed channel.

    ``enabled``: the channel is configured (it has a name and is not disabled
    in YAML); its entity is created disabled otherwise, and an entity the
    integration disabled earlier is enabled again once it is configured.
    ``create``: False when the user disabled the entity of a configured
    channel; no entity and no protocol object are created for it then.
    """
    enabled = bool(channel.get("enabled", True))
    runtime_enabled = sync_registry_enabled_state(
        entity_registry, domain, channel["unique_id"], enabled
    )
    return enabled, runtime_enabled or not enabled
