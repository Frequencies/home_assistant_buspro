"""Configuration of HDL sensors-in-one multisensors.

Decoded from HDL Buspro Setup Tool captures (HDL-MSP02.4C, HDL-MSP07M.4C).
Every block is read with an empty request whose reply is ``[0xF8, *block]``
and written with ``block`` as payload, acknowledged with ``[0xF8]``.

``pir`` (0x1600/0x1602, 14 bytes)
    ``b0`` temperature compensation, ``b1`` illuminance compensation (both
    sign-magnitude: ``0x84`` == -4), ``b12`` PIR sensitivity in percent.
    Bytes 6..11 and 13 are not round-tripped: the device reads back e.g.
    ``02 03 00 00 00 00 .. 00`` but the Setup Tool always writes
    ``02 05 02 02 02 00 .. <flag>`` (flag is model specific), and a read after
    such a write still returns the old values. Writes copy the Setup Tool.

``enable`` (0x161C/0x161E, 12 bytes)
    One 0/1 byte per "Enable setting" checkbox, see ``FIELDS``.

``broadcast`` (0x16B3/0x16B5, 1 byte)
    "Sensor broadcast enable".

``indicator`` (0xDB3E/0xDB3C, 3 bytes)
    ``02, PIR LED, working status LED``.

``constant_lighting`` (0x16A9/0x16AB, 9 bytes)
    ``b0`` enable, ``b1..b2`` target lux (big endian), ``b4`` KP %,
    ``b6`` KI %, ``b7`` control cycle in 0.1 s, ``b8`` minimum dimming %.
    ``b3``/``b5`` were always 0 and are kept as read.

The other blocks round-trip unchanged, so a write
echoes the block that was read with only the edited byte changed.
"""

import asyncio
import logging
from collections import namedtuple

from ..control import _GenericControl
from ..device import Device, startup_read_delay
from ...helpers.enums import OperateCode, SuccessOrFailure

_LOGGER = logging.getLogger(__name__)

_Block = namedtuple(
    "_Block", "read read_response write write_response length"
)

PIR_BLOCK = "pir"
ENABLE_BLOCK = "enable"
BROADCAST_BLOCK = "broadcast"
INDICATOR_BLOCK = "indicator"
CONSTANT_LIGHTING_BLOCK = "constant_lighting"

BLOCKS = {
    PIR_BLOCK: _Block(
        OperateCode.ReadSensorSettings,
        OperateCode.ReadSensorSettingsResponse,
        OperateCode.WriteSensorSettings,
        OperateCode.WriteSensorSettingsResponse,
        14,
    ),
    ENABLE_BLOCK: _Block(
        OperateCode.ReadSensorEnableSettings,
        OperateCode.ReadSensorEnableSettingsResponse,
        OperateCode.WriteSensorEnableSettings,
        OperateCode.WriteSensorEnableSettingsResponse,
        12,
    ),
    BROADCAST_BLOCK: _Block(
        OperateCode.ReadSensorBroadcast,
        OperateCode.ReadSensorBroadcastResponse,
        OperateCode.WriteSensorBroadcast,
        OperateCode.WriteSensorBroadcastResponse,
        1,
    ),
    INDICATOR_BLOCK: _Block(
        OperateCode.ReadSensorIndicators,
        OperateCode.ReadSensorIndicatorsResponse,
        OperateCode.WriteSensorIndicators,
        OperateCode.WriteSensorIndicatorsResponse,
        3,
    ),
    CONSTANT_LIGHTING_BLOCK: _Block(
        OperateCode.ReadConstantLighting,
        OperateCode.ReadConstantLightingResponse,
        OperateCode.WriteConstantLighting,
        OperateCode.WriteConstantLightingResponse,
        9,
    ),
}

# Bytes 6..11 and 13 of the PIR block exactly as the Setup Tool writes them.
SETUP_TOOL_WRITE_BYTES = {6: 0x02, 7: 0x05, 8: 0x02, 9: 0x02, 10: 0x02, 11: 0x00}
FLAG_INDEX = 13

