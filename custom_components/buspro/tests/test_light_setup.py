"""Managed dimmer setup: unconfigured channels must not leak protocol objects."""

import asyncio
import importlib
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

from custom_components.buspro.const import DATA_BUSPRO_CONFIG, DOMAIN

_STUBBED = (
    "homeassistant.components",
    "homeassistant.components.light",
    "homeassistant.exceptions",
    "homeassistant.helpers.event",
    "homeassistant.helpers.entity",
    "homeassistant.helpers.restore_state",
)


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


def _no_op_ensure_future(coro):
    coro.close()
    return MagicMock(done=lambda: True, cancel=lambda: None)


class ManagedLightSetupTest(unittest.TestCase):
    def setUp(self):
        stubs = {name: _fake_module(name) for name in _STUBBED}
        stubs["homeassistant.helpers.entity"].generate_entity_id = (
            lambda fmt, object_id, *args, **kwargs: fmt.format(object_id)
        )
        patcher = patch.dict(sys.modules, stubs)
        patcher.start()
        self.addCleanup(patcher.stop)
        sys.modules.pop("custom_components.buspro.light", None)
        self.addCleanup(sys.modules.pop, "custom_components.buspro.light", None)
        self.light = importlib.import_module("custom_components.buspro.light")

    def _channel(self, number, device_type, name):
        return {
            "number": number,
            "name": name,
            "enabled": bool(name),
            "device_type": device_type,
            "object_id": f"obj_{number}",
            "unique_id": f"{DOMAIN}-1.20-{device_type}-{number}",
        }

    def test_unconfigured_mixed_dimmer_channel_is_closed(self):
        device = {
            "address": "1.20",
            "name": "MHIOU",
            "model": "HDL-MHIOU.432",
            "device_type": "mixed_output",
            "channels": [
                self._channel(1, "dimmer", "Lamp"),
                self._channel(2, "dimmer", ""),
                self._channel(3, "relay", "Pump"),
            ],
        }
        entry = types.SimpleNamespace(
            entry_id="e1", options={"managed_devices": [device]}
        )
        hass = types.SimpleNamespace(
            data={
                DATA_BUSPRO_CONFIG: {
                    "entry_modules": {"e1": types.SimpleNamespace(hdl=MagicMock())}
                }
            }
        )
        created = []
        real_light = None

        from custom_components.buspro.pybuspro.devices import Light as real_light

        def _track(*args, **kwargs):
            light = real_light(*args, **kwargs)
            light.close = MagicMock(wraps=light.close)
            created.append(light)
            return light

        added = []
        registry = MagicMock()
        registry.async_get_entity_id.return_value = None  # nothing registered yet
        with patch.object(self.light.er, "async_get", return_value=registry), patch("asyncio.ensure_future", side_effect=_no_op_ensure_future), patch(
            "custom_components.buspro.pybuspro.devices.Light", side_effect=_track
        ), patch.object(self.light, "BusproLight", side_effect=lambda *a, **k: MagicMock(
            channel_enabled=k.get("channel_enabled")
        )):
            asyncio.run(
                self.light.async_setup_entry(hass, entry, lambda ents: added.extend(ents))
            )

        by_channel = {light._channel: light for light in created}
        self.assertEqual(set(by_channel), {1, 2})  # relay channel 3 is not a light
        by_channel[1].close.assert_not_called()
        by_channel[2].close.assert_called_once()
        self.assertEqual(len(added), 2)


if __name__ == "__main__":
    unittest.main()
