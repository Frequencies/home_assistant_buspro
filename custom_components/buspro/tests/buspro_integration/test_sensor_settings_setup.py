"""Multisensor configuration numbers: which entities are created, and writes."""

import asyncio
import enum
import importlib
import sys
import types
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

import homeassistant.const as ha_const  # noqa: E402

from custom_components.buspro.const import (  # noqa: E402
    CONF_MANAGED_DEVICES,
    DATA_BUSPRO_CONFIG,
)


class _HomeAssistantError(Exception):
    pass


class _NumberEntity:
    async def async_added_to_hass(self):
        pass

    async def async_will_remove_from_hass(self):
        pass

    @property
    def name(self):
        return self._attr_name


def _stubs():
    components = types.ModuleType("homeassistant.components")
    components.__path__ = []
    number = types.ModuleType("homeassistant.components.number")
    number.NumberEntity = _NumberEntity
    number.NumberMode = enum.Enum("NumberMode", "AUTO BOX SLIDER")
    switch = types.ModuleType("homeassistant.components.switch")
    switch.SwitchEntity = _NumberEntity
    switch.PLATFORM_SCHEMA = MagicMock()
    entity = types.ModuleType("homeassistant.helpers.entity")
    entity.generate_entity_id = lambda fmt, object_id, *a, **k: fmt.format(object_id)
    exceptions = types.ModuleType("homeassistant.exceptions")
    exceptions.HomeAssistantError = _HomeAssistantError
    return {
        "homeassistant.components": components,
        "homeassistant.components.number": number,
        "homeassistant.components.switch": switch,
        "homeassistant.helpers.entity": entity,
        "homeassistant.exceptions": exceptions,
    }


class _Entry:
    entry_id = "e1"

    def __init__(self, devices):
        self.options = {CONF_MANAGED_DEVICES: devices}


def _device(address, model):
    return {"address": address, "name": f"Sensor {address}", "model": model}


