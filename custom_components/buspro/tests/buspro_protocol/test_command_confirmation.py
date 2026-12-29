"""Command confirmation (YAML ``enable_confirmation``) on the plain devices."""

import asyncio
import unittest

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

from custom_components.buspro.pybuspro.core.telegram import Telegram  # noqa: E402
from custom_components.buspro.pybuspro.devices.climate import (  # noqa: E402
    Climate,
    ControlFloorHeatingStatus,
    ControlPanelAC,
    FloorHeating,
)
from custom_components.buspro.pybuspro.devices.cover import Cover  # noqa: E402
from custom_components.buspro.pybuspro.devices.device import (  # noqa: E402
    CommandNotConfirmed,
)
from custom_components.buspro.pybuspro.devices.light import Light  # noqa: E402
from custom_components.buspro.pybuspro.devices.switch import Switch  # noqa: E402
from custom_components.buspro.pybuspro.helpers.enums import OperateCode  # noqa: E402

DEVICE = (1, 10)
OTHER_DEVICE = (1, 11)
CLIENT = (1, 100)
SUCCESS, FAILURE = 0xF8, 0xF5


def _telegram(operate_code, payload, source=DEVICE):
    telegram = Telegram()
    telegram.operate_code = operate_code
    telegram.payload = payload
    telegram.source_address = source
    telegram.target_address = CLIENT
    return telegram


class FakeBus:
    """Delivers replies while ``send_telegram`` is still running, like a
    gateway answering before the sender gets to wait."""

    def __init__(self, respond=None):
        self.client_address = CLIENT
        self.network_interface = self
        self.sent = []
        self._callbacks = []
        self.respond = respond or (lambda telegram, count: [])

    def register_telegram_received_device_cb(self, callback, address, postfix=None):
        self._callbacks.append((callback, tuple(address), postfix))

    def unregister_telegram_received_device_cb(self, callback, address, postfix=None):
        self._callbacks.remove((callback, tuple(address), postfix))

    def callbacks(self):
        return list(self._callbacks)

    def sent_codes(self, operate_code):
        return [t for t in self.sent if t.operate_code == operate_code]

    async def send_telegram(self, telegram):
        self.sent.append(telegram)
        count = len(self.sent_codes(telegram.operate_code))
        for reply in self.respond(telegram, count):
            self.dispatch(reply)

    def dispatch(self, telegram):
        for callback, address, postfix in list(self._callbacks):
            if address[:2] in (tuple(telegram.source_address), tuple(telegram.target_address)):
                if postfix is None:
                    callback(telegram)
                else:
                    callback(telegram, postfix)


def _channel_reply(channel, level, status=SUCCESS, source=DEVICE):
    return _telegram(OperateCode.SingleChannelControlResponse, [channel, status, level], source)


def _run(coro_factory):
    async def runner():
        return await coro_factory()

    return asyncio.run(runner())


class LightConfirmationTest(unittest.TestCase):
    def _light(self, bus, **confirmation):
        light = Light(bus, DEVICE, 2)
        if confirmation:
            light.configure_confirmation(True, **confirmation)
        return light

    def test_disabled_sends_once_without_waiting(self):
        async def scenario():
            bus = FakeBus()
            light = self._light(bus)
            await asyncio.wait_for(light.set_on(), 0.5)
            light.close()
            return bus

        bus = _run(scenario)
        self.assertEqual(len(bus.sent_codes(OperateCode.SingleChannelControl)), 1)

    def test_reply_arriving_during_send_confirms_first_attempt(self):
        async def scenario():
            bus = FakeBus(lambda t, n: [_channel_reply(2, 100)]
                          if t.operate_code == OperateCode.SingleChannelControl else [])
            light = self._light(bus, timeout=0.2, retries=3)
            await light.set_on()
            light.close()
            return bus, light

        bus, light = _run(scenario)
        self.assertEqual(len(bus.sent_codes(OperateCode.SingleChannelControl)), 1)
        self.assertTrue(light.is_on)

    def test_resends_until_confirmed(self):
        async def scenario():
            bus = FakeBus(lambda t, n: [_channel_reply(2, 40)]
                          if t.operate_code == OperateCode.SingleChannelControl and n == 2 else [])
            light = self._light(bus, timeout=0.05, retries=3)
            await light.set_brightness(40)
            light.close()
            return bus

        bus = _run(scenario)
        self.assertEqual(len(bus.sent_codes(OperateCode.SingleChannelControl)), 2)

    def test_unconfirmed_raises_and_restores_level(self):
        async def scenario():
            bus = FakeBus()
            light = self._light(bus, timeout=0.05, retries=2)
            with self.assertRaises(CommandNotConfirmed):
                await light.set_on()
            light.close()
            return bus, light

        bus, light = _run(scenario)
        self.assertEqual(len(bus.sent_codes(OperateCode.SingleChannelControl)), 3)
        self.assertFalse(light.is_on)

    def test_failure_reply_wrong_channel_and_other_device_do_not_confirm(self):
        replies = [
            _channel_reply(2, 100, status=FAILURE),
            _channel_reply(3, 100),
            _channel_reply(2, 100, source=OTHER_DEVICE),
        ]

        async def scenario():
            bus = FakeBus(lambda t, n: replies
                          if t.operate_code == OperateCode.SingleChannelControl else [])
            light = self._light(bus, timeout=0.05, retries=0)
            with self.assertRaises(CommandNotConfirmed):
                await light.set_on()
            light.close()

        _run(scenario)

    def test_close_detaches_confirmation_callback(self):
        async def scenario():
            bus = FakeBus()
            light = self._light(bus, timeout=0.05, retries=0)
            self.assertEqual(len(bus.callbacks()), 2)
            light.close()
            return bus

        self.assertEqual(_run(scenario).callbacks(), [])


