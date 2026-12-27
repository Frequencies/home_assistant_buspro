"""Configuration numbers for HDL Buspro multisensors and smart panels.

Multisensors: temperature / illuminance compensation, PIR sensitivity and
constant lighting parameters. Panels: indicator / backlight brightness, press
times, minimum dimming brightness, proximity sensitivity and temperature
broadcast target. All are stored in the device itself (the same values HDL
Buspro Setup Tool edits).
"""

import logging

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import EntityCategory, PERCENTAGE, UnitOfTime
from homeassistant.exceptions import HomeAssistantError

from .const import DATA_BUSPRO_CONFIG
from .dimmer import dimmer_settings_definitions
from .helpers.entity import parse_device_address
from .panel import granite_settings_definitions, panel_settings_definitions
from .helpers.sensor_settings import sensor_settings_definitions
from .pybuspro.devices.dimmer import (
    fail_level_field,
    high_limit_field,
    low_limit_field,
    max_dimming_field,
    power_on_level_field,
)
from .pybuspro.devices import granite
from .pybuspro.devices.panel import (
    BACKLIGHT_BRIGHTNESS,
    BROADCAST_DEVICE,
    BROADCAST_COMPENSATION,
    BROADCAST_SUBNET,
    COMPENSATION_RANGE,
    DOUBLE_CLICK,
    ECO_DELAY,
    ECO_DELAY_RANGE,
    ECO_INDICATOR_BRIGHTNESS,
    LONG_PRESS,
    MIN_DIMMING_BRIGHTNESS,
    OFF_BRIGHTNESS,
    ON_BRIGHTNESS,
    PROXIMITY_SENSITIVITY,
)
from .pybuspro.devices.sensor import (
    CONSTANT_LIGHTING_CYCLE,
    CONSTANT_LIGHTING_KI,
    CONSTANT_LIGHTING_KP,
    CONSTANT_LIGHTING_LUX,
    CONSTANT_LIGHTING_MIN_BRIGHTNESS,
    ILLUMINANCE_COMPENSATION,
    PIR_SENSITIVITY,
    TEMPERATURE_COMPENSATION,
)

_LOGGER = logging.getLogger(__name__)

# Ranges as shown by HDL Buspro Setup Tool.
CONSTANT_LIGHTING_NUMBERS = (
    (CONSTANT_LIGHTING_LUX, "Constant lighting value", (0, 5000), "lx", 1),
    (
        CONSTANT_LIGHTING_CYCLE,
        "Constant lighting control cycle",
        (0.1, 5.0),
        UnitOfTime.SECONDS,
        0.1,
    ),
    (
        CONSTANT_LIGHTING_MIN_BRIGHTNESS,
        "Constant lighting min dimming brightness",
        (0, 100),
        PERCENTAGE,
        1,
    ),
    (CONSTANT_LIGHTING_KP, "Constant lighting KP", (1, 100), PERCENTAGE, 1),
    (CONSTANT_LIGHTING_KI, "Constant lighting KI", (1, 100), PERCENTAGE, 1),
)


# (field, name, (min, max), unit, step); ranges as shown by HDL Buspro Setup Tool.
PANEL_NUMBERS = (
    (OFF_BRIGHTNESS, "Indicator brightness (off)", (0, 100), PERCENTAGE, 1),
    (ON_BRIGHTNESS, "Indicator brightness (on)", (0, 100), PERCENTAGE, 1),
    (ECO_DELAY, "Eco mode delay", ECO_DELAY_RANGE, UnitOfTime.SECONDS, 1),
    (BACKLIGHT_BRIGHTNESS, "Backlight brightness", (0, 10), None, 1),
    (
        ECO_INDICATOR_BRIGHTNESS,
        "Eco indicator brightness",
        (0, 100),
        PERCENTAGE,
        1,
    ),
    (LONG_PRESS, "Long press time", (0.3, 25.0), UnitOfTime.SECONDS, 0.1),
    (DOUBLE_CLICK, "Double click time", (0.1, 2.0), UnitOfTime.SECONDS, 0.1),
    (MIN_DIMMING_BRIGHTNESS, "Min dimming brightness", (0, 100), PERCENTAGE, 1),
    (PROXIMITY_SENSITIVITY, "Proximity sensitivity", (0, 100), PERCENTAGE, 1),
    (
        BROADCAST_COMPENSATION,
        "Temperature compensation",
        COMPENSATION_RANGE,
        "°C",
        1,
    ),
    (BROADCAST_SUBNET, "Temperature broadcast subnet", (0, 254), None, 1),
    (BROADCAST_DEVICE, "Temperature broadcast device", (0, 254), None, 1),
)


