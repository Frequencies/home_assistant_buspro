"""Buspro climate platform."""

import logging
from typing import Dict, Optional, List

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
    HVACAction,
)
from homeassistant.const import (
    CONF_NAME,
    UnitOfTemperature,
    ATTR_TEMPERATURE,
)
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import generate_entity_id

from .entity import BusproDeviceEntity
from .helpers.entity import device_info_for_address, sync_registry_enabled_state
from .const import (
    HA_PRESET_TO_HDL,
    HDL_TO_HA_PRESET,
    PRESET_AWAY,
    PRESET_HOME,
    PRESET_NONE,
    PRESET_SLEEP,
    CONF_AC_HVAC_MODES,
    CONF_MAX_TEMP,
    CONF_MIN_TEMP,
    CONF_OBJECT_ID,
    CONF_UNIQUE_ID,
    CONF_CHANNELS,
    CONF_CHANNEL_NUMBER,
    CONF_DEVICE_TYPE,
    CONF_MODEL,
    DATA_BUSPRO_CONFIG,
    DEFAULT_AC_MAX_TEMP,
    DEFAULT_AC_MIN_TEMP,
    DEVICE_TYPE_AC,
    DEVICE_TYPE_FLOOR_HEATING,
)
from .catalog import DEVICE_CATALOG, DeviceSpec
from .managed import channel_count as managed_channel_count
from .managed import managed_device_info
from .managed import build_channels as build_managed_channels
from .managed import is_runtime_channel
from .pybuspro.devices.climate import ControlFloorHeatingStatus, ControlPanelAC
from .pybuspro.helpers.enums import (
    OnOffStatus,
    FloorHeatingDeviceType,
    PanelACMode,
    WorkType,
)
from .managed import runtime_managed_devices
from .yaml_compat.climate import PLATFORM_SCHEMA, async_setup_platform  # noqa: F401

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, config_entry, async_add_entities):
    """Set up UI-managed AC and floor-heating entities."""
    from .pybuspro.devices import Climate, FloorHeating

    module = hass.data[DATA_BUSPRO_CONFIG]["entry_modules"][config_entry.entry_id]
    entity_registry = er.async_get(hass)
    entities = []
    for device_config in runtime_managed_devices(hass, config_entry):
        if device_config[CONF_DEVICE_TYPE] == DEVICE_TYPE_AC:
            address = tuple(
                int(part) for part in device_config["address"].split(".")
            )
            info = managed_device_info(device_config)
            channel = device_config[CONF_CHANNELS][0]
            device = Climate(module.hdl, address, channel[CONF_NAME])
            mode_names = device_config.get(CONF_AC_HVAC_MODES)
            entities.append(
                BusproACClimate(
                    hass,
                    device,
                    None,
                    channel[CONF_OBJECT_ID],
                    channel[CONF_UNIQUE_ID],
                    min_temp=device_config.get(CONF_MIN_TEMP, DEFAULT_AC_MIN_TEMP),
                    max_temp=device_config.get(CONF_MAX_TEMP, DEFAULT_AC_MAX_TEMP),
                    precision=1,
                    device_info=info,
                    module=module,
                    supported_hvac_modes=(
                        [PanelACMode[name] for name in mode_names]
                        if mode_names
                        else None
                    ),
                )
            )
            continue
        if device_config[CONF_DEVICE_TYPE] != DEVICE_TYPE_FLOOR_HEATING:
            continue
        address = tuple(int(part) for part in device_config["address"].split("."))
        info = managed_device_info(device_config)
        channels = device_config[CONF_CHANNELS]
        model_spec = DEVICE_CATALOG.get(device_config.get(CONF_MODEL)) or DeviceSpec()
        expected_channel_count = max(
            len(channels),
            int(model_spec.channels or 0),
            managed_channel_count(device_config),
        )
        if len(channels) < expected_channel_count:
            existing_channels = {
                channel[CONF_CHANNEL_NUMBER]: channel
                for channel in channels
            }
            channel_keys = list(range(1, expected_channel_count + 1))
            names = {
                key: existing_channels.get(key, {}).get(CONF_NAME, "")
                for key in channel_keys
            }
            channels = build_managed_channels(
                device_config["address"],
                device_config[CONF_DEVICE_TYPE],
                device_config[CONF_NAME],
                channel_keys,
                names,
                existing_channels,
            )

        for channel in channels:
            channel_enabled = is_runtime_channel(channel)
            runtime_enabled = sync_registry_enabled_state(
                entity_registry,
                "climate",
                channel[CONF_UNIQUE_ID],
                channel_enabled,
            )
            if not runtime_enabled and channel_enabled:
                continue
            device = FloorHeating(
                module.hdl,
                address,
                channel[CONF_NAME]
                or f"Channel {channel[CONF_CHANNEL_NUMBER]}",
                channel_number=int(channel[CONF_CHANNEL_NUMBER]),
                device_type=FloorHeatingDeviceType.Module,
            )
            entities.append(
                BusproFloorHeatingClimate(
                    hass,
                    device,
                    [PRESET_NONE, PRESET_AWAY, PRESET_HOME, PRESET_SLEEP],
                    None,
                    channel[CONF_OBJECT_ID],
                    channel[CONF_UNIQUE_ID],
                    min_temp=5,
                    max_temp=35,
                    precision=1,
                    device_info=info,
                    channel_enabled=channel_enabled,
                    channel_number=int(channel[CONF_CHANNEL_NUMBER]),
                    module=module,
                )
            )
    async_add_entities(entities)


