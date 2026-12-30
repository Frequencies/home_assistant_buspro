"""Tests for Climate and FloorHeating telegram parsing."""

import struct
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

from custom_components.buspro.pybuspro.core.telegram import Telegram
from custom_components.buspro.pybuspro.helpers.enums import (
    OperateCode,
    PanelACCommand,
    SuccessOrFailure,
    WorkType,
)
from custom_components.buspro.pybuspro.devices.climate import (
    Climate,
    ControlPanelAC,
    FloorHeating,
)

CLIENT_ADDRESS = (1, 100)
DEVICE_ADDRESS = (1, 10)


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


def _make_climate():
    buspro = MagicMock()
    buspro.client_address = CLIENT_ADDRESS
    with patch("asyncio.ensure_future", side_effect=_no_op_ensure_future):
        device = Climate(buspro, DEVICE_ADDRESS)
    device._call_device_updated = MagicMock()
    return device


def _make_floor_heating(channel_number=None):
    buspro = MagicMock()
    buspro.client_address = CLIENT_ADDRESS
    with patch("asyncio.ensure_future", side_effect=_no_op_ensure_future):
        device = FloorHeating(buspro, DEVICE_ADDRESS, channel_number=channel_number)
    device._call_device_updated = MagicMock()
    return device


class TestClimateReadPanelACResponse(unittest.TestCase):
    """Opcode 0xE3DB — panel AC status.
    command byte at payload[0]: 3 → status; 2 → mode; 4 → current+target
    temperature.
    """
    def setUp(self):
        self._patcher = patch("asyncio.ensure_future", side_effect=_no_op_ensure_future)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()


    def test_command3_sets_status_only(self):
        device = _make_climate()
        device._telegram_received_cb(_telegram(OperateCode.ReadPanelACResponse, [3, 1]))
        self.assertEqual(device._status, 1)
        self.assertIsNone(device._mode)
        self.assertTrue(device.is_on)

    def test_command3_off(self):
        device = _make_climate()
        device._telegram_received_cb(_telegram(OperateCode.ReadPanelACResponse, [3, 0]))
        self.assertEqual(device._status, 0)
        self.assertFalse(device.is_on)

    def test_command2_sets_mode(self):
        device = _make_climate()
        device._telegram_received_cb(_telegram(OperateCode.ReadPanelACResponse, [2, 1]))
        self.assertEqual(device.mode, 1)

    def test_command4_sets_temperature(self):
        device = _make_climate()
        device._telegram_received_cb(_telegram(OperateCode.ReadPanelACResponse, [4, 23]))
        self.assertEqual(device.temperature, 23)
        self.assertEqual(device.target_temperature, 23)

    def test_command_other_no_update(self):
        device = _make_climate()
        device._telegram_received_cb(_telegram(OperateCode.ReadPanelACResponse, [9, 50]))
        device._call_device_updated.assert_not_called()

    def test_short_payload_no_update(self):
        device = _make_climate()
        device._telegram_received_cb(_telegram(OperateCode.ReadPanelACResponse, [3]))
        device._call_device_updated.assert_not_called()

    def test_control_opcode_same_parsing(self):
        device = _make_climate()
        device._telegram_received_cb(_telegram(OperateCode.ControlPanelACResponse, [3, 1]))
        self.assertEqual(device._status, 1)


class TestClimateReadStatusRequestsStatusAndMode(unittest.IsolatedAsyncioTestCase):
    """``read_status`` now reconciles both the on/off status and the AC
    mode in one call, so the periodic self-healing poll (which only calls
    ``read_status``) keeps the mode in sync too."""

    async def test_read_status_sends_status_then_mode(self):
        buspro = MagicMock()
        buspro.client_address = CLIENT_ADDRESS
        buspro._query_dedup = None  # unset dedup state, not a mocked attribute
        buspro.network_interface.send_telegram = AsyncMock()
        with patch("asyncio.ensure_future", side_effect=_no_op_ensure_future):
            device = Climate(buspro, DEVICE_ADDRESS)
        buspro.network_interface.send_telegram.reset_mock()

        await device.read_status()

        sent = [
            call.args[0].payload[0]
            for call in buspro.network_interface.send_telegram.call_args_list
        ]
        self.assertEqual(
            sent, [PanelACCommand.STATUS.value, PanelACCommand.MODE.value]
        )
        device.close()

    async def test_read_mode_sends_mode_only(self):
        buspro = MagicMock()
        buspro.client_address = CLIENT_ADDRESS
        buspro._query_dedup = None  # unset dedup state, not a mocked attribute
        buspro.network_interface.send_telegram = AsyncMock()
        with patch("asyncio.ensure_future", side_effect=_no_op_ensure_future):
            device = Climate(buspro, DEVICE_ADDRESS)
        buspro.network_interface.send_telegram.reset_mock()

        await device.read_mode()

        sent = buspro.network_interface.send_telegram.call_args.args[0]
        self.assertEqual(sent.payload, [PanelACCommand.MODE.value])
        device.close()

    async def test_control_ac_mode_sends_mode_command(self):
        buspro = MagicMock()
        buspro.client_address = CLIENT_ADDRESS
        buspro._query_dedup = None  # unset dedup state, not a mocked attribute
        buspro.network_interface.send_telegram = AsyncMock()
        with patch("asyncio.ensure_future", side_effect=_no_op_ensure_future):
            device = Climate(buspro, DEVICE_ADDRESS)
        buspro.network_interface.send_telegram.reset_mock()

        control = ControlPanelAC()
        control.mode = 3  # AUTO
        await device.control_ac_mode(control)

        sent = buspro.network_interface.send_telegram.call_args.args[0]
        self.assertEqual(sent.payload, [PanelACCommand.MODE.value, 3])
        device.close()