async def async_setup_entry(hass, config_entry, async_add_entities):
    module = hass.data[DATA_BUSPRO_CONFIG]["entry_modules"][config_entry.entry_id]
    entities = _sensor_settings_entities(module, hass, config_entry)
    entities.extend(_panel_settings_entities(module, hass, config_entry))
    entities.extend(_granite_settings_entities(module, hass, config_entry))
    entities.extend(_dimmer_settings_entities(module, hass, config_entry))
    async_add_entities(entities)


def _panel_settings_entities(module, hass, config_entry):
    entities = []
    for address, (spec, device_info) in panel_settings_definitions(
        hass, config_entry
    ).items():
        settings = module.get_panel_settings(
            parse_device_address(address), button_count=spec["button_count"]
        )
        for field, name, (minimum, maximum), unit, step in PANEL_NUMBERS:
            entities.append(
                BusproPanelSettingNumber(
                    settings,
                    address,
                    field,
                    name,
                    minimum,
                    maximum,
                    unit,
                    device_info,
                    module,
                    step,
                )
            )
    return entities


# Granite panels; ranges as shown by HDL Buspro Setup Tool.
GRANITE_NUMBERS = (
    (granite.ON_BRIGHTNESS, "Indicator brightness (on)", (0, 100), PERCENTAGE, 1),
    (granite.ECO_DELAY, "Eco mode delay", granite.ECO_DELAY_RANGE, UnitOfTime.SECONDS, 1),
    (granite.PROXIMITY_SENSITIVITY, "Proximity sensitivity", (0, 100), PERCENTAGE, 1),
    (
        granite.BROADCAST_COMPENSATION,
        "Temperature compensation",
        granite.TEMPERATURE_COMPENSATION_RANGE,
        "°C",
        1,
    ),
    (
        granite.HUMIDITY_COMPENSATION,
        "Humidity compensation",
        granite.HUMIDITY_COMPENSATION_RANGE,
        PERCENTAGE,
        1,
    ),
    (granite.BROADCAST_SUBNET, "Temperature broadcast subnet", (0, 254), None, 1),
    (granite.BROADCAST_DEVICE, "Temperature broadcast device", (0, 254), None, 1),
    # The order of the languages in the Setup Tool is not known, so this is
    # the raw code (4 is Russian).
    (granite.LANGUAGE, "Display language code", granite.LANGUAGE_RANGE, None, 1),
)


def _granite_settings_entities(module, hass, config_entry):
    entities = []
    for address, (_spec, device_info) in granite_settings_definitions(
        hass, config_entry
    ).items():
        settings = module.get_granite_settings(parse_device_address(address))
        for field, name, (minimum, maximum), unit, step in GRANITE_NUMBERS:
            entities.append(
                BusproPanelSettingNumber(
                    settings,
                    address,
                    field,
                    name,
                    minimum,
                    maximum,
                    unit,
                    device_info,
                    module,
                    step,
                )
            )
    return entities


# block -> (field name builder, label)
DIMMER_NUMBERS = (
    ("low", low_limit_field, "low limit"),
    ("high", high_limit_field, "high limit"),
    ("max", max_dimming_field, "max dimming"),
    ("fail", fail_level_field, "fail level"),
    ("power_on", power_on_level_field, "power on level"),
)

