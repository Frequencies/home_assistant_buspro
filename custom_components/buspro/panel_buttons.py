"""Read-only button information of HDL smart panels (Button setting tab).

One diagnostic sensor per button: its state is the button name, its
attributes list the targets the button controls. Read from the panel, the
same data HDL Buspro Setup Tool shows.
"""

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory

from .helpers.entity import parse_device_address
from .helpers.panel_settings import panel_settings_definitions
from .pybuspro.devices.panel_settings import BUTTON_MODES


def panel_button_entities(module, hass, config_entry):
    entities = []
    for address, (spec, device_info) in panel_settings_definitions(
        hass, config_entry
    ).items():
        settings = module.get_panel_settings(
            parse_device_address(address), button_count=spec["button_count"]
        )
        for button in range(1, spec["button_count"] + 1):
            entities.append(
                BusproPanelButtonSensor(
                    settings, address, button, device_info, module
                )
            )
    return entities


class BusproPanelButtonSensor(SensorEntity):
    """Name and targets of one panel button."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, settings, address, button, device_info, module):
        self._settings = settings
        self._button = button
        self._module = module
        self._device_update_cb = None
        self._attr_name = f"Button {button} name"
        self._attr_unique_id = f"buspro-{address}-settings-button_{button}"
        self._attr_device_info = device_info

    async def async_added_to_hass(self):
        await super().async_added_to_hass()

        async def _updated(_device):
            self.async_write_ha_state()

        self._device_update_cb = _updated
        self._settings.register_device_updated_cb(_updated)

    async def async_will_remove_from_hass(self):
        if self._device_update_cb is not None:
            self._settings.unregister_device_updated_cb(self._device_update_cb)
            self._device_update_cb = None
        await super().async_will_remove_from_hass()

    @property
    def available(self):
        return (
            bool(self._module.connected)
            and self._settings.button_name(self._button) is not None
        )

    @property
    def native_value(self):
        return self._settings.button_name(self._button)

    @property
    def extra_state_attributes(self):
        attributes = {}
        mode = self._settings.button_mode(self._button)
        if mode is not None:
            attributes["mode"] = BUTTON_MODES.get(mode, f"0x{mode:02X}")
            attributes["target_limit"] = self._settings.target_limit(self._button)
        targets = self._settings.button_targets(self._button)
        if targets is not None:
            attributes["target_count"] = len(targets)
            attributes["targets"] = targets
        return attributes
