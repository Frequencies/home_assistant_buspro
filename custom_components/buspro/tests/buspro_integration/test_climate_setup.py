"""BusproACClimate: hvac mode round trip and the periodic reconcile poll."""

import asyncio
import importlib
import sys
import types
import unittest
from datetime import timedelta
from enum import Enum
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()


class _HVACMode(str, Enum):
    OFF = "off"
    COOL = "cool"
    HEAT = "heat"
    FAN_ONLY = "fan_only"
    DRY = "dry"
    AUTO = "auto"


class _HVACAction(str, Enum):
    OFF = "off"
    COOLING = "cooling"
    HEATING = "heating"
    FAN = "fan"
    DRYING = "drying"
    IDLE = "idle"


class _ClimateEntityFeature:
    TARGET_TEMPERATURE = 1
    PRESET_MODE = 2
    TURN_OFF = 4
    TURN_ON = 8


class _ClimateEntity:
    """Stand-in for homeassistant.components.climate.ClimateEntity."""

    async def async_added_to_hass(self):
        pass

    async def async_will_remove_from_hass(self):
        pass

    def async_write_ha_state(self):
        pass


class _FakeSchema:
    def extend(self, *args, **kwargs):
        return self


def _fake_climate_module():
    module = types.ModuleType("homeassistant.components.climate")
    module.HVACMode = _HVACMode
    module.HVACAction = _HVACAction
    module.ClimateEntityFeature = _ClimateEntityFeature
    module.ClimateEntity = _ClimateEntity
    module.PLATFORM_SCHEMA = _FakeSchema()
    return module


def _fake_module(name):
    module = types.ModuleType(name)
    module.__path__ = []
    module.__getattr__ = lambda attr: (
        None if attr.startswith("__") else type(
            attr,
            (),
            {
                "__init__": lambda self, *a, **k: None,
                "extend": classmethod(lambda cls, *a, **k: cls),
            },
        )
    )
    return module


def _fake_exceptions_module():
    module = types.ModuleType("homeassistant.exceptions")

    class HomeAssistantError(Exception):
        pass

    module.HomeAssistantError = HomeAssistantError
    return module


def _no_op_ensure_future(coro):
    coro.close()
    return MagicMock(done=lambda: True, cancel=lambda: None)


class _FakeACDevice:
    """Stands in for pybuspro.devices.climate.Climate."""

    def __init__(self):
        self.device_address = (1, 10)
        self.name = "AC"
        self.is_on = False
        self.mode = None
        self.temperature = 24
        self.target_temperature = 24
        self.device_identifier = "1.10"
        self.read_status = AsyncMock()
        self.control_ac_status = MagicMock(side_effect=self._set_status)
        self.control_ac_mode = MagicMock(side_effect=self._set_mode)
        self.control_ac_temperature = AsyncMock()
        self.register_device_updated_cb = MagicMock()
        self.unregister_device_updated_cb = MagicMock()
        self.close = MagicMock()

    async def _set_status(self, control):
        if control.status is not None:
            self.is_on = bool(control.status)

    async def _set_mode(self, control):
        self.mode = control.mode


