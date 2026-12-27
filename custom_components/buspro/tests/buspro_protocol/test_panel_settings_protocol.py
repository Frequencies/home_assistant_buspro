"""Smart-panel configuration blocks (0xE010.., 0xE0E0.., 0xE0F8.., 0xE138.., 0x354B..).

Byte strings are taken verbatim from an HDL Buspro Setup Tool capture of an
HDL-MP2B/TILE.48 at 2.103.
"""

import asyncio
import sys
import unittest
import unittest.mock
from pathlib import Path


sys.path.insert(0, str(Path(__file__).parents[2]))

from pybuspro.core.telegram import Telegram  # noqa: E402
from pybuspro.devices.panel_settings import (  # noqa: E402
    BACKLIGHT_BRIGHTNESS,
    BROADCAST_DEVICE,
    BROADCAST_SUBNET,
    BROADCAST_COMPENSATION,
    BUTTON_MODES,
    button_mode_field,
    BROADCAST_TEMPERATURE,
    DOUBLE_CLICK,
    ECO_DELAY,
    ECO_INDICATOR_BRIGHTNESS,
    ECO_MODE,
    LOCK,
    LONG_PRESS,
    MIN_DIMMING_BRIGHTNESS,
    OFF_BRIGHTNESS,
    ON_BRIGHTNESS,
    PROXIMITY_SENSING,
    PROXIMITY_SENSITIVITY,
    WAKE_UP,
    FIRST_ACTION,
    PanelSettings,
    SECOND_ACTION,
    decode_button_name,
    decode_target,
    format_target,
    parse_targets,
    indicator_mode_field,
    indicator_off_color_field,
    indicator_on_color_field,
)
from pybuspro.helpers.enums import OperateCode  # noqa: E402

PANEL = (2, 103)

LEVELS = [0x64, 0x64, 0x00]
BEHAVIOUR = [0x64, 0x0A, 0x00, 0x14, 0x00, 0x00, 0x64, 0x00, 0x01, 0x64, 0x00]
PRESS_TIMES = [0xF8, 0x00, 0x00, 0x00, 0x07, 0x00, 0x03]
TEMPERATURE = [0x01, 0x02, 0xCA, 0x0A, 0x18]
BUTTON_MODES_READ = [0x01, 0x07, 0x00, 0x00, 0xC0, 0x41, 0x6A, 0xED]
INDICATOR_1 = [0x01, 0x02, 0x00, 0xFF, 0x00, 0x00, 0x00, 0x00]


class _Network:
    def __init__(self):
        self.telegrams = []

    async def send_telegram(self, telegram):
        self.telegrams.append(telegram)


class _Bus:
    def __init__(self):
        self.client_address = (200, 200)
        self.network_interface = _Network()
        self.callbacks = []

    def register_telegram_received_device_cb(self, callback, address, postfix=None):
        self.callbacks.append((callback, address, postfix))

    def unregister_telegram_received_device_cb(self, callback, address, postfix=None):
        self.callbacks.remove((callback, address, postfix))


def _telegram(operate_code, payload, source=PANEL):
    telegram = Telegram()
    telegram.operate_code = operate_code
    telegram.source_address = source
    telegram.target_address = (200, 200)
    telegram.payload = payload
    return telegram


class PanelSettingsTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bus = _Bus()
        self.settings = PanelSettings(self.bus, PANEL, button_count=2)
        self.addCleanup(self.settings.close)

    def _load(self):
        for code, payload in (
            (OperateCode.ReadPanelLevelsResponse, LEVELS),
            (OperateCode.ReadPanelBehaviourResponse, BEHAVIOUR),
            (OperateCode.ReadPanelPressTimesResponse, PRESS_TIMES),
            (OperateCode.ReadPanelTemperatureBroadcastResponse, TEMPERATURE),
            (OperateCode.ReadPanelButtonModesResponse, BUTTON_MODES_READ),
            (OperateCode.ReadPanelIndicatorResponse, INDICATOR_1),
            (
                OperateCode.ReadPanelIndicatorResponse,
                [0x02] + INDICATOR_1[1:],
            ),
        ):
            self.settings._telegram_received_cb(_telegram(code, payload))

    async def _write(self, field, value, ack_code, ack_payload):
        """Run write() while answering like the panel; return sent telegrams."""
        sent = self.bus.network_interface.telegrams
        sent.clear()
        task = asyncio.ensure_future(self.settings.write(field, value))
        for _ in range(50):
            await asyncio.sleep(0)
            if sent and sent[-1].operate_code != OperateCode.PanelBeginWrite:
                break
            if sent and sent[-1].operate_code == OperateCode.PanelBeginWrite:
                self.settings._telegram_received_cb(
                    _telegram(OperateCode.PanelBeginWriteResponse, [0xF8])
                )
        self.settings._telegram_received_cb(_telegram(ack_code, ack_payload))
        result = await task
        await asyncio.sleep(0)  # let the re-read triggered by the ack go out
        await asyncio.sleep(0)
        return result, [(t.operate_code, list(t.payload)) for t in sent]

    async def test_read_responses_decode_capture(self):
        self._load()
        s = self.settings
        self.assertEqual(s.value(OFF_BRIGHTNESS), 100)
        self.assertEqual(s.value(ON_BRIGHTNESS), 100)
        self.assertFalse(s.value(LOCK))
        self.assertEqual(s.value(BACKLIGHT_BRIGHTNESS), 10)
        self.assertFalse(s.value(WAKE_UP))
        self.assertEqual(s.value(ECO_INDICATOR_BRIGHTNESS), 100)
        self.assertTrue(s.value(PROXIMITY_SENSING))
        self.assertEqual(s.value(PROXIMITY_SENSITIVITY), 100)
        self.assertEqual(s.value(MIN_DIMMING_BRIGHTNESS), 0)
        self.assertEqual(s.value(LONG_PRESS), 0.7)
        self.assertEqual(s.value(DOUBLE_CLICK), 0.3)
        self.assertTrue(s.value(BROADCAST_TEMPERATURE))
        self.assertEqual(s.value(BROADCAST_SUBNET), 2)
        self.assertEqual(s.value(BROADCAST_DEVICE), 202)
        self.assertEqual(s.value(indicator_mode_field(1)), 2)
        self.assertEqual(s.value(indicator_on_color_field(1)), (0, 255, 0))
        self.assertEqual(s.value(indicator_off_color_field(1)), (0, 0, 0))

    async def test_ignores_other_sources_failures_and_unknown_buttons(self):
        self.settings._telegram_received_cb(
            _telegram(OperateCode.ReadPanelLevelsResponse, LEVELS, (2, 99))
        )
        self.settings._telegram_received_cb(
            _telegram(OperateCode.ReadPanelPressTimesResponse, [0xF5] + PRESS_TIMES[1:])
        )
        self.settings._telegram_received_cb(
            _telegram(OperateCode.ReadPanelBehaviourResponse, BEHAVIOUR[:5])
        )
        self.settings._telegram_received_cb(
            _telegram(OperateCode.ReadPanelIndicatorResponse, [0x03] + INDICATOR_1[1:])
        )
        for field in (OFF_BRIGHTNESS, LONG_PRESS, WAKE_UP):
            self.assertFalse(self.settings.loaded(field))
            self.assertIsNone(self.settings.value(field))
        self.assertFalse(self.settings.has_field(indicator_mode_field(3)))

    async def test_write_payloads_match_setup_tool(self):
        self._load()
        build = self.settings.build_write_payload
        # Each expected payload is a write observed in the capture.
        self.assertEqual(build(OFF_BRIGHTNESS, 50), [0x32, 0x64, 0x00])
        self.assertEqual(build(ON_BRIGHTNESS, 50), [0x64, 0x32, 0x00])
        self.assertEqual(build(LOCK, True), [0x64, 0x64, 0x01])
        self.assertEqual(
            build(BACKLIGHT_BRIGHTNESS, 0),
            [0x64, 0x00, 0x00, 0x14, 0x00, 0x00, 0x64, 0x00, 0x01, 0x64, 0x00],
        )
        self.assertEqual(
            build(ECO_INDICATOR_BRIGHTNESS, 10),
            [0x64, 0x0A, 0x00, 0x14, 0x00, 0x00, 0x0A, 0x00, 0x01, 0x64, 0x00],
        )
        self.assertEqual(build(WAKE_UP, True)[5], 1)
        self.assertEqual(build(PROXIMITY_SENSING, False)[8], 0)
        self.assertEqual(build(PROXIMITY_SENSITIVITY, 50)[9], 0x32)
        # Press times: 6 bytes read, 8 bytes written (two trailing zeros).
        self.assertEqual(
            build(LONG_PRESS, 0.3), [0, 0, 0, 0x03, 0, 0x03, 0, 0]
        )
        self.assertEqual(
            build(DOUBLE_CLICK, 0.5), [0, 0, 0, 0x07, 0, 0x05, 0, 0]
        )
        self.assertEqual(
            build(MIN_DIMMING_BRIGHTNESS, 100), [0, 0x64, 0, 0x07, 0, 0x03, 0, 0]
        )
        # Broadcast: 5 bytes read, first 4 written; unknown byte 3 preserved.
        self.assertEqual(build(BROADCAST_TEMPERATURE, False), [0x00, 0x02, 0xCA, 0x0A])
        self.assertEqual(build(BROADCAST_SUBNET, 3), [0x01, 0x03, 0xCA, 0x0A])
        # Indicator: on color red / off color yellow / modes 0..2.
        self.assertEqual(
            build(indicator_on_color_field(1), (255, 0, 0)),
            [0x01, 0x02, 0xFF, 0x00, 0x00, 0x00, 0x00, 0x00],
        )
        self.assertEqual(
            build(indicator_off_color_field(1), (255, 255, 0)),
            [0x01, 0x02, 0x00, 0xFF, 0x00, 0xFF, 0xFF, 0x00],
        )
        for mode in (0, 1, 2):
            self.assertEqual(build(indicator_mode_field(1), mode)[1], mode)
        self.assertEqual(build(indicator_mode_field(2), 1)[0], 2)

    async def test_button_modes_match_capture(self):
        self._load()
        s = self.settings
        # Button 1 Single ON/OFF (0x01), button 2 Combination ON/OFF (0x07),
        # exactly as the Setup Tool showed for 2.103.
        self.assertEqual(s.value(button_mode_field(1)), 0x01)
        self.assertEqual(s.value(button_mode_field(2)), 0x07)
        self.assertFalse(s.has_field(button_mode_field(3)))
        # buttons mode.pcapng: button 1 stepped through the dropdown in order.
        observed = [0x00, 0x02, 0x03, 0x01, 0x04, 0x05, 0x07, 0x0A, 0x0B, 0x06, 0x11, 0x10]
        self.assertEqual(list(BUTTON_MODES), observed)
        for code in observed:
            self.assertEqual(
                s.build_write_payload(button_mode_field(1), code), [code, 0x07, 0, 0]
            )
        self.assertEqual(
            s.build_write_payload(button_mode_field(2), 0x03), [0x01, 0x03, 0, 0]
        )
        with self.assertRaises(ValueError):
            s.build_write_payload(button_mode_field(1), 0x08)

    async def test_button_mode_write_sends_prelude_and_mode_block(self):
        self._load()
        result, sent = await self._write(
            button_mode_field(1),
            0x04,
            OperateCode.WritePanelButtonModesResponse,
            [0xF8],
        )
        self.assertTrue(result)
        self.assertEqual(
            sent[:2],
            [
                (OperateCode.PanelBeginWrite, [0, 0]),
                (OperateCode.WritePanelButtonModes, [0x04, 0x07, 0, 0]),
            ],
        )

    async def test_temperature_compensation_matches_capture(self):
        self._load()
        build = self.settings.build_write_payload
        self.assertEqual(self.settings.value(BROADCAST_COMPENSATION), 0)
        # temperature.pcapng: +8 -> 0x12, -8 -> 0x02, 0 -> 0x0A.
        self.assertEqual(build(BROADCAST_COMPENSATION, 8), [0x01, 0x02, 0xCA, 0x12])
        self.assertEqual(build(BROADCAST_COMPENSATION, -8), [0x01, 0x02, 0xCA, 0x02])
        self.assertEqual(build(BROADCAST_COMPENSATION, 0), [0x01, 0x02, 0xCA, 0x0A])
        with self.assertRaises(ValueError):
            build(BROADCAST_COMPENSATION, 9)

    async def test_eco_mode_and_delay_match_capture(self):
        s = self.settings
        self._load()
        # Reads 0x64 in byte 0: eco disabled, delay unknown.
        self.assertFalse(s.value(ECO_MODE))
        self.assertIsNone(s.value(ECO_DELAY))
        # eco mode.pcapng: enabling writes 0x0A, setting a delay 0x14.
        self.assertEqual(s.build_write_payload(ECO_MODE, True)[0], 0x0A)
        self.assertEqual(s.build_write_payload(ECO_DELAY, 20)[0], 0x14)
        s._telegram_received_cb(
            _telegram(
                OperateCode.ReadPanelBehaviourResponse, [0x14] + BEHAVIOUR[1:]
            )
        )
        self.assertTrue(s.value(ECO_MODE))
        self.assertEqual(s.value(ECO_DELAY), 20)
        # Disabling writes 0x64; enabling again restores the last delay.
        self.assertEqual(s.build_write_payload(ECO_MODE, False)[0], 0x64)
        s._telegram_received_cb(
            _telegram(OperateCode.ReadPanelBehaviourResponse, BEHAVIOUR)
        )
        self.assertEqual(s.build_write_payload(ECO_MODE, True)[0], 0x14)
        for bad in (9, 100, 0):
            with self.assertRaises(ValueError):
                s.build_write_payload(ECO_DELAY, bad)

    async def test_write_validates_ranges(self):
        self._load()
        build = self.settings.build_write_payload
        for field, value in (
            (BACKLIGHT_BRIGHTNESS, 11),
            (OFF_BRIGHTNESS, 101),
            (LONG_PRESS, 26.0),
            (BROADCAST_DEVICE, 255),
            (indicator_mode_field(1), 3),
            (indicator_on_color_field(1), (256, 0, 0)),
            (indicator_on_color_field(1), (1, 2)),
        ):
            with self.assertRaises(ValueError, msg=(field, value)):
                build(field, value)

    async def test_write_before_read_fails(self):
        with self.assertRaises(RuntimeError):
            self.settings.build_write_payload(LOCK, True)

    async def test_write_sends_prelude_then_block_and_applies_on_ack(self):
        self._load()
        result, sent = await self._write(
            LOCK, True, OperateCode.WritePanelLevelsResponse, [0xF8]
        )
        self.assertTrue(result)
        self.assertEqual(
            sent,
            [
                (OperateCode.PanelBeginWrite, [0, 0]),
                (OperateCode.WritePanelLevels, [0x64, 0x64, 0x01]),
                # A confirmed write is read back.
                (OperateCode.ReadPanelLevels, []),
            ],
        )
        self.assertTrue(self.settings.value(LOCK))

    async def test_indicator_write_is_acknowledged_per_button(self):
        self._load()
        result, sent = await self._write(
            indicator_on_color_field(2),
            (255, 0, 0),
            OperateCode.WritePanelIndicatorResponse,
            [0x02, 0xF8],
        )
        self.assertTrue(result)
        self.assertEqual(
            sent[1:],
            [
                (OperateCode.WritePanelIndicator, [0x02, 0x02, 0xFF, 0, 0, 0, 0, 0]),
                (OperateCode.ReadPanelIndicator, [0x02]),
            ],
        )
        self.assertEqual(self.settings.value(indicator_on_color_field(2)), (255, 0, 0))
        # Button 1 is untouched.
        self.assertEqual(self.settings.value(indicator_on_color_field(1)), (0, 255, 0))

    async def test_failed_acknowledgement_leaves_value_unchanged(self):
        self._load()
        result, _sent = await self._write(
            LOCK, True, OperateCode.WritePanelLevelsResponse, [0xF5]
        )
        self.assertFalse(result)
        self.assertFalse(self.settings.value(LOCK))

    async def test_read_requests(self):
        await self.settings.read("levels")
        await self.settings.read("indicator_2")
        sent = [(t.operate_code, list(t.payload)) for t in self.bus.network_interface.telegrams]
        self.assertEqual(
            sent,
            [
                (OperateCode.ReadPanelLevels, []),
                (OperateCode.ReadPanelIndicator, [2]),
            ],
        )


