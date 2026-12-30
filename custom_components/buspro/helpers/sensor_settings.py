"""Helpers for multisensor configuration (compensation, PIR sensitivity)."""

from ..catalog import DEVICE_CATALOG, DeviceSpec
from .entity import registry_device_definitions
from ..managed import managed_device_info, runtime_managed_devices


def sensor_settings_definitions(hass, config_entry):
    """Return ``{address: (settings_spec, device_info)}`` for supported models."""
    return settings_definitions(hass, config_entry, "sensor_settings")


def settings_definitions(hass, config_entry, key):
    """Return ``{address: (catalog spec's ``key`` attribute, device_info)}``
    for models where it is set."""
    definitions = {}
    for device in registry_device_definitions(hass, config_entry):
        spec = DEVICE_CATALOG.get(device.get("model")) or DeviceSpec()
        value = getattr(spec, key)
        if value:
            definitions[device["address"]] = (value, device["device_info"])

    for device_config in runtime_managed_devices(hass, config_entry):
        spec = DEVICE_CATALOG.get(device_config.get("model")) or DeviceSpec()
        value = getattr(spec, key)
        if value:
            definitions[device_config["address"]] = (
                value,
                managed_device_info(device_config),
            )
    return definitions
