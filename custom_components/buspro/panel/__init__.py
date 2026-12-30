"""HDL smart panels: which configured devices have buttons and settings."""

from ..helpers.sensor_settings import settings_definitions
from ..catalog import DEVICE_CATALOG, DeviceSpec
from ..helpers.entity import registry_device_definitions
from ..managed import managed_device_info, runtime_managed_devices


def panel_settings_definitions(hass, config_entry):
    """Return ``{address: (settings_spec, device_info)}`` for supported panels."""
    return settings_definitions(hass, config_entry, "panel_settings")


def granite_settings_definitions(hass, config_entry):
    """Return ``{address: (granite_settings_spec, device_info)}`` for Granite panels."""
    return settings_definitions(hass, config_entry, "granite_settings")


def panel_definitions(hass, config_entry):
    """Return supported panel addresses and their entity metadata."""
    panels = {}

    for device in registry_device_definitions(hass, config_entry):
        spec = DEVICE_CATALOG.get(device.get("model")) or DeviceSpec()
        if spec.panel_actions or spec.button_count:
            panels[device["address"]] = (
                device["name"],
                spec.button_count,
                device["device_info"],
            )

    for device_config in runtime_managed_devices(hass, config_entry):
        spec = DEVICE_CATALOG.get(device_config.get("model")) or DeviceSpec()
        if spec.panel_actions or spec.button_count:
            panels[device_config["address"]] = (
                device_config["name"],
                spec.button_count,
                managed_device_info(device_config),
            )

    return panels
