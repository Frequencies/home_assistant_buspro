"""Read-only configuration sensors of HDL dimmers (limits, load type)."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory, PERCENTAGE

from . import dimmer_diagnostic_definitions, dimmer_settings_definitions
from ..helpers.entity import parse_device_address


def dimmer_diagnostic_sensors(hass, module, config_entry):
    """Create read-only configuration diagnostics for supported dimmers."""
    entities = []
    # Dimmers with editable settings expose the limits as numbers instead.
    configurable = {
        address
        for address, (blocks, _channels, _info) in dimmer_settings_definitions(
            hass, config_entry
        ).items()
        if "low" in blocks
    }
    for address, (channel_count, device_info) in dimmer_diagnostic_definitions(
        hass, config_entry
    ).items():
        device_address = parse_device_address(address)
        diagnostics = module.get_dimmer_diagnostics(device_address, channel_count)
        if address not in configurable:
            entities.append(
                BusproDimmerDiagnosticSensor(
                    hass,
                    diagnostics,
                    address,
                    "minimum_brightness",
                    "Minimum brightness",
                    device_info,
                    module=module,
                )
            )
        for channel in range(1, channel_count + 1):
            if address not in configurable:
                entities.append(
                    BusproDimmerDiagnosticSensor(
                        hass,
                        diagnostics,
                        address,
                        "maximum_brightness",
                        f"Channel {channel} maximum brightness",
                        device_info,
                        channel,
                        module=module,
                    )
                )
            entities.append(
                BusproDimmerDiagnosticSensor(
                    hass,
                    diagnostics,
                    address,
                    "load_type",
                    f"Channel {channel} load type",
                    device_info,
                    channel,
                    module=module,
                )
            )
    return entities


class BusproDimmerDiagnosticSensor(SensorEntity):
    """Read-only dimmer configuration value."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self,
        hass,
        diagnostics,
        address,
        sensor_type,
        name,
        device_info,
        channel=None,
        module=None,
    ):
        self._hass = hass
        self._diagnostics = diagnostics
        self._sensor_type = sensor_type
        self._channel = channel
        self._module = module
        self._device_update_cb = None
        self._attr_name = name
        self._attr_device_info = device_info
        suffix = sensor_type if channel is None else f"channel-{channel}-{sensor_type}"
        self._attr_unique_id = f"buspro-{address}-dimmer-{suffix}"
        if sensor_type != "load_type":
            self._attr_native_unit_of_measurement = PERCENTAGE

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
        return connected and self.native_value is not None

    @property
    def native_value(self):
        if self._sensor_type == "minimum_brightness":
            return self._diagnostics.minimum_brightness
        if self._sensor_type == "maximum_brightness":
            return self._diagnostics.maximum_brightness(self._channel)
        load_type = self._diagnostics.load_type(self._channel)
        if load_type is None:
            return None
        return "not reported" if load_type == 255 else str(load_type)

    @property
    def extra_state_attributes(self):
        if self._sensor_type != "load_type":
            return None
        return {"raw_load_type": self._diagnostics.load_type(self._channel)}
