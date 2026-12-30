"""A colour light built from several channels of one dimmer module.

An RGB or RGBW LED strip is wired to three or four outputs of a dimmer (for
example HDL-MDLED0605.432). Each colour is an ordinary dimmer channel, so the
light is driven with the same single-channel control (0x0031) as a plain
dimmer and its state follows the per-channel replies (0x0032) and the
module's channel status (0x0034).
"""

import asyncio

from .control import _ReadStatusOfChannels, _SingleChannelControl
from .device import Device, read_until_answered, startup_read_delay
from ..helpers.enums import OperateCode
from ..helpers.generics import Generics

COLOR_MODE_RGB = "rgb"
COLOR_MODE_RGBW = "rgbw"
CHANNELS_PER_MODE = {COLOR_MODE_RGB: 3, COLOR_MODE_RGBW: 4}
MODE_FOR_CHANNEL_COUNT = {count: mode for mode, count in CHANNELS_PER_MODE.items()}

# Resend a channel that has not answered the control by then.
_ACK_WATCH_SECONDS = 1.0


def color_to_levels(color, brightness):
    """Channel levels (0-100) for a colour (0-255 each) at a brightness (0-255).

    The colour gives the mix, the brightness its intensity: the strongest
    component runs at the requested brightness and the others in proportion.
    """
    peak = max(color) if color else 0
    if peak <= 0 or brightness <= 0:
        return [0] * len(color)
    scale = brightness / 255 * 100 / peak
    return [max(0, min(100, int(round(component * scale)))) for component in color]


def levels_to_color(levels):
    """(colour 0-255, brightness 0-255) for channel levels (0-100).

    The inverse of ``color_to_levels``: the strongest channel sets the
    brightness and the colour is scaled so that channel reads 255.
    """
    peak = max(levels) if levels else 0
    if peak <= 0:
        return None, 0
    color = tuple(int(round(level / peak * 255)) for level in levels)
    brightness = max(1, min(255, int(round(peak / 100 * 255))))
    return color, brightness


class ColorLight(Device):
    """Three (RGB) or four (RGBW) channels of one dimmer driven as one light."""

    def __init__(self, buspro, device_address, channels, name=""):
        super().__init__(buspro, device_address, name)
        self._channels = tuple(int(channel) for channel in channels)
        if len(self._channels) not in MODE_FOR_CHANNEL_COUNT:
            raise ValueError("A colour light needs 3 (RGB) or 4 (RGBW) channels")
        if len(set(self._channels)) != len(self._channels):
            raise ValueError("A colour light cannot use a channel twice")
        self._levels = {channel: 0 for channel in self._channels}
        self._requested = None
        self._awaiting = set()
        self._ack_task = None
        self._closed = False
        self.register_telegram_received_cb(self._telegram_received_cb)
        self._spawn(self._initial_read())

    @property
    def color_mode(self):
        return MODE_FOR_CHANNEL_COUNT[len(self._channels)]

    @property
    def channels(self):
        return self._channels

    @property
    def levels(self):
        """Current channel levels (0-100), in colour order."""
        return [self._levels[channel] for channel in self._channels]

    @property
    def is_on(self):
        return any(self.levels)

    @property
    def device_identifier(self):
        return f"{self._device_address}-color-{'_'.join(map(str, self._channels))}"

    def close(self):
        if self._closed:
            return
        self._closed = True
        if self._ack_task is not None and not self._ack_task.done():
            self._ack_task.cancel()
        super().close()
        try:
            self.unregister_telegram_received_cb(self._telegram_received_cb)
        except ValueError:
            pass

    def _telegram_received_cb(self, telegram):
        payload = telegram.payload or []
        updated = False
        if telegram.operate_code == OperateCode.SingleChannelControlResponse:
            if len(payload) >= 3 and payload[0] in self._levels:
                self._levels[payload[0]] = int(payload[2])
                self._awaiting.discard(payload[0])
                updated = True
        elif telegram.operate_code == OperateCode.ReadStatusOfChannelsResponse:
            if payload:
                count = int(payload[0])
                for channel in self._channels:
                    if channel <= count and channel < len(payload):
                        self._levels[channel] = int(payload[channel])
                        updated = True
        elif telegram.operate_code == OperateCode.SceneControlResponse:
            self._spawn(self.read_status())
        if updated:
            self._status_received = True
            self._call_device_updated()

    async def _initial_read(self):
        await asyncio.sleep(startup_read_delay(self._device_address, base=5))
        await read_until_answered(self.read_status, lambda: self._status_received)

    async def read_status(self):
        read = _ReadStatusOfChannels(self._buspro)
        read.subnet_id, read.device_id = self._device_address
        await read.send()

    async def set_levels(self, levels, running_time_seconds=0):
        """Set every colour channel (levels 0-100, in colour order)."""
        levels = [max(0, min(100, int(level))) for level in levels]
        if len(levels) != len(self._channels):
            raise ValueError("One level per colour channel is required")
        requested = dict(zip(self._channels, levels))
        self._requested = (requested, running_time_seconds)
        # Show the new colour at once (like a dimmer channel); a channel
        # that does not answer is sent again by the ack watch.
        self._levels.update(requested)
        self._awaiting = set(requested)
        for channel, level in requested.items():
            await self._send_channel(channel, level, running_time_seconds)
        self._start_ack_watch()

    async def set_off(self, running_time_seconds=0):
        await self.set_levels([0] * len(self._channels), running_time_seconds)

    async def _send_channel(self, channel, level, running_time_seconds):
        minutes, seconds = Generics().calculate_minutes_seconds(running_time_seconds)
        control = _SingleChannelControl(self._buspro)
        control.subnet_id, control.device_id = self._device_address
        control.channel_number = channel
        control.channel_level = level
        control.running_time_minutes = minutes
        control.running_time_seconds = seconds
        await control.send()

    def _start_ack_watch(self):
        if self._ack_task is not None and not self._ack_task.done():
            self._ack_task.cancel()
        requested = self._requested

        async def _watch():
            try:
                await asyncio.sleep(_ACK_WATCH_SECONDS)
                if self._requested is not requested:
                    return  # a newer command replaced this one
                levels, running_time = requested
                for channel in sorted(self._awaiting):
                    await self._send_channel(channel, levels[channel], running_time)
                self._awaiting.clear()
            except asyncio.CancelledError:
                pass

        self._ack_task = self._spawn(_watch())
