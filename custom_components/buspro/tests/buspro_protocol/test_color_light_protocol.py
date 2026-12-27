"""RGB / RGBW colour lights over several dimmer channels."""

import asyncio
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parents[2]))

from pybuspro.buspro import Buspro  # noqa: E402
from pybuspro.core.telegram import Telegram  # noqa: E402
from pybuspro.devices import color_light  # noqa: E402
from pybuspro.devices.color_light import (  # noqa: E402
    ColorLight,
    color_to_levels,
    levels_to_color,
)
from pybuspro.helpers.enums import OperateCode  # noqa: E402

DIMMER = (1, 40)
CLIENT = (1, 254)


class _Network:
    def __init__(self):
        self.sent = []

    async def send_telegram(self, telegram):
        self.sent.append(telegram)


class FakeBus(Buspro):
    def __init__(self, loop):
        super().__init__(("127.0.0.1", 6000), loop, client_address=CLIENT)
        self.network_interface = _Network()

    def deliver(self, operate_code, payload, source=DIMMER):
        telegram = Telegram()
        telegram.source_address = source
        telegram.target_address = CLIENT
        telegram.operate_code = operate_code
        telegram.payload = list(payload)
        self._callback_all_messages(telegram)

    def controls(self):
        return [
            (t.payload[0], t.payload[1])
            for t in self.network_interface.sent
            if t.operate_code == OperateCode.SingleChannelControl
        ]


class ColorMathTest(unittest.TestCase):
    def test_color_and_brightness_to_levels(self):
        self.assertEqual(color_to_levels((255, 128, 0), 255), [100, 50, 0])
        self.assertEqual(color_to_levels((255, 128, 0), 128), [50, 25, 0])
        self.assertEqual(color_to_levels((0, 0, 0, 255), 255), [0, 0, 0, 100])
        self.assertEqual(color_to_levels((0, 0, 0), 255), [0, 0, 0])
        self.assertEqual(color_to_levels((255, 0, 0), 0), [0, 0, 0])

    def test_levels_back_to_color(self):
        self.assertEqual(levels_to_color([50, 25, 0]), ((255, 128, 0), 128))
        self.assertEqual(levels_to_color([0, 0, 0, 0]), (None, 0))
        self.assertEqual(levels_to_color([0, 0, 0, 1])[1], 3)


class ColorLightTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bus = FakeBus(asyncio.get_running_loop())
        patcher = patch.object(color_light, "startup_read_delay", return_value=0)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.light = ColorLight(self.bus, DIMMER, [1, 2, 3, 4], name="Strip")
        self.addCleanup(self.light.close)
        await asyncio.sleep(0.01)  # let the startup read go out

    def test_needs_three_or_four_distinct_channels(self):
        for channels in ([1, 2], [1, 2, 3, 4, 5], [1, 1, 2]):
            with self.assertRaises(ValueError):
                ColorLight(self.bus, DIMMER, channels)

    async def test_reads_module_status_and_follows_replies(self):
        self.assertEqual(self.light.color_mode, "rgbw")
        reads = [t for t in self.bus.network_interface.sent
                 if t.operate_code == OperateCode.ReadStatusOfChannels]
        self.assertEqual(len(reads), 1)

        self.bus.deliver(OperateCode.ReadStatusOfChannelsResponse, [6, 10, 20, 30, 40, 99, 99])
        self.assertEqual(self.light.levels, [10, 20, 30, 40])
        self.bus.deliver(OperateCode.SingleChannelControlResponse, [3, 0xF8, 0])
        self.bus.deliver(OperateCode.SingleChannelControlResponse, [5, 0xF8, 70])
        self.assertEqual(self.light.levels, [10, 20, 0, 40])
        # Another module's reply is not this light's state.
        self.bus.deliver(OperateCode.SingleChannelControlResponse, [1, 0xF8, 100], source=(1, 41))
        self.assertEqual(self.light.levels[0], 10)

    async def test_set_levels_sends_each_channel_and_resends_unanswered(self):
        with patch.object(color_light, "_ACK_WATCH_SECONDS", 0.01):
            await self.light.set_levels([100, 50, 0, 20], 2)
            self.assertEqual(self.light.levels, [100, 50, 0, 20])
            self.assertTrue(self.light.is_on)
            self.assertEqual(self.bus.controls(), [(1, 100), (2, 50), (3, 0), (4, 20)])
            for channel, level in ((1, 100), (2, 50), (4, 20)):
                self.bus.deliver(OperateCode.SingleChannelControlResponse, [channel, 0xF8, level])
            await asyncio.sleep(0.05)
        # Only channel 3 never answered.
        self.assertEqual(self.bus.controls()[4:], [(3, 0)])
        running = self.bus.network_interface.sent[1].payload[2:]
        self.assertEqual(running, [0, 2])

    async def test_newer_command_cancels_resend(self):
        with patch.object(color_light, "_ACK_WATCH_SECONDS", 0.01):
            await self.light.set_levels([100, 0, 0, 0])
            await self.light.set_off()
            for channel in (1, 2, 3, 4):
                self.bus.deliver(OperateCode.SingleChannelControlResponse, [channel, 0xF8, 0])
            await asyncio.sleep(0.05)
        self.assertEqual(len(self.bus.controls()), 8)
        self.assertFalse(self.light.is_on)


if __name__ == "__main__":
    unittest.main()
