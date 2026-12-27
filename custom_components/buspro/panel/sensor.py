"""Read-only button information of HDL smart panels (Button setting tab).

One diagnostic sensor per button: its state is the button name, its
attributes list the targets the button controls. Read from the panel, the
same data HDL Buspro Setup Tool shows.
"""

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory

from ..helpers.entity import parse_device_address
from . import granite_settings_definitions, panel_definitions, panel_settings_definitions
from ..pybuspro.devices.panel import BUTTON_MODES
from ..const import DOMAIN
from ..helpers.actions import decode_action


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


# (name, property, device class, unit, category)
GRANITE_SENSORS = (
    ("Humidity", "humidity", "humidity", "%", None),
    ("Supply voltage", "voltage", "voltage", "V", EntityCategory.DIAGNOSTIC),
)


def granite_sensor_entities(module, hass, config_entry):
    entities = []
    for address, (_spec, device_info) in granite_settings_definitions(
        hass, config_entry
    ).items():
        settings = module.get_granite_settings(parse_device_address(address))
        for name, attribute, device_class, unit, category in GRANITE_SENSORS:
            entities.append(
                BusproGraniteSensor(
                    settings, address, name, attribute, device_class, unit,
                    category, device_info, module,
                )
            )
    return entities


class BusproGraniteSensor(SensorEntity):
    """A value the Granite panel measures (humidity, supply voltage)."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_state_class = "measurement"

    def __init__(
        self, settings, address, name, attribute, device_class, unit, category,
        device_info, module,
    ):
        self._settings = settings
        self._attribute = attribute
        self._module = module
        self._device_update_cb = None
        self._attr_name = name
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = unit
        self._attr_entity_category = category
        self._attr_unique_id = f"buspro-{address}-granite-{attribute}"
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
            and getattr(self._settings, self._attribute) is not None
        )

    @property
    def native_value(self):
        return getattr(self._settings, self._attribute)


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


class BusproPanelLastActionSensor(SensorEntity):
    """Readable summary of the most recent command transmitted by a panel."""

    _attr_has_entity_name = True
    _attr_name = "Last action"
    _attr_should_poll = False

    def __init__(
        self, hass, buspro, device_address, address, device_info, settings_lookup=None
    ):
        self._hass = hass
        self._buspro = buspro
        self._device_address = device_address
        self._settings_lookup = settings_lookup
        self._telegram_cb = self._handle_telegram
        self._attr_unique_id = f"{DOMAIN}-{address}-last-action"
        self._attr_device_info = device_info

    async def async_added_to_hass(self):
        """Subscribe to telegrams involving this physical panel."""
        await super().async_added_to_hass()
        self._buspro.register_telegram_received_device_cb(
            self._telegram_cb, self._device_address
        )

    async def async_will_remove_from_hass(self):
        """Unsubscribe from panel telegrams."""
        self._buspro.unregister_telegram_received_device_cb(
            self._telegram_cb, self._device_address
        )
        await super().async_will_remove_from_hass()

    def _handle_telegram(self, telegram):
        if tuple(telegram.source_address or ()) != self._device_address:
            return
        decoded = decode_action(
            telegram,
            self._hass,
            self._settings_lookup(self._device_address)
            if self._settings_lookup
            else None,
        )
        if decoded is None:
            return
        event_type, attributes = decoded
        self._attr_native_value = attributes["summary"]
        self._attr_extra_state_attributes = {
            "action_type": event_type,
            **attributes,
        }
        self.async_write_ha_state()


def panel_sensors(hass, module, config_entry):
    """Create the last-action sensor and the button sensors of every panel."""
    entities = []
    for address, (_name, _button_count, device_info) in panel_definitions(
        hass, config_entry
    ).items():
        device_address = tuple(int(part) for part in address.split("."))
        entities.append(
            BusproPanelLastActionSensor(
                hass,
                module.hdl,
                device_address,
                address,
                device_info,
                settings_lookup=module.find_panel_settings,
            )
        )
    entities.extend(panel_button_entities(module, hass, config_entry))
    entities.extend(granite_sensor_entities(module, hass, config_entry))
    return entities
