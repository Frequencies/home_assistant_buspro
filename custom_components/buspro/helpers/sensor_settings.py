"""Helpers for multisensor configuration (compensation, PIR sensitivity)."""

from ..catalog import DEVICE_CATALOG
from ..const import CONF_MANAGED_DEVICES
from ..managed import managed_device_info
from .entity import registry_device_definitions


def sensor_settings_definitions(hass, config_entry):
    """Return ``{address: (settings_spec, device_info)}`` for supported models."""
    definitions = {}
    for device in registry_device_definitions(hass, config_entry):
        spec = DEVICE_CATALOG.get(device.get("model"), {})
        if spec.get("sensor_settings"):
            definitions[device["address"]] = (
                spec["sensor_settings"],
                device["device_info"],
            )

    for device_config in config_entry.options.get(CONF_MANAGED_DEVICES, []):
        spec = DEVICE_CATALOG.get(device_config.get("model"), {})
        if spec.get("sensor_settings"):
            definitions[device_config["address"]] = (
                spec["sensor_settings"],
                managed_device_info(device_config),
            )
    return definitions