class SwitchConfirmationTest(unittest.TestCase):
    def test_unconfirmed_raises_and_restores_state(self):
        async def scenario():
            bus = FakeBus()
            switch = Switch(bus, DEVICE, 4)
            switch.configure_confirmation(True, timeout=0.05, retries=1)
            with self.assertRaises(CommandNotConfirmed):
                await switch.set_on()
            switch.close()
            return bus, switch

        bus, switch = _run(scenario)
        self.assertEqual(len(bus.sent_codes(OperateCode.SingleChannelControl)), 2)
        self.assertFalse(switch.is_on)

    def test_confirmed(self):
        async def scenario():
            bus = FakeBus(lambda t, n: [_channel_reply(4, 100)])
            switch = Switch(bus, DEVICE, 4)
            switch.configure_confirmation(True, timeout=0.2, retries=1)
            await switch.set_on()
            switch.close()
            return switch

        self.assertTrue(_run(scenario).is_on)


class CoverConfirmationTest(unittest.TestCase):
    def test_tilt_command_needs_reply_for_tilt_channel(self):
        def respond(telegram, count):
            if telegram.operate_code != OperateCode.CurtainSwitchControl:
                return []
            # First a reply for the main channel only, then the tilt channel.
            channel = 1 if count == 1 else 3
            return [_telegram(OperateCode.CurtainSwitchControlResponse, [channel, 1])]

        async def scenario():
            bus = FakeBus(respond)
            cover = Cover(bus, DEVICE, 1)
            cover.configure_confirmation(True, timeout=0.05, retries=2)
            await cover.open_cover_tilt()
            cover.close()
            return bus

        bus = _run(scenario)
        self.assertEqual(len(bus.sent_codes(OperateCode.CurtainSwitchControl)), 2)


class ClimateConfirmationTest(unittest.TestCase):
    def test_ac_temperature_needs_temperature_reply(self):
        def respond(telegram, count):
            if telegram.operate_code != OperateCode.ControlPanelAC:
                return []
            command = 3 if count == 1 else 4  # status reply first, then temperature
            return [_telegram(OperateCode.ControlPanelACResponse, [command, 22])]

        async def scenario():
            bus = FakeBus(respond)
            ac = Climate(bus, DEVICE)
            ac.configure_confirmation(True, timeout=0.05, retries=2)
            control = ControlPanelAC()
            control.normal_temperature = 22
            await ac.control_ac_temperature(control)
            ac.close()
            return bus

        bus = _run(scenario)
        self.assertEqual(len(bus.sent_codes(OperateCode.ControlPanelAC)), 2)

    def test_ac_mode_needs_mode_reply(self):
        def respond(telegram, count):
            if telegram.operate_code != OperateCode.ControlPanelAC:
                return []
            # Wrong field on the first attempt, the real mode reply on the retry.
            command = 3 if count == 1 else 2
            return [_telegram(OperateCode.ControlPanelACResponse, [command, telegram.payload[1]])]

        async def scenario():
            bus = FakeBus(respond)
            ac = Climate(bus, DEVICE)
            ac.configure_confirmation(True, timeout=0.05, retries=2)
            control = ControlPanelAC()
            control.mode = 1  # HEAT
            await ac.control_ac_mode(control)
            ac.close()
            return bus

        bus = _run(scenario)
        self.assertEqual(len(bus.sent_codes(OperateCode.ControlPanelAC)), 2)

    def _floor_heating_bus(self, confirm=True):
        status = [0, 21, 1, 1, 20, 21, 18, 15]

        def respond(telegram, count):
            if telegram.operate_code == OperateCode.ReadFloorHeatingStatus:
                return [_telegram(OperateCode.ReadFloorHeatingStatusResponse, status)]
            if telegram.operate_code == OperateCode.ControlFloorHeatingStatus and confirm:
                return [_telegram(OperateCode.ControlFloorHeatingStatusResponse,
                                  [SUCCESS] + list(telegram.payload))]
            return []

        return FakeBus(respond)

    def test_floor_heating_read_write_confirmed_twice_in_a_row(self):
        async def scenario():
            bus = self._floor_heating_bus()
            heating = FloorHeating(bus, DEVICE)
            heating.configure_confirmation(True, timeout=0.2, retries=0)
            for temperature in (22, 23):
                control = ControlFloorHeatingStatus()
                control.normal_temperature = temperature
                await heating.control_heating_status(control)
            heating.close()
            return bus

        bus = _run(scenario)
        # The second change is not lost to the read de-duplication window.
        self.assertEqual(len(bus.sent_codes(OperateCode.ReadFloorHeatingStatus)), 2)
        writes = bus.sent_codes(OperateCode.ControlFloorHeatingStatus)
        self.assertEqual([w.payload[3] for w in writes], [22, 23])

    def test_floor_heating_unconfirmed_repeats_read_and_write(self):
        async def scenario():
            bus = self._floor_heating_bus(confirm=False)
            heating = FloorHeating(bus, DEVICE)
            heating.configure_confirmation(True, timeout=0.05, retries=2)
            control = ControlFloorHeatingStatus()
            control.normal_temperature = 22
            with self.assertRaises(CommandNotConfirmed):
                await heating.control_heating_status(control)
            await asyncio.sleep(0)  # let the spawned writes run
            heating.close()
            return bus

        bus = _run(scenario)
        self.assertEqual(len(bus.sent_codes(OperateCode.ReadFloorHeatingStatus)), 3)
        self.assertEqual(len(bus.sent_codes(OperateCode.ControlFloorHeatingStatus)), 3)


if __name__ == "__main__":
    unittest.main()
