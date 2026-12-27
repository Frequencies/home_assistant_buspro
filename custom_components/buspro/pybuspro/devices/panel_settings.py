"""Configuration of HDL smart panels (HDL-MP2B/TILE.48).

Decoded from an HDL Buspro Setup Tool capture of one panel. A block is read
with an empty request (``indicator``: ``[button]``) and written with the same
bytes it returns, acknowledged with ``[0xF8]`` (``indicator``: ``[button,
0xF8]``). Before every write the Setup Tool sends ``0x354D [0, 0]``, which the
panel acknowledges with ``[0xF8]``; this class does the same.

``levels`` (0xE010/0xE012, 3 bytes)
    ``b0`` indicator brightness in the off state, ``b1`` in the on state
    (percent), ``b2`` lock control (1 == panel locked).

``behaviour`` (0xE138/0xE13A, 11 bytes)
    ``b1`` backlight brightness 0..10, ``b5`` wake up and trigger,
    ``b6`` indicator brightness in eco mode (percent), ``b8`` proximity
    sensing, ``b9`` proximity sensitivity (percent). ``b0`` is eco mode and
    its delay in one: 10..99 is the delay in seconds with eco enabled, 100
    (0x64) means eco disabled. ``b2``, ``b3`` (0x14), ``b4``, ``b7`` and
    ``b10`` (0 or 0x64 depending on the panel) are kept as read.

``press_times`` (0xE0E0/0xE0E2)
    The reply is ``[0xF8, *6 bytes]``, the write is those 6 bytes plus two
    zero bytes. ``b1`` minimum dimming brightness (percent), ``b3`` long
    press and ``b5`` double click in 0.1 s.

``temperature`` (0xE0F8/0xE0FA)
    The reply is 5 bytes, the write the first 4: ``b0`` broadcast on/off,
    ``b1``/``b2`` target subnet / device, ``b3`` temperature compensation
    with an offset of 10 (0x02 == -8, 0x0A == 0, 0x12 == +8). The 5th reply
    byte is the measured temperature and is not written back.

``indicator_<n>`` (0x354B/0x3549, 8 bytes, one per button)
    ``[button, RGB mode, on R, G, B, off R, G, B]``. RGB mode 0 == no action,
    1 == flash once, 2 == last status.

``button_modes`` (0xE008/0xE00A)
    ``[mode of button 1, 2, 3, 4]``, see ``BUTTON_MODES``. The reply carries
    four more bytes that change between reads and are ignored; the write is
    the four mode bytes only.

Button names and targets are read only (``Button setting`` tab):

``0xE004 [button]`` -> ``0xE005 [button, name x 20]``
    Name in the Windows ANSI code page (cp1251 on the capture), zero padded.
``0xE000 [button, n]`` -> ``0xE001 [button, n, type, subnet, device, channel,
param, t1, t2]``
    Target ``n`` (1-based). Type 0x59 is "single channel control": param is
    the level (0x64 == ON) and ``t1:t2`` the time shown as "Param 3". A target
    with type 0x00 / 0xFF or subnet 0xFF is unused and ends the list. In the
    two-action modes (``MODE_ACTIONS``) the second action's list starts at
    slot 50. Written with ``0xE002`` (same layout, acknowledged with
    ``[button, n]``) after the ``0x354D`` prelude, one prelude per batch.
    Deleting writes an unused entry; the Setup Tool also moves the later
    entries up so that a list never has a gap.
"""

import asyncio
import logging
import re
from collections import namedtuple

from .control import _GenericControl
from .device import Device, startup_read_delay
from ..helpers.enums import OperateCode, SuccessOrFailure

_LOGGER = logging.getLogger(__name__)

_Block = namedtuple(
    "_Block",
    "read read_response write write_response length prefixed write_length",
)

LEVELS_BLOCK = "levels"
BEHAVIOUR_BLOCK = "behaviour"
PRESS_TIMES_BLOCK = "press_times"
TEMPERATURE_BLOCK = "temperature"
INDICATOR_BLOCK = "indicator"
BUTTON_MODES_BLOCK = "button_modes"

