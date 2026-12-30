"""Universal switch managed-device switch entities (switch.py).

Covers: the DEVICE_TYPE_UNIVERSAL_SWITCH branch of switch.py's
async_setup_entry (reusing the same managed-channel machinery as relay
channels), the disabled-channel close() needed because a UniversalSwitch
owns its bus callback directly (no shared coordinator like RelayModule), and
BusproSwitch's polling flag: UniversalSwitch.read_status() is not
implemented, so its entity must opt out of the periodic reconcile and leave
async_update a no-op, while a relay-style (polling=True) entity keeps
reconciling as before.
"""

import asyncio
import importlib
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

import homeassistant.const as ha_const  # noqa: E402

from custom_components.buspro.const import (  # noqa: E402
    CONF_MANAGED_DEVICES,
    DATA_BUSPRO_CONFIG,
    DOMAIN,
)


class _HomeAssistantError(Exception):
    pass


class _Entity:
    async def async_added_to_hass(self):
        pass

    async def async_will_remove_from_hass(self):
        pass

    @property
    def name(self):
        return self._attr_name


def _stubs():
    components = types.ModuleType("homeassistant.components")
    components.__path__ = []
    switch = types.ModuleType("homeassistant.components.switch")
    switch.SwitchEntity = _Entity
    switch.PLATFORM_SCHEMA = MagicMock()
    entity = types.ModuleType("homeassistant.helpers.entity")
    entity.generate_entity_id = lambda fmt, object_id, *a, **k: fmt.format(object_id)
    exceptions = types.ModuleType("homeassistant.exceptions")
    exceptions.HomeAssistantError = _HomeAssistantError
    return {
        "homeassistant.components": components,
        "homeassistant.components.switch": switch,
        "homeassistant.helpers.entity": entity,
        "homeassistant.exceptions": exceptions,
    }


def _no_op_ensure_future(coro):
    try:
        coro.close()
    except AttributeError:
        pass
    return MagicMock(done=lambda: True, cancel=lambda: None)


class _SwitchModuleTestCase(unittest.TestCase):
    """Common setUp: stub just enough of Home Assistant to import switch.py."""

    def setUp(self):
        patcher = patch.dict(sys.modules, _stubs())
        patcher.start()
        self.addCleanup(patcher.stop)
        for attr, value in (
            ("EntityCategory", types.SimpleNamespace(CONFIG="config")),
        ):
            if not hasattr(ha_const, attr):
                setattr(ha_const, attr, value)
                self.addCleanup(delattr, ha_const, attr)
        sys.modules.pop("custom_components.buspro.switch", None)
        self.addCleanup(sys.modules.pop, "custom_components.buspro.switch", None)
        self.switch = importlib.import_module("custom_components.buspro.switch")