class SensorSettingsSetupTest(unittest.TestCase):
    def setUp(self):
        patcher = patch.dict(sys.modules, _stubs())
        patcher.start()
        self.addCleanup(patcher.stop)
        for attr, value in (
            ("EntityCategory", enum.Enum("EntityCategory", "CONFIG DIAGNOSTIC")),
            ("PERCENTAGE", "%"),
            ("UnitOfTime", types.SimpleNamespace(SECONDS="s")),
        ):
            if not hasattr(ha_const, attr):
                setattr(ha_const, attr, value)
                self.addCleanup(delattr, ha_const, attr)
        sys.modules.pop("custom_components.buspro.number", None)
        self.addCleanup(sys.modules.pop, "custom_components.buspro.number", None)
        self.number = importlib.import_module("custom_components.buspro.number")
        sys.modules.pop("custom_components.buspro.switch", None)
        self.addCleanup(sys.modules.pop, "custom_components.buspro.switch", None)
        self.switch = importlib.import_module("custom_components.buspro.switch")

        self.settings = {}
        self.module = MagicMock(connected=True)

        def _get(address, write_flag=0):
            settings = MagicMock(write_flag=write_flag)
            settings.loaded.return_value = True
            settings.write = AsyncMock(return_value=True)
            self.settings[address] = settings
            return settings

        self.module.get_sensor_settings.side_effect = _get
        self.hass = MagicMock()
        self.hass.data = {DATA_BUSPRO_CONFIG: {"entry_modules": {"e1": self.module}}}

    def _entities(self, devices, platform=None):
        added = []
        with patch(
            "custom_components.buspro.helpers.sensor_settings.registry_device_definitions",
            return_value=[],
        ):
            if platform is None:
                asyncio.run(
                    self.number.async_setup_entry(
                        self.hass, _Entry(devices), added.extend
                    )
                )
            else:
                added.extend(
                    self.switch._sensor_settings_switches(
                        self.module, self.hass, _Entry(devices)
                    )
                )
        return {entity._attr_unique_id: entity for entity in added}

    def test_entities_follow_model_capabilities(self):
        entities = self._entities(
            [
                _device("2.12", "HDL-MSP02.4C"),
                _device("2.10", "HDL-MSP07M.4C"),
                _device("2.13", "HDL-MS08M.4C"),
            ]
        )
        self.assertEqual(
            set(entities),
            {
                "buspro-2.12-settings-pir_sensitivity",
                "buspro-2.12-settings-temperature_compensation",
                "buspro-2.12-settings-illuminance_compensation",
                "buspro-2.12-settings-constant_lighting_lux",
                "buspro-2.12-settings-constant_lighting_cycle",
                "buspro-2.12-settings-constant_lighting_min_brightness",
                "buspro-2.12-settings-constant_lighting_kp",
                "buspro-2.12-settings-constant_lighting_ki",
                "buspro-2.10-settings-pir_sensitivity",
                "buspro-2.10-settings-temperature_compensation",
                "buspro-2.10-settings-constant_lighting_lux",
                "buspro-2.10-settings-constant_lighting_cycle",
                "buspro-2.10-settings-constant_lighting_min_brightness",
                "buspro-2.10-settings-constant_lighting_kp",
                "buspro-2.10-settings-constant_lighting_ki",
            },
        )
        temp_02 = entities["buspro-2.12-settings-temperature_compensation"]
        temp_07 = entities["buspro-2.10-settings-temperature_compensation"]
        lux = entities["buspro-2.12-settings-illuminance_compensation"]
        self.assertEqual((temp_02._attr_native_min_value, temp_02._attr_native_max_value), (-5, 5))
        self.assertEqual((temp_07._attr_native_min_value, temp_07._attr_native_max_value), (-10, 10))
        self.assertEqual((lux._attr_native_min_value, lux._attr_native_max_value), (-100, 100))
        self.assertEqual(self.settings[(2, 12)].write_flag, 0x01)
        self.assertEqual(self.settings[(2, 10)].write_flag, 0x00)

    def test_set_value_writes_and_reports_failure(self):
        entity = self._entities([_device("2.12", "HDL-MSP02.4C")])[
            "buspro-2.12-settings-pir_sensitivity"
        ]
        settings = self.settings[(2, 12)]
        asyncio.run(entity.async_set_native_value(55.0))
        settings.write.assert_awaited_once_with("pir_sensitivity", 55)

        settings.write.return_value = False
        with self.assertRaises(_HomeAssistantError):
            asyncio.run(entity.async_set_native_value(60.0))

        cycle = self._entities([_device("2.10", "HDL-MSP07M.4C")])[
            "buspro-2.10-settings-constant_lighting_cycle"
        ]
        self.assertEqual(cycle._attr_native_step, 0.1)
        asyncio.run(cycle.async_set_native_value(0.5))
        self.settings[(2, 10)].write.assert_awaited_once_with(
            "constant_lighting_cycle", 0.5
        )

        settings.loaded.return_value = False
        self.assertFalse(entity.available)
        with self.assertRaises(_HomeAssistantError):
            asyncio.run(entity.async_set_native_value(60.0))


    def test_switches_follow_model_capabilities(self):
        entities = self._entities(
            [_device("2.12", "HDL-MSP02.4C"), _device("2.10", "HDL-MSP07M.4C")],
            platform="switch",
        )
        msp02 = {uid for uid in entities if uid.startswith("buspro-2.12-")}
        msp07m = {uid for uid in entities if uid.startswith("buspro-2.10-")}
        self.assertEqual(len(msp02), 9)
        self.assertEqual(len(msp07m), 12)
        self.assertIn("buspro-2.10-settings-constant_lighting", msp07m)
        self.assertNotIn("buspro-2.12-settings-dry_contact_1", msp02)
        self.assertNotIn("buspro-2.12-settings-status_led", msp02)
        self.assertIn("buspro-2.10-settings-status_led", msp07m)

        led = entities["buspro-2.10-settings-pir_led"]
        settings = self.settings[(2, 10)]
        asyncio.run(led.async_turn_off())
        settings.write.assert_awaited_once_with("pir_led", False)
        settings.write.return_value = False
        with self.assertRaises(_HomeAssistantError):
            asyncio.run(led.async_turn_on())


if __name__ == "__main__":
    unittest.main()
