"""Dimmer channel settings (0xF016-0xF023, 0x1802-0x1805).

Byte strings are taken verbatim from HDL Buspro Setup Tool captures on an
HDL-MDLED0605.432 (2.9, 6 channels).
"""

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2]))

from pybuspro.core.telegram import Telegram  # noqa: E402
from pybuspro.devices.dimmer import DimmerDiagnostics  # noqa: E402
from pybuspro.devices import dimmer_settings as dimmer_settings_module  # noqa: E402
from pybuspro.devices.dimmer_settings import (  # noqa: E402
    CURVES,
    DimmerSettings,
    dimming_curve_field,
    fail_level_field,
    high_limit_field,
    low_limit_field,
    max_dimming_field,
    power_on_level_field,
)
from pybuspro.helpers.enums import OperateCode  # noqa: E402

DIMMER = (2, 9)

# Replies to the Setup Tool's "Read" (captured).
LOW_READ = [0, 0, 0, 0, 0, 0, 0]
HIGH_READ = [1, 0x64, 0x64, 0x64, 0x64, 0x64, 0x64]
MAX_READ = [0x64] * 6
CURVE_READ = [0xF8, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0]  # channel 4: Curve 2.0


class _Network:
    def __init__(self):
        self.telegrams = []

    async def send_telegram(self, telegram):
        self.telegrams.append(telegram)


class _Bus:
    def __init__(self):
        self.client_address = (200, 200)
        self.network_interface = _Network()

    def register_telegram_received_device_cb(self, callback, address, postfix=None):
        pass

    def unregister_telegram_received_device_cb(self, callback, address, postfix=None):
        pass


def _telegram(operate_code, payload, source=DIMMER):
    telegram = Telegram()
    telegram.operate_code = operate_code
    telegram.source_address = source
    telegram.target_address = (200, 200)
    telegram.payload = payload
    return telegram


class DimmerSettingsTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bus = _Bus()
        self.settings = DimmerSettings(self.bus, DIMMER, 6)
        self.addCleanup(self.settings.close)

    def _feed(self, code, payload, source=DIMMER):
        self.settings._telegram_received_cb(_telegram(code, payload, source))

    def _load_all(self):
        self._feed(OperateCode.ReadLimitOfEveryChannelResponse, LOW_READ)
        self._feed(OperateCode.ReadLimitOfEveryChannelResponse, HIGH_READ)
        self._feed(OperateCode.ReadMaxDimmingOfEveryChannelResponse, MAX_READ)
        self._feed(OperateCode.ReadDimmingCurveResponse, CURVE_READ)

    def _sent(self):
        return [
            (t.operate_code, list(t.payload))
            for t in self.bus.network_interface.telegrams
        ]

    async def test_read_responses_are_decoded(self):
        self.assertFalse(self.settings.loaded(low_limit_field(1)))
        self._load_all()
        for channel in range(1, 7):
            self.assertEqual(self.settings.value(low_limit_field(channel)), 0)
            self.assertEqual(self.settings.value(high_limit_field(channel)), 100)
            self.assertEqual(self.settings.value(max_dimming_field(channel)), 100)
            self.assertEqual(
                self.settings.value(dimming_curve_field(channel)),
                2 if channel == 4 else 0,
            )

    async def test_typed_limit_replies_land_in_their_own_block(self):
        self._feed(
            OperateCode.ReadLimitOfEveryChannelResponse, [1, 10, 20, 30, 40, 50, 60]
        )
        self.assertTrue(self.settings.loaded(high_limit_field(1)))
        self.assertFalse(self.settings.loaded(low_limit_field(1)))
        self.assertEqual(self.settings.value(high_limit_field(6)), 60)

    async def test_ignores_other_sources_and_malformed_replies(self):
        self._feed(OperateCode.ReadLimitOfEveryChannelResponse, HIGH_READ, (2, 99))
        self._feed(OperateCode.ReadLimitOfEveryChannelResponse, HIGH_READ[:4])
        self._feed(OperateCode.ReadLimitOfEveryChannelResponse, [7] + [1] * 6)
        self._feed(OperateCode.ReadMaxDimmingOfEveryChannelResponse, [50, 50])
        self._feed(OperateCode.ReadDimmingCurveResponse, [0xF5] + CURVE_READ[1:])
        self._feed(OperateCode.ReadDimmingCurveResponse, CURVE_READ[:6])
        for field in (
            low_limit_field(1),
            high_limit_field(1),
            max_dimming_field(1),
            dimming_curve_field(1),
        ):
            self.assertFalse(self.settings.loaded(field), field)
            self.assertIsNone(self.settings.value(field))

    async def test_reads_match_setup_tool_requests(self):
        await self.settings.read("low")
        await self.settings.read("high")
        await self.settings.read("max")
        await self.settings.read("curve")
        self.assertEqual(
            self._sent(),
            [
                (OperateCode.ReadLimitOfEveryChannel, [0]),
                (OperateCode.ReadLimitOfEveryChannel, [1]),
                (OperateCode.ReadMaxDimmingOfEveryChannel, []),
                (OperateCode.ReadDimmingCurve, []),
            ],
        )

    async def test_write_payloads_match_setup_tool(self):
        self._load_all()
        build = self.settings.build_write_payload
        # Capture: low limit of channel 1 set to 100, high limit to 0,
        # max dimming to 50, curve to 1.5 / 2.0 / 3.0.
        self.assertEqual(build(low_limit_field(1), 100), [0, 100, 0, 0, 0, 0, 0])
        self.assertEqual(build(high_limit_field(1), 0), [1, 0, 100, 100, 100, 100, 100])
        self.assertEqual(build(max_dimming_field(1), 50), [50, 100, 100, 100, 100, 100])
        self.assertEqual(
            build(dimming_curve_field(1), 1), [0, 1, 0, 0, 2] + [0] * 8
        )
        self.assertEqual(
            build(dimming_curve_field(4), 2), [0, 0, 0, 0, 2] + [0] * 8
        )
        self.assertEqual(
            build(dimming_curve_field(6), 3), [0, 0, 0, 0, 2, 0, 3] + [0] * 6
        )

    async def test_write_validation(self):
        with self.assertRaises(RuntimeError):
            self.settings.build_write_payload(low_limit_field(1), 5)
        self._load_all()
        for field, value in (
            (low_limit_field(1), 101),
            (low_limit_field(1), -1),
            (max_dimming_field(1), 101),
            (dimming_curve_field(1), 4),
            (low_limit_field(7), 5),
        ):
            with self.assertRaises(ValueError, msg=(field, value)):
                self.settings.build_write_payload(field, value)

    async def _write_with_ack(self, field, value, ack_code, ack_payload):
        async def _ack():
            await asyncio.sleep(0)
            self._feed(ack_code, ack_payload)

        ack = asyncio.ensure_future(_ack())
        result = await self.settings.write(field, value)
        await ack
        await asyncio.sleep(0)
        await asyncio.sleep(0)
        return result

    async def test_write_waits_for_ack_and_rereads(self):
        self._load_all()
        cases = (
            (
                low_limit_field(2),
                10,
                OperateCode.WriteLimitOfEveryChannel,
                OperateCode.WriteLimitOfEveryChannelResponse,
                [0],
                OperateCode.ReadLimitOfEveryChannel,
                [0],
            ),
            (
                high_limit_field(2),
                90,
                OperateCode.WriteLimitOfEveryChannel,
                OperateCode.WriteLimitOfEveryChannelResponse,
                [1],
                OperateCode.ReadLimitOfEveryChannel,
                [1],
            ),
            (
                max_dimming_field(2),
                80,
                OperateCode.WriteMaxDimmingOfEveryChannel,
                OperateCode.WriteMaxDimmingOfEveryChannelResponse,
                [],
                OperateCode.ReadMaxDimmingOfEveryChannel,
                [],
            ),
            (
                dimming_curve_field(2),
                3,
                OperateCode.WriteDimmingCurve,
                OperateCode.WriteDimmingCurveResponse,
                [0xF8],
                OperateCode.ReadDimmingCurve,
                [],
            ),
        )
        for field, value, write, ack_code, ack, read, read_payload in cases:
            self.bus.network_interface.telegrams.clear()
            self.assertTrue(
                await self._write_with_ack(field, value, ack_code, ack), field
            )
            sent = self._sent()
            self.assertEqual(sent[0][0], write, field)
            self.assertEqual(sent[1], (read, read_payload), field)
            self.assertEqual(self.settings.value(field), value, field)

    async def test_curve_write_failure_keeps_value(self):
        self._load_all()
        ok = await self._write_with_ack(
            dimming_curve_field(4),
            0,
            OperateCode.WriteDimmingCurveResponse,
            [0xF5],
        )
        self.assertFalse(ok)
        self.assertEqual(self.settings.value(dimming_curve_field(4)), 2)

    async def test_setup_tool_write_ack_triggers_reread(self):
        self._feed(OperateCode.WriteLimitOfEveryChannelResponse, [1])
        await asyncio.sleep(0)
        await asyncio.sleep(0)
        self.assertEqual(
            self._sent(), [(OperateCode.ReadLimitOfEveryChannel, [1])]
        )

    async def test_curve_labels(self):
        self.assertEqual(
            list(CURVES.values()),
            ["Curve 1.0", "Curve 1.5", "Curve 2.0", "Curve 3.0"],
        )


