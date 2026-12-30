"""HDL dimmers: which configured devices support diagnostics and settings."""

from ..catalog import DEVICE_CATALOG, DeviceSpec
from ..helpers.entity import registry_device_definitions
from ..managed import managed_device_info, runtime_managed_devices


def _dimmers_with(hass, config_entry, key):
    """Yield ``(address, catalog spec, device_info)`` of dimmers having ``key``."""
    found = {}
    for device in registry_device_definitions(hass, config_entry):
        spec = DEVICE_CATALOG.get(device.get("model")) or DeviceSpec()
        if getattr(spec, key):
            found[device["address"]] = (spec, device["device_info"])

    for device_config in runtime_managed_devices(hass, config_entry):
        spec = DEVICE_CATALOG.get(device_config.get("model")) or DeviceSpec()
        if getattr(spec, key):
            found[device_config["address"]] = (
                spec,
                managed_device_info(device_config),
            )
    return found


def dimmer_diagnostic_definitions(hass, config_entry):
    """Return configured dimmers that support extended diagnostics."""
    return {
        address: (int(spec.channels), device_info)
        for address, (spec, device_info) in _dimmers_with(
            hass, config_entry, "dimmer_diagnostics"
        ).items()
    }


def dimmer_settings_definitions(hass, config_entry):
    """Return ``{address: (blocks, channel_count, device_info)}`` of dimmers
    whose per-channel settings can be edited."""
    return {
        address: (tuple(spec.dimmer_settings), int(spec.channels), device_info)
        for address, (spec, device_info) in _dimmers_with(
            hass, config_entry, "dimmer_settings"
        ).items()
    }