BLOCKS = {
    LEVELS_BLOCK: _Block(
        OperateCode.ReadPanelLevels,
        OperateCode.ReadPanelLevelsResponse,
        OperateCode.WritePanelLevels,
        OperateCode.WritePanelLevelsResponse,
        3,
        False,
        3,
    ),
    BEHAVIOUR_BLOCK: _Block(
        OperateCode.ReadPanelBehaviour,
        OperateCode.ReadPanelBehaviourResponse,
        OperateCode.WritePanelBehaviour,
        OperateCode.WritePanelBehaviourResponse,
        11,
        False,
        11,
    ),
    PRESS_TIMES_BLOCK: _Block(
        OperateCode.ReadPanelPressTimes,
        OperateCode.ReadPanelPressTimesResponse,
        OperateCode.WritePanelPressTimes,
        OperateCode.WritePanelPressTimesResponse,
        6,
        True,
        8,
    ),
    TEMPERATURE_BLOCK: _Block(
        OperateCode.ReadPanelTemperatureBroadcast,
        OperateCode.ReadPanelTemperatureBroadcastResponse,
        OperateCode.WritePanelTemperatureBroadcast,
        OperateCode.WritePanelTemperatureBroadcastResponse,
        5,
        False,
        4,
    ),
    BUTTON_MODES_BLOCK: _Block(
        OperateCode.ReadPanelButtonModes,
        OperateCode.ReadPanelButtonModesResponse,
        OperateCode.WritePanelButtonModes,
        OperateCode.WritePanelButtonModesResponse,
        4,
        False,
        4,
    ),
}
_INDICATOR = _Block(
    OperateCode.ReadPanelIndicator,
    OperateCode.ReadPanelIndicatorResponse,
    OperateCode.WritePanelIndicator,
    OperateCode.WritePanelIndicatorResponse,
    8,
    False,
    8,
)

OFF_BRIGHTNESS = "off_brightness"
ON_BRIGHTNESS = "on_brightness"
LOCK = "lock"
BACKLIGHT_BRIGHTNESS = "backlight_brightness"
WAKE_UP = "wake_up"
ECO_INDICATOR_BRIGHTNESS = "eco_indicator_brightness"
PROXIMITY_SENSING = "proximity_sensing"
PROXIMITY_SENSITIVITY = "proximity_sensitivity"
MIN_DIMMING_BRIGHTNESS = "min_dimming_brightness"
LONG_PRESS = "long_press"
DOUBLE_CLICK = "double_click"
BROADCAST_TEMPERATURE = "broadcast_temperature"
BROADCAST_SUBNET = "broadcast_subnet"
BROADCAST_DEVICE = "broadcast_device"

BROADCAST_COMPENSATION = "temperature_compensation"
ECO_MODE = "eco_mode"
ECO_DELAY = "eco_delay"

FLAG, PERCENT, TENTHS, BYTE, MODE, COLOR, ECO, OFFSET, BUTTON_MODE = (
    "flag",
    "percent",
    "tenths",
    "byte",
    "mode",
    "color",
    "eco",
    "offset",
    "button_mode",
)

ECO_DISABLED = 0x64
ECO_DELAY_RANGE = (10, 99)
COMPENSATION_RANGE = (-8, 8)
COMPENSATION_OFFSET = 10

# field -> (block, byte index, kind)
FIELDS = {
    OFF_BRIGHTNESS: (LEVELS_BLOCK, 0, PERCENT),
    ON_BRIGHTNESS: (LEVELS_BLOCK, 1, PERCENT),
    LOCK: (LEVELS_BLOCK, 2, FLAG),
    BACKLIGHT_BRIGHTNESS: (BEHAVIOUR_BLOCK, 1, BYTE),
    WAKE_UP: (BEHAVIOUR_BLOCK, 5, FLAG),
    ECO_INDICATOR_BRIGHTNESS: (BEHAVIOUR_BLOCK, 6, PERCENT),
    PROXIMITY_SENSING: (BEHAVIOUR_BLOCK, 8, FLAG),
    PROXIMITY_SENSITIVITY: (BEHAVIOUR_BLOCK, 9, PERCENT),
    MIN_DIMMING_BRIGHTNESS: (PRESS_TIMES_BLOCK, 1, PERCENT),
    LONG_PRESS: (PRESS_TIMES_BLOCK, 3, TENTHS),
    DOUBLE_CLICK: (PRESS_TIMES_BLOCK, 5, TENTHS),
    BROADCAST_TEMPERATURE: (TEMPERATURE_BLOCK, 0, FLAG),
    BROADCAST_SUBNET: (TEMPERATURE_BLOCK, 1, BYTE),
    BROADCAST_DEVICE: (TEMPERATURE_BLOCK, 2, BYTE),
    BROADCAST_COMPENSATION: (TEMPERATURE_BLOCK, 3, OFFSET),
    ECO_MODE: (BEHAVIOUR_BLOCK, 0, ECO),
    ECO_DELAY: (BEHAVIOUR_BLOCK, 0, ECO),
}

