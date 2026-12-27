"""Configuration of HDL smart panels (HDL-MP2B/TILE.48).

``fields`` describes the blocks below, ``targets`` the button name and
target formats, ``settings`` the ``PanelSettings`` device that reads and
writes them.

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

from .fields import (  # noqa: F401
    BACKLIGHT_BRIGHTNESS,
    BROADCAST_COMPENSATION,
    BROADCAST_DEVICE,
    BROADCAST_SUBNET,
    BROADCAST_TEMPERATURE,
    BUTTON_MODES,
    COLORS,
    COMPENSATION_RANGE,
    DOUBLE_CLICK,
    ECO_DELAY,
    ECO_DELAY_RANGE,
    ECO_INDICATOR_BRIGHTNESS,
    ECO_MODE,
    FIRST_ACTION,
    LOCK,
    LONG_PRESS,
    MAX_MODE_BUTTONS,
    MIN_DIMMING_BRIGHTNESS,
    MODE_ACTIONS,
    OFF_BRIGHTNESS,
    ON_BRIGHTNESS,
    PROXIMITY_SENSING,
    PROXIMITY_SENSITIVITY,
    SECOND_ACTION,
    WAKE_UP,
    button_mode_field,
    indicator_mode_field,
    indicator_off_color_field,
    indicator_on_color_field,
)
from .settings import PanelSettings  # noqa: F401
from .targets import (  # noqa: F401
    decode_button_name,
    decode_target,
    format_target,
    parse_targets,
)
