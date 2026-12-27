"""Legacy YAML setup of Buspro climate devices (``climate: - platform: buspro``)."""

import logging
import asyncio

import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from homeassistant.components.climate import PLATFORM_SCHEMA
from homeassistant.const import CONF_NAME, CONF_DEVICES, CONF_ADDRESS
from homeassistant.helpers import device_registry as dr

from ..const import (
    HA_PRESET_TO_HDL,
    PRESET_AWAY,
    PRESET_HOME,
    PRESET_NONE,
    PRESET_SLEEP,
    DATA_BUSPRO,
    CONF_OBJECT_ID,
    CONF_UNIQUE_ID,
    DEFAULT_OBJECT_ID,
    CONF_DEVICE_TYPE,
    DEVICE_TYPE_FLOOR_HEATING,
    DOMAIN,
    CONF_ENABLE_CONFIRMATION,
    CONF_CONFIRMATION_TIMEOUT,
    CONF_CONFIRMATION_RETRIES,
    DEFAULT_ENABLE_CONFIRMATION,
    DEFAULT_CONFIRMATION_TIMEOUT,
    DEFAULT_CONFIRMATION_RETRIES,
)
from ..catalog import DEVICE_CATALOG
from ..pybuspro.helpers.enums import ClimateDeviceType, FloorHeatingDeviceType

_LOGGER = logging.getLogger(__name__)

CONF_PRESET_MODES = "preset_modes"
CONF_RELAY_ADDRESS = "relay_address"
CONF_CHANNEL = "channel"
CONF_TYPE = "type"
CONF_FH_DEVICE_TYPE = "floor_heating_device_type"
CONF_MIN_TEMP = "min_temp"
CONF_MAX_TEMP = "max_temp"
CONF_PRECISION = "precision"


PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend({
    vol.Required(CONF_DEVICES): vol.All(
        cv.ensure_list,
        [
            vol.All(
                {
                    vol.Required(CONF_ADDRESS): cv.string,
                    vol.Required(CONF_NAME): cv.string,
                    vol.Optional(CONF_TYPE, default=ClimateDeviceType.FloorHeating.value): vol.In(
                        [x.value for x in ClimateDeviceType]
                    ),
                    vol.Optional(CONF_FH_DEVICE_TYPE): vol.In([x.value for x in FloorHeatingDeviceType]),
                    vol.Optional(CONF_PRESET_MODES, default=[]): vol.All(
                        cv.ensure_list, [vol.In(HA_PRESET_TO_HDL)]
                    ),
                    vol.Optional(CONF_RELAY_ADDRESS, default=""): cv.string,
                    vol.Optional(CONF_OBJECT_ID, default=DEFAULT_OBJECT_ID): cv.string,
                    vol.Optional(CONF_UNIQUE_ID): cv.string,
                    vol.Optional(CONF_CHANNEL): vol.All(vol.Coerce(int), vol.Range(min=1, max=6)),
                    vol.Optional(CONF_MIN_TEMP): vol.Coerce(float),
                    vol.Optional(CONF_MAX_TEMP): vol.Coerce(float),
                    vol.Optional(CONF_PRECISION): vol.In([1, 0.5, 0.1]),
                    vol.Optional(
                        CONF_ENABLE_CONFIRMATION,
                        default=DEFAULT_ENABLE_CONFIRMATION
                    ): cv.boolean,
                    vol.Optional(
                        CONF_CONFIRMATION_TIMEOUT,
                        default=DEFAULT_CONFIRMATION_TIMEOUT
                    ): vol.All(cv.positive_float, vol.Range(min=0.1, max=60)),
                    vol.Optional(
                        CONF_CONFIRMATION_RETRIES,
                        default=DEFAULT_CONFIRMATION_RETRIES
                    ): vol.All(cv.positive_int, vol.Range(min=0, max=10)),
                }
            )
        ],
    )
})


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    from ..pybuspro.devices import Climate, FloorHeating, Sensor
    from ..climate import BusproACClimate, BusproFloorHeatingClimate

    hdl = hass.data[DATA_BUSPRO].hdl
    devices = []
    module_channels = {}

    device_registry = dr.async_get(hass)

    def _expected_floor_module_channels(address):
        registered = device_registry.async_get_device(
            identifiers={(DOMAIN, address)}, connections=set()
        )
        if registered is None or not registered.model:
            return None
        spec = DEVICE_CATALOG.get(registered.model, {})
        if spec.get(CONF_DEVICE_TYPE) != DEVICE_TYPE_FLOOR_HEATING:
            return None
        channels = spec.get("channels")
        if channels is None:
            return None
        return int(channels)

    for device_config in config[CONF_DEVICES]:
        address = device_config[CONF_ADDRESS]
        name = device_config[CONF_NAME]
        preset_modes = device_config[CONF_PRESET_MODES]
        climate_type = device_config[CONF_TYPE]
        channel_number = device_config.get(CONF_CHANNEL)

        address2 = address.split(".")
        device_address = (int(address2[0]), int(address2[1]))

        relay_sensor = None
        relay_address = device_config[CONF_RELAY_ADDRESS]
        if relay_address:
            relay_address2 = relay_address.split(".")
            if len(relay_address2) < 3:
                _LOGGER.warning(
                    "Ignoring malformed relay_address %r — expected subnet.device.channel",
                    relay_address,
                )
            else:
                relay_device_address = (int(relay_address2[0]), int(relay_address2[1]))
                relay_channel_number = int(relay_address2[2])
                relay_sensor = Sensor(hdl, relay_device_address, channel_number=relay_channel_number)

        object_id = device_config[CONF_OBJECT_ID] or name
        unique_id = device_config.get(CONF_UNIQUE_ID)
        min_temp = device_config.get(CONF_MIN_TEMP)
        max_temp = device_config.get(CONF_MAX_TEMP)
        precision = device_config.get(CONF_PRECISION)

        if climate_type == ClimateDeviceType.AC.value:
            device = Climate(hdl, device_address, name)
            # Pass confirmation configuration to device
            device.enable_confirmation = device_config.get(
                CONF_ENABLE_CONFIRMATION,
                DEFAULT_ENABLE_CONFIRMATION
            )
            device.confirmation_timeout = device_config.get(
                CONF_CONFIRMATION_TIMEOUT,
                DEFAULT_CONFIRMATION_TIMEOUT
            )
            device.confirmation_retries = device_config.get(
                CONF_CONFIRMATION_RETRIES,
                DEFAULT_CONFIRMATION_RETRIES
            )
            devices.append(
                BusproACClimate(
                    hass, device, relay_sensor, object_id, unique_id, min_temp, max_temp, precision
                )
            )
            continue

        fh_type_raw = device_config.get(CONF_FH_DEVICE_TYPE)
        if fh_type_raw:
            fh_type = FloorHeatingDeviceType(fh_type_raw)
        else:
            fh_type = FloorHeatingDeviceType.Module if channel_number is not None else FloorHeatingDeviceType.DLP

        if fh_type == FloorHeatingDeviceType.Module and channel_number is None:
            _LOGGER.error("Missing 'channel' for floor heating module '%s'", name)
            continue

        if fh_type == FloorHeatingDeviceType.Module:
            module_state = module_channels.setdefault(
                address,
                {
                    "device_address": device_address,
                    "channels": set(),
                    "name": name,
                    "expected": _expected_floor_module_channels(address),
                },
            )
            module_state["channels"].add(int(channel_number))

        device = FloorHeating(hdl, device_address, name, channel_number=channel_number, device_type=fh_type)
        # Pass confirmation configuration to device
        device.enable_confirmation = device_config.get(
            CONF_ENABLE_CONFIRMATION,
            DEFAULT_ENABLE_CONFIRMATION
        )
        device.confirmation_timeout = device_config.get(
            CONF_CONFIRMATION_TIMEOUT,
            DEFAULT_CONFIRMATION_TIMEOUT
        )
        device.confirmation_retries = device_config.get(
            CONF_CONFIRMATION_RETRIES,
            DEFAULT_CONFIRMATION_RETRIES
        )
        devices.append(BusproFloorHeatingClimate(
            hass,
            device,
            preset_modes,
            relay_sensor,
            object_id,
            unique_id,
            min_temp,
            max_temp,
            precision,
            channel_number=channel_number,
        ))

    for address, state in module_channels.items():
        expected_count = state["expected"]
        if expected_count is None:
            continue
        configured_channels = state["channels"]
        for channel_number in range(1, expected_count + 1):
            if channel_number in configured_channels:
                continue
            device = FloorHeating(
                hdl,
                state["device_address"],
                f"{state['name']} Channel {channel_number}",
                channel_number=channel_number,
                device_type=FloorHeatingDeviceType.Module,
            )
            devices.append(
                BusproFloorHeatingClimate(
                    hass,
                    device,
                    [PRESET_NONE, PRESET_AWAY, PRESET_HOME, PRESET_SLEEP],
                    None,
                    f"hdl_buspro_floor_heating_{address.replace('.', '_')}_{channel_number}",
                    f"{DOMAIN}-{address}-floor_heating-{channel_number}",
                    None,
                    None,
                    None,
                    channel_enabled=False,
                    channel_number=channel_number,
                )
            )

    async_add_entities(devices)
    if devices:
        sem = asyncio.Semaphore(5)

        async def _refresh(device):
            async with sem:
                await device.async_update()

        await asyncio.gather(*(_refresh(device) for device in devices))
