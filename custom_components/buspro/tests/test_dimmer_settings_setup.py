"""Dimmer channel settings: which entities are created, and writes."""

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


class _Entity:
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
    number.NumberEntity = _Entity
    number.NumberMode = enum.Enum("NumberMode", "AUTO BOX SLIDER")
    select = types.ModuleType("homeassistant.components.select")
    select.SelectEntity = _Entity
    exceptions = types.ModuleType("homeassistant.exceptions")
    exceptions.HomeAssistantError = _HomeAssistantError
    return {
        "homeassistant.components": components,
        "homeassistant.components.number": number,
        "homeassistant.components.select": select,
        "homeassistant.exceptions": exceptions,
    }


class _Entry:
    entry_id = "e1"

    def __init__(self, devices):
        self.options = {CONF_MANAGED_DEVICES: devices}


def _device(address, model):
    return {"address": address, "name": f"Dimmer {address}", "model": model}


class DimmerSettingsSetupTest(unittest.TestCase):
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
        for name in ("number", "panel_select"):
            full = f"custom_components.buspro.{name}"
            sys.modules.pop(full, None)
            self.addCleanup(sys.modules.pop, full, None)
            setattr(self, name, importlib.import_module(full))

        self.settings = {}
        self.module = MagicMock(connected=True)

        def _get(address, channel_count, blocks=None):
            settings = MagicMock(channel_count=channel_count, blocks=blocks)
            settings.loaded.return_value = True
            settings.write = AsyncMock(return_value=True)
            self.settings[address] = settings
            return settings

        self.module.get_dimmer_settings.side_effect = _get
        self.hass = MagicMock()
        self.hass.data = {DATA_BUSPRO_CONFIG: {"entry_modules": {"e1": self.module}}}

    def _entities(self, devices, platform):
        added = []
        entry = _Entry(devices)
        with patch(
            "custom_components.buspro.helpers.dimmer.registry_device_definitions",
            return_value=[],
        ), patch(
            "custom_components.buspro.helpers.sensor_settings.registry_device_definitions",
            return_value=[],
        ), patch(
            "custom_components.buspro.helpers.panel_settings.registry_device_definitions",
            return_value=[],
            create=True,
        ):
            if platform == "number":
                added.extend(
                    self.number._dimmer_settings_entities(
                        self.module, self.hass, entry
                    )
                )
            else:
                added.extend(
                    self.panel_select._dimmer_curve_selects(
                        self.module, self.hass, entry
                    )
                )
        return {entity._attr_unique_id: entity for entity in added}

    def test_only_configurable_dimmers_get_entities(self):
        devices = [
            _device("2.9", "HDL-MDLED0605.432"),
            _device("2.1", "SB-DN-DALI64"),
            _device("2.5", "HDL-MD0602.432"),
        ]
        numbers = self._entities(devices, "number")
        selects = self._entities(devices, "select")
        # 2.9: 6 channels x (low, high, max) numbers and a curve select;
        # DALI: 64 channels x (low, high, fail, power on) numbers, no select.
        self.assertEqual(len(numbers), 6 * 3 + 64 * 4)
        self.assertEqual(len(selects), 6)
        self.assertEqual(len(self.settings), 2)
        self.assertEqual(self.settings[(2, 1)].blocks, ("low", "high", "fail", "power_on"))
        self.assertEqual(self.settings[(2, 9)].blocks, ("low", "high", "max", "curve"))
        self.assertIn("buspro-2.1-settings-fail_level_64", numbers)
        self.assertIn("buspro-2.1-settings-power_on_level_2", numbers)
        self.assertNotIn("buspro-2.1-settings-max_dimming_1", numbers)
        self.assertNotIn("buspro-2.1-settings-dimming_curve_1", selects)
        # DALI channels are opt-in, the 6-channel dimmer's are on.
        self.assertFalse(
            numbers["buspro-2.1-settings-low_limit_1"]._attr_entity_registry_enabled_default
        )
        self.assertTrue(
            numbers["buspro-2.9-settings-low_limit_1"]._attr_entity_registry_enabled_default
        )
        self.assertIn("buspro-2.9-settings-low_limit_1", numbers)
        self.assertIn("buspro-2.9-settings-high_limit_6", numbers)
        self.assertIn("buspro-2.9-settings-max_dimming_3", numbers)
        self.assertIn("buspro-2.9-settings-dimming_curve_4", selects)

    def test_number_writes_percent(self):
        numbers = self._entities([_device("2.9", "HDL-MDLED0605.432")], "number")
        number = numbers["buspro-2.9-settings-low_limit_2"]
        self.assertEqual(number.name, "Channel 2 low limit")
        self.assertEqual(
            (number._attr_native_min_value, number._attr_native_max_value), (0, 100)
        )
        asyncio.run(number.async_set_native_value(15.0))
        settings = self.settings[(2, 9)]
        settings.write.assert_awaited_once_with("low_limit_2", 15)

    def test_number_reports_unconfirmed_write(self):
        numbers = self._entities([_device("2.9", "HDL-MDLED0605.432")], "number")
        settings = self.settings[(2, 9)]
        settings.write.return_value = False
        with self.assertRaises(_HomeAssistantError) as raised:
            asyncio.run(
                numbers["buspro-2.9-settings-max_dimming_1"].async_set_native_value(50)
            )
        self.assertIn("Dimmer did not confirm", str(raised.exception))

    def test_curve_select(self):
        selects = self._entities([_device("2.9", "HDL-MDLED0605.432")], "select")
        select = selects["buspro-2.9-settings-dimming_curve_4"]
        self.assertEqual(
            select._attr_options, ["Curve 1.0", "Curve 1.5", "Curve 2.0", "Curve 3.0"]
        )
        settings = self.settings[(2, 9)]
        settings.value.return_value = 2
        self.assertEqual(select.current_option, "Curve 2.0")
        asyncio.run(select.async_select_option("Curve 3.0"))
        settings.write.assert_awaited_once_with("dimming_curve_4", 3)
        with self.assertRaises(_HomeAssistantError):
            asyncio.run(select.async_select_option("Curve 9.0"))


if __name__ == "__main__":
    unittest.main()
