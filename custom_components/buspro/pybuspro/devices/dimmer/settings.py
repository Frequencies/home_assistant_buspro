"""Per-channel configuration of HDL dimmers.

Decoded from HDL Buspro Setup Tool captures of an HDL-MDLED0605.432 (6
channels) and SB-DN-DALI64 (64 channels). Every value is one byte per channel.

``low`` / ``high`` (``0xF016`` read, ``0xF018`` write)
    Low limit and high limit in percent. Both requests carry a leading type
    byte, ``0`` for the low and ``1`` for the high limit. The read reply is
    ``0xF017 [type, ch1..chN]``, the write is ``0xF018 [type, ch1..chN]`` and
    is acknowledged with ``0xF019 [type]``.

``fail`` / ``power_on`` (SB-DN-DALI64 only; same ``0xF016`` / ``0xF018``)
    Fail level and "during power on" level in percent, types ``3`` and ``4``.
    The DALI module has no max dimming or curve block. It takes ~1.5 s to
    answer a write with ``0xF019 [0xF8]`` (instead of echoing the type) and
    announces once it has programmed the ballasts with a later ``0xF019
    [type]``. HDL Studio repeats each write five times and reports a time
    out; the value is stored all the same.

``max`` (``0xF020`` read, ``0xF022`` write)
    Maximum dimming in percent. ``0xF020 []`` is answered with
    ``0xF021 [ch1..chN]``, ``0xF022 [ch1..chN]`` with an empty ``0xF023``.

``curve`` (``0x1802`` read, ``0x1804`` write)
    Dimming curve, ``0`` = Curve 1.0, ``1`` = 1.5, ``2`` = 2.0, ``3`` = 3.0.
    ``0x1802 []`` is answered with ``0x1803 [0xF8, b0..b12]``, ``0x1804
    [b0..b12]`` with ``0x1805 [0xF8]``. The curve of channel ``n`` is byte
    ``n``; byte 0 is unused. Writes echo the bytes that were read.

The function type (Lighting / Switching) is not decoded yet.
"""

import asyncio
import logging
from collections import namedtuple

from ..control import _GenericControl
from ..device import Device, startup_read_delay
from ...helpers.enums import OperateCode, SuccessOrFailure

_LOGGER = logging.getLogger(__name__)

LOW_BLOCK = "low"
HIGH_BLOCK = "high"
MAX_BLOCK = "max"
CURVE_BLOCK = "curve"
FAIL_BLOCK = "fail"
POWER_ON_BLOCK = "power_on"

# Number of bytes of the dimming curve block (index 0 is unused).
CURVE_LENGTH = 13
MAX_CURVE_CHANNELS = CURVE_LENGTH - 1

CURVES = {0: "Curve 1.0", 1: "Curve 1.5", 2: "Curve 2.0", 3: "Curve 3.0"}

_Block = namedtuple(
    "_Block", "read read_payload read_response write write_response"
)

BLOCKS = {
    LOW_BLOCK: _Block(
        OperateCode.ReadLimitOfEveryChannel,
        [0],
        OperateCode.ReadLimitOfEveryChannelResponse,
        OperateCode.WriteLimitOfEveryChannel,
        OperateCode.WriteLimitOfEveryChannelResponse,
    ),
    HIGH_BLOCK: _Block(
        OperateCode.ReadLimitOfEveryChannel,
        [1],
        OperateCode.ReadLimitOfEveryChannelResponse,
        OperateCode.WriteLimitOfEveryChannel,
        OperateCode.WriteLimitOfEveryChannelResponse,
    ),
    MAX_BLOCK: _Block(
        OperateCode.ReadMaxDimmingOfEveryChannel,
        [],
        OperateCode.ReadMaxDimmingOfEveryChannelResponse,
        OperateCode.WriteMaxDimmingOfEveryChannel,
        OperateCode.WriteMaxDimmingOfEveryChannelResponse,
    ),
    FAIL_BLOCK: _Block(
        OperateCode.ReadLimitOfEveryChannel,
        [3],
        OperateCode.ReadLimitOfEveryChannelResponse,
        OperateCode.WriteLimitOfEveryChannel,
        OperateCode.WriteLimitOfEveryChannelResponse,
    ),
    POWER_ON_BLOCK: _Block(
        OperateCode.ReadLimitOfEveryChannel,
        [4],
        OperateCode.ReadLimitOfEveryChannelResponse,
        OperateCode.WriteLimitOfEveryChannel,
        OperateCode.WriteLimitOfEveryChannelResponse,
    ),
    CURVE_BLOCK: _Block(
        OperateCode.ReadDimmingCurve,
        [],
        OperateCode.ReadDimmingCurveResponse,
        OperateCode.WriteDimmingCurve,
        OperateCode.WriteDimmingCurveResponse,
    ),
}

