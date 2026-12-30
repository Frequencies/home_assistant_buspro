"""
This component provides switch support for Buspro.

For more details about this platform, please refer to the documentation at
https://home-assistant.io/components/...
"""

import logging

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import CONF_NAME, EntityCategory
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import generate_entity_id

from .entity import BusproDeviceEntity
from .helpers.entity import (
    device_info_for_address,
    parse_device_address,
    sync_registry_enabled_state,
)
from .panel import granite_settings_definitions, panel_settings_definitions
from .helpers.sensor_settings import sensor_settings_definitions
from .pybuspro.devices import granite
from .pybuspro.devices.panel import (
    BROADCAST_TEMPERATURE,
    ECO_MODE,
    LOCK,
    PROXIMITY_SENSING,
    WAKE_UP,
)
from .const import (
    CONF_OBJECT_ID,
    CONF_UNIQUE_ID,
    CONF_CHANNEL_NUMBER,
    DATA_BUSPRO_CONFIG,
    DEVICE_TYPE_RELAY,
    DEVICE_TYPE_UNIVERSAL_SWITCH,
)
from .managed import (
    runtime_managed_devices,
    channels_for_device_type,
    is_runtime_channel,
    managed_device_info,
)
from homeassistant.helpers import entity_registry as er
from .yaml_compat.switch import PLATFORM_SCHEMA, async_setup_platform  # noqa: F401

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, config_entry, async_add_entities):
    """Set up UI-managed Buspro relay channels and universal switches."""
    from .pybuspro.devices import RelayModule, UniversalSwitch

    module = hass.data[DATA_BUSPRO_CONFIG]["entry_modules"][config_entry.entry_id]
    entity_registry = er.async_get(hass)
    entities = []
    relay_modules = {}
    for device_config in runtime_managed_devices(hass, config_entry):
        address = tuple(int(part) for part in device_config["address"].split("."))
        info = managed_device_info(device_config)
        for channel in channels_for_device_type(
            device_config, DEVICE_TYPE_RELAY
        ):
            channel_enabled = is_runtime_channel(channel)
            runtime_enabled = sync_registry_enabled_state(
                entity_registry,
                "switch",
                channel[CONF_UNIQUE_ID],
                channel_enabled,
            )
            if not runtime_enabled and channel_enabled:
                continue
            relay_module = relay_modules.get(address)
            if relay_module is None:
                relay_module = RelayModule(module.hdl, address)
                relay_modules[address] = relay_module
            device = relay_module.channel(
                channel[CONF_CHANNEL_NUMBER],
                channel[CONF_NAME] or f"Channel {channel[CONF_CHANNEL_NUMBER]}",
            )
            entities.append(
                BusproSwitch(
                    hass,
                    device,
                    channel[CONF_OBJECT_ID],
                    channel[CONF_UNIQUE_ID],
                    device_info=info,
                    channel_enabled=channel_enabled,
                    module=module,
                )
            )
        for channel in channels_for_device_type(
            device_config, DEVICE_TYPE_UNIVERSAL_SWITCH
        ):
            channel_enabled = is_runtime_channel(channel)
            runtime_enabled = sync_registry_enabled_state(
                entity_registry,
                "switch",
                channel[CONF_UNIQUE_ID],
                channel_enabled,
            )
            if not runtime_enabled and channel_enabled:
                continue
            # Unlike a relay channel, a universal switch owns its bus
            # callback directly (no shared coordinator), so a disabled
            # entity - never added, so never closed on removal - must be
            # closed here instead or its callback registration would leak.
            device = UniversalSwitch(
                module.hdl,
                address,
                int(channel[CONF_CHANNEL_NUMBER]),
                channel[CONF_NAME] or f"Switch {channel[CONF_CHANNEL_NUMBER]}",
            )
            if not channel_enabled:
                device.close()
            entities.append(
                BusproSwitch(
                    hass,
                    device,
                    channel[CONF_OBJECT_ID],
                    channel[CONF_UNIQUE_ID],
                    device_info=info,
                    channel_enabled=channel_enabled,
                    module=module,
                    # UniversalSwitch.read_status() is not implemented (no
                    # bus command to re-request status on demand): state
                    # only ever changes via the telegram callback the
                    # device already listens with, so there is nothing for
                    # a periodic reconcile to read.
                    polling=False,
                )
            )
    entities.extend(_sensor_settings_switches(module, hass, config_entry))
    entities.extend(_panel_settings_switches(module, hass, config_entry))
    entities.extend(_granite_settings_switches(module, hass, config_entry))
    async_add_entities(entities)


SENSOR_SETTING_SWITCH_NAMES = {
    "sensor_broadcast": "Sensor broadcast",
    "temperature_sensor": "Enable temperature sensor",
    "illuminance_sensor": "Enable brightness sensor",
    "pir_sensor": "Enable PIR sensor",
    "dry_contact_1": "Enable dry contact 1",
    "dry_contact_2": "Enable dry contact 2",
    "uv_switch_1": "Enable UV switch 1",
    "uv_switch_2": "Enable UV switch 2",
    "logic_condition": "Logic status as condition",
    "status_led": "Working status LED",
    "pir_led": "PIR LED",
    "constant_lighting": "Constant lighting",
}


def _sensor_settings_switches(module, hass, config_entry):
    """On/off configuration options stored in supported multisensors."""
    entities = []
    for address, (spec, device_info) in sensor_settings_definitions(
        hass, config_entry
    ).items():
        settings = module.get_sensor_settings(
            parse_device_address(address), write_flag=spec.get("write_flag", 0)
        )
        for field in spec.get("switches", ()):
            entities.append(
                BusproSensorSettingSwitch(
                    settings,
                    address,
                    field,
                    SENSOR_SETTING_SWITCH_NAMES[field],
                    device_info,
                    module,
                )
            )
    return entities


