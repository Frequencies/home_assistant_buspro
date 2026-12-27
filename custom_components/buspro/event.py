"""Event platform: smart-panel buttons and logic-controller telegrams."""

from .const import DATA_BUSPRO_CONFIG
from .logic_controller.event import logic_controller_events
from .panel.event import panel_events


async def async_setup_entry(hass, config_entry, async_add_entities):
    """Set up events for supported catalog and UI-managed devices."""
    module = hass.data[DATA_BUSPRO_CONFIG]["entry_modules"][config_entry.entry_id]
    entities = panel_events(hass, module, config_entry)
    entities.extend(logic_controller_events(hass, module, config_entry))
    async_add_entities(entities)