TEMPERATURE_COMPENSATION = "temperature_compensation"
ILLUMINANCE_COMPENSATION = "illuminance_compensation"
PIR_SENSITIVITY = "pir_sensitivity"
SENSOR_BROADCAST = "sensor_broadcast"
TEMPERATURE_SENSOR = "temperature_sensor"
ILLUMINANCE_SENSOR = "illuminance_sensor"
PIR_SENSOR = "pir_sensor"
DRY_CONTACT_1 = "dry_contact_1"
DRY_CONTACT_2 = "dry_contact_2"
UV_SWITCH_1 = "uv_switch_1"
UV_SWITCH_2 = "uv_switch_2"
LOGIC_CONDITION = "logic_condition"
PIR_LED = "pir_led"
STATUS_LED = "status_led"
CONSTANT_LIGHTING = "constant_lighting"
CONSTANT_LIGHTING_LUX = "constant_lighting_lux"
CONSTANT_LIGHTING_CYCLE = "constant_lighting_cycle"
CONSTANT_LIGHTING_MIN_BRIGHTNESS = "constant_lighting_min_brightness"
CONSTANT_LIGHTING_KP = "constant_lighting_kp"
CONSTANT_LIGHTING_KI = "constant_lighting_ki"

SIGNED, PERCENT, FLAG, UINT16, TENTHS = "signed", "percent", "flag", "uint16", "tenths"

# field -> (block, byte index, kind)
FIELDS = {
    TEMPERATURE_COMPENSATION: (PIR_BLOCK, 0, SIGNED),
    ILLUMINANCE_COMPENSATION: (PIR_BLOCK, 1, SIGNED),
    PIR_SENSITIVITY: (PIR_BLOCK, 12, PERCENT),
    TEMPERATURE_SENSOR: (ENABLE_BLOCK, 0, FLAG),
    ILLUMINANCE_SENSOR: (ENABLE_BLOCK, 1, FLAG),
    PIR_SENSOR: (ENABLE_BLOCK, 5, FLAG),
    DRY_CONTACT_1: (ENABLE_BLOCK, 6, FLAG),
    DRY_CONTACT_2: (ENABLE_BLOCK, 7, FLAG),
    UV_SWITCH_1: (ENABLE_BLOCK, 8, FLAG),
    UV_SWITCH_2: (ENABLE_BLOCK, 9, FLAG),
    LOGIC_CONDITION: (ENABLE_BLOCK, 10, FLAG),
    SENSOR_BROADCAST: (BROADCAST_BLOCK, 0, FLAG),
    PIR_LED: (INDICATOR_BLOCK, 1, FLAG),
    STATUS_LED: (INDICATOR_BLOCK, 2, FLAG),
    CONSTANT_LIGHTING: (CONSTANT_LIGHTING_BLOCK, 0, FLAG),
    CONSTANT_LIGHTING_LUX: (CONSTANT_LIGHTING_BLOCK, 1, UINT16),
    CONSTANT_LIGHTING_KP: (CONSTANT_LIGHTING_BLOCK, 4, PERCENT),
    CONSTANT_LIGHTING_KI: (CONSTANT_LIGHTING_BLOCK, 6, PERCENT),
    CONSTANT_LIGHTING_CYCLE: (CONSTANT_LIGHTING_BLOCK, 7, TENTHS),
    CONSTANT_LIGHTING_MIN_BRIGHTNESS: (CONSTANT_LIGHTING_BLOCK, 8, PERCENT),
}

_SUCCESS = SuccessOrFailure.Success.value[0]
_READ_SPACING_SECONDS = 1
_RETRY_SECONDS = 60
_REFRESH_SECONDS = 30 * 60
_WRITE_TIMEOUT_SECONDS = 5


def decode_sign_magnitude(value):
    """Bit 7 is the sign, bits 0..6 the magnitude."""
    magnitude = value & 0x7F
    return -magnitude if value & 0x80 else magnitude


def encode_sign_magnitude(value):
    value = int(value)
    if not -0x7F <= value <= 0x7F:
        raise ValueError(f"{value} is out of sign-magnitude range")
    return (0x80 | -value) if value < 0 else value


