"""HDL smart panels: which configured devices have buttons and settings."""

from ..helpers.sensor_settings import settings_definitions
from ..catalog import DEVICE_CATALOG
from ..const import CONF_MANAGED_DEVICES
from ..helpers.entity import registry_device_definitions
from ..managed import managed_device_info


def panel_settings_definitions(hass, config_entry):
    """Return ``{address: (settings_spec, device_info)}`` for supported panels."""
    return settings_definitions(hass, config_entry, "panel_settings")


def panel_definitions(hass, config_entry):
    """Return supported panel addresses and their entity metadata."""
    panels = {}

    for device in registry_device_definitions(hass, config_entry):
        spec = DEVICE_CATALOG.get(device.get("model"), {})
        if spec.get("panel_actions") or spec.get("button_count"):
            panels[device["address"]] = (
                device["name"],
                int(spec.get("button_count", 0)),
                device["device_info"],
            )

    for device_config in config_entry.options.get(CONF_MANAGED_DEVICES, []):
        spec = DEVICE_CATALOG.get(device_config.get("model"), {})
        if spec.get("panel_actions") or spec.get("button_count"):
            panels[device_config["address"]] = (
                device_config["name"],
                int(spec.get("button_count", 0)),
                managed_device_info(device_config),
            )

    return panels
