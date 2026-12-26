"""Multisensor configuration block (0x1600-0x1603).

Byte strings below are taken verbatim from HDL Buspro Setup Tool captures on
HDL-MSP02.4C (2.12, write flag 0x01) and HDL-MSP07M.4C (2.10/2.11, flag 0x00).
"""

import asyncio
import sys
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).parents[2]))

from pybuspro.core.telegram import Telegram  # noqa: E402
from pybuspro.devices.sensor_settings import (  # noqa: E402
    CONSTANT_LIGHTING,
    CONSTANT_LIGHTING_CYCLE,
    CONSTANT_LIGHTING_KI,
    CONSTANT_LIGHTING_KP,
    CONSTANT_LIGHTING_LUX,
    CONSTANT_LIGHTING_MIN_BRIGHTNESS,
    DRY_CONTACT_1,
    ILLUMINANCE_COMPENSATION,
    LOGIC_CONDITION,
    PIR_LED,
    PIR_SENSOR,
    SENSOR_BROADCAST,
    STATUS_LED,
    TEMPERATURE_SENSOR,
    UV_SWITCH_1,
    UV_SWITCH_2,
    PIR_SENSITIVITY,
    SensorSettings,
    TEMPERATURE_COMPENSATION,
    decode_sign_magnitude,
    encode_sign_magnitude,
)
from pybuspro.helpers.enums import OperateCode  # noqa: E402

MSP02 = (2, 12)
MSP02_READ = [0xF8, 0, 0, 0, 0, 0, 0, 2, 3, 0, 0, 0, 0, 0x34, 0]
MSP07M = (2, 10)
MSP07M_READ = [0xF8, 0, 0, 0, 0, 0, 0, 2, 1, 0, 0, 0, 0, 0x50, 0]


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


def _telegram(operate_code, payload, source):
    telegram = Telegram()
    telegram.operate_code = operate_code
    telegram.source_address = source
    telegram.target_address = (200, 200)
    telegram.payload = payload
    return telegram


class SignMagnitudeTest(unittest.TestCase):
    def test_round_trip(self):
        # 0x84 == -4 C and 0x64 == +100 lx were observed on the bus.
        self.assertEqual(decode_sign_magnitude(0x84), -4)
        self.assertEqual(decode_sign_magnitude(0x64), 100)
        self.assertEqual(encode_sign_magnitude(-4), 0x84)
        self.assertEqual(encode_sign_magnitude(5), 0x05)
        self.assertEqual(encode_sign_magnitude(0), 0)
        for value in range(-100, 101):
            self.assertEqual(decode_sign_magnitude(encode_sign_magnitude(value)), value)

    def test_out_of_range(self):
        with self.assertRaises(ValueError):
            encode_sign_magnitude(128)


class SensorSettingsTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bus = _Bus()

    def _settings(self, address, flag):
        settings = SensorSettings(self.bus, address, write_flag=flag)
        self.addCleanup(settings.close)
        return settings

    async def test_read_response_decodes_values(self):
        settings = self._settings(MSP02, 0x01)
        block = list(MSP02_READ)
        block[1] = 0x85  # -5 C
        block[2] = 0x64  # +100 lx
        settings._telegram_received_cb(
            _telegram(OperateCode.ReadSensorSettingsResponse, block, MSP02)
        )
        self.assertTrue(settings.loaded(PIR_SENSITIVITY))
        self.assertEqual(settings.value(TEMPERATURE_COMPENSATION), -5)
        self.assertEqual(settings.value(ILLUMINANCE_COMPENSATION), 100)
        self.assertEqual(settings.value(PIR_SENSITIVITY), 52)

    async def test_ignores_other_sources_and_failures(self):
        settings = self._settings(MSP02, 0x01)
        settings._telegram_received_cb(
            _telegram(OperateCode.ReadSensorSettingsResponse, MSP02_READ, (2, 99))
        )
        settings._telegram_received_cb(
            _telegram(
                OperateCode.ReadSensorSettingsResponse, [0xF5] + MSP02_READ[1:], MSP02
            )
        )
        settings._telegram_received_cb(
            _telegram(OperateCode.ReadSensorSettingsResponse, MSP02_READ[:5], MSP02)
        )
        self.assertFalse(settings.loaded(PIR_SENSITIVITY))
        self.assertIsNone(settings.value(PIR_SENSITIVITY))

    async def test_write_payloads_match_setup_tool(self):
        msp02 = self._settings(MSP02, 0x01)
        msp02._telegram_received_cb(
            _telegram(OperateCode.ReadSensorSettingsResponse, MSP02_READ, MSP02)
        )
        tail = [0, 0, 0, 0, 0, 2, 5, 2, 2, 2, 0]
        self.assertEqual(
            msp02.build_write_payload(PIR_SENSITIVITY, 55), [0] + tail + [0x37, 0x01]
        )
        self.assertEqual(
            msp02.build_write_payload(TEMPERATURE_COMPENSATION, 5),
            [0x05] + tail + [0x34, 0x01],
        )
        self.assertEqual(
            msp02.build_write_payload(ILLUMINANCE_COMPENSATION, 100),
            [0x00, 0x64] + tail[1:] + [0x34, 0x01],
        )

        msp07m = self._settings(MSP07M, 0x00)
        msp07m._telegram_received_cb(
            _telegram(OperateCode.ReadSensorSettingsResponse, MSP07M_READ, MSP07M)
        )
        self.assertEqual(
            msp07m.build_write_payload(TEMPERATURE_COMPENSATION, -4),
            [0x84] + tail + [0x50, 0x00],
        )

    async def test_write_waits_for_ack_and_rereads(self):
        settings = self._settings(MSP02, 0x01)
        settings._telegram_received_cb(
            _telegram(OperateCode.ReadSensorSettingsResponse, MSP02_READ, MSP02)
        )
        updates = []

        async def _updated(_device):
            updates.append(settings.value(PIR_SENSITIVITY))

        settings.register_device_updated_cb(_updated)

        async def _ack():
            await asyncio.sleep(0)
            settings._telegram_received_cb(
                _telegram(OperateCode.WriteSensorSettingsResponse, [0xF8], MSP02)
            )

        ack = asyncio.ensure_future(_ack())
        self.assertTrue(await settings.write(PIR_SENSITIVITY, 55))
        await ack
        await asyncio.sleep(0)
        await asyncio.sleep(0)

        codes = [t.operate_code for t in self.bus.network_interface.telegrams]
        self.assertEqual(
            codes, [OperateCode.WriteSensorSettings, OperateCode.ReadSensorSettings]
        )
        self.assertEqual(settings.value(PIR_SENSITIVITY), 55)
        self.assertIn(55, updates)

    async def test_write_failure_keeps_value(self):
        settings = self._settings(MSP02, 0x01)
        settings._telegram_received_cb(
            _telegram(OperateCode.ReadSensorSettingsResponse, MSP02_READ, MSP02)
        )

        async def _nack():
            await asyncio.sleep(0)
            settings._telegram_received_cb(
                _telegram(OperateCode.WriteSensorSettingsResponse, [0xF5], MSP02)
            )

        nack = asyncio.ensure_future(_nack())
        self.assertFalse(await settings.write(PIR_SENSITIVITY, 55))
        await nack
        self.assertEqual(settings.value(PIR_SENSITIVITY), 52)

    async def test_write_before_read_and_out_of_range(self):
        settings = self._settings(MSP02, 0x01)
        with self.assertRaises(RuntimeError):
            settings.build_write_payload(PIR_SENSITIVITY, 50)
        settings._telegram_received_cb(
            _telegram(OperateCode.ReadSensorSettingsResponse, MSP02_READ, MSP02)
        )
        with self.assertRaises(ValueError):
            settings.build_write_payload(PIR_SENSITIVITY, 101)

    async def test_setup_tool_write_ack_triggers_reread(self):
        settings = self._settings(MSP02, 0x01)
        settings._telegram_received_cb(
            _telegram(OperateCode.WriteSensorSettingsResponse, [0xF8], MSP02)
        )
        await asyncio.sleep(0)
        await asyncio.sleep(0)
        self.assertEqual(
            self.bus.network_interface.telegrams[-1].operate_code,
            OperateCode.ReadSensorSettings,
        )



