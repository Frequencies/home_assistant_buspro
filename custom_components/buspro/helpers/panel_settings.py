"""Helpers for smart-panel configuration (brightness, press times, indicators)."""

from .sensor_settings import settings_definitions


def panel_settings_definitions(hass, config_entry):
    """Return ``{address: (settings_spec, device_info)}`` for supported panels."""
    return settings_definitions(hass, config_entry, "panel_settings")