# SB-DN-DALI64 (2.1, 64 channels), replies to the Setup Tool's "Read".
DALI = (2, 1)
DALI_LOW = [0] + [0x38] * 26 + [0] * 38
DALI_HIGH = [1] + [0x64] * 64
DALI_FAIL = [3] + [0] * 64
DALI_POWER_ON = [4] + [0] * 64


class DaliSettingsTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bus = _Bus()
        self.settings = DimmerSettings(
            self.bus, DALI, 64, ("low", "high", "fail", "power_on")
        )
        self.addCleanup(self.settings.close)
        for payload in (DALI_LOW, DALI_HIGH, DALI_FAIL, DALI_POWER_ON):
            self._feed(OperateCode.ReadLimitOfEveryChannelResponse, payload)

    def _feed(self, code, payload):
        self.settings._telegram_received_cb(_telegram(code, payload, DALI))

    def _sent(self):
        return [
            (t.operate_code, list(t.payload))
            for t in self.bus.network_interface.telegrams
        ]

    async def test_all_four_limit_blocks_are_decoded(self):
        s = self.settings
        self.assertEqual(s.value(low_limit_field(1)), 56)
        self.assertEqual(s.value(low_limit_field(26)), 56)
        self.assertEqual(s.value(low_limit_field(27)), 0)
        self.assertEqual(s.value(high_limit_field(64)), 100)
        self.assertEqual(s.value(fail_level_field(2)), 0)
        self.assertEqual(s.value(power_on_level_field(2)), 0)
        # DALI has no max dimming / curve block.
        self.assertFalse(s.loaded(max_dimming_field(1)))
        self.assertFalse(s.loaded(dimming_curve_field(1)))
        with self.assertRaises(RuntimeError):
            s.build_write_payload(max_dimming_field(1), 50)

    async def test_write_payloads_match_setup_tool(self):
        build = self.settings.build_write_payload
        # Capture: channel 2 high limit 90, fail level 30, power on 40.
        high = build(high_limit_field(2), 90)
        self.assertEqual(high, [1, 100, 90] + [100] * 62)
        self.assertEqual(build(fail_level_field(2), 30), [3, 0, 30] + [0] * 62)
        self.assertEqual(build(power_on_level_field(2), 40), [4, 0, 40] + [0] * 62)
        self.assertEqual(
            build(low_limit_field(1), 0), [0, 0] + [0x38] * 25 + [0] * 38
        )

    async def test_reads_only_the_blocks_it_has(self):
        original = dimmer_settings_module._READ_SPACING_SECONDS
        dimmer_settings_module._READ_SPACING_SECONDS = 0
        self.addCleanup(
            setattr, dimmer_settings_module, "_READ_SPACING_SECONDS", original
        )
        await self.settings.read()
        self.assertEqual(
            self._sent(), [(OperateCode.ReadLimitOfEveryChannel, [t]) for t in (0, 1, 3, 4)]
        )

    async def test_accepted_ack_completes_a_pending_write(self):
        async def _ack():
            await asyncio.sleep(0)
            self._feed(OperateCode.WriteLimitOfEveryChannelResponse, [0xF8])

        ack = asyncio.ensure_future(_ack())
        self.assertTrue(await self.settings.write(fail_level_field(2), 30))
        await ack
        await asyncio.sleep(0)
        await asyncio.sleep(0)
        self.assertEqual(self.settings.value(fail_level_field(2)), 30)
        self.assertEqual(
            self._sent(),
            [
                (OperateCode.WriteLimitOfEveryChannel, [3, 0, 30] + [0] * 62),
                (OperateCode.ReadLimitOfEveryChannel, [3]),
            ],
        )

    async def test_completion_notice_rereads_its_block(self):
        # The module announces with F019 [type] once the ballasts are done.
        self._feed(OperateCode.WriteLimitOfEveryChannelResponse, [4])
        await asyncio.sleep(0)
        await asyncio.sleep(0)
        self.assertEqual(self._sent(), [(OperateCode.ReadLimitOfEveryChannel, [4])])

    async def test_foreign_accepted_acks_are_debounced_into_one_reread(self):
        original = dimmer_settings_module._REREAD_DELAY_SECONDS
        original_spacing = dimmer_settings_module._READ_SPACING_SECONDS
        dimmer_settings_module._REREAD_DELAY_SECONDS = 0.02
        dimmer_settings_module._READ_SPACING_SECONDS = 0
        self.addCleanup(setattr, dimmer_settings_module, "_REREAD_DELAY_SECONDS", original)
        self.addCleanup(
            setattr, dimmer_settings_module, "_READ_SPACING_SECONDS", original_spacing
        )
        # HDL Studio repeats each write five times; every one is acknowledged.
        for _ in range(5):
            self._feed(OperateCode.WriteLimitOfEveryChannelResponse, [0xF8])
        await asyncio.sleep(0.01)
        self.assertEqual(self._sent(), [])
        await asyncio.sleep(0.1)
        self.assertEqual(
            self._sent(),
            [(OperateCode.ReadLimitOfEveryChannel, [t]) for t in (0, 1, 3, 4)],
        )

    async def test_no_reply_times_out(self):
        original = dimmer_settings_module._WRITE_TIMEOUT_SECONDS
        dimmer_settings_module._WRITE_TIMEOUT_SECONDS = 0.01
        self.addCleanup(setattr, dimmer_settings_module, "_WRITE_TIMEOUT_SECONDS", original)
        self.assertFalse(await self.settings.write(power_on_level_field(2), 40))
        self.assertEqual(self.settings.value(power_on_level_field(2)), 0)


class DimmerDiagnosticsLimitsTest(unittest.IsolatedAsyncioTestCase):
    async def test_typed_limit_replies_are_ignored_when_settings_own_them(self):
        diagnostics = DimmerDiagnostics(_Bus(), DIMMER, 6, read_limits=False)
        self.addCleanup(diagnostics.close)
        diagnostics._telegram_received_cb(
            _telegram(OperateCode.ReadLimitOfEveryChannelResponse, HIGH_READ)
        )
        self.assertIsNone(diagnostics.minimum_brightness)
        self.assertIsNone(diagnostics.maximum_brightness(1))


if __name__ == "__main__":
    unittest.main()
