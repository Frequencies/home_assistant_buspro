import asyncio

from .control import _UniversalSwitch, _ReadStatusOfUniversalSwitch
from .device import Device, read_until_answered, startup_read_delay
from ..helpers.enums import *


class UniversalSwitch(Device):
    def __init__(self, buspro, device_address, switch_number, name="", delay_read_current_state_seconds=0):
        super().__init__(buspro, device_address, name)
        # device_address = (subnet_id, device_id, switch_number)

        self._buspro = buspro
        self._device_address = device_address
        self._switch_number = switch_number
        self._switch_status = SwitchStatusOnOff.OFF.value
        self._closed = False
        self.register_telegram_received_cb(self._telegram_received_cb)
        self._call_read_current_status_of_universal_switch(run_from_init=True)

    def close(self):
        if self._closed:
            return
        self._closed = True
        super().close()
        try:
            self.unregister_telegram_received_cb(self._telegram_received_cb)
        except ValueError:
            pass

    def _telegram_received_cb(self, telegram):
        # Both replies are [switch_number, status]. Only this switch's reply
        # applies: "<=" let a reply for switch 5 overwrite switches 1-5.
        if telegram.operate_code not in (
            OperateCode.UniversalSwitchControlResponse,
            OperateCode.ReadStatusOfUniversalSwitchResponse,
        ):
            return
        payload = telegram.payload or []
        if len(payload) >= 2 and payload[0] == self._switch_number:
            self._switch_status = int(payload[1])
            self._status_received = True
            self._call_device_updated()

    async def set_on(self):
        await self._set(OnOff.ON)

    async def set_off(self):
        await self._set(OnOff.OFF)

    async def read_status(self):
        raise NotImplementedError

    @property
    def is_on(self):
        # Status is stored as the raw byte; comparing it with an enum made
        # every switch report "on".
        return self._switch_status != SwitchStatusOnOff.OFF.value

    @property
    def channel_number(self):
        return self._switch_number

    @property
    def device_identifier(self):
        return f"{self._device_address}-{self._switch_number}"

    async def _set(self, switch_status):
        self._switch_status = switch_status.value

        us = _UniversalSwitch(self._buspro)
        us.subnet_id, us.device_id = self._device_address
        us.switch_number = self._switch_number
        us.switch_status = switch_status
        await us.send()

    def _call_read_current_status_of_universal_switch(self, run_from_init=False):

        async def send_read():
            read_status_of_universal_switch = _ReadStatusOfUniversalSwitch(self._buspro)
            read_status_of_universal_switch.subnet_id, read_status_of_universal_switch.device_id = self._device_address
            read_status_of_universal_switch.switch_number = self._switch_number
            await read_status_of_universal_switch.send()

        async def read_current_state_of_universal_switch():
            if not run_from_init:
                await send_read()
                return
            await asyncio.sleep(startup_read_delay(self._device_address, base=1))
            await read_until_answered(send_read, lambda: self._status_received)

        self._spawn(read_current_state_of_universal_switch())