class BusproACClimateTest(unittest.TestCase):
    """Real hvac mode round trip and the periodic self-healing poll."""

    _STUBBED = (
        "homeassistant.components",
        "homeassistant.helpers.event",
        "homeassistant.helpers.entity",
        "homeassistant.helpers.restore_state",
    )

    def setUp(self):
        stubs = {name: _fake_module(name) for name in self._STUBBED}
        stubs["homeassistant.components.climate"] = _fake_climate_module()
        stubs["homeassistant.exceptions"] = _fake_exceptions_module()
        patcher = patch.dict(sys.modules, stubs)
        patcher.start()
        self.addCleanup(patcher.stop)
        sys.modules["homeassistant.helpers.entity"].generate_entity_id = (
            lambda fmt, object_id, *a, **k: fmt.format(object_id)
        )
        sys.modules.pop("custom_components.buspro.climate", None)
        self.addCleanup(sys.modules.pop, "custom_components.buspro.climate", None)
        self.climate = importlib.import_module("custom_components.buspro.climate")

    def _entity(self, module=None, **kwargs):
        device = _FakeACDevice()
        # A plain namespace (not a MagicMock) so a missing
        # ``state_reconcile_interval`` behaves like the real "no module" or
        # "legacy YAML module" case instead of auto-vivifying a mock value.
        if module is None:
            module = SimpleNamespace()
        with patch("asyncio.ensure_future", side_effect=_no_op_ensure_future):
            entity = self.climate.BusproACClimate(
                MagicMock(),
                device,
                None,
                "test_ac",
                device_info={"fake": True},
                module=module,
                **kwargs,
            )
        return entity, device

    # -- hvac mode round trip -------------------------------------------------

    def test_hvac_modes_lists_all_six(self):
        entity, _ = self._entity()
        HVACMode = self.climate.HVACMode
        self.assertEqual(
            entity.hvac_modes,
            [
                HVACMode.OFF,
                HVACMode.COOL,
                HVACMode.HEAT,
                HVACMode.FAN_ONLY,
                HVACMode.AUTO,
                HVACMode.DRY,
            ],
        )

    def test_hvac_modes_restricted_to_configured_subset(self):
        from custom_components.buspro.pybuspro.helpers.enums import PanelACMode

        entity, _ = self._entity(
            supported_hvac_modes=[PanelACMode.COOL, PanelACMode.DRY]
        )
        HVACMode = self.climate.HVACMode
        # Canonical PanelACMode order (COOL, ..., DRY), not input order.
        self.assertEqual(
            entity.hvac_modes, [HVACMode.OFF, HVACMode.COOL, HVACMode.DRY]
        )

    def test_hvac_modes_unset_defaults_to_all_six(self):
        """Backward compatibility: no configured subset behaves exactly as
        before this became configurable."""
        entity, _ = self._entity(supported_hvac_modes=None)
        HVACMode = self.climate.HVACMode
        self.assertEqual(
            entity.hvac_modes,
            [
                HVACMode.OFF,
                HVACMode.COOL,
                HVACMode.HEAT,
                HVACMode.FAN_ONLY,
                HVACMode.AUTO,
                HVACMode.DRY,
            ],
        )

    def test_min_max_temp_use_configured_values(self):
        entity, _ = self._entity(min_temp=18, max_temp=26)
        self.assertEqual(entity.min_temp, 18)
        self.assertEqual(entity.max_temp, 26)

    def test_hvac_mode_off_when_device_off(self):
        entity, device = self._entity()
        device.is_on = False
        self.assertEqual(entity.hvac_mode, self.climate.HVACMode.OFF)

    def test_hvac_mode_decodes_each_byte(self):
        entity, device = self._entity()
        device.is_on = True
        HVACMode = self.climate.HVACMode
        expected = {
            0: HVACMode.COOL,
            1: HVACMode.HEAT,
            2: HVACMode.FAN_ONLY,
            3: HVACMode.AUTO,
            4: HVACMode.DRY,
        }
        for byte_value, ha_mode in expected.items():
            device.mode = byte_value
            self.assertEqual(entity.hvac_mode, ha_mode)

    def test_set_hvac_mode_round_trips_all_six(self):
        entity, device = self._entity()
        HVACMode = self.climate.HVACMode
        expected_byte = {
            HVACMode.COOL: 0,
            HVACMode.HEAT: 1,
            HVACMode.FAN_ONLY: 2,
            HVACMode.AUTO: 3,
            HVACMode.DRY: 4,
        }
        for ha_mode, byte_value in expected_byte.items():
            asyncio.run(entity.async_set_hvac_mode(ha_mode))
            self.assertTrue(device.is_on)
            self.assertEqual(device.mode, byte_value)
            self.assertEqual(entity.hvac_mode, ha_mode)

        asyncio.run(entity.async_set_hvac_mode(HVACMode.OFF))
        self.assertFalse(device.is_on)
        self.assertEqual(entity.hvac_mode, HVACMode.OFF)

    def test_set_hvac_mode_unsupported_logs_and_does_not_send(self):
        entity, device = self._entity()
        asyncio.run(entity.async_set_hvac_mode("potato"))
        device.control_ac_status.assert_not_called()
        device.control_ac_mode.assert_not_called()

    # -- periodic reconcile poll -----------------------------------------------

    def test_default_reconcile_interval_matches_constant(self):
        const = importlib.import_module("custom_components.buspro.const")
        entity, _ = self._entity()
        self.assertEqual(
            entity._polling_interval,
            timedelta(seconds=const.DEFAULT_STATE_RECONCILE_INTERVAL_SECONDS),
        )

    def test_configured_reconcile_interval_is_used(self):
        module = SimpleNamespace(state_reconcile_interval=timedelta(seconds=120))
        entity, _ = self._entity(module=module)
        self.assertEqual(entity._polling_interval, timedelta(seconds=120))

    def test_periodic_poll_calls_read_status(self):
        module = SimpleNamespace(state_reconcile_interval=timedelta(seconds=30))
        entity, device = self._entity(module=module)
        captured = {}

        def fake_call_later(hass, delay, action):
            action(None)
            return MagicMock(name="unsub_start_poll")

        def fake_track_time_interval(hass, action, interval):
            captured["action"] = action
            captured["interval"] = interval
            return MagicMock(name="unsub_poll_interval")

        event_module = sys.modules["homeassistant.helpers.event"]
        event_module.async_call_later = fake_call_later
        event_module.async_track_time_interval = fake_track_time_interval

        with patch(
            "custom_components.buspro.entity.attach_entity_to_physical_device",
            MagicMock(),
        ):
            asyncio.run(entity.async_added_to_hass())

        self.assertEqual(captured["interval"], timedelta(seconds=30))
        asyncio.run(captured["action"](None))
        device.read_status.assert_called_once()

    # -- async_setup_entry wires the module's resolved interval through -----

    def test_setup_entry_uses_the_module_reconcile_interval(self):
        """The module (constructed once in ``__init__.py`` from the gateway
        option) is the single source of truth; climate's own setup does no
        interval computation of its own."""
        const = importlib.import_module("custom_components.buspro.const")
        device_config = {
            const.CONF_DEVICE_TYPE: const.DEVICE_TYPE_AC,
            "address": "1.10",
            "name": "AC Device",
            const.CONF_MODEL: "HDL Buspro AC Controller",
            const.CONF_CHANNELS: [
                {
                    "name": "AC",
                    const.CONF_OBJECT_ID: "ac1",
                    const.CONF_UNIQUE_ID: "uid1",
                }
            ],
        }
        module = SimpleNamespace(
            hdl=MagicMock(), state_reconcile_interval=timedelta(seconds=123)
        )
        hass = SimpleNamespace(
            data={
                const.DATA_BUSPRO_CONFIG: {"entry_modules": {"e1": module}}
            }
        )
        config_entry = SimpleNamespace(
            entry_id="e1",
            data={},
            options={const.CONF_MANAGED_DEVICES: [device_config]},
        )

        created = []
        with patch(
            "custom_components.buspro.pybuspro.devices.Climate",
            side_effect=lambda *a, **k: MagicMock(),
        ), patch("asyncio.ensure_future", side_effect=_no_op_ensure_future):
            asyncio.run(
                self.climate.async_setup_entry(
                    hass, config_entry, created.extend
                )
            )

        self.assertEqual(len(created), 1)
        self.assertEqual(created[0]._polling_interval, timedelta(seconds=123))

    def _setup_entry_with_device_config(self, extra_device_config):
        const = importlib.import_module("custom_components.buspro.const")
        device_config = {
            const.CONF_DEVICE_TYPE: const.DEVICE_TYPE_AC,
            "address": "1.10",
            "name": "AC Device",
            const.CONF_MODEL: "HDL Buspro AC Controller",
            const.CONF_CHANNELS: [
                {
                    "name": "AC",
                    const.CONF_OBJECT_ID: "ac1",
                    const.CONF_UNIQUE_ID: "uid1",
                }
            ],
            **extra_device_config,
        }
        module = SimpleNamespace(hdl=MagicMock())
        hass = SimpleNamespace(
            data={const.DATA_BUSPRO_CONFIG: {"entry_modules": {"e1": module}}}
        )
        config_entry = SimpleNamespace(
            entry_id="e1",
            data={},
            options={const.CONF_MANAGED_DEVICES: [device_config]},
        )
        created = []
        with patch(
            "custom_components.buspro.pybuspro.devices.Climate",
            side_effect=lambda *a, **k: MagicMock(),
        ), patch("asyncio.ensure_future", side_effect=_no_op_ensure_future):
            asyncio.run(
                self.climate.async_setup_entry(hass, config_entry, created.extend)
            )
        self.assertEqual(len(created), 1)
        return created[0]

    def test_setup_entry_unconfigured_ac_matches_pre_existing_defaults(self):
        """Backward compatibility: a device_config without the new keys gets
        exactly the hardcoded 16-30 range and every hvac mode, as before."""
        entity = self._setup_entry_with_device_config({})
        self.assertEqual(entity.min_temp, 16)
        self.assertEqual(entity.max_temp, 30)
        self.assertIsNone(entity._supported_ac_modes)

    def test_setup_entry_reads_configured_ac_options(self):
        const = importlib.import_module("custom_components.buspro.const")
        from custom_components.buspro.pybuspro.helpers.enums import PanelACMode

        entity = self._setup_entry_with_device_config({
            const.CONF_AC_HVAC_MODES: ["COOL", "FAN_ONLY"],
            const.CONF_MIN_TEMP: 18,
            const.CONF_MAX_TEMP: 26,
        })
        self.assertEqual(entity.min_temp, 18)
        self.assertEqual(entity.max_temp, 26)
        self.assertEqual(
            entity._supported_ac_modes, [PanelACMode.COOL, PanelACMode.FAN_ONLY]
        )
        self.assertEqual(
            entity.hvac_modes,
            [self.climate.HVACMode.OFF, self.climate.HVACMode.COOL, self.climate.HVACMode.FAN_ONLY],
        )

    def test_timer_cancelled_on_removal(self):
        module = SimpleNamespace(state_reconcile_interval=timedelta(seconds=30))
        entity, _ = self._entity(module=module)
        unsub_interval = MagicMock(name="unsub_poll_interval")

        def fake_call_later(hass, delay, action):
            action(None)
            return MagicMock(name="unsub_start_poll")

        def fake_track_time_interval(hass, action, interval):
            return unsub_interval

        event_module = sys.modules["homeassistant.helpers.event"]
        event_module.async_call_later = fake_call_later
        event_module.async_track_time_interval = fake_track_time_interval

        with patch(
            "custom_components.buspro.entity.attach_entity_to_physical_device",
            MagicMock(),
        ):
            asyncio.run(entity.async_added_to_hass())
        unsub_interval.assert_not_called()

        asyncio.run(entity.async_will_remove_from_hass())
        unsub_interval.assert_called_once()


if __name__ == "__main__":
    unittest.main()