NAME_1 = [0x01, 0xCB, 0xFE, 0xF1, 0xF2, 0xF0, 0xE0] + [0] * 14
NAME_2 = [0x02, 0xC1, 0xF0, 0xE0] + [0] * 17
TARGET_2_1 = [0x02, 0x01, 0x59, 0x02, 0x05, 0x01, 0x64, 0x00, 0x00]
TARGET_2_2 = [0x02, 0x02, 0x59, 0x02, 0x05, 0x02, 0x64, 0x00, 0x00]
TARGET_2_3 = [0x02, 0x03, 0x00, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF]


class PanelButtonInfoTest(unittest.IsolatedAsyncioTestCase):
    """Bytes from 2.103 button settings.pcapng (buttons "Люстра" and "Бра")."""

    async def asyncSetUp(self):
        self.bus = _Bus()
        self.settings = PanelSettings(self.bus, PANEL, button_count=2)
        self.addCleanup(self.settings.close)

    def test_decoders(self):
        self.assertEqual(decode_button_name(NAME_1[1:]), "Люстра")
        self.assertEqual(decode_button_name(NAME_2[1:]), "Бра")
        self.assertEqual(
            decode_target(TARGET_2_1),
            {
                "index": 1,
                "type": 0x59,
                "type_name": "single_channel",
                "subnet": 2,
                "device": 5,
                "channel": 1,
                "level": 100,
                "time": "0:00",
                "raw": "59020501640000",
            },
        )
        self.assertIsNone(decode_target(TARGET_2_3))
        self.assertIsNone(decode_target([2, 4, 0xFF, 0xFF, 0xFF, 0, 0, 0, 0]))
        self.assertIsNone(decode_target(TARGET_2_1[:5]))

    async def test_names_are_stored_per_button(self):
        for payload in (NAME_1, NAME_2, [0x03] + NAME_2[1:]):
            self.settings._telegram_received_cb(
                _telegram(OperateCode.ReadPanelButtonNameResponse, payload)
            )
        self.assertEqual(self.settings.button_name(1), "Люстра")
        self.assertEqual(self.settings.button_name(2), "Бра")
        self.assertIsNone(self.settings.button_name(3))

    async def test_read_button_info_walks_targets_until_unused(self):
        replies = {
            (2, 1): TARGET_2_1,
            (2, 2): TARGET_2_2,
            (2, 3): TARGET_2_3,
            (1, 1): [1, 1, 0x59, 2, 5, 4, 0x64, 0, 0],
            (1, 2): [1, 2] + TARGET_2_3[2:],
        }
        names = {1: NAME_1, 2: NAME_2}
        dropped = {(2, 2)}  # the panel drops the first read of this one
        sent = self.bus.network_interface

        original = sent.send_telegram

        async def answer(telegram):
            await original(telegram)
            payload = list(telegram.payload)
            if telegram.operate_code == OperateCode.ReadPanelButtonName:
                self.settings._telegram_received_cb(
                    _telegram(OperateCode.ReadPanelButtonNameResponse, names[payload[0]])
                )
            elif telegram.operate_code == OperateCode.ReadPanelButtonTarget:
                key = tuple(payload)
                if key in dropped:
                    dropped.discard(key)
                    return
                self.settings._telegram_received_cb(
                    _telegram(OperateCode.ReadPanelButtonTargetResponse, replies[key])
                )

        sent.send_telegram = answer
        with unittest.mock.patch(
            "pybuspro.devices.panel_settings._READ_SPACING_SECONDS", 0
        ), unittest.mock.patch(
            "pybuspro.devices.panel_settings._TARGET_TIMEOUT_SECONDS", 0.05
        ):
            await self.settings.read_button_info()

        self.assertEqual(self.settings.button_name(1), "Люстра")
        targets_1 = self.settings.button_targets(1)
        targets_2 = self.settings.button_targets(2)
        self.assertEqual([t["channel"] for t in targets_1], [4])
        self.assertEqual([(t["device"], t["channel"]) for t in targets_2], [(5, 1), (5, 2)])

    def _set_modes(self, button_1, button_2):
        self.settings._telegram_received_cb(
            _telegram(
                OperateCode.ReadPanelButtonModesResponse,
                [button_1, button_2, 0, 0, 0, 0, 0, 0],
            )
        )

    async def test_target_limit_follows_button_mode(self):
        self.assertIsNone(self.settings.target_limit(1))
        expected = {
            0x00: 0,
            0x01: 1, 0x02: 1, 0x03: 1, 0x06: 1,
            0x04: 99, 0x05: 99, 0x07: 99,
            0x0A: 49, 0x0B: 49, 0x10: 49, 0x11: 49,
        }
        self.assertEqual(set(expected), set(BUTTON_MODES))
        for mode, limit in expected.items():
            self._set_modes(mode, 0x07)
            self.assertEqual(self.settings.target_limit(1), limit, hex(mode))
            self.assertEqual(self.settings.target_limit(2), 99)
        self.assertIsNone(self.settings.target_limit(3))

    async def _read_info(self, replies):
        requests = []
        original = self.bus.network_interface.send_telegram

        async def answer(telegram):
            await original(telegram)
            payload = list(telegram.payload)
            if telegram.operate_code == OperateCode.ReadPanelButtonTarget:
                requests.append(tuple(payload))
                self.settings._telegram_received_cb(
                    _telegram(
                        OperateCode.ReadPanelButtonTargetResponse,
                        replies.get(tuple(payload), list(payload) + TARGET_2_3[2:]),
                    )
                )

        self.bus.network_interface.send_telegram = answer
        with unittest.mock.patch(
            "pybuspro.devices.panel_settings._READ_SPACING_SECONDS", 0
        ), unittest.mock.patch(
            "pybuspro.devices.panel_settings._TARGET_TIMEOUT_SECONDS", 0.01
        ):
            await self.settings.read_button_info()
        return requests

    async def test_read_stops_at_the_mode_limit(self):
        # Button 1 Single ON/OFF (1 target), button 2 Invalid (0 targets).
        self._set_modes(0x01, 0x00)
        replies = {(1, 1): [1, 1, 0x59, 2, 5, 4, 0x64, 0, 0]}
        requests = await self._read_info(replies)
        self.assertEqual(requests, [(1, 1)])  # no read past the limit, none for Invalid
        self.assertEqual(len(self.settings.button_targets(1)), 1)
        self.assertEqual(self.settings.button_targets(2), [])

    async def test_second_action_targets_start_at_slot_50(self):
        # clicks.pcapng: button 1 in Short / Long Press (0x11) has channel 4
        # as the first action and channel 5 at slot 0x32 as the second.
        self._set_modes(0x11, 0x07)
        requests = await self._read_info(
            {
                (1, 1): [1, 1, 0x59, 2, 5, 4, 0x64, 0, 0],
                (1, 50): [1, 50, 0x59, 2, 5, 5, 0x64, 0, 0],
                (2, 1): TARGET_2_1,
            }
        )
        self.assertEqual(
            [r for r in requests if r[0] == 1], [(1, 1), (1, 2), (1, 50), (1, 51)]
        )
        targets = self.settings.button_targets(1)
        self.assertEqual(
            [(t["index"], t["channel"], t["action"]) for t in targets],
            [(1, 4, "short_press"), (50, 5, "long_press")],
        )
        # Combination ON/OFF has one list and no action names.
        self.assertNotIn("action", self.settings.button_targets(2)[0])

    async def test_full_button_is_complete_without_an_unused_entry(self):
        self._set_modes(0x01, 0x07)
        requests = await self._read_info(
            {
                (1, 1): [1, 1, 0x59, 2, 5, 4, 0x64, 0, 0],
                (2, 1): TARGET_2_1,
                (2, 2): TARGET_2_2,
            }
        )
        self.assertIn((2, 3), requests)
        self.assertEqual(len(self.settings.button_targets(2)), 2)

    async def test_unanswered_targets_are_not_stored(self):
        with unittest.mock.patch(
            "pybuspro.devices.panel_settings._READ_SPACING_SECONDS", 0
        ), unittest.mock.patch(
            "pybuspro.devices.panel_settings._TARGET_TIMEOUT_SECONDS", 0.01
        ):
            await self.settings.read_button_info()
        self.assertIsNone(self.settings.button_targets(1))