# Modules with more channels than this (DALI) get their per-channel entities
# disabled; enable the channels in use from the entity registry.
DIMMER_ENABLED_CHANNELS = 8


def _dimmer_settings_entities(module, hass, config_entry):
    entities = []
    for address, (blocks, channel_count, device_info) in dimmer_settings_definitions(
        hass, config_entry
    ).items():
        settings = module.get_dimmer_settings(
            parse_device_address(address), channel_count, blocks
        )
        for channel in range(1, channel_count + 1):
            for block, field_for, label in DIMMER_NUMBERS:
                if block not in blocks:
                    continue
                entity = BusproDimmerSettingNumber(
                    settings,
                    address,
                    field_for(channel),
                    f"Channel {channel} {label}",
                    0,
                    100,
                    PERCENTAGE,
                    device_info,
                    module,
                )
                entity._attr_entity_registry_enabled_default = (
                    channel_count <= DIMMER_ENABLED_CHANNELS
                )
                entities.append(entity)
    return entities


def _sensor_settings_entities(module, hass, config_entry):
    entities = []
    for address, (spec, device_info) in sensor_settings_definitions(
        hass, config_entry
    ).items():
        settings = module.get_sensor_settings(
            parse_device_address(address), write_flag=spec.get("write_flag", 0)
        )
        fields = [(PIR_SENSITIVITY, "PIR sensitivity", (0, 100), PERCENTAGE, 1)]
        if spec.get("temperature_compensation"):
            fields.append(
                (
                    TEMPERATURE_COMPENSATION,
                    "Temperature compensation",
                    spec["temperature_compensation"],
                    "°C",
                    1,
                )
            )
        if spec.get("illuminance_compensation"):
            fields.append(
                (
                    ILLUMINANCE_COMPENSATION,
                    "Illuminance compensation",
                    spec["illuminance_compensation"],
                    "lx",
                    1,
                )
            )
        if spec.get("constant_lighting"):
            fields.extend(CONSTANT_LIGHTING_NUMBERS)
        for field, name, (minimum, maximum), unit, step in fields:
            entities.append(
                BusproSensorSettingNumber(
                    settings,
                    address,
                    field,
                    name,
                    minimum,
                    maximum,
                    unit,
                    device_info,
                    module,
                    step,
                )
            )
    return entities


class BusproSensorSettingNumber(NumberEntity):
    """One configuration value stored in a multisensor."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_mode = NumberMode.BOX
    _device_label = "Sensor"

    def __init__(
        self,
        settings,
        address,
        field,
        name,
        minimum,
        maximum,
        unit,
        device_info,
        module,
        step=1,
    ):
        self._settings = settings
        self._field = field
        self._module = module
        self._device_update_cb = None
        self._attr_name = name
        self._attr_unique_id = f"buspro-{address}-settings-{field}"
        self._attr_native_min_value = minimum
        self._attr_native_max_value = maximum
        self._attr_native_step = step
        self._attr_native_unit_of_measurement = unit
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
    def native_value(self):
        return self._settings.value(self._field)

    async def async_set_native_value(self, value):
        if not self._settings.loaded(self._field):
            raise HomeAssistantError(f"{self._device_label} settings have not been read yet")
        try:
            ok = await self._settings.write(
                self._field,
                value if self._attr_native_step < 1 else int(round(value)),
            )
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err
        if not ok:
            raise HomeAssistantError(
                f"{self._device_label} did not confirm the new {self.name.lower()}"
            )


class BusproPanelSettingNumber(BusproSensorSettingNumber):
    """One configuration value stored in a smart panel."""

    _device_label = "Panel"


class BusproDimmerSettingNumber(BusproSensorSettingNumber):
    """One per-channel configuration value stored in a dimmer."""

    _device_label = "Dimmer"