class TestClimateBroadcastTemperatureResponse(unittest.TestCase):
    """Opcode 0xE3E5 — temperature broadcast for Climate (Panel AC)."""
    def setUp(self):
        self._patcher = patch("asyncio.ensure_future", side_effect=_no_op_ensure_future)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()


    def test_temperature_at_payload_1(self):
        device = _make_climate()
        device._telegram_received_cb(_telegram(OperateCode.BroadcastTemperatureResponse, [0, 21]))
        self.assertEqual(device.temperature, 21)

    def test_short_payload_no_update(self):
        device = _make_climate()
        device._telegram_received_cb(_telegram(OperateCode.BroadcastTemperatureResponse, [0]))
        device._call_device_updated.assert_not_called()


class TestFloorHeatingReadStatusResponse(unittest.TestCase):
    """Opcode 0x1945 in FloorHeating (climate.py).
    Layout: [temp_type, current_temp, status, mode, normal, day, night, away] (8 bytes min).
    """
    def setUp(self):
        self._patcher = patch("asyncio.ensure_future", side_effect=_no_op_ensure_future)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()


    def _payload(self, temp_type=0, temp=22, status=1, mode=1,
                 normal=20, day=23, night=18, away=16):
        return [temp_type, temp, status, mode, normal, day, night, away]

    def test_all_fields_parsed(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingStatusResponse,
                                               self._payload()))
        self.assertEqual(device.temperature, 22)
        self.assertEqual(device._status, 1)
        self.assertEqual(device._mode, 1)
        self.assertEqual(device._normal_temperature, 20)
        self.assertEqual(device._day_temperature, 23)
        self.assertEqual(device._night_temperature, 18)
        self.assertEqual(device._away_temperature, 16)

    def test_short_payload_ignored(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingStatusResponse,
                                               [0, 22, 1]))
        device._call_device_updated.assert_not_called()

    def test_is_on_when_status_1(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingStatusResponse,
                                               self._payload(status=1)))
        self.assertTrue(device.is_on)

    def test_is_off_when_status_0(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingStatusResponse,
                                               self._payload(status=0)))
        self.assertFalse(device.is_on)

    def test_temperature_type_parsed(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingStatusResponse,
                                               self._payload(temp_type=1)))
        self.assertEqual(device._temperature_type, 1)


class TestFloorHeatingControlStatusResponse(unittest.TestCase):
    """Opcode 0x1947 in FloorHeating (climate.py).
    payload[0] = success/fail; only fires update on success.
    """
    def setUp(self):
        self._patcher = patch("asyncio.ensure_future", side_effect=_no_op_ensure_future)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()


    def test_success_updates_all_fields(self):
        device = _make_floor_heating()
        payload = [SuccessOrFailure.Success.value[0], 0, 1, 2, 20, 23, 18, 16]
        device._telegram_received_cb(_telegram(OperateCode.ControlFloorHeatingStatusResponse, payload))
        self.assertEqual(device._status, 1)
        self.assertEqual(device._mode, 2)
        device._call_device_updated.assert_called_once()

    def test_failure_no_update(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ControlFloorHeatingStatusResponse,
                                               [0x00, 0, 1, 2, 20, 23, 18, 16]))
        device._call_device_updated.assert_not_called()

    def test_short_payload_ignored(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ControlFloorHeatingStatusResponse,
                                               [SuccessOrFailure.Success.value[0], 0]))
        device._call_device_updated.assert_not_called()