def _entry(subnet, device, channel, level=0x64):
    return bytes([0x59, subnet, device, channel, level, 0, 0])


UNUSED = bytes([0x00] + [0xFF] * 6)


class TargetTextTest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(
            parse_targets("2.5:4, 2.5:5=50;\n2.6:1=0"),
            [_entry(2, 5, 4), _entry(2, 5, 5, 50), _entry(2, 6, 1, 0)],
        )
        self.assertEqual(parse_targets(""), [])
        self.assertEqual(parse_targets(" , "), [])
        self.assertEqual(
            parse_targets("#59020501640300"), [bytes.fromhex("59020501640300")]
        )

    def test_parse_rejects_bad_targets(self):
        for bad in ("2.5", "2.5:", "a.b:c", "2.255:1", "2.5:0", "2.5:256", "2.5:1=101", "2.5:1 2.5:2"):
            with self.assertRaises(ValueError, msg=bad):
                parse_targets(bad)

    def test_format_round_trips_through_parse(self):
        for entry in (
            _entry(2, 5, 4),
            _entry(2, 5, 5, 50),
            _entry(2, 5, 6, 0),
            bytes.fromhex("59020501640300"),  # has a time: shown raw
            bytes.fromhex("12020501640000"),  # other type: shown raw
        ):
            target = decode_target([1, 1, *entry])
            self.assertEqual(parse_targets(format_target(target)), [entry])
        self.assertEqual(format_target(decode_target([1, 1, *_entry(2, 5, 4)])), "2.5:4")
        self.assertEqual(
            format_target(decode_target([1, 1, *_entry(2, 5, 5, 50)])), "2.5:5=50"
        )


