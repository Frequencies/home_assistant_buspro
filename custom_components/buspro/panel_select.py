"""Configuration selects for HDL Buspro smart panels (platform code of ``select.py``).

Per button: the indicator RGB mode and the on / off indicator colors, stored
in the panel itself (the same values HDL Buspro Setup Tool edits).
"""

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.exceptions import HomeAssistantError

from .const import DATA_BUSPRO_CONFIG
from .dimmer import dimmer_settings_definitions
from .helpers.entity import parse_device_address
from .panel import granite_settings_definitions, panel_settings_definitions
from .pybuspro.devices import granite
from .pybuspro.devices.dimmer import CURVES, dimming_curve_field
from .pybuspro.devices.panel import (
    BUTTON_MODES,
    COLORS,
    MAX_MODE_BUTTONS,
    button_mode_field,
    indicator_mode_field,
    indicator_off_color_field,
    indicator_on_color_field,
)

MODE_OPTIONS = {
    0: "No action",
    1: "Flash once",
    2: "Last status",
}
BUTTON_MODE_OPTIONS = {label: code for code, label in BUTTON_MODES.items()}
COLOR_OPTIONS = {name.capitalize(): rgb for name, rgb in COLORS.items()}
FUNCTION_OPTIONS = {
    name.replace("_", " ").capitalize(): code
    for code, name in granite.FUNCTION_NAMES.items()
}
LANGUAGE_OPTIONS = {name: code for code, name in granite.LANGUAGES.items()}
TEMPERATURE_ACCURACY_OPTIONS = {"0.5 °C": 0, "1 °C": 1}


async def async_setup_entry(hass, config_entry, async_add_entities):
    module = hass.data[DATA_BUSPRO_CONFIG]["entry_modules"][config_entry.entry_id]
    entities = []
    for address, (spec, device_info) in panel_settings_definitions(
        hass, config_entry
    ).items():
        settings = module.get_panel_settings(
            parse_device_address(address), button_count=spec["button_count"]
        )
        for button in range(1, min(spec["button_count"], MAX_MODE_BUTTONS) + 1):
            entities.append(
                BusproPanelSettingSelect(
                    settings,
                    address,
                    button_mode_field(button),
                    f"Button {button} mode",
                    BUTTON_MODE_OPTIONS,
                    device_info,
                    module,
                )
            )
        for button in range(1, spec["button_count"] + 1):
            entities.append(
                BusproPanelSettingSelect(
                    settings,
                    address,
                    indicator_mode_field(button),
                    f"Button {button} indicator mode",
                    {label: mode for mode, label in MODE_OPTIONS.items()},
                    device_info,
                    module,
                )
            )
            for field, name in (
                (indicator_on_color_field(button), "on color"),
                (indicator_off_color_field(button), "off color"),
            ):
                entities.append(
                    BusproPanelSettingSelect(
                        settings,
                        address,
                        field,
                        f"Button {button} indicator {name}",
                        COLOR_OPTIONS,
                        device_info,
                        module,
                    )
                )
    entities.extend(_granite_selects(module, hass, config_entry))
    entities.extend(_dimmer_curve_selects(module, hass, config_entry))
    async_add_entities(entities)


def _granite_selects(module, hass, config_entry):
    entities = []
    for address, (_spec, device_info) in granite_settings_definitions(
        hass, config_entry
    ).items():
        settings = module.get_granite_settings(parse_device_address(address))
        entities.append(
            BusproPanelSettingSelect(
                settings,
                address,
                granite.TEMPERATURE_ACCURACY,
                "Temperature display accuracy",
                TEMPERATURE_ACCURACY_OPTIONS,
                device_info,
                module,
            )
        )
        entities.append(
            BusproPanelSettingSelect(
                settings,
                address,
                granite.LANGUAGE,
                "Display language",
                LANGUAGE_OPTIONS,
                device_info,
                module,
            )
        )
        for number in range(1, granite.FUNCTION_COUNT + 1):
            entities.append(
                BusproPanelSettingSelect(
                    settings,
                    address,
                    granite.function_shortcut_field(number),
                    f"Function shortcut {number}",
                    FUNCTION_OPTIONS,
                    device_info,
                    module,
                )
            )
    return entities


def _dimmer_curve_selects(module, hass, config_entry):
    entities = []
    curve_options = {label: code for code, label in CURVES.items()}
    for address, (blocks, channel_count, device_info) in dimmer_settings_definitions(
        hass, config_entry
    ).items():
        if "curve" not in blocks:
            continue
        settings = module.get_dimmer_settings(
            parse_device_address(address), channel_count, blocks
        )
        for channel in range(1, channel_count + 1):
            entities.append(
                BusproDimmerSettingSelect(
                    settings,
                    address,
                    dimming_curve_field(channel),
                    f"Channel {channel} dimming curve",
                    curve_options,
                    device_info,
                    module,
                )
            )
    return entities


class BusproPanelSettingSelect(SelectEntity):
    """One option list stored in a smart panel."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_has_entity_name = True
    _attr_should_poll = False
    _device_label = "Panel"

    def __init__(self, settings, address, field, name, options, device_info, module):
        self._settings = settings
        self._field = field
        self._module = module
        self._options_by_label = dict(options)
        self._labels_by_value = {value: label for label, value in options.items()}
        self._device_update_cb = None
        self._attr_name = name
        self._attr_unique_id = f"buspro-{address}-settings-{field}"
        self._attr_options = list(options)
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
        return bool(self._module.connected) and self._settings.loaded(self._field)

    @property
    def current_option(self):
        # A color set to something the list does not offer (e.g. from the
        # Setup Tool's additional colors) has no label and shows as unknown.
        return self._labels_by_value.get(self._settings.value(self._field))

    async def async_select_option(self, option):
        if not self._settings.loaded(self._field):
            raise HomeAssistantError(f"{self._device_label} settings have not been read yet")
        try:
            ok = await self._settings.write(self._field, self._options_by_label[option])
        except (KeyError, ValueError) as err:
            raise HomeAssistantError(f"Invalid option {option!r}") from err
        if not ok:
            raise HomeAssistantError(
                f"{self._device_label} did not confirm the new {self._attr_name.lower()}"
            )


class BusproDimmerSettingSelect(BusproPanelSettingSelect):
    """One per-channel option list stored in a dimmer."""

    _device_label = "Dimmer"