class _BusproClimateBase(BusproDeviceEntity, ClimateEntity):
    def __init__(
        self,
        hass,
        device,
        relay_sensor,
        object_id,
        unique_id=None,
        min_temp=None,
        max_temp=None,
        precision=None,
        device_info=None,
        channel_enabled=True,
        module=None,
    ):
        self._hass = hass
        self._device = device
        self._module = module
        self._relay_sensor = relay_sensor
        self._relay_sensor_is_on = relay_sensor.single_channel_is_on if relay_sensor is not None else None
        self._relay_sensor_update_cb = None
        self._configured_unique_id = unique_id
        self._channel_enabled = channel_enabled
        self._attr_device_info = device_info or device_info_for_address(
            hass, device.device_address
        )
        self._configured_min_temp = min_temp
        self._configured_max_temp = max_temp
        self._configured_precision = precision
        self._polling_interval = self._reconcile_interval(module)
        self.entity_id = generate_entity_id("climate.{}", object_id, None, hass)

    @callback
    def async_register_callbacks(self):
        super().async_register_callbacks()
        if self._relay_sensor is not None:
            async def after_relay_sensor_update_callback(device):
                self._relay_sensor_is_on = device.single_channel_is_on
                self.async_write_ha_state()

            self._relay_sensor_update_cb = after_relay_sensor_update_callback
            self._relay_sensor.register_device_updated_cb(after_relay_sensor_update_callback)

    async def async_will_remove_from_hass(self):
        if self._relay_sensor is not None:
            if self._relay_sensor_update_cb is not None:
                try:
                    self._relay_sensor.unregister_device_updated_cb(self._relay_sensor_update_cb)
                except ValueError:
                    pass
                self._relay_sensor_update_cb = None
            self._relay_sensor.close()
        await super().async_will_remove_from_hass()

    async def async_update(self, *args):
        await self._device.read_status()
        if self._relay_sensor is not None:
            await self._relay_sensor.read_sensor_status()

    # Home Assistant 2026.12 renamed the temperature properties to native_*
    # (the old names stop working in 2027.11). Both are defined so older
    # releases keep working; a class providing both makes current releases
    # use the native ones without a deprecation warning. Keep the pairs in
    # the same class: a subclass overriding only one name breaks that.
    @property
    def native_temperature_unit(self):
        return UnitOfTemperature.CELSIUS

    @property
    def temperature_unit(self):
        return self.native_temperature_unit

    @property
    def native_current_temperature(self):
        return self._device.temperature

    @property
    def current_temperature(self):
        return self.native_current_temperature

    @property
    def native_target_temperature(self):
        return self._device.target_temperature

    @property
    def target_temperature(self):
        return self.native_target_temperature

    @property
    def target_temperature_step(self):
        return self._configured_precision if self._configured_precision is not None else 1

    @property
    def min_temp(self):
        if self._configured_min_temp is not None:
            return self._configured_min_temp
        return super().min_temp

    @property
    def max_temp(self):
        if self._configured_max_temp is not None:
            return self._configured_max_temp
        return super().max_temp

    @property
    def precision(self):
        if self._configured_precision is not None:
            return self._configured_precision
        return super().precision