class SensorSettings(Device):
    """Reads and writes the configuration blocks of one multisensor."""

    def __init__(self, buspro, device_address, write_flag=0):
        super().__init__(buspro, device_address)
        self._write_flag = write_flag
        self._blocks = {}
        self._write_lock = asyncio.Lock()
        self._write_ack = {}
        self._closed = False
        self._by_read_response = {b.read_response: name for name, b in BLOCKS.items()}
        self._by_write_response = {b.write_response: name for name, b in BLOCKS.items()}
        self.register_telegram_received_cb(self._telegram_received_cb)
        self._refresh_task = asyncio.ensure_future(self._refresh_loop())

    def _telegram_received_cb(self, telegram):
        if tuple(telegram.source_address or ()) != tuple(self._device_address):
            return
        payload = list(telegram.payload or ())
        name = self._by_read_response.get(telegram.operate_code)
        if name is not None:
            length = BLOCKS[name].length
            if len(payload) < length + 1 or payload[0] != _SUCCESS:
                return
            self._blocks[name] = payload[1 : length + 1]
            self._call_device_updated()
            return
        name = self._by_write_response.get(telegram.operate_code)
        if name is not None:
            success = bool(payload) and payload[0] == _SUCCESS
            ack = self._write_ack.get(name)
            if ack is not None and not ack.done():
                ack.set_result(success)
            if success:
                # Also covers writes made by HDL Buspro Setup Tool: re-read so
                # Home Assistant shows what the device actually stored.
                self._spawn(self.read(name))

    async def _send(self, operate_code, payload):
        control = _GenericControl(self._buspro)
        control.subnet_id, control.device_id = self._device_address
        control.operate_code = operate_code
        control.payload = payload
        await control.send()

    async def read(self, block=None):
        """Read one block, or every block missing so far / all when refreshing."""
        names = [block] if block is not None else list(BLOCKS)
        for index, name in enumerate(names):
            if index:
                await asyncio.sleep(_READ_SPACING_SECONDS)
            await self._send(BLOCKS[name].read, [])

    async def _refresh_loop(self):
        try:
            await asyncio.sleep(startup_read_delay(self._device_address, base=20))
            while not self._closed:
                await self.read()
                await asyncio.sleep(
                    _REFRESH_SECONDS
                    if len(self._blocks) == len(BLOCKS)
                    else _RETRY_SECONDS
                )
        except asyncio.CancelledError:
            pass

    def loaded(self, field):
        return FIELDS[field][0] in self._blocks

    def value(self, field):
        block, index, kind = FIELDS[field]
        data = self._blocks.get(block)
        if data is None:
            return None
        raw = data[index]
        if kind == SIGNED:
            return decode_sign_magnitude(raw)
        if kind == FLAG:
            return raw != 0
        if kind == UINT16:
            return (raw << 8) | data[index + 1]
        if kind == TENTHS:
            return raw / 10
        return raw

    def build_write_payload(self, field, value):
        """Return the write payload for ``field``'s block with it set to ``value``."""
        block, index, kind = FIELDS[field]
        if block not in self._blocks:
            raise RuntimeError("Sensor settings have not been read yet")
        data = list(self._blocks[block])
        if block == PIR_BLOCK:
            for byte_index, byte in SETUP_TOOL_WRITE_BYTES.items():
                data[byte_index] = byte
            data[FLAG_INDEX] = self._write_flag
        if kind == SIGNED:
            data[index] = encode_sign_magnitude(value)
        elif kind == FLAG:
            data[index] = 1 if value else 0
        elif kind == UINT16:
            value = int(round(value))
            if not 0 <= value <= 0xFFFF:
                raise ValueError(f"{value} is out of range 0..65535")
            data[index], data[index + 1] = value >> 8, value & 0xFF
        elif kind == TENTHS:
            raw = int(round(value * 10))
            if not 0 <= raw <= 0xFF:
                raise ValueError(f"{value} is out of range 0..25.5")
            data[index] = raw
        else:
            value = int(round(value))
            if not 0 <= value <= 100:
                raise ValueError(f"{value} is out of range 0..100")
            data[index] = value
        return data

    async def write(self, field, value):
        """Write one setting; returns True once the device acknowledged it."""
        block, index, _kind = FIELDS[field]
        async with self._write_lock:
            payload = self.build_write_payload(field, value)
            ack = asyncio.get_running_loop().create_future()
            self._write_ack[block] = ack
            try:
                await self._send(BLOCKS[block].write, payload)
                try:
                    success = await asyncio.wait_for(ack, _WRITE_TIMEOUT_SECONDS)
                except asyncio.TimeoutError:
                    _LOGGER.warning(
                        "No reply from %s to %s settings write",
                        self._device_address,
                        block,
                    )
                    return False
            finally:
                self._write_ack.pop(block, None)
            if success:
                # Reflect the change right away; the re-read triggered by
                # the acknowledgement confirms it.
                width = 2 if FIELDS[field][2] == UINT16 else 1
                self._blocks[block][index : index + width] = payload[index : index + width]
                self._call_device_updated()
            return success

    def close(self):
        self._closed = True
        if not self._refresh_task.done():
            self._refresh_task.cancel()
        super().close()
        try:
            self.unregister_telegram_received_cb(self._telegram_received_cb)
        except ValueError:
            pass
