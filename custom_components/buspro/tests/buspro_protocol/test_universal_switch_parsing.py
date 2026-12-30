"""Tests for UniversalSwitch telegram parsing."""

import unittest
from unittest.mock import MagicMock, patch

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

from custom_components.buspro.pybuspro.core.telegram import Telegram
from custom_components.buspro.pybuspro.helpers.enums import OperateCode
from custom_components.buspro.pybuspro.devices.universal_switch import UniversalSwitch

CLIENT_ADDRESS = (1, 100)
DEVICE_ADDRESS = (1, 10)
SWITCH_NUMBER = 3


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


def _make_universal_switch(switch_number=SWITCH_NUMBER):
    buspro = MagicMock()
    buspro.client_address = CLIENT_ADDRESS
    with patch("asyncio.ensure_future", side_effect=_no_op_ensure_future):
        device = UniversalSwitch(buspro, DEVICE_ADDRESS, switch_number=switch_number)
    device._call_device_updated = MagicMock()
    return device


class TestUniversalSwitchControlResponse(unittest.TestCase):
    """Opcode 0xE01D — universal switch control echo.
    payload[0]=switch_number, payload[1]=status.
    Guard: payload[0] == self._switch_number.
    """

    def setUp(self):
        self._patcher = patch("asyncio.ensure_future", side_effect=_no_op_ensure_future)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()

    def test_matching_switch_on(self):
        device = _make_universal_switch()
        device._telegram_received_cb(_telegram(OperateCode.UniversalSwitchControlResponse,
                                               [SWITCH_NUMBER, 1]))
        self.assertEqual(device._switch_status, 1)
        self.assertTrue(device.is_on)

    def test_matching_switch_off(self):
        device = _make_universal_switch()
        device._switch_status = 1
        device._telegram_received_cb(_telegram(OperateCode.UniversalSwitchControlResponse,
                                               [SWITCH_NUMBER, 0]))
        self.assertEqual(device._switch_status, 0)
        self.assertFalse(device.is_on)

    def test_non_matching_switch_ignored(self):
        device = _make_universal_switch()
        device._telegram_received_cb(_telegram(OperateCode.UniversalSwitchControlResponse,
                                               [SWITCH_NUMBER + 1, 1]))
        device._call_device_updated.assert_not_called()

    def test_switch_number_1(self):
        device = _make_universal_switch(switch_number=1)
        device._telegram_received_cb(_telegram(OperateCode.UniversalSwitchControlResponse, [1, 1]))
        self.assertTrue(device.is_on)

    def test_device_updated_called_on_match(self):
        device = _make_universal_switch()
        device._telegram_received_cb(_telegram(OperateCode.UniversalSwitchControlResponse,
                                               [SWITCH_NUMBER, 1]))
        device._call_device_updated.assert_called_once()


class TestUniversalSwitchReadStatusResponse(unittest.TestCase):
    """Opcode 0xE019 — universal switch status read.
    payload[0]=switch_number, payload[1]=status (same layout as 0xE01D).
    Guard: payload[0] == self._switch_number.
    """

    def setUp(self):
        self._patcher = patch("asyncio.ensure_future", side_effect=_no_op_ensure_future)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()

    def test_own_switch_on(self):
        device = _make_universal_switch(switch_number=3)
        device._telegram_received_cb(_telegram(OperateCode.ReadStatusOfUniversalSwitchResponse,
                                               [3, 1]))
        self.assertEqual(device._switch_status, 1)
        self.assertTrue(device.is_on)
        device._call_device_updated.assert_called_once()

    def test_own_switch_off(self):
        device = _make_universal_switch(switch_number=2)
        device._switch_status = 1
        device._telegram_received_cb(_telegram(OperateCode.ReadStatusOfUniversalSwitchResponse,
                                               [2, 0]))
        self.assertEqual(device._switch_status, 0)
        self.assertFalse(device.is_on)

    def test_reply_for_higher_switch_ignored(self):
        """A reply for switch 4 must not overwrite switches 1-3 (old "<=" bug)."""
        device = _make_universal_switch(switch_number=1)
        device._telegram_received_cb(_telegram(OperateCode.ReadStatusOfUniversalSwitchResponse,
                                               [4, 1]))
        device._call_device_updated.assert_not_called()
        self.assertFalse(device.is_on)

    def test_reply_for_lower_switch_ignored(self):
        device = _make_universal_switch(switch_number=5)
        device._telegram_received_cb(_telegram(OperateCode.ReadStatusOfUniversalSwitchResponse,
                                               [3, 1]))
        device._call_device_updated.assert_not_called()

    def test_short_payload_ignored(self):
        device = _make_universal_switch(switch_number=3)
        device._telegram_received_cb(_telegram(OperateCode.ReadStatusOfUniversalSwitchResponse,
                                               [3]))
        device._call_device_updated.assert_not_called()


class TestUniversalSwitchChannelNumber(unittest.TestCase):
    """``channel_number`` lets a generic switch entity label the entity the
    same way it already does for a relay channel, without a device-type
    special case."""

    def setUp(self):
        self._patcher = patch("asyncio.ensure_future", side_effect=_no_op_ensure_future)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()

    def test_channel_number_is_the_switch_number(self):
        device = _make_universal_switch(switch_number=7)
        self.assertEqual(device.channel_number, 7)


class TestUniversalSwitchSet(unittest.TestCase):
    """set_on/set_off keep the raw status, so is_on follows them."""

    def test_set_off_reports_off(self):
        import asyncio

        device = _make_universal_switch()
        sent = []

        async def _send(telegram):
            sent.append(telegram)

        device._buspro.network_interface.send_telegram = _send
        asyncio.run(device.set_on())
        self.assertTrue(device.is_on)
        asyncio.run(device.set_off())
        self.assertFalse(device.is_on)
        self.assertEqual([t.payload for t in sent], [[SWITCH_NUMBER, 255], [SWITCH_NUMBER, 0]])


if __name__ == "__main__":
    unittest.main()
