"""Text entities for the button targets of HDL Buspro smart panels.

One text entity per button (and a second one for the second action of the
two-action modes) holds the whole target list as ``subnet.device:channel`` in
a comma separated list, optionally ``=level`` (default 100 == ON), for example
``2.5:4, 2.5:5=50``. Editing it rewrites the slots that changed, the same as
HDL Buspro Setup Tool's Button setting tab.
"""

from homeassistant.components.text import TextEntity, TextMode
from homeassistant.const import EntityCategory
from homeassistant.exceptions import HomeAssistantError

from .const import DATA_BUSPRO_CONFIG
from .helpers.entity import parse_device_address
from .panel import granite_settings_definitions, panel_settings_definitions
from .pybuspro.devices import granite
from .pybuspro.devices.panel import (
    BUTTON_MODES,
    FIRST_ACTION,
    MAX_MODE_BUTTONS,
    MODE_ACTIONS,
    SECOND_ACTION,
    format_target,
    parse_targets,
)

MAX_TEXT_LENGTH = 255  # Home Assistant's limit for a text state


async def async_setup_entry(hass, config_entry, async_add_entities):
    module = hass.data[DATA_BUSPRO_CONFIG]["entry_modules"][config_entry.entry_id]
    entities = panel_target_entities(module, hass, config_entry)
    entities.extend(granite_text_entities(module, hass, config_entry))
    async_add_entities(entities)


def panel_target_entities(module, hass, config_entry):
    entities = []
    for address, (spec, device_info) in panel_settings_definitions(
        hass, config_entry
    ).items():
        settings = module.get_panel_settings(
            parse_device_address(address), button_count=spec["button_count"]
        )
        # The button mode block holds four modes, so only four buttons can have
        # targets edited here.
        for button in range(1, min(spec["button_count"], MAX_MODE_BUTTONS) + 1):
            for action in (FIRST_ACTION, SECOND_ACTION):
                entities.append(
                    BusproPanelTargetsText(
                        settings, address, button, action, device_info, module
                    )
                )
    return entities


def granite_text_entities(module, hass, config_entry):
    entities = []
    for address, (_spec, device_info) in granite_settings_definitions(
        hass, config_entry
    ).items():
        settings = module.get_granite_settings(parse_device_address(address))
        entities.append(
            BusproGranitePasswordText(settings, address, device_info, module)
        )
    return entities


class BusproGranitePasswordText(TextEntity):
    """The four digit screensaver password of a Granite panel."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_mode = TextMode.PASSWORD
    _attr_native_min = granite.PASSWORD_LENGTH
    _attr_native_max = granite.PASSWORD_LENGTH
    _attr_pattern = r"^\d{4}$"
    _attr_name = "Screensaver password code"

    def __init__(self, settings, address, device_info, module):
        self._settings = settings
        self._module = module
        self._device_update_cb = None
        self._attr_unique_id = f"buspro-{address}-settings-{granite.PASSWORD_CODE}"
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
        return bool(self._module.connected) and self._settings.loaded(
            granite.PASSWORD_CODE
        )

    @property
    def native_value(self):
        return self._settings.value(granite.PASSWORD_CODE)

    async def async_set_value(self, value):
        try:
            ok = await self._settings.write(granite.PASSWORD_CODE, value)
        except (ValueError, RuntimeError) as err:
            raise HomeAssistantError(str(err)) from err
        if not ok:
            raise HomeAssistantError("The panel did not confirm the new password")


class BusproPanelTargetsText(TextEntity):
    """The targets of one button action, as editable text."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_mode = TextMode.TEXT
    _attr_native_min = 0
    _attr_native_max = MAX_TEXT_LENGTH

    def __init__(self, settings, address, button, action, device_info, module):
        self._settings = settings
        self._button = button
        self._action = action
        self._module = module
        self._device_update_cb = None
        suffix = "second action targets" if action == SECOND_ACTION else "targets"
        self._attr_name = f"Button {button} {suffix}"
        self._attr_unique_id = (
            f"buspro-{address}-settings-button_{button}_"
            f"{'targets_2' if action == SECOND_ACTION else 'targets'}"
        )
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
        # Unavailable until read, for a mode without targets, and for the
        # second action of a single-action mode.
        return (
            bool(self._module.connected)
            and self._settings.target_list(self._button, self._action) is not None
        )

    @property
    def native_value(self):
        targets = self._settings.target_list(self._button, self._action)
        if targets is None:
            return None
        return ", ".join(format_target(target) for target in targets)

    @property
    def extra_state_attributes(self):
        attributes = {"target_limit": self._settings.target_limit(self._button)}
        mode = self._settings.button_mode(self._button)
        if mode is not None:
            attributes["mode"] = BUTTON_MODES.get(mode, f"0x{mode:02X}")
            actions = MODE_ACTIONS.get(mode)
            if actions:
                attributes["action"] = actions[self._action]
        return attributes

    async def async_set_value(self, value):
        if self._settings.target_list(self._button, self._action) is None:
            raise HomeAssistantError(
                "Panel button targets are not available (not read yet, or the "
                "button mode has no such action)"
            )
        try:
            ok = await self._settings.replace_button_targets(
                self._button, self._action, parse_targets(value)
            )
        except (ValueError, RuntimeError) as err:
            raise HomeAssistantError(str(err)) from err
        if not ok:
            raise HomeAssistantError("The panel did not confirm the change")
