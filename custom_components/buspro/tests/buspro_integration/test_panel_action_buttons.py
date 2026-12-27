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
        import homeassistant.const as ha_const

        if not hasattr(ha_const, "EntityCategory"):
            ha_const.EntityCategory = enum.Enum("EntityCategory", "CONFIG DIAGNOSTIC")
            self.addCleanup(delattr, ha_const, "EntityCategory")
        import importlib

        # Re-import so the entity classes bind to the stubbed HA modules.
        for attr, name in (
            ("actions", "helpers.actions"),
            ("panel_event", "panel.event"),
            ("panel_sensor", "panel.sensor"),
        ):
            full = f"custom_components.buspro.{name}"
            sys.modules.pop(full, None)
            self.addCleanup(sys.modules.pop, full, None)
            setattr(self, attr, importlib.import_module(full))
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
        event_type, attrs = self.actions.decode_action(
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
        _type, attrs = self.actions.decode_action(
            self._telegram((2, 5), 5, 0), None, settings
        )
        self.assertEqual(attrs["button_action"], "long_press")

    def test_shared_output_lists_every_button_only(self):
        settings = _Settings({(2, 5, 4): [(1, None), (2, None)]}, {1: "A", 2: "B"})
        _type, attrs = self.actions.decode_action(
            self._telegram((2, 5), 4, 100), None, settings
        )
        self.assertEqual(attrs["buttons"], [1, 2])
        self.assertNotIn("button", attrs)
        self.assertNotIn("button_name", attrs)

    def test_no_match_or_no_settings_changes_nothing(self):
        for settings in (None, _Settings({}, {})):
            _type, attrs = self.actions.decode_action(
                self._telegram((2, 5), 4, 100), None, settings
            )
            for key in ("button", "buttons", "button_name", "button_action"):
                self.assertNotIn(key, attrs)

    def test_button_without_a_name(self):
        settings = _Settings({(2, 5, 4): [(1, None)]}, {})
        _type, attrs = self.actions.decode_action(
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

        sensor = self.panel_sensor.BusproPanelLastActionSensor(
            None, MagicMock(), (2, 103), "2.103", None, settings_lookup=lookup
        )
        sensor.async_write_ha_state = MagicMock()
        sensor._handle_telegram(self._telegram((2, 5), 4, 100))
        self.assertEqual(lookups, [(2, 103)])
        self.assertEqual(sensor._attr_extra_state_attributes["button_name"], "Люстра")
        self.assertEqual(sensor._attr_native_value, "HDL Buspro 2.5, channel 4: on")

        action = self.panel_event.BusproPanelActionEvent(
            None, MagicMock(), (2, 103), "2.103", None, settings_lookup=lookup
        )
        action._trigger_event = MagicMock()
        action.async_write_ha_state = MagicMock()
        action._handle_telegram(self._telegram((2, 5), 4, 0))
        event_type, attrs = action._trigger_event.call_args.args
        self.assertEqual((event_type, attrs["button"]), ("channel_off", 1))

        # Without a lookup (panel models without settings) nothing is added.
        plain = self.panel_sensor.BusproPanelLastActionSensor(
            None, MagicMock(), (2, 103), "2.103", None
        )
        plain.async_write_ha_state = MagicMock()
        plain._handle_telegram(self._telegram((2, 5), 4, 100))
        self.assertNotIn("button", plain._attr_extra_state_attributes)

    def _button(self, number, settings):
        entity = self.panel_event.BusproPanelButtonEvent(
            MagicMock(),
            (2, 103),
            "2.103",
            "Panel",
            number,
            None,
            settings_lookup=lambda address: settings,
        )
        entity._trigger_event = MagicMock()
        entity.async_write_ha_state = MagicMock()
        return entity

    def test_button_event_fires_for_its_own_target_only(self):
        settings = _Settings(
            {(2, 5, 4): [(1, None)], (2, 5, 1): [(2, None)]}, {}
        )
        button_1, button_2 = self._button(1, settings), self._button(2, settings)
        telegram = self._telegram((2, 5), 4, 100)
        button_1._handle_telegram(telegram)
        button_2._handle_telegram(telegram)
        button_1._trigger_event.assert_called_once()
        button_2._trigger_event.assert_not_called()
        event_type, attrs = button_1._trigger_event.call_args.args
        self.assertEqual(event_type, "on")
        self.assertEqual(
            attrs,
            {
                "button_number": 1,
                "status": 100,
                "target_address": [2, 5],
                "channel": 4,
            },
        )
        button_1._handle_telegram(self._telegram((2, 5), 4, 0))
        self.assertEqual(button_1._trigger_event.call_args.args[0], "off")

    def test_button_with_two_outputs_fires_once_per_press(self):
        # Button 2 controls 2-5 channels 1 and 2: one press, two commands.
        settings = _Settings(
            {(2, 5, 1): [(2, None)], (2, 5, 2): [(2, None)]}, {}
        )
        button = self._button(2, settings)
        with patch.object(self.panel_event.time, "monotonic") as clock:
            clock.return_value = 100.0
            button._handle_telegram(self._telegram((2, 5), 1, 0))
            clock.return_value = 100.05
            button._handle_telegram(self._telegram((2, 5), 2, 0))
            self.assertEqual(button._trigger_event.call_count, 1)
            # The next press (also "off") is a new event.
            clock.return_value = 102.0
            button._handle_telegram(self._telegram((2, 5), 1, 0))
            self.assertEqual(button._trigger_event.call_count, 2)
            # A different kind right after is not swallowed.
            clock.return_value = 102.1
            button._handle_telegram(self._telegram((2, 5), 1, 100))
            self.assertEqual(button._trigger_event.call_count, 3)

    def test_button_event_ignores_shared_outputs_and_other_sources(self):
        shared = _Settings({(2, 5, 4): [(1, None), (2, None)]}, {})
        button = self._button(1, shared)
        button._handle_telegram(self._telegram((2, 5), 4, 100))
        other = self._telegram((2, 5), 4, 100)
        other.source_address = (2, 99)
        button._handle_telegram(other)
        no_settings = self._button(1, None)
        no_settings._handle_telegram(self._telegram((2, 5), 4, 100))
        button._trigger_event.assert_not_called()
        no_settings._trigger_event.assert_not_called()

    def test_button_event_reports_the_action_of_two_action_modes(self):
        settings = _Settings({(2, 5, 5): [(1, "long_press")]}, {})
        button = self._button(1, settings)
        button._handle_telegram(self._telegram((2, 5), 5, 100))
        self.assertEqual(
            button._trigger_event.call_args.args[1]["button_action"], "long_press"
        )

    def test_universal_switch_buttons_still_work(self):
        button = self._button(3, _Settings({}, {}))
        telegram = types.SimpleNamespace(
            operate_code=self.OperateCode.UniversalSwitchControl,
            payload=[3, 1],
            target_address=(255, 255),
            source_address=(2, 103),
        )
        button._handle_telegram(telegram)
        event_type, attrs = button._trigger_event.call_args.args
        self.assertEqual((event_type, attrs["status"]), ("on", 1))
        telegram.payload = [2, 1]  # another button's switch
        button._trigger_event.reset_mock()
        button._handle_telegram(telegram)
        button._trigger_event.assert_not_called()

    def test_logic_controller_decoding_is_unaffected(self):
        _type, attrs = self.actions.decode_action(
            self._telegram((2, 5), 4, 100), None
        )
        self.assertNotIn("button", attrs)


if __name__ == "__main__":
    unittest.main()
