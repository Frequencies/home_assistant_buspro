"""Shared read/write plumbing for the dimmer, panel, granite and sensor
configuration devices.

Each of them polls one or more "blocks" of bytes over the bus, with a pause
between successive read requests, and writes one by registering a future
keyed by the block, sending the write telegram, and waiting for the matching
acknowledgement telegram with a timeout. This module factors that mechanical
part out; what a block means, its opcodes and its byte layout stay with each
device.
"""

import asyncio

from .control import _GenericControl
from .device import Device


class SettingsDevice(Device):
    """``Device`` plus the request/acknowledgement plumbing the settings
    devices share."""

    async def _send(self, operate_code, payload):
        control = _GenericControl(self._buspro)
        control.subnet_id, control.device_id = self._device_address
        control.operate_code = operate_code
        control.payload = payload
        await control.send()

    async def _read_spaced(self, names, request, spacing):
        """Send ``request(name)`` (an ``(operate_code, payload)`` pair) for
        each of ``names``, waiting ``spacing`` seconds between requests."""
        for index, name in enumerate(names):
            if index:
                await asyncio.sleep(spacing)
            operate_code, payload = request(name)
            await self._send(operate_code, payload)

    async def _write_with_ack(self, acks, key, send, timeout):
        """Register a future at ``acks[key]``, run ``send()``, then wait up
        to ``timeout`` seconds for the future to resolve.

        Returns the future's result. Raises ``asyncio.TimeoutError`` if
        nothing resolved it in time; the pending future is removed from
        ``acks`` either way.
        """
        ack = asyncio.get_running_loop().create_future()
        acks[key] = ack
        try:
            await send()
            return await asyncio.wait_for(ack, timeout)
        finally:
            acks.pop(key, None)

    def _resolve_ack(self, acks, key, success):
        """Complete the pending write future at ``acks[key]`` and, on
        success, re-read ``key`` so Home Assistant reflects what the device
        (or e.g. the HDL Setup Tool) actually stored."""
        ack = acks.get(key)
        if ack is not None and not ack.done():
            ack.set_result(success)
        if success:
            self._spawn(self.read(key))

    def _close_settings(self, *tasks):
        """Common ``close()`` body: cancel the given loop tasks and detach
        the telegram callback."""
        self._closed = True
        for task in tasks:
            if task is not None and not task.done():
                task.cancel()
        super().close()
        try:
            self.unregister_telegram_received_cb(self._telegram_received_cb)
        except ValueError:
            pass
