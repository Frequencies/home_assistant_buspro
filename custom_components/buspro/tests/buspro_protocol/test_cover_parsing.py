"""Tests for Cover telegram parsing."""

import unittest
from unittest.mock import MagicMock, patch

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

from custom_components.buspro.pybuspro.core.telegram import Telegram
from custom_components.buspro.pybuspro.helpers.enums import OperateCode
from custom_components.buspro.pybuspro.devices.cover import Cover

CLIENT_ADDRESS = (1, 100)
DEVICE_ADDRESS = (1, 10)
CHANNEL = 1


def _no_op_ensure_future(coro):
    try:
        coro.close()
    except AttributeError:
        pass
    return MagicMock(done=lambda: True, cancel=lambda: None)


def _telegram(operate_code, payload, target_address=None, source_address=None):
    t = Telegram()
    t.operate_code = operate_code
    t.payload = payload
    t.target_address = target_address or (0, 0)
    t.source_address = source_address or DEVICE_ADDRESS
    return t


def _make_cover():
    buspro = MagicMock()
    buspro.client_address = CLIENT_ADDRESS
    with patch("asyncio.ensure_future", side_effect=_no_op_ensure_future):
        device = Cover(buspro, DEVICE_ADDRESS, channel_number=CHANNEL)
    device._call_device_updated = MagicMock()
    return device


class TestCoverCurtainSwitchControlResponse(unittest.TestCase):
    """Opcode 0xE3E1 — cover control echo.
    payload[0]=channel, payload[1]=state (0=stop, 1=opening, 2=closing).
    Guard: payload[0] == self._channel AND len >= 2.
    """
    def setUp(self):
        self._patcher = patch("asyncio.ensure_future", side_effect=_no_op_ensure_future)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()


    def test_state_opening(self):
        device = _make_cover()
        device._telegram_received_cb(_telegram(OperateCode.CurtainSwitchControlResponse,
                                               [CHANNEL, 1]))
        self.assertEqual(device._state, 1)
        self.assertTrue(device.is_opening)
        self.assertFalse(device.is_closing)

    def test_state_closing(self):
        device = _make_cover()
        device._telegram_received_cb(_telegram(OperateCode.CurtainSwitchControlResponse,
                                               [CHANNEL, 2]))
        self.assertEqual(device._state, 2)
        self.assertTrue(device.is_closing)
        self.assertFalse(device.is_opening)

    def test_state_stopped(self):
        device = _make_cover()
        device._state = 1
        device._telegram_received_cb(_telegram(OperateCode.CurtainSwitchControlResponse,
                                               [CHANNEL, 0]))
        self.assertEqual(device._state, 0)
        self.assertFalse(device.is_opening)
        self.assertFalse(device.is_closing)

    def test_wrong_channel_ignored(self):
        device = _make_cover()
        device._telegram_received_cb(_telegram(OperateCode.CurtainSwitchControlResponse,
                                               [CHANNEL + 1, 1]))
        device._call_device_updated.assert_not_called()

    def test_short_payload_ignored(self):
        device = _make_cover()
        device._telegram_received_cb(_telegram(OperateCode.CurtainSwitchControlResponse,
                                               [CHANNEL]))
        device._call_device_updated.assert_not_called()

    def test_device_updated_called_on_state_change(self):
        device = _make_cover()
        device._telegram_received_cb(_telegram(OperateCode.CurtainSwitchControlResponse,
                                               [CHANNEL, 1]))
        device._call_device_updated.assert_called_once()


class TestCoverReadStatusofCurtainSwitchResponse(unittest.TestCase):
    """Opcode 0xE3E3 — status read. Same handling as 0xE3E1."""
    def setUp(self):
        self._patcher = patch("asyncio.ensure_future", side_effect=_no_op_ensure_future)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()


    def test_state_opening(self):
        device = _make_cover()
        device._telegram_received_cb(_telegram(OperateCode.ReadStatusofCurtainSwitchResponse,
                                               [CHANNEL, 1]))
        self.assertTrue(device.is_opening)

    def test_state_closing(self):
        device = _make_cover()
        device._telegram_received_cb(_telegram(OperateCode.ReadStatusofCurtainSwitchResponse,
                                               [CHANNEL, 2]))
        self.assertTrue(device.is_closing)

    def test_state_stopped(self):
        device = _make_cover()
        device._telegram_received_cb(_telegram(OperateCode.ReadStatusofCurtainSwitchResponse,
                                               [CHANNEL, 0]))
        self.assertFalse(device.is_opening)
        self.assertFalse(device.is_closing)

    def test_wrong_channel_ignored(self):
        device = _make_cover()
        device._telegram_received_cb(_telegram(OperateCode.ReadStatusofCurtainSwitchResponse,
                                               [CHANNEL + 5, 1]))
        device._call_device_updated.assert_not_called()

    def test_short_payload_ignored(self):
        device = _make_cover()
        device._telegram_received_cb(_telegram(OperateCode.ReadStatusofCurtainSwitchResponse,
                                               [CHANNEL]))
        device._call_device_updated.assert_not_called()


class TestCoverInitialReadRetry(unittest.IsolatedAsyncioTestCase):
    """A lost startup read is repeated until the channel answers (shared
    device.read_until_answered, as proven first for FloorHeating)."""

    async def test_read_repeats_until_status_received(self):
        import asyncio
        from custom_components.buspro.pybuspro.devices import cover as cover_module
        from custom_components.buspro.pybuspro.devices import device as device_module

        device = _make_cover()
        device._pending_tasks.clear()
        device.close()
        device._status_received = False
        calls = []

        async def fake_read():
            calls.append(None)
            if len(calls) == 3:
                device._status_received = True

        device.read_status = fake_read
        with patch.object(cover_module, "startup_read_delay", return_value=0), \
                patch.object(device_module, "STARTUP_READ_RETRY_DELAYS", (0, 0, 0, 0, 0)):
            device._call_read_status(run_from_init=True)
            await asyncio.gather(*device._pending_tasks)
        self.assertEqual(len(calls), 3)


if __name__ == "__main__":
    unittest.main()