class ManagedUniversalSwitchSetupTest(_SwitchModuleTestCase):
    def _channel(self, number, name):
        return {
            "number": number,
            "name": name,
            "enabled": bool(name),
            "object_id": f"obj_{number}",
            "unique_id": f"{DOMAIN}-1.10-universal_switch-{number}",
        }

    def _device_config(self, channels):
        return {
            "address": "1.10",
            "name": "Universal switches",
            "model": "HDL Buspro Universal Switch",
            "device_type": "universal_switch",
            "channels": channels,
        }

    def _setup(self, device_config):
        entry = types.SimpleNamespace(
            entry_id="e1", options={CONF_MANAGED_DEVICES: [device_config]}
        )
        hass = types.SimpleNamespace(
            data={
                DATA_BUSPRO_CONFIG: {
                    "entry_modules": {"e1": types.SimpleNamespace(hdl=MagicMock())}
                }
            }
        )
        registry = MagicMock()
        registry.async_get_entity_id.return_value = None  # nothing registered yet
        created = []

        from custom_components.buspro.pybuspro.devices.universal_switch import (
            UniversalSwitch as real_universal_switch,
        )

        def _track(*args, **kwargs):
            device = real_universal_switch(*args, **kwargs)
            device.close = MagicMock(wraps=device.close)
            created.append(device)
            return device

        added = []
        with patch.object(
            self.switch.er, "async_get", return_value=registry
        ), patch(
            "asyncio.ensure_future", side_effect=_no_op_ensure_future
        ), patch(
            "custom_components.buspro.pybuspro.devices.UniversalSwitch",
            side_effect=_track,
        ), patch.object(
            self.switch,
            "BusproSwitch",
            side_effect=lambda *a, **k: MagicMock(
                channel_enabled=k.get("channel_enabled"),
                polling=k.get("polling", True),
            ),
        ):
            asyncio.run(
                self.switch.async_setup_entry(hass, entry, added.extend)
            )
        return created, added

    def test_named_channel_creates_an_enabled_non_polling_switch(self):
        device_config = self._device_config([self._channel(3, "Scene A")])
        created, added = self._setup(device_config)

        self.assertEqual(len(created), 1)
        self.assertEqual(created[0].channel_number, 3)
        created[0].close.assert_not_called()

        self.assertEqual(len(added), 1)
        self.assertTrue(added[0].channel_enabled)
        self.assertFalse(added[0].polling)

    def test_unconfigured_channel_is_closed_but_still_created_disabled(self):
        """Mirrors cover.py's own disabled-channel handling: a UniversalSwitch
        owns its bus callback directly, so an entity that is never added (and
        so never removed/closed) must have its device closed up front."""
        device_config = self._device_config([self._channel(5, "")])
        created, added = self._setup(device_config)

        self.assertEqual(len(created), 1)
        created[0].close.assert_called_once()

        self.assertEqual(len(added), 1)
        self.assertFalse(added[0].channel_enabled)

    def test_several_channels_each_get_their_own_device(self):
        device_config = self._device_config(
            [self._channel(1, "Scene A"), self._channel(2, "Scene B")]
        )
        created, added = self._setup(device_config)

        self.assertEqual({d.channel_number for d in created}, {1, 2})
        self.assertEqual(len(added), 2)


class _FakeSwitchDevice:
    """Minimal device double exposing only what BusproSwitch touches."""

    def __init__(self):
        self.channel_number = 7
        self.device_address = (1, 10)
        self.device_identifier = "1.10-7"
        self.read_status_calls = 0

    async def read_status(self):
        self.read_status_calls += 1


class BusproSwitchPollingTest(_SwitchModuleTestCase):
    """UniversalSwitch.read_status() is not implemented, so its entity opts
    out of BusproDeviceEntity's periodic reconcile (``polling=False``); a
    relay channel keeps reconciling as before (``polling=True``, the
    default)."""

    def _entity(self, polling):
        device = _FakeSwitchDevice()
        entity = self.switch.BusproSwitch(
            MagicMock(),
            device,
            "obj",
            "uid",
            device_info=MagicMock(),
            channel_enabled=True,
            module=None,
            polling=polling,
        )
        return entity, device

    def test_polling_false_has_no_reconcile_interval_and_async_update_is_a_no_op(self):
        entity, device = self._entity(polling=False)
        self.assertIsNone(entity._polling_interval)

        asyncio.run(entity.async_update())

        self.assertEqual(device.read_status_calls, 0)

    def test_polling_true_keeps_reconciling_via_read_status(self):
        entity, device = self._entity(polling=True)
        self.assertIsNotNone(entity._polling_interval)

        asyncio.run(entity.async_update())

        self.assertEqual(device.read_status_calls, 1)

    def test_polling_defaults_to_true_for_backward_compatibility(self):
        """The legacy YAML path constructs BusproSwitch without ``polling``;
        it must keep reconciling exactly as before this flag existed."""
        device = _FakeSwitchDevice()
        entity = self.switch.BusproSwitch(MagicMock(), device, "obj", "uid")
        self.assertIsNotNone(entity._polling_interval)


if __name__ == "__main__":
    unittest.main()