# 2.11 (HDL-MSP07M.4C) reads, matching its Setup Tool page: temperature,
# brightness, PIR, UV switch 1 and logic enabled; dry contacts, UV switch 2
# and both LEDs disabled.
MSP07M_ENABLE_READ = [0xF8, 1, 1, 0, 0, 0, 1, 0, 0, 1, 0, 1, 1]
MSP07M_INDICATOR_READ = [0xF8, 2, 0, 0]
# 2.10 baseline as written by the Setup Tool, and its single-option writes.
MSP07M_ENABLE = [1, 1, 0, 0, 0, 1, 1, 1, 1, 0, 1, 0]


class SensorOptionsTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bus = _Bus()
        self.settings = SensorSettings(self.bus, MSP07M)
        self.addCleanup(self.settings.close)

    def _receive(self, operate_code, payload):
        self.settings._telegram_received_cb(_telegram(operate_code, payload, MSP07M))

    async def test_enable_block_decodes_checkboxes(self):
        self._receive(OperateCode.ReadSensorEnableSettingsResponse, MSP07M_ENABLE_READ)
        self.assertTrue(self.settings.value(TEMPERATURE_SENSOR))
        self.assertTrue(self.settings.value(PIR_SENSOR))
        self.assertFalse(self.settings.value(DRY_CONTACT_1))
        self.assertTrue(self.settings.value(UV_SWITCH_1))
        self.assertFalse(self.settings.value(UV_SWITCH_2))
        self.assertTrue(self.settings.value(LOGIC_CONDITION))
        self.assertFalse(self.settings.loaded(PIR_LED))

    async def test_enable_writes_match_setup_tool(self):
        self._receive(
            OperateCode.ReadSensorEnableSettingsResponse, [0xF8] + MSP07M_ENABLE
        )
        for field, index, value in (
            (TEMPERATURE_SENSOR, 0, False),
            (PIR_SENSOR, 5, False),
            (DRY_CONTACT_1, 6, False),
            (UV_SWITCH_2, 9, True),
            (LOGIC_CONDITION, 10, False),
        ):
            expected = list(MSP07M_ENABLE)
            expected[index] = int(value)
            self.assertEqual(self.settings.build_write_payload(field, value), expected)

    async def test_broadcast_and_indicators(self):
        self._receive(OperateCode.ReadSensorBroadcastResponse, [0xF8, 1])
        self._receive(OperateCode.ReadSensorIndicatorsResponse, [0xF8, 2, 1, 1])
        self.assertTrue(self.settings.value(SENSOR_BROADCAST))
        self.assertEqual(self.settings.build_write_payload(SENSOR_BROADCAST, False), [0])
        # Setup Tool: working status LED off -> 02 01 00, PIR LED off -> 02 00 01.
        self.assertEqual(self.settings.build_write_payload(STATUS_LED, False), [2, 1, 0])
        self.assertEqual(self.settings.build_write_payload(PIR_LED, False), [2, 0, 1])

        self._receive(OperateCode.ReadSensorIndicatorsResponse, MSP07M_INDICATOR_READ)
        self.assertFalse(self.settings.value(PIR_LED))
        self.assertFalse(self.settings.value(STATUS_LED))

    async def test_option_write_uses_its_own_opcodes(self):
        self._receive(OperateCode.ReadSensorIndicatorsResponse, [0xF8, 2, 1, 1])

        async def _ack():
            await asyncio.sleep(0)
            self._receive(OperateCode.WriteSensorIndicatorsResponse, [0xF8])

        ack = asyncio.ensure_future(_ack())
        self.assertTrue(await self.settings.write(PIR_LED, False))
        await ack
        await asyncio.sleep(0)
        await asyncio.sleep(0)
        sent = [(t.operate_code, t.payload) for t in self.bus.network_interface.telegrams]
        self.assertEqual(
            sent,
            [
                (OperateCode.WriteSensorIndicators, [2, 0, 1]),
                (OperateCode.ReadSensorIndicators, []),
            ],
        )
        self.assertFalse(self.settings.value(PIR_LED))