# Maximum value a BYTE field may take.
BYTE_LIMITS = {BACKLIGHT_BRIGHTNESS: 10, BROADCAST_SUBNET: 254, BROADCAST_DEVICE: 254}

# Indicator RGB mode, byte 1 of the indicator block.
RGB_MODES = {0: "no_action", 1: "flash_once", 2: "last_status"}

# Button mode codes, from writing every entry of the Setup Tool's dropdown in
# its order (2.103 buttons mode.pcapng).
BUTTON_MODES = {
    0x00: "Invalid",
    0x02: "Single ON",
    0x03: "Single OFF",
    0x01: "Single ON/OFF",
    0x04: "Combination ON",
    0x05: "Combination OFF",
    0x07: "Combination ON/OFF",
    0x0A: "Dblclick/Single",
    0x0B: "Dblclick/Combined",
    0x06: "Momentary",
    0x11: "Short / Long Press",
    0x10: "Short Press / Long Jog",
}
MAX_MODE_BUTTONS = 4

# Targets a button supports in each mode, as listed by the Setup Tool. The
# double click / long press modes allow 49 per action: the first action's
# targets are slots 1..49, the second action's start at slot 50 (0x32).
MAX_TARGETS = 99
MODE_TARGET_LIMITS = {
    0x00: 0,
    0x04: 99,
    0x05: 99,
    0x07: 99,
    0x0A: 49,
    0x0B: 49,
    0x11: 49,
    0x10: 49,
}
SECOND_ACTION_FIRST_SLOT = 50
# Modes with two actions: (first action, second action).
MODE_ACTIONS = {
    0x0A: ("single_click", "double_click"),
    0x0B: ("combination", "double_click"),
    0x11: ("short_press", "long_press"),
    0x10: ("short_press", "long_jog"),
}
UNUSED_TARGET = bytes([0x00, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF])
FIRST_ACTION, SECOND_ACTION = 0, 1
DEFAULT_TARGET_LIMIT = 1  # single ON / OFF / ON/OFF and momentary


def button_mode_field(button):
    return f"button_mode_{button}"


# Colors the Setup Tool offers for the indicators (red, green, yellow, black
# were captured; the others are the other RGB corners).
COLORS = {
    "black": (0x00, 0x00, 0x00),
    "red": (0xFF, 0x00, 0x00),
    "green": (0x00, 0xFF, 0x00),
    "blue": (0x00, 0x00, 0xFF),
    "yellow": (0xFF, 0xFF, 0x00),
    "cyan": (0x00, 0xFF, 0xFF),
    "magenta": (0xFF, 0x00, 0xFF),
    "white": (0xFF, 0xFF, 0xFF),
}


def indicator_mode_field(button):
    return f"indicator_mode_{button}"


def indicator_on_color_field(button):
    return f"indicator_on_color_{button}"


def indicator_off_color_field(button):
    return f"indicator_off_color_{button}"


def indicator_block(button):
    return f"{INDICATOR_BLOCK}_{button}"


NAME_LENGTH = 20
NAME_ENCODING = "cp1251"
TARGET_TYPE_SINGLE_CHANNEL = 0x59
_TARGET_TIMEOUT_SECONDS = 2


def decode_button_name(data):
    return bytes(data[:NAME_LENGTH]).split(b"\x00")[0].decode(
        NAME_ENCODING, errors="replace"
    )