class TestFloorHeatingModuleStatusResponse(unittest.TestCase):
    """Opcode 0x1C5F — module floor heating.
    work byte at payload[1]: lower nibble = on/off, upper nibble = work_type.
    current temperature at payload[9]; heating output at payload[10].
    """
    def setUp(self):
        self._patcher = patch("asyncio.ensure_future", side_effect=_no_op_ensure_future)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()


    def _payload(self, channel=0, work=0x01, temp_type=0, mode=1,
                 normal=20, day=23, night=18, away=16, p8=0, current=21, valve=1, p11=5):
        return [channel, work, temp_type, mode, normal, day, night, away, p8, current, valve, p11, 0, 0]

    def test_status_on_from_lower_nibble(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingModuleStatusResponse,
                                               self._payload(work=0x01)))
        self.assertEqual(device._status, 1)
        self.assertTrue(device.is_on)

    def test_status_off_from_lower_nibble(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingModuleStatusResponse,
                                               self._payload(work=0x10)))
        self.assertEqual(device._status, 0)
        self.assertFalse(device.is_on)

    def test_work_type_from_upper_nibble(self):
        device = _make_floor_heating()
        # work=0x11 → upper nibble = 1 → WorkType.Cooling
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingModuleStatusResponse,
                                               self._payload(work=0x11)))
        self.assertEqual(device._work_type, WorkType.Cooling)

    def test_heating_work_type(self):
        device = _make_floor_heating()
        # upper nibble = 0 → WorkType.Heating
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingModuleStatusResponse,
                                               self._payload(work=0x01)))
        self.assertEqual(device._work_type, WorkType.Heating)

    def test_current_temperature_at_payload_9(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingModuleStatusResponse,
                                               self._payload(current=23, p11=5)))
        self.assertEqual(device.temperature, 23)

    def test_heating_output_at_payload_10(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingModuleStatusResponse,
                                               self._payload(valve=1)))
        self.assertEqual(device._valve, 1)

    def test_channel_filter_match(self):
        device = _make_floor_heating(channel_number=2)
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingModuleStatusResponse,
                                               self._payload(channel=2, work=0x01)))
        self.assertEqual(device._status, 1)

    def test_channel_filter_mismatch_ignored(self):
        device = _make_floor_heating(channel_number=2)
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingModuleStatusResponse,
                                               self._payload(channel=3, work=0x01)))
        device._call_device_updated.assert_not_called()

    def test_short_payload_ignored(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingModuleStatusResponse,
                                               [0, 0x01, 0]))
        device._call_device_updated.assert_not_called()

    def test_all_temperatures_parsed(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingModuleStatusResponse,
                                               self._payload(normal=21, day=25, night=17, away=15)))
        self.assertEqual(device._normal_temperature, 21)
        self.assertEqual(device._day_temperature, 25)
        self.assertEqual(device._night_temperature, 17)
        self.assertEqual(device._away_temperature, 15)


class TestFloorHeatingControlModuleStatusResponse(unittest.TestCase):
    """Opcode 0x1C5D — status broadcast after a write; same layout as 0x1C5F
    (captured from HDL Setup Tool: [1,1,0,1,23,20,19,19,0,23,1,5,0,0])."""
    def setUp(self):
        self._patcher = patch("asyncio.ensure_future", side_effect=_no_op_ensure_future)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()

    def test_captured_frame(self):
        device = _make_floor_heating(channel_number=1)
        device._telegram_received_cb(_telegram(OperateCode.ControlFloorHeatingModuleStatusResponse,
                                               [1, 1, 0, 1, 23, 20, 19, 19, 0, 23, 1, 5, 0, 0]))
        self.assertEqual(device.temperature, 23)
        self.assertEqual(device.target_temperature, 23)
        self.assertEqual(device._day_temperature, 20)
        self.assertEqual(device._night_temperature, 19)
        self.assertEqual(device._away_temperature, 19)

    def test_short_payload_ignored(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ControlFloorHeatingModuleStatusResponse,
                                               [0, 0x01]))
        device._call_device_updated.assert_not_called()

    def test_status_parsed(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ControlFloorHeatingModuleStatusResponse,
                                               [0, 0x01, 0, 1, 20, 23, 18, 16, 0, 21]))
        self.assertEqual(device._status, 1)


class TestFloorHeatingTemperatureNewResponse(unittest.TestCase):
    """Opcode 0x1949 — little-endian IEEE 754 float at payload[1:5]."""
    def setUp(self):
        self._patcher = patch("asyncio.ensure_future", side_effect=_no_op_ensure_future)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()


    def _payload(self, temp_float, channel=0):
        raw = list(struct.pack("<f", temp_float))
        return [channel] + raw

    def test_positive_temperature(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingTemperatureNewResponse,
                                               self._payload(22.5)))
        self.assertAlmostEqual(device.temperature, 22.5, places=3)

    def test_negative_temperature(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingTemperatureNewResponse,
                                               self._payload(-5.0)))
        self.assertAlmostEqual(device.temperature, -5.0, places=3)

    def test_zero_temperature(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingTemperatureNewResponse,
                                               self._payload(0.0)))
        self.assertAlmostEqual(device.temperature, 0.0, places=3)

    def test_short_payload_ignored(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingTemperatureNewResponse,
                                               [0, 1, 2]))
        device._call_device_updated.assert_not_called()

    def test_channel_filter_match(self):
        device = _make_floor_heating(channel_number=1)
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingTemperatureNewResponse,
                                               self._payload(25.0, channel=1)))
        self.assertAlmostEqual(device.temperature, 25.0, places=3)

    def test_channel_filter_mismatch_ignored(self):
        device = _make_floor_heating(channel_number=1)
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingTemperatureNewResponse,
                                               self._payload(25.0, channel=2)))
        device._call_device_updated.assert_not_called()


