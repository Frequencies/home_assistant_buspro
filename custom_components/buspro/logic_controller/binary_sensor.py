"""Connectivity binary sensor of HDL logic controllers."""

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorDeviceClass,
)
from homeassistant.const import EntityCategory

from . import logic_controller_coordinator, logic_controller_definitions


def logic_controller_connectivity_sensors(hass, module, config_entry):
    """Create connectivity diagnostics for registered logic controllers."""
    return [
        BusproLogicControllerConnectivitySensor(
            logic_controller_coordinator(module, address), address, device_info,
            module=module,
        )
        for address, device_info in logic_controller_definitions(
            hass, config_entry
        ).items()
    ]


class BusproLogicControllerConnectivitySensor(BinarySensorEntity):
    """Connectivity status of an HDL logic controller."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_has_entity_name = True
    _attr_name = "Connectivity"
    _attr_should_poll = False

    def __init__(self, coordinator, address, device_info, module=None):
        self._coordinator = coordinator
        self._module = module
        self._device_update_cb = None
        self._attr_device_info = device_info
        self._attr_unique_id = f"buspro-{address}-logic-connectivity"

    async def async_added_to_hass(self):
        await super().async_added_to_hass()

        async def _updated(_device):
            self.async_write_ha_state()

        self._device_update_cb = _updated
        self._coordinator.register_device_updated_cb(_updated)

    async def async_will_remove_from_hass(self):
        if self._device_update_cb is not None:
            self._coordinator.unregister_device_updated_cb(
                self._device_update_cb
            )
            self._device_update_cb = None
        await super().async_will_remove_from_hass()

    @property
    def available(self):
        connected = self._module.connected if self._module is not None else True
        return connected and self._coordinator.online is not None

    @property
    def is_on(self):
        return self._coordinator.online