# Blocks that begin their payload with the 0 / 1 type byte.
_TYPED_BLOCKS = {LOW_BLOCK: 0, HIGH_BLOCK: 1, FAIL_BLOCK: 3, POWER_ON_BLOCK: 4}
_BLOCK_BY_TYPE = {kind: block for block, kind in _TYPED_BLOCKS.items()}

# What the SB-DN-DALI64 answers a write with once it accepted it.
_ACCEPTED = 0xF8
# Quiet time after the last unsolicited acknowledgement before re-reading.
_REREAD_DELAY_SECONDS = 3

_SUCCESS = SuccessOrFailure.Success.value[0]
_READ_SPACING_SECONDS = 1
_RETRY_SECONDS = 60
_REFRESH_SECONDS = 30 * 60
_WRITE_TIMEOUT_SECONDS = 10


def low_limit_field(channel):
    return f"low_limit_{channel}"


def high_limit_field(channel):
    return f"high_limit_{channel}"


def fail_level_field(channel):
    return f"fail_level_{channel}"


def power_on_level_field(channel):
    return f"power_on_level_{channel}"


def max_dimming_field(channel):
    return f"max_dimming_{channel}"


def dimming_curve_field(channel):
    return f"dimming_curve_{channel}"


_PREFIXES = {
    "low_limit_": LOW_BLOCK,
    "high_limit_": HIGH_BLOCK,
    "fail_level_": FAIL_BLOCK,
    "power_on_level_": POWER_ON_BLOCK,
    "max_dimming_": MAX_BLOCK,
    "dimming_curve_": CURVE_BLOCK,
}


def _split_field(field):
    """Return ``(block, channel)`` for a field name such as ``low_limit_3``."""
    for prefix, block in _PREFIXES.items():
        if field.startswith(prefix):
            return block, int(field[len(prefix):])
    raise KeyError(field)