# AC mode byte (PanelACMode) <-> Home Assistant HVACMode, in both
# directions. Keyed by the raw wire value so it maps directly onto
# ``Climate.mode`` without an extra decode step.
_AC_MODE_TO_HVAC_MODE: Dict[int, HVACMode] = {
    PanelACMode.COOL.value: HVACMode.COOL,
    PanelACMode.HEAT.value: HVACMode.HEAT,
    PanelACMode.FAN_ONLY.value: HVACMode.FAN_ONLY,
    PanelACMode.AUTO.value: HVACMode.AUTO,
    PanelACMode.DRY.value: HVACMode.DRY,
}
_HVAC_MODE_TO_AC_MODE: Dict[HVACMode, int] = {
    ha_mode: ac_mode for ac_mode, ha_mode in _AC_MODE_TO_HVAC_MODE.items()
}
_HVAC_MODE_TO_ACTION: Dict[HVACMode, HVACAction] = {
    HVACMode.COOL: HVACAction.COOLING,
    HVACMode.HEAT: HVACAction.HEATING,
    HVACMode.FAN_ONLY: HVACAction.FAN,
    HVACMode.AUTO: HVACAction.IDLE,
    HVACMode.DRY: HVACAction.DRYING,
}


class BusproACClimate(_BusproClimateBase):
    def __init__(
        self,
        hass,
        device,
        relay_sensor,
        object_id,
        unique_id=None,
        min_temp=None,
        max_temp=None,
        precision=None,
        device_info=None,
        module=None,
        supported_hvac_modes: Optional[List[PanelACMode]] = None,
    ):
        super().__init__(
            hass,
            device,
            relay_sensor,
            object_id,
            unique_id,
            min_temp,
            max_temp,
            precision,
            device_info,
            channel_enabled=True,
            module=module,
        )
        self._attr_supported_features = (
            ClimateEntityFeature.TARGET_TEMPERATURE
            | ClimateEntityFeature.TURN_OFF
            | ClimateEntityFeature.TURN_ON
        )
        # None means every PanelACMode (the pre-existing behaviour, kept as
        # the default so an unconfigured unit is unaffected).
        self._supported_ac_modes = supported_hvac_modes

    @property
    def hvac_action(self) -> HVACAction:
        if not self._device.is_on:
            return HVACAction.OFF
        if self._relay_sensor_is_on is False:
            return HVACAction.IDLE
        return _HVAC_MODE_TO_ACTION.get(self.hvac_mode, HVACAction.IDLE)

    @property
    def hvac_mode(self) -> HVACMode:
        if not self._device.is_on:
            return HVACMode.OFF
        return _AC_MODE_TO_HVAC_MODE.get(self._device.mode, HVACMode.COOL)

    @property
    def hvac_modes(self) -> List[HVACMode]:
        if self._supported_ac_modes is None:
            return [HVACMode.OFF, *_AC_MODE_TO_HVAC_MODE.values()]
        # Walk PanelACMode (not the configured list) to keep the canonical
        # order regardless of how the user picked them.
        return [
            HVACMode.OFF,
            *(
                _AC_MODE_TO_HVAC_MODE[mode.value]
                for mode in PanelACMode
                if mode in self._supported_ac_modes
            ),
        ]

    async def async_turn_off(self) -> None:
        await self.async_set_hvac_mode(HVACMode.OFF)

    async def async_turn_on(self) -> None:
        await self.async_set_hvac_mode(HVACMode.COOL)

    async def async_set_hvac_mode(self, hvac_mode: str) -> None:
        if hvac_mode == HVACMode.OFF:
            control = ControlPanelAC()
            control.status = OnOffStatus.OFF.value
            await self._async_send(self._device.control_ac_status(control))
            self.async_write_ha_state()
            return

        ac_mode = _HVAC_MODE_TO_AC_MODE.get(hvac_mode)
        if ac_mode is None:
            _LOGGER.error("Unsupported AC hvac mode: %s", hvac_mode)
            return

        status_control = ControlPanelAC()
        status_control.status = OnOffStatus.ON.value
        await self._async_send(self._device.control_ac_status(status_control))

        mode_control = ControlPanelAC()
        mode_control.mode = ac_mode
        await self._async_send(self._device.control_ac_mode(mode_control))
        self.async_write_ha_state()

    async def async_set_temperature(self, **kwargs):
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is None:
            return
        control = ControlPanelAC()
        control.normal_temperature = int(round(temperature))
        await self._async_send(self._device.control_ac_temperature(control))
        self.async_write_ha_state()


