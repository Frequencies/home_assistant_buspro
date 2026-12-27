"""Panel Action / Last action report which button caused a channel command."""

import enum
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()


def _stubs():
    components = types.ModuleType("homeassistant.components")
    components.__path__ = []
    event = types.ModuleType("homeassistant.components.event")
    event.EventEntity = object
    event.EventDeviceClass = types.SimpleNamespace(BUTTON="button")
    sensor = types.ModuleType("homeassistant.components.sensor")
    sensor.SensorEntity = object
    return {
        "homeassistant.components": components,
        "homeassistant.components.event": event,
        "homeassistant.components.sensor": sensor,
    }


class _Settings:
    """What PanelSettings offers for button attribution."""

    def __init__(self, matches, names):
        self._matches = matches
        self._names = names

    def buttons_for_target(self, subnet, device, channel):
        return self._matches.get((subnet, device, channel), [])

    def button_name(self, button):
        return self._names.get(button)


class PanelActionButtonTest(unittest.TestCase):
    def setUp(self):
        patcher = patch.dict(sys.modules, _stubs())
        patcher.start()
        self.addCleanup(patcher.stop)
        sys.modules.pop("custom_components.buspro.event", None)
        self.addCleanup(sys.modules.pop, "custom_components.buspro.event", None)
        import importlib

        self.event = importlib.import_module("custom_components.buspro.event")
        from custom_components.buspro.pybuspro.helpers.enums import OperateCode

        self.OperateCode = OperateCode

    def _telegram(self, target, channel, level):
        return types.SimpleNamespace(
            operate_code=self.OperateCode.SingleChannelControl,
            payload=[channel, level, 0, 0],
            target_address=target,
            source_address=(2, 103),
        )

    def test_unique_button_is_reported_with_its_name(self):
        settings = _Settings({(2, 5, 4): [(1, None)]}, {1: "Люстра"})
        event_type, attrs = self.event._decode_action(
            self._telegram((2, 5), 4, 100), None, settings
        )
        self.assertEqual(event_type, "channel_on")
        self.assertEqual(attrs["button"], 1)
        self.assertEqual(attrs["button_name"], "Люстра")
        self.assertNotIn("button_action", attrs)
        self.assertNotIn("buttons", attrs)
        # The state text other automations may use is unchanged.
        self.assertEqual(attrs["summary"], "HDL Buspro 2.5, channel 4: on")

    def test_two_action_mode_reports_the_action(self):
        settings = _Settings({(2, 5, 5): [(1, "long_press")]}, {1: "Люстра"})
        _type, attrs = self.event._decode_action(
            self._telegram((2, 5), 5, 0), None, settings
        )
        self.assertEqual(attrs["button_action"], "long_press")

    def test_shared_output_lists_every_button_only(self):
        settings = _Settings({(2, 5, 4): [(1, None), (2, None)]}, {1: "A", 2: "B"})
        _type, attrs = self.event._decode_action(
            self._telegram((2, 5), 4, 100), None, settings
        )
        self.assertEqual(attrs["buttons"], [1, 2])
        self.assertNotIn("button", attrs)
        self.assertNotIn("button_name", attrs)

    def test_no_match_or_no_settings_changes_nothing(self):
        for settings in (None, _Settings({}, {})):
            _type, attrs = self.event._decode_action(
                self._telegram((2, 5), 4, 100), None, settings
            )
            for key in ("button", "buttons", "button_name", "button_action"):
                self.assertNotIn(key, attrs)

    def test_button_without_a_name(self):
        settings = _Settings({(2, 5, 4): [(1, None)]}, {})
        _type, attrs = self.event._decode_action(
            self._telegram((2, 5), 4, 100), None, settings
        )
        self.assertEqual(attrs["button"], 1)
        self.assertNotIn("button_name", attrs)

    def test_entities_look_the_settings_up_per_telegram(self):
        settings = _Settings({(2, 5, 4): [(1, None)]}, {1: "Люстра"})
        lookups = []

        def lookup(address):
            lookups.append(address)
            return settings

        sensor = self.event.BusproPanelLastActionSensor(
            None, MagicMock(), (2, 103), "2.103", None, settings_lookup=lookup
        )
        sensor.async_write_ha_state = MagicMock()
        sensor._handle_telegram(self._telegram((2, 5), 4, 100))
        self.assertEqual(lookups, [(2, 103)])
        self.assertEqual(sensor._attr_extra_state_attributes["button_name"], "Люстра")
        self.assertEqual(sensor._attr_native_value, "HDL Buspro 2.5, channel 4: on")

        action = self.event.BusproPanelActionEvent(
            None, MagicMock(), (2, 103), "2.103", None, settings_lookup=lookup
        )
        action._trigger_event = MagicMock()
        action.async_write_ha_state = MagicMock()
        action._handle_telegram(self._telegram((2, 5), 4, 0))
        event_type, attrs = action._trigger_event.call_args.args
        self.assertEqual((event_type, attrs["button"]), ("channel_off", 1))

        # Without a lookup (panel models without settings) nothing is added.
        plain = self.event.BusproPanelLastActionSensor(
            None, MagicMock(), (2, 103), "2.103", None
        )
        plain.async_write_ha_state = MagicMock()
        plain._handle_telegram(self._telegram((2, 5), 4, 100))
        self.assertNotIn("button", plain._attr_extra_state_attributes)

    def test_logic_controller_decoding_is_unaffected(self):
        _type, attrs = self.event._decode_action(
            self._telegram((2, 5), 4, 100), None
        )
        self.assertNotIn("button", attrs)


if __name__ == "__main__":
    unittest.main()