class DimmerSettings(Device):
    """Reads and writes the per-channel configuration of one dimmer."""

    def __init__(self, buspro, device_address, channel_count, blocks=None):
        super().__init__(buspro, device_address)
        self._channel_count = channel_count
        self._enabled = tuple(blocks) if blocks else tuple(BLOCKS)
        self._reread_task = None
        self._blocks = {}
        self._write_lock = asyncio.Lock()
        self._write_ack = {}
        self._closed = False
        self.register_telegram_received_cb(self._telegram_received_cb)
        self._refresh_task = asyncio.ensure_future(self._refresh_loop())

    def _block_length(self, block):
        if block == CURVE_BLOCK:
            return CURVE_LENGTH
        return self._channel_count

    def _telegram_received_cb(self, telegram):
        if tuple(telegram.source_address or ()) != tuple(self._device_address):
            return
        code = telegram.operate_code
        payload = list(telegram.payload or ())
        if code == OperateCode.ReadLimitOfEveryChannelResponse:
            self._store_limits(payload)
        elif code == OperateCode.ReadMaxDimmingOfEveryChannelResponse:
            if len(payload) >= self._channel_count:
                self._store(MAX_BLOCK, payload[: self._channel_count])
        elif code == OperateCode.ReadDimmingCurveResponse:
            if len(payload) > CURVE_LENGTH and payload[0] == _SUCCESS:
                self._store(CURVE_BLOCK, payload[1 : CURVE_LENGTH + 1])
        elif code == OperateCode.WriteLimitOfEveryChannelResponse:
            kind = payload[0] if payload else None
            if kind == _ACCEPTED:
                self._limits_accepted()
            elif _BLOCK_BY_TYPE.get(kind) in self._enabled:
                self._acknowledge(_BLOCK_BY_TYPE[kind], True)
        elif code == OperateCode.WriteMaxDimmingOfEveryChannelResponse:
            self._acknowledge(MAX_BLOCK, True)
        elif code == OperateCode.WriteDimmingCurveResponse:
            self._acknowledge(
                CURVE_BLOCK, bool(payload) and payload[0] == _SUCCESS
            )

    def _store_limits(self, payload):
        """``[type, ch1..chN]``; type 0 is the low and 1 the high limit."""
        block = _BLOCK_BY_TYPE.get(payload[0] if payload else None)
        if (
            block is None
            or block not in self._enabled
            or len(payload) < self._channel_count + 1
        ):
            return
        self._store(block, payload[1 : self._channel_count + 1])

    def _limits_accepted(self):
        """``0xF019 [0xF8]``: the answer of a DALI module to a limits write."""
        pending = [
            block
            for block in _TYPED_BLOCKS
            if (ack := self._write_ack.get(block)) is not None and not ack.done()
        ]
        for block in pending:
            self._acknowledge(block, True)
        if not pending:
            # Written by someone else (HDL Studio sends each write several
            # times): re-read once things have settled.
            if self._reread_task is not None and not self._reread_task.done():
                self._reread_task.cancel()
            self._reread_task = self._spawn(self._delayed_reread())

    async def _delayed_reread(self):
        await asyncio.sleep(_REREAD_DELAY_SECONDS)
        for index, block in enumerate(b for b in self._enabled if b in _TYPED_BLOCKS):
            if index:
                await asyncio.sleep(_READ_SPACING_SECONDS)
            await self.read(block)

    def _store(self, block, values):
        self._blocks[block] = list(values)
        self._call_device_updated()

    def _acknowledge(self, block, success):
        ack = self._write_ack.get(block)
        if ack is not None and not ack.done():
            ack.set_result(success)
        if success:
            # Also covers writes made by HDL Buspro Setup Tool: re-read so
            # Home Assistant shows what the device actually stored.
            self._spawn(self.read(block))

    async def _send(self, operate_code, payload):
        control = _GenericControl(self._buspro)
        control.subnet_id, control.device_id = self._device_address
        control.operate_code = operate_code
        control.payload = payload
        await control.send()

    async def read(self, block=None):
        """Read one block, or all of them."""
        names = [block] if block is not None else list(self._enabled)
        for index, name in enumerate(names):
            if index:
                await asyncio.sleep(_READ_SPACING_SECONDS)
            spec = BLOCKS[name]
            await self._send(spec.read, list(spec.read_payload))

    async def _refresh_loop(self):
        try:
            await asyncio.sleep(startup_read_delay(self._device_address, base=25))
            while not self._closed:
                await self.read()
                await asyncio.sleep(
                    _REFRESH_SECONDS
                    if len(self._blocks) == len(self._enabled)
                    else _RETRY_SECONDS
                )
        except asyncio.CancelledError:
            pass

    def loaded(self, field):
        block, channel = _split_field(field)
        return (
            block in self._enabled
            and block in self._blocks
            and 1 <= channel <= self._channel_count
        )

    def value(self, field):
        block, channel = _split_field(field)
        data = self._blocks.get(block)
        if data is None:
            return None
        return data[channel if block == CURVE_BLOCK else channel - 1]

    def build_write_payload(self, field, value):
        """Return the write payload for ``field``'s block with it set to ``value``."""
        block, channel = _split_field(field)
        if block not in self._enabled or block not in self._blocks:
            raise RuntimeError("Dimmer settings have not been read yet")
        if not 1 <= channel <= self._channel_count:
            raise ValueError(f"Channel {channel} does not exist")
        value = int(round(value))
        data = list(self._blocks[block])
        if block == CURVE_BLOCK:
            if value not in CURVES:
                raise ValueError(f"{value} is not a dimming curve")
            data[channel] = value
        else:
            if not 0 <= value <= 100:
                raise ValueError(f"{value} is out of range 0..100")
            data[channel - 1] = value
        if block in _TYPED_BLOCKS:
            data.insert(0, _TYPED_BLOCKS[block])
        return data

    async def write(self, field, value):
        """Write one setting; returns True once the device acknowledged it."""
        block, channel = _split_field(field)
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
                        "No reply from %s to %s dimmer settings write",
                        self._device_address,
                        block,
                    )
                    return False
            finally:
                self._write_ack.pop(block, None)
            if success:
                # Reflect the change right away; the re-read triggered by the
                # acknowledgement confirms it.
                index = channel if block == CURVE_BLOCK else channel - 1
                self._blocks[block][index] = payload[
                    index + (1 if block in _TYPED_BLOCKS else 0)
                ]
                self._call_device_updated()
            return success

    def close(self):
        self._closed = True
        if self._reread_task is not None and not self._reread_task.done():
            self._reread_task.cancel()
        if not self._refresh_task.done():
            self._refresh_task.cancel()
        super().close()
        try:
            self.unregister_telegram_received_cb(self._telegram_received_cb)
        except ValueError:
            pass
