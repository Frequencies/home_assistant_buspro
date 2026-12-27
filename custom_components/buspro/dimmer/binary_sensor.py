"""Connectivity binary sensor of HDL dimmers."""

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorDeviceClass,
)
from homeassistant.const import EntityCategory

from . import dimmer_diagnostic_definitions
from ..helpers.entity import parse_device_address


def dimmer_connectivity_sensors(hass, module, config_entry):
    """Create device-connectivity diagnostics for supported dimmers."""
    entities = []
    for address, (channel_count, device_info) in dimmer_diagnostic_definitions(
        hass, config_entry
    ).items():
        diagnostics = module.get_dimmer_diagnostics(
            parse_device_address(address), channel_count
        )
        entities.append(
            BusproDimmerConnectivitySensor(
                hass, diagnostics, address, device_info, module=module,
            )
        )
    return entities


class BusproDimmerConnectivitySensor(BinarySensorEntity):
    """Connectivity status reported by an HDL dimmer."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_has_entity_name = True
    _attr_name = "Connectivity"
    _attr_should_poll = False

    def __init__(self, hass, diagnostics, address, device_info, module=None):
        self._hass = hass
        self._diagnostics = diagnostics
        self._module = module
        self._device_update_cb = None
        self._attr_device_info = device_info
        self._attr_unique_id = f"buspro-{address}-dimmer-connectivity"

    async def async_added_to_hass(self):
        await super().async_added_to_hass()

        async def _updated(_device):
            self.async_write_ha_state()

        self._device_update_cb = _updated
        self._diagnostics.register_device_updated_cb(_updated)

    async def async_will_remove_from_hass(self):
        if self._device_update_cb is not None:
            self._diagnostics.unregister_device_updated_cb(self._device_update_cb)
            self._device_update_cb = None
        await super().async_will_remove_from_hass()

    @property
    def available(self):
        connected = self._module.connected if self._module is not None else True
        return connected and self._diagnostics.online is not None

    @property
    def is_on(self):
        return self._diagnostics.online
