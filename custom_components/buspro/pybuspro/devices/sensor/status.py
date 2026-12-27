import asyncio
import logging

# from ..helpers.generics import Generics
from ..control import _ReadSensorStatus, _ReadStatusOfUniversalSwitch, _ReadStatusOfChannels, _ReadFloorHeatingStatus, \
    _ReadDryContactStatus, _ReadSensorsInOneStatus
from ..device import Device, startup_read_delay
from ...helpers.enums import *

_LOGGER = logging.getLogger(__name__)

class Sensor(Device):
    def __init__(self, buspro, device_address, universal_switch_number=None, channel_number=None, device=None,
                 switch_number=None, motion_uv_switch=None, name="", delay_read_current_state_seconds=0):
        super().__init__(buspro, device_address, name)

        self._buspro = buspro
        self._device_address = device_address
        self._universal_switch_number = universal_switch_number
        self._channel_number = channel_number
        self._name = name
        self._device = device
        self._switch_number = switch_number
        self._motion_uv_switch = motion_uv_switch

        self._current_temperature = None
        self._current_humidity = None
        self._brightness = None
        self._motion_sensor = None
        self._sonic = None
        self._dry_contact_1_status = None
        self._dry_contact_2_status = None
        self._universal_switch_status = OnOffStatus.OFF
        self._channel_status = 0
        self._switch_status = 0

        self.register_telegram_received_cb(self._telegram_received_cb)
        self._initial_read_task = self._call_read_current_status_of_sensor(run_from_init=True)

    def _telegram_received_cb(self, telegram):
        # Several branches index fixed payload offsets; a short/malformed frame
        # would otherwise raise IndexError. Ignore such frames quietly.
        try:
            self._handle_telegram(telegram)
        except IndexError:
            _LOGGER.debug("Ignoring short sensor telegram: %s", telegram)

    def _handle_telegram(self, telegram):
        if telegram.operate_code == OperateCode.ReadSensorStatusResponse:
            if len(telegram.payload) < 8:
                return
            success_or_fail = telegram.payload[0]
            if self._is_response_for_client(telegram):
                self._current_temperature = telegram.payload[1]
            brightness_high = telegram.payload[2]
            brightness_low = telegram.payload[3]
            self._motion_sensor = telegram.payload[4]
            self._sonic = telegram.payload[5]
            self._dry_contact_1_status = telegram.payload[6]
            self._dry_contact_2_status = telegram.payload[7]
            if success_or_fail == SuccessOrFailure.Success.value[0]:
                self._brightness = (brightness_high << 8) | brightness_low
                self._call_device_updated()

        elif telegram.operate_code == OperateCode.ReadSensorsInOneStatusResponse:
            if len(telegram.payload) < 10:
                return
            if self._is_response_for_client(telegram):
                # The sensors-in-one frame encodes temperature with a +20
                # offset (20 == 0 C, allowing negatives). The 0xE3E5 broadcast
                # sends the actual value, so only this polled frame subtracts
                # it. Confirmed on HDL-MSP02.4C: raw 49 -> 29 C.
                self._current_temperature = telegram.payload[1] - 20
            # 0xFF marks "no humidity sensor" on this frame (e.g. MSP02.4C).
            humidity = telegram.payload[4]
            self._current_humidity = None if humidity == 0xFF else humidity
            self._motion_sensor = telegram.payload[7]
            self._dry_contact_1_status = telegram.payload[8]
            self._dry_contact_2_status = telegram.payload[9]

            brightness_high = telegram.payload[2]
            brightness_low = telegram.payload[3]
            self._brightness = (brightness_high << 8) | brightness_low

            self._call_device_updated()

        elif telegram.operate_code == OperateCode.BroadcastSensorStatusResponse:
            self._current_temperature = telegram.payload[0]
            brightness_high = telegram.payload[1]
            brightness_low = telegram.payload[2]
            self._motion_sensor = telegram.payload[3]
            self._sonic = telegram.payload[4]
            self._dry_contact_1_status = telegram.payload[5]
            self._dry_contact_2_status = telegram.payload[6]
            self._brightness = (brightness_high << 8) | brightness_low
            self._call_device_updated()

        elif telegram.operate_code == OperateCode.BroadcastSensorStatusAutoResponse:
            self._current_temperature = telegram.payload[0]

            brightness_high = telegram.payload[1]
            brightness_low = telegram.payload[2]
            self._motion_sensor = telegram.payload[3]
            self._sonic = telegram.payload[4]
            self._dry_contact_1_status = telegram.payload[5]
            self._dry_contact_2_status = telegram.payload[6]
            self._brightness = (brightness_high << 8) | brightness_low
            self._call_device_updated()

        elif telegram.operate_code == OperateCode.ReadFloorHeatingStatusResponse:
            self._current_temperature = telegram.payload[1]
            self._call_device_updated()

        elif telegram.operate_code == OperateCode.BroadcastTemperatureResponse:
            self._current_temperature = telegram.payload[1]
            self._call_device_updated()

        elif telegram.operate_code == OperateCode.BroadcastLuminanceResponse:
            # 0xE441: periodic lux broadcast from sensors-in-one devices.
            # payload = [?, 1, HIGH, LOW, ?, ?]; lux = (HIGH<<8)|LOW.
            # Only the device's own broadcast with sub-type 1 carries lux.
            if (
                len(telegram.payload) >= 4
                and telegram.payload[1] == 1
                and self._is_from_device(telegram)
            ):
                self._brightness = (telegram.payload[2] << 8) | telegram.payload[3]
                self._call_device_updated()

        elif telegram.operate_code == OperateCode.ReadStatusOfUniversalSwitchResponse:
            switch_number = telegram.payload[0]
            universal_switch_status = telegram.payload[1]

            updated = False
            if switch_number == self._universal_switch_number:
                self._universal_switch_status = universal_switch_status
                updated = True
            if self._update_motion_from_uv(telegram, switch_number, universal_switch_status):
                updated = True
            if updated:
                self._call_device_updated()

        elif telegram.operate_code == OperateCode.BroadcastStatusOfUniversalSwitch:
            payload = telegram.payload
            if not payload:
                return
            # payload = [count, status_1, status_2, ...]; only trust switch
            # numbers the frame actually carries.
            available = min(payload[0], len(payload) - 1)
            updated = False
            if (
                self._universal_switch_number is not None
                and self._universal_switch_number <= available
            ):
                self._universal_switch_status = payload[self._universal_switch_number]
                updated = True
            if (
                self._motion_uv_switch is not None
                and self._motion_uv_switch <= available
                and self._update_motion_from_uv(
                    telegram,
                    self._motion_uv_switch,
                    payload[self._motion_uv_switch],
                )
            ):
                updated = True
            if updated:
                self._call_device_updated()

        elif telegram.operate_code == OperateCode.UniversalSwitchControlResponse:
            switch_number = telegram.payload[0]
            universal_switch_status = telegram.payload[1]

            if switch_number == self._universal_switch_number:
                self._universal_switch_status = universal_switch_status
                self._call_device_updated()
            elif self._update_motion_from_uv(telegram, switch_number, universal_switch_status):
                self._call_device_updated()

        elif telegram.operate_code == OperateCode.ReadStatusOfChannelsResponse:
            if self._channel_number is None:
                _LOGGER.warning("Sensor channel number is not set, ignoring telegram")
                return
            if self._channel_number <= telegram.payload[0]:
                self._channel_status = telegram.payload[self._channel_number]
                self._call_device_updated()

        elif telegram.operate_code == OperateCode.SingleChannelControlResponse:
            if self._channel_number == telegram.payload[0]:
                # if telegram.payload[1] == SuccessOrFailure.Success::
                self._channel_status = telegram.payload[2]
                self._call_device_updated()

        elif telegram.operate_code == OperateCode.ReadDryContactStatusResponse:
            if self._switch_number == telegram.payload[1]:
                self._switch_status = telegram.payload[2]
                self._call_device_updated()

    def _is_response_for_client(self, telegram):
        return tuple(telegram.target_address or ()) == self._buspro.client_address

    def _is_from_device(self, telegram):
        return tuple(telegram.source_address or ()) == tuple(self._device_address)

    def _update_motion_from_uv(self, telegram, switch_number, status):
        """Mirror the motion UV switch into the PIR state.

        Some multisensors (e.g. HDL-MSP02.4C) report motion via a UV switch
        (0xE01D / 0xE017 / 0xE019) in addition to the polled 0x1605 frame, so
        tracking it gives real-time motion without waiting for the next poll.
        Only frames sent by the sensor itself count: the bus also dispatches
        frames merely *targeted* at this address. The sensor cannot tell a
        PIR-driven UV change from one forced by another panel, so a forced
        change shows as motion until the next poll corrects it.
        """
        if (
            self._motion_uv_switch is None
            or switch_number != self._motion_uv_switch
            or not self._is_from_device(telegram)
        ):
            return False
        self._motion_sensor = status
        return True

    @property
    def motion_uv_switch(self):
        return self._motion_uv_switch

    @motion_uv_switch.setter
    def motion_uv_switch(self, value):
        self._motion_uv_switch = value

    async def read_sensor_status(self):
        if self._universal_switch_number is not None:
            rsous = _ReadStatusOfUniversalSwitch(self._buspro)
            rsous.subnet_id, rsous.device_id = self._device_address
            rsous.switch_number = self._universal_switch_number
            await rsous.send()
        elif self._channel_number is not None:
            rsoc = _ReadStatusOfChannels(self._buspro)
            rsoc.subnet_id, rsoc.device_id = self._device_address
            await rsoc.send()
        elif self._device is not None and self._device == "dlp":
            rfhs = _ReadFloorHeatingStatus(self._buspro)
            rfhs.subnet_id, rfhs.device_id = self._device_address
            await rfhs.send()
        elif self._device is not None and self._device == "dry_contact":
            rdcs = _ReadDryContactStatus(self._buspro)
            rdcs.subnet_id, rdcs.device_id = self._device_address
            rdcs.switch_number = self._switch_number
            await rdcs.send()
        elif self._device is not None and self._device == "sensors_in_one":
            rsios = _ReadSensorsInOneStatus(self._buspro)
            rsios.subnet_id, rsios.device_id = self._device_address
            await rsios.send()
        else:
            rss = _ReadSensorStatus(self._buspro)
            rss.subnet_id, rss.device_id = self._device_address
            await rss.send()

    @property
    def temperature(self):
        return self._current_temperature

    @property
    def brightness(self):
        return self._brightness

    @property
    def humidity(self):
        return self._current_humidity

    @property
    def movement(self):
        vals = [self._motion_sensor, self._sonic]
        if all(v is None for v in vals):
            return None
        return any((v or 0) != 0 for v in vals)

    @property
    def dry_contact_1_is_on(self):
        if self._dry_contact_1_status == 1:
            return True
        else:
            return False

    @property
    def dry_contact_2_is_on(self):
        if self._dry_contact_2_status == 1:
            return True
        else:
            return False

    @property
    def universal_switch_is_on(self):
        if self._universal_switch_status == 1:
            return True
        else:
            return False

    @property
    def single_channel_is_on(self):
        if self._channel_status > 0:
            return True
        else:
            return False

    @property
    def switch_status(self):
        if self._switch_status == 1:
            return True
        else:
            return False

    @property
    def device_identifier(self):
        return f"{self._device_address}-{self._universal_switch_number}-{self._channel_number}-{self._switch_number}"

    def close(self):
        """Detach this device from the bus and cancel its pending initial read."""
        if self._initial_read_task is not None and not self._initial_read_task.done():
            self._initial_read_task.cancel()
        self._initial_read_task = None
        super().close()
        try:
            self.unregister_telegram_received_cb(self._telegram_received_cb)
        except ValueError:
            pass

    def _call_read_current_status_of_sensor(self, run_from_init=False):

        async def read_current_status_of_sensor():
            if run_from_init:
                await asyncio.sleep(startup_read_delay(self._device_address, base=5))
            await self.read_sensor_status()

        return asyncio.ensure_future(read_current_status_of_sensor())