class TestFloorHeatingTemperatureLegacyResponse(unittest.TestCase):
    """Opcode 0xE3E8 — signed 7-bit temperature.
    raw >> 7 = sign bit (1 = negative); raw & 0x7F = magnitude.
    """
    def setUp(self):
        self._patcher = patch("asyncio.ensure_future", side_effect=_no_op_ensure_future)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()


    def _payload(self, raw_temp, channel=0):
        return [channel, raw_temp]

    def test_positive_temperature(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingTemperatureLegacyResponse,
                                               self._payload(25)))
        self.assertEqual(device.temperature, 25)

    def test_negative_temperature(self):
        # 0x85 = 1000_0101b → sign=1, magnitude=5 → -5
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingTemperatureLegacyResponse,
                                               self._payload(0x85)))
        self.assertEqual(device.temperature, -5)

    def test_zero(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingTemperatureLegacyResponse,
                                               self._payload(0)))
        self.assertEqual(device.temperature, 0)

    def test_max_positive(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingTemperatureLegacyResponse,
                                               self._payload(0x7F)))  # sign=0, mag=127 → +127
        self.assertEqual(device.temperature, 127)

    def test_min_negative(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingTemperatureLegacyResponse,
                                               self._payload(0xFF)))  # sign=1, mag=127 → -127
        self.assertEqual(device.temperature, -127)

    def test_short_payload_ignored(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingTemperatureLegacyResponse,
                                               [0]))
        device._call_device_updated.assert_not_called()

    def test_channel_filter_mismatch_ignored(self):
        device = _make_floor_heating(channel_number=1)
        device._telegram_received_cb(_telegram(OperateCode.ReadFloorHeatingTemperatureLegacyResponse,
                                               self._payload(25, channel=2)))
        device._call_device_updated.assert_not_called()


class TestFloorHeatingBroadcastTemperature(unittest.TestCase):
    """Opcode 0xE3E5 — temperature broadcast for FloorHeating."""
    def setUp(self):
        self._patcher = patch("asyncio.ensure_future", side_effect=_no_op_ensure_future)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()


    def test_temperature_at_payload_1(self):
        device = _make_floor_heating()
        device._telegram_received_cb(_telegram(OperateCode.BroadcastTemperatureResponse, [0, 19]))
        self.assertEqual(device.temperature, 19)

    def test_other_channel_broadcast_ignored(self):
        """A module also broadcasts other sensors (captured: [13, 5, ...])."""
        device = _make_floor_heating(channel_number=1)
        device._telegram_received_cb(_telegram(OperateCode.BroadcastTemperatureResponse, [1, 23, 0, 0, 184, 65]))
        device._telegram_received_cb(_telegram(OperateCode.BroadcastTemperatureResponse, [13, 5, 154, 153, 153, 64]))
        self.assertEqual(device.temperature, 23)


if __name__ == "__main__":
    unittest.main()


class TestFloorHeatingInitialReadRetry(unittest.IsolatedAsyncioTestCase):
    """A lost startup read is repeated until a status arrives."""

    async def test_read_repeats_until_status_received(self):
        import asyncio
        from unittest.mock import AsyncMock
        from custom_components.buspro.pybuspro.devices import climate as climate_module
        from custom_components.buspro.pybuspro.devices import device as device_module

        buspro = MagicMock()
        buspro.client_address = CLIENT_ADDRESS
        device = FloorHeating(buspro, DEVICE_ADDRESS, channel_number=1)
        device._pending_tasks.clear()
        for task in list(device._pending_tasks):
            task.cancel()
        device.close()
        device._status_received = False
        calls = []

        async def fake_read(dedup=True):
            calls.append(dedup)
            if len(calls) == 3:
                device._status_received = True

        device.read_status = fake_read
        with patch.object(climate_module, "startup_read_delay", return_value=0), \
                patch.object(device_module, "STARTUP_READ_RETRY_DELAYS", (0, 0, 0, 0, 0)):
            device._call_read_current_status(run_from_init=True)
            await asyncio.gather(*device._pending_tasks)
        self.assertEqual(calls, [False, False, False])