def format_target(target):
    """Compact text of a decoded target: ``2.5:4`` or ``2.5:4=50`` (level).

    A target that cannot be written that way (other type, non-zero time) is
    shown as ``#`` plus its 7 raw bytes in hex, which parses back unchanged.
    """
    if target["type"] == TARGET_TYPE_SINGLE_CHANNEL and target["time"] == "0:00":
        text = f"{target['subnet']}.{target['device']}:{target['channel']}"
        return text if target["level"] == 100 else f"{text}={target['level']}"
    return "#" + target["raw"]


_TARGET_TEXT = re.compile(r"^(\d+)\.(\d+):(\d+)(?:=(\d+))?$")
_RAW_TARGET_TEXT = re.compile(r"^#([0-9a-fA-F]{14})$")


def parse_targets(text):
    """Parse ``2.5:4, 2.5:5=50`` into 7-byte target entries (see format_target)."""
    entries = []
    for token in re.split(r"[,;\n]", text or ""):
        token = token.strip()
        if not token:
            continue
        raw = _RAW_TARGET_TEXT.match(token)
        if raw:
            entries.append(bytes.fromhex(raw.group(1)))
            continue
        match = _TARGET_TEXT.match(token)
        if not match:
            raise ValueError(
                f"{token!r} is not a target; use subnet.device:channel[=level], "
                "for example 2.5:4 or 2.5:4=50"
            )
        subnet, device, channel = (int(match.group(i)) for i in (1, 2, 3))
        level = 100 if match.group(4) is None else int(match.group(4))
        if not (0 <= subnet <= 254 and 0 <= device <= 254):
            raise ValueError(f"{subnet}.{device} is not a valid device address")
        if not 1 <= channel <= 255:
            raise ValueError(f"{channel} is not a valid channel")
        if not 0 <= level <= 100:
            raise ValueError(f"{level} is out of range 0..100")
        entries.append(
            bytes([TARGET_TYPE_SINGLE_CHANNEL, subnet, device, channel, level, 0, 0])
        )
    return entries


def decode_target(payload):
    """Decode a 0xE001 reply, or return None for an unused target."""
    if len(payload) < 9 or payload[2] in (0x00, 0xFF) or payload[3] == 0xFF:
        return None
    target = {
        "index": payload[1],
        "type": payload[2],
        "subnet": payload[3],
        "device": payload[4],
        "channel": payload[5],
        "level": payload[6],
        "time": f"{payload[7]}:{payload[8]:02d}",
        "raw": bytes(payload[2:9]).hex(),
    }
    if payload[2] == TARGET_TYPE_SINGLE_CHANNEL:
        target["type_name"] = "single_channel"
    return target


_SUCCESS = SuccessOrFailure.Success.value[0]
_READ_SPACING_SECONDS = 1
_RETRY_SECONDS = 60
_REFRESH_SECONDS = 30 * 60
_WRITE_TIMEOUT_SECONDS = 5
_PRELUDE_TIMEOUT_SECONDS = 2