# 2.10 (HDL-MSP07M.4C): read reply, then single-field Setup Tool writes.
CONSTANT_LIGHTING_READ = [0xF8, 0x00, 0x01, 0xF4, 0x00, 0x01, 0x00, 0x01, 0x01, 0x00]


class ConstantLightingTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bus = _Bus()
        self.settings = SensorSettings(self.bus, MSP07M)
        self.addCleanup(self.settings.close)
        self.settings._telegram_received_cb(
            _telegram(
                OperateCode.ReadConstantLightingResponse,
                CONSTANT_LIGHTING_READ,
                MSP07M,
            )
        )

    async def test_decode(self):
        self.assertFalse(self.settings.value(CONSTANT_LIGHTING))
        self.assertEqual(self.settings.value(CONSTANT_LIGHTING_LUX), 500)
        self.assertEqual(self.settings.value(CONSTANT_LIGHTING_CYCLE), 0.1)
        self.assertEqual(self.settings.value(CONSTANT_LIGHTING_MIN_BRIGHTNESS), 0)
        self.assertEqual(self.settings.value(CONSTANT_LIGHTING_KP), 1)
        self.assertEqual(self.settings.value(CONSTANT_LIGHTING_KI), 1)

    async def test_writes_match_setup_tool(self):
        build = self.settings.build_write_payload
        self.assertEqual(
            build(CONSTANT_LIGHTING_LUX, 0), [0, 0, 0, 0, 1, 0, 1, 1, 0]
        )
        self.assertEqual(
            build(CONSTANT_LIGHTING, True), [1, 1, 0xF4, 0, 1, 0, 1, 1, 0]
        )
        self.assertEqual(
            build(CONSTANT_LIGHTING_CYCLE, 0.5), [0, 1, 0xF4, 0, 1, 0, 1, 5, 0]
        )
        self.assertEqual(
            build(CONSTANT_LIGHTING_MIN_BRIGHTNESS, 100),
            [0, 1, 0xF4, 0, 1, 0, 1, 1, 0x64],
        )
        self.assertEqual(
            build(CONSTANT_LIGHTING_KP, 2), [0, 1, 0xF4, 0, 2, 0, 1, 1, 0]
        )
        self.assertEqual(
            build(CONSTANT_LIGHTING_KI, 2), [0, 1, 0xF4, 0, 1, 0, 2, 1, 0]
        )
        self.assertEqual(build(CONSTANT_LIGHTING_LUX, 5000)[1:3], [0x13, 0x88])
        # Same layout on HDL-MSP02.4C (2.12): min dimming 1 % -> b8 = 0x01.
        self.assertEqual(
            build(CONSTANT_LIGHTING_MIN_BRIGHTNESS, 1),
            [0, 1, 0xF4, 0, 1, 0, 1, 1, 0x01],
        )

    async def test_lux_write_updates_both_bytes(self):
        async def _ack():
            await asyncio.sleep(0)
            self.settings._telegram_received_cb(
                _telegram(OperateCode.WriteConstantLightingResponse, [0xF8], MSP07M)
            )

        ack = asyncio.ensure_future(_ack())
        self.assertTrue(await self.settings.write(CONSTANT_LIGHTING_LUX, 1200))
        await ack
        self.assertEqual(self.settings.value(CONSTANT_LIGHTING_LUX), 1200)
        self.assertEqual(
            self.bus.network_interface.telegrams[0].operate_code,
            OperateCode.WriteConstantLighting,
        )


if __name__ == "__main__":
    unittest.main()