class PanelTargetWriteTest(unittest.IsolatedAsyncioTestCase):
    """Target writes against a fake panel that keeps its slots (clicks.pcapng)."""

    async def asyncSetUp(self):
        self.bus = _Bus()
        self.settings = PanelSettings(self.bus, PANEL, button_count=2)
        self.addCleanup(self.settings.close)
        self.slots = {}  # (button, slot) -> 7 bytes
        self.writes = []
        self.sent_codes = []
        self.ack_writes = True
        original = self.bus.network_interface.send_telegram

        async def panel(telegram):
            await original(telegram)
            code, payload = telegram.operate_code, list(telegram.payload)
            self.sent_codes.append(code)
            reply = self.settings._telegram_received_cb
            if code == OperateCode.PanelBeginWrite:
                reply(_telegram(OperateCode.PanelBeginWriteResponse, [0xF8]))
            elif code == OperateCode.WritePanelButtonTarget:
                self.writes.append(tuple(payload))
                if self.ack_writes:
                    self.slots[(payload[0], payload[1])] = bytes(payload[2:9])
                    reply(_telegram(OperateCode.WritePanelButtonTargetResponse, payload[:2]))
            elif code == OperateCode.WritePanelButtonModes:
                reply(_telegram(OperateCode.WritePanelButtonModesResponse, [0xF8]))
            elif code == OperateCode.ReadPanelButtonTarget:
                entry = self.slots.get(tuple(payload), UNUSED)
                reply(
                    _telegram(
                        OperateCode.ReadPanelButtonTargetResponse, payload + list(entry)
                    )
                )
            elif code == OperateCode.ReadPanelButtonName:
                reply(_telegram(OperateCode.ReadPanelButtonNameResponse, NAME_1))

        self.bus.network_interface.send_telegram = panel
        for patch in (
            unittest.mock.patch("pybuspro.devices.panel_settings._READ_SPACING_SECONDS", 0),
            unittest.mock.patch("pybuspro.devices.panel_settings._TARGET_TIMEOUT_SECONDS", 0.01),
            unittest.mock.patch("pybuspro.devices.panel_settings._WRITE_TIMEOUT_SECONDS", 0.05),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    async def _setup(self, mode, targets=()):
        """Panel with button 1 in ``mode`` and ``{slot: entry}`` targets."""
        self.settings._telegram_received_cb(
            _telegram(
                OperateCode.ReadPanelButtonModesResponse, [mode, 0x07, 0, 0, 0, 0, 0, 0]
            )
        )
        for slot, entry in dict(targets).items():
            self.slots[(1, slot)] = entry
        await self.settings.read_button_info([1])
        self.writes.clear()
        self.sent_codes.clear()

    async def test_buttons_for_target(self):
        await self._setup(
            0x11,
            {1: _entry(2, 5, 4), 2: _entry(2, 5, 6), 50: _entry(2, 5, 5)},
        )
        s = self.settings
        self.assertEqual(s.buttons_for_target(2, 5, 4), [(1, "short_press")])
        self.assertEqual(s.buttons_for_target(2, 5, 5), [(1, "long_press")])
        self.assertEqual(s.buttons_for_target(2, 6, 4), [])
        self.assertEqual(s.buttons_for_target(2, 5, 9), [])
        # The same output used by two buttons is reported for both.
        s._button_targets[2] = [
            {"type": 0x59, "subnet": 2, "device": 5, "channel": 4, "index": 1}
        ]
        self.assertEqual(s.buttons_for_target(2, 5, 4), [(1, "short_press"), (2, None)])

    async def test_add_second_action_target_matches_capture(self):
        # Short / Long Press with channel 4 as the first action.
        await self._setup(0x11, {1: _entry(2, 5, 4)})
        self.assertTrue(
            await self.settings.set_button_target(1, SECOND_ACTION, None, (2, 5), 5, 100)
        )
        # clicks.pcapng: 354D prelude, then E002 01 32 59 02 05 05 64 00 00.
        self.assertEqual(self.sent_codes[0], OperateCode.PanelBeginWrite)
        self.assertEqual(self.writes, [(1, 0x32, 0x59, 2, 5, 5, 0x64, 0, 0)])
        targets = self.settings.button_targets(1)
        self.assertEqual(
            [(t["index"], t["channel"], t["action"]) for t in targets],
            [(1, 4, "short_press"), (50, 5, "long_press")],
        )

    async def test_append_and_replace_in_first_action(self):
        await self._setup(0x07, {1: _entry(2, 5, 1)})
        await self.settings.set_button_target(1, FIRST_ACTION, None, (2, 5), 2, 100)
        self.assertEqual(self.writes[-1][:2], (1, 2))
        # Replacing keeps the entry's time bytes.
        self.slots[(1, 1)] = bytes([0x59, 2, 5, 1, 0x64, 3, 7])
        await self.settings.read_button_info([1])
        await self.settings.set_button_target(1, FIRST_ACTION, 1, (2, 6), 9, 50)
        self.assertEqual(self.writes[-1], (1, 1, 0x59, 2, 6, 9, 50, 3, 7))
        with self.assertRaises(ValueError):  # leaves a gap
            await self.settings.set_button_target(1, FIRST_ACTION, 4, (2, 5), 3, 100)

    async def test_clear_all_writes_unused_entries(self):
        await self._setup(0x11, {1: _entry(2, 5, 4), 50: _entry(2, 5, 5)})
        self.assertTrue(await self.settings.clear_button_target(1, SECOND_ACTION))
        # clicks.pcapng: E002 01 32 00 ff ff ff ff ff ff
        self.assertEqual(self.writes, [(1, 0x32, 0x00) + (0xFF,) * 6])
        self.assertEqual(len(self.settings.button_targets(1)), 1)

    async def test_clear_one_moves_later_targets_up(self):
        await self._setup(
            0x07, {1: _entry(2, 5, 1), 2: _entry(2, 5, 2), 3: _entry(2, 5, 3)}
        )
        self.assertTrue(await self.settings.clear_button_target(1, FIRST_ACTION, 2))
        self.assertEqual(
            self.writes,
            [(1, 2, *_entry(2, 5, 3)), (1, 3, *UNUSED)],
        )
        self.assertEqual(
            [t["channel"] for t in self.settings.button_targets(1)], [1, 3]
        )
        # One prelude for the whole batch.
        self.assertEqual(self.sent_codes.count(OperateCode.PanelBeginWrite), 1)

    async def test_replace_writes_only_changed_slots(self):
        await self._setup(
            0x07, {1: _entry(2, 5, 1), 2: _entry(2, 5, 2), 3: _entry(2, 5, 3)}
        )
        # Slot 1 is unchanged, slot 2 gets a new channel, slot 3 is dropped.
        ok = await self.settings.replace_button_targets(
            1, FIRST_ACTION, parse_targets("2.5:1, 2.5:9")
        )
        self.assertTrue(ok)
        self.assertEqual(
            self.writes, [(1, 2, *_entry(2, 5, 9)), (1, 3, *UNUSED)]
        )
        self.assertEqual(
            [t["channel"] for t in self.settings.button_targets(1)], [1, 9]
        )
        self.writes.clear()
        self.sent_codes.clear()
        # Same list again: nothing written, not even the prelude.
        await self.settings.replace_button_targets(
            1, FIRST_ACTION, parse_targets("2.5:1, 2.5:9")
        )
        self.assertEqual((self.writes, self.sent_codes.count(OperateCode.PanelBeginWrite)), ([], 0))

    async def test_replace_keeps_the_time_of_unchanged_entries(self):
        await self._setup(0x07, {1: bytes.fromhex("59020501640307")})
        await self.settings.replace_button_targets(
            1, FIRST_ACTION, parse_targets("2.5:1, 2.5:2")
        )
        # Only the new second slot is written; slot 1 keeps its 3:07 time.
        self.assertEqual([w[1] for w in self.writes], [2])
        self.assertEqual(self.slots[(1, 1)], bytes.fromhex("59020501640307"))

    async def test_replace_second_action_and_clear_all(self):
        await self._setup(0x11, {1: _entry(2, 5, 4), 50: _entry(2, 5, 5)})
        await self.settings.replace_button_targets(
            1, SECOND_ACTION, parse_targets("2.5:5, 2.5:6")
        )
        self.assertEqual(self.writes, [(1, 51, *_entry(2, 5, 6))])
        self.writes.clear()
        await self.settings.replace_button_targets(1, FIRST_ACTION, [])
        self.assertEqual(self.writes, [(1, 1, *UNUSED)])

    async def test_replace_validation_and_target_list(self):
        self.assertIsNone(self.settings.target_list(1, FIRST_ACTION))  # not read
        await self._setup(0x01, {1: _entry(2, 5, 4)})  # Single ON/OFF: 1 target
        self.assertEqual(len(self.settings.target_list(1, FIRST_ACTION)), 1)
        self.assertIsNone(self.settings.target_list(1, SECOND_ACTION))
        with self.assertRaises(ValueError):
            await self.settings.replace_button_targets(
                1, FIRST_ACTION, parse_targets("2.5:1, 2.5:2")
            )
        with self.assertRaises(ValueError):
            await self.settings.replace_button_targets(1, FIRST_ACTION, [b"\x59\x02"])
        await self._setup(0x00)  # Invalid: no targets at all
        self.assertIsNone(self.settings.target_list(1, FIRST_ACTION))
        self.assertEqual(self.writes, [])

    async def test_mode_write_refreshes_the_buttons_targets(self):
        await self._setup(0x07, {1: _entry(2, 5, 1)})
        self.assertTrue(await self.settings.write(button_mode_field(1), 0x11))
        for _ in range(100):
            await asyncio.sleep(0)
        self.assertIn(OperateCode.ReadPanelButtonTarget, self.sent_codes)

    async def test_validation(self):
        with self.assertRaises(RuntimeError):  # nothing read yet
            await self.settings.set_button_target(1, FIRST_ACTION, None, (2, 5), 1, 100)
        await self._setup(0x00)  # Invalid supports no targets
        with self.assertRaises(ValueError):
            await self.settings.set_button_target(1, FIRST_ACTION, None, (2, 5), 1, 100)
        await self._setup(0x01, {1: _entry(2, 5, 4)})
        with self.assertRaises(ValueError):  # Single ON/OFF: one target only
            await self.settings.set_button_target(1, FIRST_ACTION, 2, (2, 5), 1, 100)
        with self.assertRaises(ValueError):  # only one action
            await self.settings.set_button_target(1, SECOND_ACTION, None, (2, 5), 1, 100)
        for args in (((2, 255), 1, 100), ((2, 5), 0, 100), ((2, 5), 1, 101)):
            with self.assertRaises(ValueError):
                await self.settings.set_button_target(1, FIRST_ACTION, 1, *args)
        with self.assertRaises(ValueError):
            await self.settings.clear_button_target(1, FIRST_ACTION, 2)
        self.assertEqual(self.writes, [])

    async def test_unconfirmed_write_returns_false(self):
        await self._setup(0x07, {1: _entry(2, 5, 1)})
        self.ack_writes = False
        self.assertFalse(
            await self.settings.set_button_target(1, FIRST_ACTION, None, (2, 5), 2, 100)
        )
        self.assertEqual(len(self.settings.button_targets(1)), 1)


if __name__ == "__main__":
    unittest.main()