class PanelSettings(Device):
    """Reads and writes the configuration blocks of one smart panel."""

    def __init__(self, buspro, device_address, button_count=2):
        super().__init__(buspro, device_address)
        self._blocks = {}
        self._eco_delay = ECO_DELAY_RANGE[0]  # last delay seen, used to re-enable eco
        self._definitions = dict(BLOCKS)
        self._fields = dict(FIELDS)
        self._indicator_blocks = {}
        for button in range(1, button_count + 1):
            name = indicator_block(button)
            self._definitions[name] = _INDICATOR
            self._indicator_blocks[button] = name
            self._fields[indicator_mode_field(button)] = (name, 1, MODE)
            self._fields[indicator_on_color_field(button)] = (name, 2, COLOR)
            self._fields[indicator_off_color_field(button)] = (name, 5, COLOR)
        for button in range(1, min(button_count, MAX_MODE_BUTTONS) + 1):
            self._fields[button_mode_field(button)] = (
                BUTTON_MODES_BLOCK,
                button - 1,
                BUTTON_MODE,
            )
        self._write_lock = asyncio.Lock()
        self._write_ack = {}
        self._prelude_ack = None
        self._button_count = button_count
        self._button_names = {}
        self._button_targets = {}
        self._target_replies = {}
        self._target_write_acks = {}
        self._closed = False
        self._by_read_response = {
            b.read_response: name
            for name, b in BLOCKS.items()
        }
        self._by_write_response = {
            b.write_response: name
            for name, b in BLOCKS.items()
        }
        self.register_telegram_received_cb(self._telegram_received_cb)
        self._refresh_task = asyncio.ensure_future(self._refresh_loop())

    def _indicator_name(self, payload):
        if not payload:
            return None
        return self._indicator_blocks.get(payload[0])

    def _telegram_received_cb(self, telegram):
        if tuple(telegram.source_address or ()) != tuple(self._device_address):
            return
        payload = list(telegram.payload or ())
        code = telegram.operate_code

        if code == OperateCode.PanelBeginWriteResponse:
            ack = self._prelude_ack
            if ack is not None and not ack.done():
                ack.set_result(True)
            return

        if code == OperateCode.ReadPanelButtonNameResponse:
            if len(payload) >= 2 and 1 <= payload[0] <= self._button_count:
                self._button_names[payload[0]] = decode_button_name(payload[1:])
                self._call_device_updated()
            return
        if code == OperateCode.WritePanelButtonTargetResponse:
            if len(payload) >= 2:
                ack = self._target_write_acks.get((payload[0], payload[1]))
                if ack is not None and not ack.done():
                    ack.set_result(True)
            return
        if code == OperateCode.ReadPanelButtonTargetResponse:
            if len(payload) >= 2:
                reply = self._target_replies.get((payload[0], payload[1]))
                if reply is not None and not reply.done():
                    reply.set_result(payload)
            return

        if code == _INDICATOR.read_response:
            name = self._indicator_name(payload)
            if name is not None and len(payload) >= _INDICATOR.length:
                self._blocks[name] = payload[: _INDICATOR.length]
                self._call_device_updated()
            return
        if code == _INDICATOR.write_response:
            name = self._indicator_name(payload)
            if name is not None:
                self._acknowledged(name, len(payload) > 1 and payload[1] == _SUCCESS)
            return

        name = self._by_read_response.get(code)
        if name is not None:
            block = BLOCKS[name]
            start = 1 if block.prefixed else 0
            if len(payload) < start + block.length:
                return
            if block.prefixed and payload[0] != _SUCCESS:
                return
            self._blocks[name] = payload[start : start + block.length]
            self._remember_eco_delay()
            self._call_device_updated()
            return
        name = self._by_write_response.get(code)
        if name is not None:
            self._acknowledged(name, bool(payload) and payload[0] == _SUCCESS)

    def _remember_eco_delay(self):
        data = self._blocks.get(BEHAVIOUR_BLOCK)
        if data and ECO_DELAY_RANGE[0] <= data[0] <= ECO_DELAY_RANGE[1]:
            self._eco_delay = data[0]

    def _acknowledged(self, name, success):
        ack = self._write_ack.get(name)
        if ack is not None and not ack.done():
            ack.set_result(success)
        if success:
            # Also covers writes made by HDL Buspro Setup Tool: re-read so
            # Home Assistant shows what the panel actually stored.
            self._spawn(self.read(name))

    async def _send(self, operate_code, payload):
        control = _GenericControl(self._buspro)
        control.subnet_id, control.device_id = self._device_address
        control.operate_code = operate_code
        control.payload = payload
        await control.send()

    def _read_request(self, name):
        if name.startswith(INDICATOR_BLOCK + "_"):
            return [int(name.rsplit("_", 1)[1])]
        return []

    async def read(self, block=None):
        """Read one block, or every block when none is given."""
        names = [block] if block is not None else list(self._definitions)
        for index, name in enumerate(names):
            if index:
                await asyncio.sleep(_READ_SPACING_SECONDS)
            await self._send(self._definitions[name].read, self._read_request(name))

    def button_name(self, button):
        return self._button_names.get(button)

    def button_mode(self, button):
        """Mode code of ``button`` (see ``BUTTON_MODES``); None until read."""
        if not self.has_field(button_mode_field(button)):
            return None
        return self.value(button_mode_field(button))

    def target_limit(self, button):
        """How many targets ``button`` supports in its current mode, or None."""
        mode = self.button_mode(button)
        if mode is None:
            return None
        return MODE_TARGET_LIMITS.get(mode, DEFAULT_TARGET_LIMIT)

    def buttons_for_target(self, subnet, device, channel):
        """Buttons whose single-channel targets include this output channel.

        Returns ``[(button, action or None), ...]`` from the targets read so
        far; the level is not compared because toggling modes send both ON
        and OFF for one target.
        """
        matches = []
        for button, targets in sorted(self._button_targets.items()):
            for target in targets:
                if (
                    target["type"] == TARGET_TYPE_SINGLE_CHANNEL
                    and target["subnet"] == subnet
                    and target["device"] == device
                    and target["channel"] == channel
                ):
                    matches.append((button, target.get("action")))
        return matches

    def button_targets(self, button):
        """Decoded targets of ``button``; None until they have been read."""
        return self._button_targets.get(button)

    async def _read_target(self, button, index):
        reply = asyncio.get_running_loop().create_future()
        self._target_replies[(button, index)] = reply
        try:
            await self._send(OperateCode.ReadPanelButtonTarget, [button, index])
            return await asyncio.wait_for(reply, _TARGET_TIMEOUT_SECONDS)
        except asyncio.TimeoutError:
            return None
        finally:
            self._target_replies.pop((button, index), None)

    async def _read_target_list(self, button, first, count, action):
        """Read ``count`` slots from ``first`` until an unused one.

        Returns ``(targets, complete)``; incomplete when the panel stopped
        answering.
        """
        targets = []
        for index in range(first, first + count):
            # The panel occasionally drops a read; the Setup Tool re-sends.
            payload = await self._read_target(button, index)
            if payload is None:
                payload = await self._read_target(button, index)
            if payload is None:
                return targets, False
            target = decode_target(payload)
            if target is None:
                break
            if action:
                target["action"] = action
            targets.append(target)
        return targets, True

    async def read_button_info(self, buttons=None):
        """Read the name and targets of ``buttons`` (default: every button)."""
        for button in buttons or range(1, self._button_count + 1):
            await asyncio.sleep(_READ_SPACING_SECONDS)
            await self._send(OperateCode.ReadPanelButtonName, [button])
            limit = self.target_limit(button)
            if limit is None:
                limit = MAX_TARGETS
            actions = MODE_ACTIONS.get(self.button_mode(button))
            lists = []
            if limit:
                lists.append((1, limit, actions[0] if actions else None))
                if actions:
                    lists.append((SECOND_ACTION_FIRST_SLOT, limit, actions[1]))
            targets = []
            complete = True
            for first, count, action in lists:
                found, done = await self._read_target_list(
                    button, first, count, action
                )
                targets.extend(found)
                if not done:
                    complete = False
                    break
            if complete:
                self._button_targets[button] = targets
                self._call_device_updated()

    def _action_targets(self, button, action):
        """The targets of one action of ``button`` as (first slot, targets)."""
        targets = self._button_targets.get(button)
        if targets is None:
            raise RuntimeError("Panel button targets have not been read yet")
        limit = self.target_limit(button)
        if limit is None:
            raise RuntimeError("Panel button modes have not been read yet")
        if not limit:
            raise ValueError("The button's mode does not support targets")
        if action == SECOND_ACTION and self.button_mode(button) not in MODE_ACTIONS:
            raise ValueError("The button's mode has only one action")
        first = SECOND_ACTION_FIRST_SLOT if action == SECOND_ACTION else 1
        return first, limit, [t for t in targets if first <= t["index"] < first + limit]

    async def _write_slots(self, button, writes):
        """Write ``[(slot, 7 target bytes)]`` after one prelude; True on success."""
        async with self._write_lock:
            await self._begin_write()
            for slot, entry in writes:
                ack = asyncio.get_running_loop().create_future()
                self._target_write_acks[(button, slot)] = ack
                try:
                    await self._send(
                        OperateCode.WritePanelButtonTarget,
                        [button, slot, *entry],
                    )
                    try:
                        await asyncio.wait_for(ack, _WRITE_TIMEOUT_SECONDS)
                    except asyncio.TimeoutError:
                        _LOGGER.warning(
                            "No reply from %s to target write (button %s, slot %s)",
                            self._device_address,
                            button,
                            slot,
                        )
                        return False
                finally:
                    self._target_write_acks.pop((button, slot), None)
        return True

    async def set_button_target(
        self, button, action, position, target_address, channel, level
    ):
        """Add (``position`` None or one past the end) or replace a target.

        ``action`` is FIRST_ACTION or SECOND_ACTION, ``position`` is 1-based
        within that action's list. Returns True once the panel confirmed.
        """
        subnet, device = target_address
        if not (0 <= subnet <= 254 and 0 <= device <= 254):
            raise ValueError(f"{subnet}.{device} is not a valid device address")
        if not 1 <= channel <= 255:
            raise ValueError(f"{channel} is not a valid channel")
        if not 0 <= level <= 100:
            raise ValueError(f"{level} is out of range 0..100")
        first, limit, current = self._action_targets(button, action)
        if position is None:
            position = len(current) + 1
        if not 1 <= position <= min(len(current) + 1, limit):
            raise ValueError(
                f"Position {position} is outside 1..{min(len(current) + 1, limit)} "
                f"(this mode supports {limit} targets per action)"
            )
        time_bytes = (
            bytes.fromhex(current[position - 1]["raw"])[5:7]
            if position <= len(current)
            else bytes(2)
        )
        entry = bytes([TARGET_TYPE_SINGLE_CHANNEL, subnet, device, channel, level]) + time_bytes
        ok = await self._write_slots(button, [(first + position - 1, entry)])
        await self.read_button_info([button])
        return ok

    def target_list(self, button, action):
        """Targets of one action as read from the panel, or None if unavailable.

        Unavailable: not read yet, the mode supports no targets, or the mode
        has no such action.
        """
        try:
            return self._action_targets(button, action)[2]
        except (RuntimeError, ValueError):
            return None

    async def replace_button_targets(self, button, action, entries):
        """Make one action's list equal ``entries`` (7-byte target entries).

        Only the slots that differ are written; entries equal to the current
        one at the same position keep their time bytes.
        """
        first, limit, current = self._action_targets(button, action)
        if len(entries) > limit:
            raise ValueError(
                f"{len(entries)} targets given, this mode supports {limit} per action"
            )
        if any(len(entry) != 7 for entry in entries):
            raise ValueError("A target entry is 7 bytes")
        old = [bytes.fromhex(target["raw"]) for target in current]
        new = [bytes(entry) for entry in entries]
        for position, entry in enumerate(old[: len(new)]):
            if new[position][:5] == entry[:5]:
                new[position] = entry
        writes = []
        for position in range(max(len(old), len(new))):
            desired = new[position] if position < len(new) else UNUSED_TARGET
            existing = old[position] if position < len(old) else UNUSED_TARGET
            if desired != existing:
                writes.append((first + position, desired))
        ok = await self._write_slots(button, writes) if writes else True
        await self.read_button_info([button])
        return ok

    async def clear_button_target(self, button, action, position=None):
        """Remove one target (later ones move up) or all of the action's."""
        first, _limit, current = self._action_targets(button, action)
        if position is None:
            remaining = []
        elif 1 <= position <= len(current):
            remaining = current[: position - 1] + current[position:]
        else:
            raise ValueError(
                f"Position {position} is outside 1..{len(current)}"
                if current
                else "There are no targets to remove"
            )
        writes = []
        for offset, old in enumerate(current):
            entry = (
                bytes.fromhex(remaining[offset]["raw"])
                if offset < len(remaining)
                else UNUSED_TARGET
            )
            if entry != bytes.fromhex(old["raw"]):
                writes.append((first + offset, entry))
        ok = await self._write_slots(button, writes) if writes else True
        await self.read_button_info([button])
        return ok

    async def _refresh_loop(self):
        try:
            await asyncio.sleep(startup_read_delay(self._device_address, base=25))
            while not self._closed:
                await self.read()
                await self.read_button_info()
                await asyncio.sleep(
                    _REFRESH_SECONDS
                    if len(self._blocks) == len(self._definitions)
                    else _RETRY_SECONDS
                )
        except asyncio.CancelledError:
            pass

    def has_field(self, field):
        return field in self._fields

    def loaded(self, field):
        return self._fields[field][0] in self._blocks

    def value(self, field):
        block, index, kind = self._fields[field]
        data = self._blocks.get(block)
        if data is None:
            return None
        if kind == COLOR:
            return tuple(data[index : index + 3])
        raw = data[index]
        if kind == ECO:
            if field == ECO_MODE:
                return raw != ECO_DISABLED
            # Unknown while eco mode is off; setting it turns eco mode on.
            return raw if raw != ECO_DISABLED else None
        if kind == OFFSET:
            return raw - COMPENSATION_OFFSET
        if kind == FLAG:
            return raw != 0
        if kind == TENTHS:
            return raw / 10
        return raw

    def build_write_payload(self, field, value):
        """Return the write payload for ``field``'s block with it set to ``value``."""
        block, index, kind = self._fields[field]
        if block not in self._blocks:
            raise RuntimeError("Panel settings have not been read yet")
        data = list(self._blocks[block])
        if kind == FLAG:
            data[index] = 1 if value else 0
        elif kind == TENTHS:
            raw = int(round(value * 10))
            if not 0 <= raw <= 0xFF:
                raise ValueError(f"{value} is out of range 0..25.5")
            data[index] = raw
        elif kind == ECO:
            if field == ECO_MODE:
                delay = self._eco_delay if value else ECO_DISABLED
            else:
                delay = int(round(value))
            low, high = ECO_DELAY_RANGE
            if (field == ECO_DELAY or delay != ECO_DISABLED) and not (
                low <= delay <= high
            ):
                raise ValueError(f"{delay} is out of range {low}..{high}")
            data[index] = delay
        elif kind == OFFSET:
            value = int(round(value))
            low, high = COMPENSATION_RANGE
            if not low <= value <= high:
                raise ValueError(f"{value} is out of range {low}..{high}")
            data[index] = value + COMPENSATION_OFFSET
        elif kind == BUTTON_MODE:
            value = int(value)
            if value not in BUTTON_MODES:
                raise ValueError(f"{value} is not a valid button mode")
            data[index] = value
        elif kind == MODE:
            value = int(value)
            if value not in RGB_MODES:
                raise ValueError(f"{value} is not a valid RGB mode")
            data[index] = value
        elif kind == COLOR:
            color = tuple(int(part) for part in value)
            if len(color) != 3 or any(not 0 <= part <= 0xFF for part in color):
                raise ValueError(f"{value} is not an RGB color")
            data[index : index + 3] = color
        else:
            value = int(round(value))
            maximum = 100 if kind == PERCENT else BYTE_LIMITS.get(field, 0xFF)
            if not 0 <= value <= maximum:
                raise ValueError(f"{value} is out of range 0..{maximum}")
            data[index] = value
        length = self._definitions[block].write_length
        return (data + [0] * length)[:length]

    async def _begin_write(self):
        """Send what the Setup Tool sends before every write."""
        ack = asyncio.get_running_loop().create_future()
        self._prelude_ack = ack
        try:
            await self._send(OperateCode.PanelBeginWrite, [0, 0])
            try:
                await asyncio.wait_for(ack, _PRELUDE_TIMEOUT_SECONDS)
            except asyncio.TimeoutError:
                _LOGGER.debug("No reply from %s to write prelude", self._device_address)
        finally:
            self._prelude_ack = None

    async def write(self, field, value):
        """Write one setting; returns True once the panel acknowledged it."""
        block, index, kind = self._fields[field]
        async with self._write_lock:
            payload = self.build_write_payload(field, value)
            ack = asyncio.get_running_loop().create_future()
            self._write_ack[block] = ack
            try:
                await self._begin_write()
                await self._send(self._definitions[block].write, payload)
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
                # Reflect the change right away; the re-read triggered by the
                # acknowledgement confirms it.
                width = 3 if kind == COLOR else 1
                self._blocks[block][index : index + width] = payload[
                    index : index + width
                ]
                self._remember_eco_delay()
                self._call_device_updated()
                if block == BUTTON_MODES_BLOCK:
                    # The mode decides the target limit and actions.
                    self._spawn(self.read_button_info([index + 1]))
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