class BusproFloorHeatingClimate(_BusproClimateBase):
    def __init__(
        self,
        hass,
        device,
        preset_modes,
        relay_sensor,
        object_id,
        unique_id=None,
        min_temp=None,
        max_temp=None,
        precision=None,
        device_info=None,
        channel_enabled=True,
        channel_number=None,
        module=None,
    ):
        super().__init__(
            hass,
            device,
            relay_sensor,
            object_id,
            unique_id,
            min_temp,
            max_temp,
            precision,
            device_info,
            channel_enabled,
            module=module,
        )
        self._attr_entity_registry_enabled_default = channel_enabled
        self._attr_extra_state_attributes = {
            "channel_number": channel_number,
            "channel_configured": channel_enabled,
        }
        self._preset_modes = preset_modes
        features = (
            ClimateEntityFeature.TARGET_TEMPERATURE
            | ClimateEntityFeature.TURN_OFF
            | ClimateEntityFeature.TURN_ON
        )
        # Only advertise PRESET_MODE when presets are actually configured;
        # otherwise preset_modes returns None and HA warns on the mismatch.
        if preset_modes:
            features |= ClimateEntityFeature.PRESET_MODE
        self._attr_supported_features = features

    @property
    def preset_mode(self) -> Optional[str]:
        return HDL_TO_HA_PRESET.get(self._device.mode, PRESET_NONE)

    @property
    def preset_modes(self) -> Optional[List[str]]:
        if not self._preset_modes:
            return None
        # Preserve the canonical preset order (set intersection is unordered).
        configured = set(self._preset_modes)
        return [preset for preset in HA_PRESET_TO_HDL if preset in configured]

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        if not self._channel_enabled:
            raise HomeAssistantError("Buspro channel is not configured")
        if preset_mode not in HA_PRESET_TO_HDL:
            preset_mode = PRESET_NONE
        control = ControlFloorHeatingStatus()
        control.mode = HA_PRESET_TO_HDL[preset_mode]
        await self._async_send(self._device.control_heating_status(control))
        self.async_write_ha_state()

    @property
    def hvac_action(self):
        if not self._device.is_on:
            return HVACAction.OFF
        if self._relay_sensor_is_on is None:
            return HVACAction.HEATING
        return HVACAction.HEATING if self._relay_sensor_is_on else HVACAction.IDLE

    @property
    def hvac_mode(self):
        if not self._device.is_on:
            return HVACMode.OFF
        if self._device.work_type in (WorkType.Cooling, WorkType.CoolingPower):
            return HVACMode.COOL
        return HVACMode.HEAT

    @property
    def hvac_modes(self):
        if self._device.device_type == FloorHeatingDeviceType.Module:
            return [HVACMode.HEAT, HVACMode.COOL, HVACMode.OFF]
        return [HVACMode.HEAT, HVACMode.OFF]

    async def async_turn_off(self) -> None:
        await self.async_set_hvac_mode(HVACMode.OFF)

    async def async_turn_on(self) -> None:
        await self.async_set_hvac_mode(HVACMode.HEAT)

    async def async_set_hvac_mode(self, hvac_mode: str) -> None:
        if not self._channel_enabled:
            raise HomeAssistantError("Buspro channel is not configured")
        control = ControlFloorHeatingStatus()

        if hvac_mode == HVACMode.OFF:
            control.status = OnOffStatus.OFF.value
        elif hvac_mode == HVACMode.HEAT:
            control.status = OnOffStatus.ON.value
            control.work_type = WorkType.Heating
        elif hvac_mode == HVACMode.COOL and self._device.device_type == FloorHeatingDeviceType.Module:
            control.status = OnOffStatus.ON.value
            control.work_type = WorkType.Cooling
        else:
            _LOGGER.error("Unsupported floor heating hvac mode: %s", hvac_mode)
            return

        await self._async_send(self._device.control_heating_status(control))
        self.async_write_ha_state()

    async def async_set_temperature(self, **kwargs):
        if not self._channel_enabled:
            raise HomeAssistantError("Buspro channel is not configured")
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is None:
            return

        control = ControlFloorHeatingStatus()
        target_temperature = int(round(temperature))
        preset = HDL_TO_HA_PRESET.get(self._device.mode, PRESET_NONE)

        if preset == PRESET_NONE:
            control.normal_temperature = target_temperature
        elif preset == PRESET_HOME:
            control.day_temperature = target_temperature
        elif preset == PRESET_SLEEP:
            control.night_temperature = target_temperature
        elif preset == PRESET_AWAY:
            control.away_temperature = target_temperature
        else:
            control.normal_temperature = target_temperature

        await self._async_send(self._device.control_heating_status(control))
        self.async_write_ha_state()
