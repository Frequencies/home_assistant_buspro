"""Configuration of HDL Granite display panels (HDL-MPTL4C.48).

Decoded from an HDL Buspro Setup Tool capture of one panel (2.100, Basic
information tab). Granite panels do not use the ``0xE0xx`` blocks of the
TILE.48 panels (see ``..panel``) but a parameter protocol:

``0x2F02 [0, 0, 1, id]`` -> ``0x2F03 [0, 0, 1, id, value...]``
    Read parameter ``id``. The Setup Tool first asks ``0x2F00 [0, 0, 1]`` for
    the supported ids (``0x2F01``); this class does not need that.
``0x2F04 [0, 0, 1, id, value...]`` -> ``0x2F05 [0, 0, 1, id]``
    Write parameter ``id``. No ``0x354D`` prelude is sent. The write carries
    the bytes the read returned; where it is shorter, the difference is noted
    below. The three scope bytes are ``0, 0, 1`` for the device parameters
    and ``5, 1, 1`` for the proximity sensing parameters.

Parameters (``scope 0, 0, 1`` unless noted):

``0x05`` (1 byte)
    Indicator brightness, on status (percent).
``0x10`` (2 bytes)
    Eco mode: ``b0`` is always 0, ``b1`` the delay in seconds (10..99);
    0 means eco mode is disabled.
``0x13`` (1 byte)
    Display language, 0..11 (the Setup Tool dropdown has 12 entries; 4 is
    Russian). The order of the entries is not known.
``0x07`` (5 bytes, 4 written)
    Temperature broadcast: ``b0`` broadcast on/off, ``b1``/``b2`` target
    subnet / device, ``b3`` compensation with an offset of 10 (-8..+8) and the
    measured temperature in ``b4`` (not written back).
``0x15`` (14 bytes)
    Environment parameter display: ``b0`` is 6 (the number of rows), ``b1`` a
    bit mask of the enabled rows (bit 0 humidity, bit 1 indoor temperature,
    the other rows are outdoor temperature, TVOC, CO2 and PM2.5 in the order
    of the Setup Tool; the capture only toggled the first two; bits 6 and 7
    are always set). ``b2`` onward are two bytes per row, source type and
    channel; source type 1 is local and 2 fresh air. They are kept as read.
    Choosing another source in the Setup Tool also writes ``0x1A``, which is
    not decoded.
``0x17`` (8 bytes)
    Display: ``b2`` broadcast voltage (0 == not broadcast, 1 == broadcast;
    the voltage itself is read with ``0xE440 [2, 0]`` -> ``0xE441 [2, 0, hi,
    lo]`` in tenths of a volt) and ``b7`` the measured humidity. The Setup
    Tool writes ``b0`` as 2 while the panel reports 3, so bit 0 of ``b0`` is
    cleared when writing; the other bytes are kept as read.
``0x21`` (1 byte)
    Temperature display accuracy: 0 == 0.5 degree, 1 == 1 degree.
``0x1B`` (6 bytes)
    Screensaver: ``b0`` password display enabled, ``b1`` universal password,
    ``b2``..``b5`` the four password digits (0..9 each).
``0x19`` (1 byte)
    Humidity compensation with an offset of 10 (-10..+10 percent RH).
``scope 5, 1, 1``: ``0x01`` and ``0x02`` (1 byte each)
    Proximity sensing on/off and its sensitivity (percent).

Page setting, Overview tab (``scope 0, 0, 1``):

``0x14`` (1 byte)
    Bit mask of the enabled pages: bit 0 scene, 1 lighting, 2 shading, 3
    music, 4 HVAC, 5 floor heating, 6 fresh air; bit 7 is always set. Scene,
    lighting and floor heating are confirmed by their state in the Setup Tool;
    the others follow the order in which the capture toggled the checkboxes.
``0x0F`` (5 bytes)
    Function shortcuts: ``b1``..``b4`` are functions 1..4: 0 disabled,
    otherwise the page's bit + 1 (2 == lighting, 6 == floor heating confirmed).
    The panel reports ``0xF3`` in ``b0``, the Setup Tool writes ``0x0F``.
``0x0E`` (4 bytes)
    Scene shortcuts: bits 0..2 of ``b0`` enable scene shortcut 1..3. ``b1``..
    ``b3`` (the scenes) were not changed in the capture and are kept as read.

Not decoded: ``0x12`` (a byte, 0), ``0x1A``, ``0x1D`` (written over and over
by the Setup Tool), ``0x09`` and ``0x16`` (date and time display and
formats), the lighting and floor heating targets and the sleep group.
"""

from .settings import (  # noqa: F401
    BROADCAST_COMPENSATION,
    BROADCAST_DEVICE,
    BROADCAST_SUBNET,
    BROADCAST_TEMPERATURE,
    BROADCAST_VOLTAGE,
    DISPLAY_HUMIDITY,
    DISPLAY_TEMPERATURE,
    ECO_DELAY,
    ECO_DELAY_RANGE,
    ECO_MODE,
    HUMIDITY_COMPENSATION,
    HUMIDITY_COMPENSATION_RANGE,
    LANGUAGE,
    LANGUAGE_RANGE,
    ON_BRIGHTNESS,
    PROXIMITY_SENSING,
    PROXIMITY_SENSITIVITY,
    PASSWORD_CODE,
    PASSWORD_LENGTH,
    SCREENSAVER_PASSWORD,
    TEMPERATURE_ACCURACY,
    TEMPERATURE_COMPENSATION_RANGE,
    UNIVERSAL_PASSWORD,
    FUNCTION_COUNT,
    FUNCTION_NAMES,
    PAGE_NAMES,
    SCENE_SHORTCUT_COUNT,
    function_shortcut_field,
    page_field,
    scene_shortcut_field,
    GraniteSettings,
)
