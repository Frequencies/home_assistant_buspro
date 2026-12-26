"""Configuration numbers for HDL Buspro multisensors.

Temperature / illuminance compensation, PIR sensitivity and constant
lighting parameters, stored in the sensor itself (the same values HDL Buspro
Setup Tool edits).
"""

import logging

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import EntityCategory, PERCENTAGE, UnitOfTime
from homeassistant.exceptions import HomeAssistantError

from .const import DATA_BUSPRO_CONFIG
from .helpers.entity import parse_device_address
from .helpers.sensor_settings import sensor_settings_definitions
from .pybuspro.devices.sensor_settings import (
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


async def async_setup_entry(hass, config_entry, async_add_entities):
    module = hass.data[DATA_BUSPRO_CONFIG]["entry_modules"][config_entry.entry_id]
    async_add_entities(_sensor_settings_entities(module, hass, config_entry))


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
            raise HomeAssistantError("Sensor settings have not been read yet")
        try:
            ok = await self._settings.write(
                self._field,
                value if self._attr_native_step < 1 else int(round(value)),
            )
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err
        if not ok:
            raise HomeAssistantError(
                f"Sensor did not confirm the new {self.name.lower()}"
            )
