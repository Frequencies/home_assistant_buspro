"""Smart-panel configuration entities: which are created, and writes."""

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
    switch = types.ModuleType("homeassistant.components.switch")
    switch.SwitchEntity = _Entity
    switch.PLATFORM_SCHEMA = MagicMock()
    select = types.ModuleType("homeassistant.components.select")
    select.SelectEntity = _Entity
    text = types.ModuleType("homeassistant.components.text")
    text.TextEntity = _Entity
    text.TextMode = enum.Enum("TextMode", "TEXT PASSWORD")
    sensor = types.ModuleType("homeassistant.components.sensor")
    sensor.SensorEntity = _Entity
    entity = types.ModuleType("homeassistant.helpers.entity")
    entity.generate_entity_id = lambda fmt, object_id, *a, **k: fmt.format(object_id)
    exceptions = types.ModuleType("homeassistant.exceptions")
    exceptions.HomeAssistantError = _HomeAssistantError
    return {
        "homeassistant.components": components,
        "homeassistant.components.number": number,
        "homeassistant.components.switch": switch,
        "homeassistant.components.select": select,
        "homeassistant.components.sensor": sensor,
        "homeassistant.components.text": text,
        "homeassistant.helpers.entity": entity,
        "homeassistant.exceptions": exceptions,
    }


class _Entry:
    entry_id = "e1"

    def __init__(self, devices):
        self.options = {CONF_MANAGED_DEVICES: devices}


def _device(address, model):
    return {"address": address, "name": f"Panel {address}", "model": model}