PANEL_SETTING_SWITCHES = (
    (LOCK, "Lock panel"),
    (ECO_MODE, "Eco mode"),
    (WAKE_UP, "Wake up and trigger"),
    (PROXIMITY_SENSING, "Proximity sensing"),
    (BROADCAST_TEMPERATURE, "Broadcast temperature"),
)


def _panel_settings_switches(module, hass, config_entry):
    """On/off configuration options stored in supported smart panels."""
    entities = []
    for address, (spec, device_info) in panel_settings_definitions(
        hass, config_entry
    ).items():
        settings = module.get_panel_settings(
            parse_device_address(address), button_count=spec["button_count"]
        )
        for field, name in PANEL_SETTING_SWITCHES:
            entities.append(
                BusproPanelSettingSwitch(
                    settings, address, field, name, device_info, module
                )
            )
    return entities


GRANITE_SETTING_SWITCHES = (
    (granite.ECO_MODE, "Eco mode"),
    (granite.PROXIMITY_SENSING, "Proximity sensing"),
    (granite.BROADCAST_TEMPERATURE, "Broadcast temperature"),
    (granite.DISPLAY_HUMIDITY, "Display humidity"),
    (granite.DISPLAY_TEMPERATURE, "Display indoor temperature"),
    (granite.BROADCAST_VOLTAGE, "Broadcast voltage"),
    (granite.SCREENSAVER_PASSWORD, "Screensaver password"),
    (granite.UNIVERSAL_PASSWORD, "Universal password"),
    *(
        (granite.page_field(page), f"Page {page.replace('_', ' ')}")
        for page in granite.PAGE_NAMES
    ),
    *(
        (granite.scene_shortcut_field(number), f"Scene shortcut {number}")
        for number in range(1, granite.SCENE_SHORTCUT_COUNT + 1)
    ),
)


def _granite_settings_switches(module, hass, config_entry):
    """On/off configuration options stored in Granite panels."""
    entities = []
    for address, (_spec, device_info) in granite_settings_definitions(
        hass, config_entry
    ).items():
        settings = module.get_granite_settings(parse_device_address(address))
        for field, name in GRANITE_SETTING_SWITCHES:
            entities.append(
                BusproPanelSettingSwitch(
                    settings, address, field, name, device_info, module
                )
            )
    return entities


class BusproSensorSettingSwitch(SwitchEntity):
    """One on/off option stored in a multisensor (HDL Setup Tool checkbox)."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_has_entity_name = True
    _attr_should_poll = False
    _device_label = "Sensor"

    def __init__(self, settings, address, field, name, device_info, module):
        self._settings = settings
        self._field = field
        self._module = module
        self._device_update_cb = None
        self._attr_name = name
        self._attr_unique_id = f"buspro-{address}-settings-{field}"
        self._attr_device_info = device_info

    async def async_added_to_hass(self):
        await super().async_added_to_hass()

        async def _updated(_device):
            self.async_write_ha_state()

        self._device_update_cb = _updated
        self._settings.register_device_updated_cb(_updated)

    async def async_will_remove_from_hass(self):
        if self._device_update_cb is not None:
            self._settings.unregister_device_updated_cb(self._device_update_cb)
            self._device_update_cb = None
        await super().async_will_remove_from_hass()

    @property
    def available(self):
        return bool(self._module.connected) and self._settings.loaded(self._field)

    @property
    def is_on(self):
        return self._settings.value(self._field)

    async def async_turn_on(self, **kwargs):
        await self._write(True)

    async def async_turn_off(self, **kwargs):
        await self._write(False)

    async def _write(self, value):
        if not self._settings.loaded(self._field):
            raise HomeAssistantError(f"{self._device_label} settings have not been read yet")
        if not await self._settings.write(self._field, value):
            raise HomeAssistantError(
                f"{self._device_label} did not confirm the change to {self._attr_name}"
            )


class BusproPanelSettingSwitch(BusproSensorSettingSwitch):
    """One on/off option stored in a smart panel."""

    _device_label = "Panel"


# noinspection PyAbstractClass
class BusproSwitch(BusproDeviceEntity, SwitchEntity):
    """Representation of a Buspro switch."""

    def __init__(
        self,
        hass,
        device,
        object_id,
        unique_id=None,
        device_info=None,
        channel_enabled=True,
        module=None,
        polling=True,
    ):
        self._hass = hass
        self._device = device
        self._module = module
        self._configured_unique_id = unique_id
        self._attr_device_info = device_info or device_info_for_address(
            hass, device.device_address
        )
        self._attr_extra_state_attributes = {
            "channel_number": device.channel_number,
            "channel_configured": channel_enabled,
        }
        self._channel_enabled = channel_enabled
        self._attr_entity_registry_enabled_default = channel_enabled
        # Some devices (e.g. a universal switch) have no bus command to
        # re-request status on demand, so there is nothing for a periodic
        # reconcile to read; async_update then stays a no-op.
        self._polling_interval = self._reconcile_interval(module) if polling else None
        self.entity_id = generate_entity_id("switch.{}", object_id, None, hass)

    async def async_update(self, *args):
        if self._polling_interval is not None:
            await self._device.read_status()

    @property
    def is_on(self):
        """Return true if the switch is on."""
        return self._device.is_on

    async def async_turn_on(self, **kwargs):
        """Instruct the switch to turn on."""
        if not self._channel_enabled:
            raise HomeAssistantError("Buspro channel is not configured")
        await self._async_send(self._device.set_on())
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs):
        """Instruct the switch to turn off."""
        if not self._channel_enabled:
            raise HomeAssistantError("Buspro channel is not configured")
        await self._async_send(self._device.set_off())
        self.async_write_ha_state()
