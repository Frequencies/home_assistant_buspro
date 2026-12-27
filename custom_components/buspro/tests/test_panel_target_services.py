"""set_panel_button_target / clear_panel_button_target service handlers."""

import asyncio
import sys
import types
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

import custom_components.buspro as buspro_init  # noqa: E402
from custom_components.buspro import services  # noqa: E402
from custom_components.buspro.pybuspro.devices.panel_settings import (  # noqa: E402
    FIRST_ACTION,
    SECOND_ACTION,
)


class _HomeAssistantError(Exception):
    pass


def _call(**data):
    return types.SimpleNamespace(data=data)


class PanelTargetServiceTest(unittest.TestCase):
    def setUp(self):
        exceptions = types.ModuleType("homeassistant.exceptions")
        exceptions.HomeAssistantError = _HomeAssistantError
        patcher = patch.dict(sys.modules, {"homeassistant.exceptions": exceptions})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.settings = MagicMock()
        self.settings.has_field.side_effect = lambda field: field in (
            "button_mode_1",
            "button_mode_2",
        )
        self.settings.set_button_target = AsyncMock(return_value=True)
        self.settings.clear_button_target = AsyncMock(return_value=True)
        self.module = buspro_init.BusproModule.__new__(buspro_init.BusproModule)
        self.module._panel_settings = {(2, 103): self.settings}

    def test_set_passes_arguments(self):
        asyncio.run(
            services.async_set_panel_button_target(
                self.module,
                _call(
                    address=[2, 103],
                    button=1,
                    action="second",
                    position=None,
                    target_address=[2, 5],
                    channel=5,
                    level=100,
                )
            )
        )
        self.settings.set_button_target.assert_awaited_once_with(
            1, SECOND_ACTION, None, (2, 5), 5, 100
        )

    def test_clear_passes_arguments(self):
        asyncio.run(
            services.async_clear_panel_button_target(
                self.module,
                _call(address=[2, 103], button=2, action="first", position=3)
            )
        )
        self.settings.clear_button_target.assert_awaited_once_with(
            2, FIRST_ACTION, 3
        )

    def test_errors_become_home_assistant_errors(self):
        base = dict(address=[2, 103], button=1, action="first", position=1)
        for error in (ValueError("bad"), RuntimeError("not read")):
            self.settings.clear_button_target.side_effect = error
            with self.assertRaises(_HomeAssistantError) as ctx:
                asyncio.run(
                    services.async_clear_panel_button_target(self.module, _call(**base))
                )
            self.assertEqual(str(ctx.exception), str(error))
        self.settings.clear_button_target.side_effect = None
        self.settings.clear_button_target.return_value = False
        with self.assertRaises(_HomeAssistantError):
            asyncio.run(services.async_clear_panel_button_target(self.module, _call(**base)))

    def test_unknown_panel_or_button(self):
        for address, button in (([2, 99], 1), ([2, 103], 3)):
            with self.assertRaises(_HomeAssistantError):
                asyncio.run(
                    services.async_clear_panel_button_target(
                        self.module,
                        _call(address=address, button=button, action="first")
                    )
                )
        self.settings.clear_button_target.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