class PanelSettingsSetupTest(unittest.TestCase):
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
        for name in ("number", "switch", "panel_select", "panel.sensor", "text"):
            full = f"custom_components.buspro.{name}"
            sys.modules.pop(full, None)
            self.addCleanup(sys.modules.pop, full, None)
            setattr(self, name.replace(".", "_"), importlib.import_module(full))

        self.settings = {}
        self.module = MagicMock(connected=True)

        def _get(address, button_count=2):
            settings = MagicMock(button_count=button_count)
            settings.loaded.return_value = True
            settings.write = AsyncMock(return_value=True)
            self.settings[address] = settings
            return settings

        self.module.get_panel_settings.side_effect = _get

        def _get_granite(address):
            settings = MagicMock()
            settings.loaded.return_value = True
            settings.write = AsyncMock(return_value=True)
            self.settings[address] = settings
            return settings

        self.module.get_granite_settings.side_effect = _get_granite
        self.hass = MagicMock()
        self.hass.data = {DATA_BUSPRO_CONFIG: {"entry_modules": {"e1": self.module}}}

    def _entities(self, devices, platform):
        added = []
        entry = _Entry(devices)
        with patch(
            "custom_components.buspro.helpers.sensor_settings.registry_device_definitions",
            return_value=[],
        ):
            if platform == "number":
                added.extend(
                    self.number._panel_settings_entities(self.module, self.hass, entry)
                )
            elif platform == "switch":
                added.extend(
                    self.switch._panel_settings_switches(self.module, self.hass, entry)
                )
            else:
                asyncio.run(
                    self.panel_select.async_setup_entry(self.hass, entry, added.extend)
                )
        return {entity._attr_unique_id: entity for entity in added}

    def test_only_supported_panels_get_entities(self):
        devices = [
            _device("2.103", "HDL-MP2B/TILE.48"),
            _device("2.104", "HDL-MP2B.480"),
            _device("2.12", "HDL-MSP02.4C"),
        ]
        for platform in ("number", "switch", "select"):
            entities = self._entities(devices, platform)
            self.assertTrue(entities, platform)
            self.assertTrue(all(uid.startswith("buspro-2.103-") for uid in entities))
        self.assertEqual(list(self.settings), [(2, 103)])
        self.assertEqual(self.settings[(2, 103)].button_count, 2)

    def test_granite_panel_gets_its_own_entities(self):
        devices = [
            _device("2.100", "HDL-MPTL4C.48"),
            _device("2.103", "HDL-MP2B/TILE.48"),
        ]
        entry = _Entry(devices)
        with patch(
            "custom_components.buspro.helpers.sensor_settings.registry_device_definitions",
            return_value=[],
        ):
            numbers = self.number._granite_settings_entities(
                self.module, self.hass, entry
            )
            switches = self.switch._granite_settings_switches(
                self.module, self.hass, entry
            )
            selects = self.panel_select._granite_selects(
                self.module, self.hass, entry
            )
            texts = self.text.granite_text_entities(self.module, self.hass, entry)
        fields = lambda entities: sorted(  # noqa: E731
            e._attr_unique_id.rsplit("settings-", 1)[1] for e in entities
        )
        self.assertEqual(
            fields(numbers),
            sorted(
                [
                    "eco_delay",
                    "humidity_compensation",
                    "on_brightness",
                    "proximity_sensitivity",
                    "temperature_compensation",
                    "broadcast_subnet",
                    "broadcast_device",
                ]
            ),
        )
        self.assertEqual(
            fields(switches),
            sorted(
                [
                    "eco_mode",
                    "proximity_sensing",
                    "broadcast_temperature",
                    "display_humidity",
                    "display_temperature",
                    "broadcast_voltage",
                    "screensaver_password",
                    "universal_password",
                    *(
                        f"page_{page}"
                        for page in (
                            "scene",
                            "lighting",
                            "shading",
                            "music",
                            "hvac",
                            "floor_heating",
                            "fresh_air",
                        )
                    ),
                    "scene_shortcut_1",
                    "scene_shortcut_2",
                    "scene_shortcut_3",
                ]
            ),
        )
        self.assertEqual(
            fields(selects),
            sorted(
                [
                    "temperature_accuracy",
                    "language",
                    "function_shortcut_1",
                    "function_shortcut_2",
                    "function_shortcut_3",
                    "function_shortcut_4",
                ]
            ),
        )
        self.assertEqual(fields(texts), ["password_code"])
        for entity in numbers + switches + selects + texts:
            self.assertTrue(entity._attr_unique_id.startswith("buspro-2.100-"))
        self.assertEqual(list(self.settings), [(2, 100)])
        self.module.get_panel_settings.assert_not_called()

    def test_granite_sensors(self):
        entry = _Entry(
            [_device("2.100", "HDL-MPTL4C.48"), _device("2.103", "HDL-MP2B/TILE.48")]
        )
        with patch(
            "custom_components.buspro.helpers.sensor_settings.registry_device_definitions",
            return_value=[],
        ):
            added = self.panel_sensor.granite_sensor_entities(
                self.module, self.hass, entry
            )
        self.assertEqual(
            [e._attr_unique_id for e in added],
            ["buspro-2.100-granite-humidity", "buspro-2.100-granite-voltage"],
        )
        settings = self.settings[(2, 100)]
        humidity, voltage = added
        settings.humidity, settings.voltage = None, 23.3
        self.assertFalse(humidity.available)
        self.assertTrue(voltage.available)
        settings.humidity = 37
        self.assertTrue(humidity.available)
        self.assertEqual(humidity.native_value, 37)
        self.assertEqual(voltage.native_value, 23.3)
        self.assertEqual(
            (humidity._attr_device_class, humidity._attr_native_unit_of_measurement),
            ("humidity", "%"),
        )

    def test_button_sensors(self):
        added = []
        with patch(
            "custom_components.buspro.helpers.sensor_settings.registry_device_definitions",
            return_value=[],
        ):
            added = self.panel_sensor.panel_button_entities(
                self.module, self.hass, _Entry([_device("2.103", "HDL-MP2B/TILE.48")])
            )
        self.assertEqual(
            [e._attr_unique_id for e in added],
            ["buspro-2.103-settings-button_1", "buspro-2.103-settings-button_2"],
        )
        settings = self.settings[(2, 103)]
        sensor = added[0]
        settings.button_name.return_value = None
        self.assertFalse(sensor.available)
        settings.button_name.return_value = "Люстра"
        self.assertTrue(sensor.available)
        self.assertEqual(sensor.native_value, "Люстра")
        settings.button_targets.return_value = None
        settings.button_mode.return_value = None
        self.assertEqual(sensor.extra_state_attributes, {})
        settings.button_mode.return_value = 0x0A
        settings.target_limit.return_value = 49
        self.assertEqual(
            sensor.extra_state_attributes,
            {"mode": "Dblclick/Single", "target_limit": 49},
        )
        settings.button_mode.return_value = None
        settings.button_targets.return_value = [{"channel": 4}]
        self.assertEqual(
            sensor.extra_state_attributes,
            {"target_count": 1, "targets": [{"channel": 4}]},
        )
        settings.button_name.assert_called_with(1)

    def test_target_text_entities(self):
        with patch(
            "custom_components.buspro.helpers.sensor_settings.registry_device_definitions",
            return_value=[],
        ):
            added = self.text.panel_target_entities(
                self.module, self.hass, _Entry([_device("2.103", "HDL-MP2B/TILE.48")])
            )
        self.assertEqual(
            [e._attr_unique_id for e in added],
            [
                "buspro-2.103-settings-button_1_targets",
                "buspro-2.103-settings-button_1_targets_2",
                "buspro-2.103-settings-button_2_targets",
                "buspro-2.103-settings-button_2_targets_2",
            ],
        )
        settings = self.settings[(2, 103)]
        first, second = added[0], added[1]
        self.assertEqual((first.name, second.name), (
            "Button 1 targets", "Button 1 second action targets"))
        self.assertEqual(first._attr_native_max, 255)

        settings.target_list.return_value = [
            {"type": 0x59, "subnet": 2, "device": 5, "channel": 4, "level": 100,
             "time": "0:00", "raw": "59020504640000"},
            {"type": 0x59, "subnet": 2, "device": 5, "channel": 5, "level": 50,
             "time": "0:00", "raw": "59020505320000"},
        ]
        self.assertTrue(first.available)
        self.assertEqual(first.native_value, "2.5:4, 2.5:5=50")
        settings.target_list.return_value = None
        self.assertFalse(first.available)
        self.assertIsNone(first.native_value)

        # The second action reports its name from the mode.
        settings.target_limit.return_value = 49
        settings.button_mode.return_value = 0x11
        self.assertEqual(
            second.extra_state_attributes,
            {"target_limit": 49, "mode": "Short / Long Press", "action": "long_press"},
        )
        settings.button_mode.return_value = 0x01
        self.assertNotIn("action", second.extra_state_attributes)

        settings.target_list.return_value = []
        settings.replace_button_targets = AsyncMock(return_value=True)
        asyncio.run(first.async_set_value("2.5:4, 2.5:5=50"))
        (button, action, entries), _ = settings.replace_button_targets.call_args
        self.assertEqual((button, action, len(entries)), (1, 0, 2))
        asyncio.run(second.async_set_value(""))
        self.assertEqual(settings.replace_button_targets.call_args.args[1:], (1, []))

        with self.assertRaises(_HomeAssistantError):
            asyncio.run(first.async_set_value("nonsense"))
        settings.replace_button_targets.side_effect = ValueError("too many")
        with self.assertRaises(_HomeAssistantError):
            asyncio.run(first.async_set_value("2.5:4"))
        settings.replace_button_targets.side_effect = None
        settings.replace_button_targets.return_value = False
        with self.assertRaises(_HomeAssistantError):
            asyncio.run(first.async_set_value("2.5:4"))
        settings.target_list.return_value = None
        with self.assertRaises(_HomeAssistantError):
            asyncio.run(first.async_set_value("2.5:4"))

    def test_four_button_tile_gets_four_buttons_of_selects(self):
        entities = self._entities([_device("2.104", "HDL-MP4B/TILE.48")], "select")
        self.assertEqual(len(entities), 16)
        self.assertIn("buspro-2.104-settings-indicator_on_color_4", entities)
        self.assertEqual(self.settings[(2, 104)].button_count, 4)

    def test_all_tile_models_get_settings(self):
        devices = [
            _device("2.101", "HDL-MP4S/TILE.48"),
            _device("2.102", "HDL-MP2B/TILE.48"),
            _device("2.104", "HDL-MP4B/TILE.48"),
            _device("2.105", "HDL-MP4B-A/TILE.48"),
        ]
        entities = self._entities(devices, "select")
        self.assertEqual(len(entities), 4 * (4 + 2 + 4 + 4))
        self.assertEqual(
            {a: s.button_count for a, s in self.settings.items()},
            {(2, 101): 4, (2, 102): 2, (2, 104): 4, (2, 105): 4},
        )

    def test_numbers(self):
        entities = self._entities([_device("2.103", "HDL-MP2B/TILE.48")], "number")
        self.assertEqual(
            set(entities),
            {
                f"buspro-2.103-settings-{field}"
                for field in (
                    "off_brightness",
                    "on_brightness",
                    "backlight_brightness",
                    "eco_indicator_brightness",
                    "long_press",
                    "double_click",
                    "min_dimming_brightness",
                    "proximity_sensitivity",
                    "eco_delay",
                    "temperature_compensation",
                    "broadcast_subnet",
                    "broadcast_device",
                )
            },
        )
        backlight = entities["buspro-2.103-settings-backlight_brightness"]
        self.assertEqual(
            (backlight._attr_native_min_value, backlight._attr_native_max_value),
            (0, 10),
        )
        long_press = entities["buspro-2.103-settings-long_press"]
        self.assertEqual(
            (long_press._attr_native_min_value, long_press._attr_native_max_value),
            (0.3, 25.0),
        )
        self.assertEqual(long_press._attr_native_step, 0.1)

        settings = self.settings[(2, 103)]
        asyncio.run(long_press.async_set_native_value(0.8))
        settings.write.assert_awaited_once_with("long_press", 0.8)
        settings.write.reset_mock()
        asyncio.run(backlight.async_set_native_value(4.0))
        settings.write.assert_awaited_once_with("backlight_brightness", 4)

        settings.write.return_value = False
        with self.assertRaises(_HomeAssistantError) as ctx:
            asyncio.run(backlight.async_set_native_value(5.0))
        self.assertIn("Panel did not confirm", str(ctx.exception))

        settings.loaded.return_value = False
        self.assertFalse(backlight.available)
        with self.assertRaises(_HomeAssistantError):
            asyncio.run(backlight.async_set_native_value(5.0))

    def test_switches(self):
        entities = self._entities([_device("2.103", "HDL-MP2B/TILE.48")], "switch")
        self.assertEqual(
            set(entities),
            {
                "buspro-2.103-settings-lock",
                "buspro-2.103-settings-eco_mode",
                "buspro-2.103-settings-wake_up",
                "buspro-2.103-settings-proximity_sensing",
                "buspro-2.103-settings-broadcast_temperature",
            },
        )
        settings = self.settings[(2, 103)]
        lock = entities["buspro-2.103-settings-lock"]
        asyncio.run(lock.async_turn_on())
        settings.write.assert_awaited_once_with("lock", True)
        settings.write.return_value = False
        with self.assertRaises(_HomeAssistantError) as ctx:
            asyncio.run(lock.async_turn_off())
        self.assertIn("Panel did not confirm", str(ctx.exception))

    def test_selects(self):
        entities = self._entities([_device("2.103", "HDL-MP2B/TILE.48")], "select")
        self.assertEqual(
            set(entities),
            {
                f"buspro-2.103-settings-indicator_{kind}_{button}"
                for button in (1, 2)
                for kind in ("mode", "on_color", "off_color")
            }
            | {f"buspro-2.103-settings-button_mode_{button}" for button in (1, 2)},
        )
        settings = self.settings[(2, 103)]
        button_mode = entities["buspro-2.103-settings-button_mode_2"]
        self.assertEqual(len(button_mode._attr_options), 12)
        settings.value.return_value = 0x07
        self.assertEqual(button_mode.current_option, "Combination ON/OFF")
        asyncio.run(button_mode.async_select_option("Momentary"))
        settings.write.assert_awaited_once_with("button_mode_2", 0x06)
        settings.write.reset_mock()
        mode = entities["buspro-2.103-settings-indicator_mode_1"]
        self.assertEqual(mode._attr_options, ["No action", "Flash once", "Last status"])
        settings.value.return_value = 1
        self.assertEqual(mode.current_option, "Flash once")
        asyncio.run(mode.async_select_option("Last status"))
        settings.write.assert_awaited_once_with("indicator_mode_1", 2)

        settings.write.reset_mock()
        color = entities["buspro-2.103-settings-indicator_on_color_2"]
        settings.value.return_value = (0, 255, 0)
        self.assertEqual(color.current_option, "Green")
        asyncio.run(color.async_select_option("Yellow"))
        settings.write.assert_awaited_once_with(
            "indicator_on_color_2", (255, 255, 0)
        )
        # A color the list does not offer is shown as unknown, not as an error.
        settings.value.return_value = (12, 34, 56)
        self.assertIsNone(color.current_option)

        settings.write.return_value = False
        with self.assertRaises(_HomeAssistantError):
            asyncio.run(color.async_select_option("Red"))
        with self.assertRaises(_HomeAssistantError):
            asyncio.run(color.async_select_option("Purple"))

    def test_select_module_does_not_shadow_stdlib(self):
        """``select.py`` is on sys.path in tests; the stdlib module must still import."""
        import select as stdlib_select

        self.assertTrue(hasattr(stdlib_select, "select"))
        self.assertNotIn("buspro", stdlib_select.__file__)


if __name__ == "__main__":
    unittest.main()
