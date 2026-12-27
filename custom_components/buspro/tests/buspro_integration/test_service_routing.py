"""Services resolve their gateway per call instead of using the last one set up."""

import asyncio
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

from custom_components.buspro import services  # noqa: E402
from custom_components.buspro.const import DATA_BUSPRO_CONFIG, DOMAIN  # noqa: E402


class _ServiceValidationError(Exception):
    pass


def _module(host, panels=()):
    module = MagicMock()
    module.gateway_host = host
    module.find_panel_settings.side_effect = (
        lambda address: object() if tuple(address) in panels else None
    )
    return module


class _Services:
    def __init__(self):
        self.handlers = {}

    def has_service(self, domain, service):
        return (domain, service) in self.handlers

    def async_register(self, domain, service, handler, schema=None):
        self.handlers[(domain, service)] = handler

    def async_remove(self, domain, service):
        self.handlers.pop((domain, service), None)


def _hass(entry_modules, yaml_module=None, titles=None):
    titles = titles or {}
    data = {"entry_modules": dict(entry_modules)}
    if yaml_module is not None:
        data["yaml_module"] = yaml_module
    return types.SimpleNamespace(
        data={DATA_BUSPRO_CONFIG: data},
        config_entries=types.SimpleNamespace(
            async_get_entry=lambda entry_id: types.SimpleNamespace(
                title=titles.get(entry_id)
            )
        ),
        services=_Services(),
    )


def _call(service, **data):
    return types.SimpleNamespace(service=service, data=data)


class ResolveServiceModuleTest(unittest.TestCase):
    def setUp(self):
        exceptions = types.ModuleType("homeassistant.exceptions")
        exceptions.ServiceValidationError = _ServiceValidationError
        exceptions.HomeAssistantError = Exception
        patcher = patch.dict(sys.modules, {"homeassistant.exceptions": exceptions})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.home = _module("10.0.0.1", panels={(2, 103)})
        self.garage = _module("10.0.0.2")
        self.hass = _hass(
            {"e1": self.home, "e2": self.garage}, titles={"e1": "Home", "e2": "Garage"}
        )

    def resolve(self, service="activate_scene", **data):
        return services.resolve_service_module(self.hass, _call(service, **data))

    def test_single_gateway_needs_no_selector(self):
        self.hass = _hass({"e1": self.home})
        self.assertIs(self.resolve(), self.home)

    def test_selector_by_entry_id_title_or_host(self):
        self.assertIs(self.resolve(gateway="e2"), self.garage)
        self.assertIs(self.resolve(gateway="Garage"), self.garage)
        self.assertIs(self.resolve(gateway=" 10.0.0.1 "), self.home)

    def test_yaml_gateway(self):
        yaml_module = _module("10.0.0.3")
        self.hass = _hass({"e1": self.home}, yaml_module=yaml_module)
        self.assertIs(self.resolve(gateway="yaml"), yaml_module)

    def test_ambiguous_and_unknown_calls_send_nothing(self):
        with self.assertRaises(_ServiceValidationError):
            self.resolve()
        with self.assertRaises(_ServiceValidationError):
            self.resolve(gateway="Cellar")
        self.hass = _hass({"e1": self.home, "e2": self.garage}, titles={"e1": "X", "e2": "X"})
        with self.assertRaises(_ServiceValidationError):
            self.resolve(gateway="X")

    def test_panel_service_finds_the_gateway_with_the_panel(self):
        self.assertIs(
            self.resolve("set_panel_button_target", address=[2, 103]), self.home
        )
        with self.assertRaises(_ServiceValidationError):
            self.resolve("set_panel_button_target", address=[9, 9])

    def test_registered_handler_routes_each_call(self):
        # Registered with the garage module (set up last), the call still
        # goes to the gateway it names.
        calls = []

        async def fake(module, call):
            calls.append(module)

        with patch.object(
            services,
            "_SERVICES",
            ((services.SERVICE_BUSPRO_ACTIVATE_SCENE, fake, None),),
        ):
            services.register_services(self.hass, self.garage, force=True)
            handler = self.hass.services.handlers[
                (DOMAIN, services.SERVICE_BUSPRO_ACTIVATE_SCENE)
            ]
            asyncio.run(handler(_call("activate_scene", gateway="Home")))
            asyncio.run(handler(_call("activate_scene", gateway="e2")))
        self.assertEqual(calls, [self.home, self.garage])


if __name__ == "__main__":
    unittest.main()
