"""Configuration blocks and fields of HDL smart panels (see the package docstring)."""

from collections import namedtuple

from ...helpers.enums import OperateCode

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
