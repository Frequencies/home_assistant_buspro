"""Buspro service actions (raw telegrams, scenes, universal switches, panels)."""

import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from homeassistant.core import HomeAssistant

from .const import DATA_BUSPRO_CONFIG, DOMAIN

DEFAULT_SCENE_NAME = "BUSPRO SCENE"
DEFAULT_SEND_MESSAGE_NAME = "BUSPRO MESSAGE"

SERVICE_BUSPRO_SEND_MESSAGE = "send_message"
SERVICE_BUSPRO_ACTIVATE_SCENE = "activate_scene"
SERVICE_BUSPRO_UNIVERSAL_SWITCH = "set_universal_switch"
SERVICE_BUSPRO_SET_PANEL_BUTTON_TARGET = "set_panel_button_target"
SERVICE_BUSPRO_CLEAR_PANEL_BUTTON_TARGET = "clear_panel_button_target"

SERVICE_BUSPRO_ATTR_OPERATE_CODE = "operate_code"
SERVICE_BUSPRO_ATTR_ADDRESS = "address"
SERVICE_BUSPRO_ATTR_PAYLOAD = "payload"
SERVICE_BUSPRO_ATTR_SCENE_ADDRESS = "scene_address"
SERVICE_BUSPRO_ATTR_SWITCH_NUMBER = "switch_number"
SERVICE_BUSPRO_ATTR_STATUS = "status"
SERVICE_BUSPRO_ATTR_GATEWAY = "gateway"
YAML_GATEWAY = "yaml"

# Optional on every service: which gateway sends the telegram.
_GATEWAY = {vol.Optional(SERVICE_BUSPRO_ATTR_GATEWAY): cv.string}

"""{ "address": [1,74], "scene_address": [3,5] }"""
SERVICE_BUSPRO_ACTIVATE_SCENE_SCHEMA = vol.Schema({
    **_GATEWAY,
    vol.Required(SERVICE_BUSPRO_ATTR_ADDRESS): vol.Any([cv.positive_int]),
    vol.Required(SERVICE_BUSPRO_ATTR_SCENE_ADDRESS): vol.Any([cv.positive_int]),
})

"""{ "address": [1,74], "operate_code": [4,12], "payload": [1,75,0,3] }"""
SERVICE_BUSPRO_SEND_MESSAGE_SCHEMA = vol.Schema({
    **_GATEWAY,
    vol.Required(SERVICE_BUSPRO_ATTR_ADDRESS): vol.Any([cv.positive_int]),
    vol.Required(SERVICE_BUSPRO_ATTR_OPERATE_CODE): vol.Any([cv.positive_int]),
    vol.Required(SERVICE_BUSPRO_ATTR_PAYLOAD): vol.Any([cv.positive_int]),
})

"""{ "address": [1,100], "switch_number": 100, "status": 1 }"""
SERVICE_BUSPRO_UNIVERSAL_SWITCH_SCHEMA = vol.Schema({
    **_GATEWAY,
    vol.Required(SERVICE_BUSPRO_ATTR_ADDRESS): vol.Any([cv.positive_int]),
    vol.Required(SERVICE_BUSPRO_ATTR_SWITCH_NUMBER): vol.Any(cv.positive_int),
    vol.Required(SERVICE_BUSPRO_ATTR_STATUS): vol.Any(cv.positive_int),
})

_PANEL_ADDRESS = vol.All([cv.positive_int], vol.Length(min=2, max=2))
_PANEL_ACTION = vol.In(["first", "second"])

"""{ "address": [2,103], "button": 1, "action": "second", "position": 1,
     "target_address": [2,5], "channel": 4, "level": 100 }"""
SERVICE_BUSPRO_SET_PANEL_BUTTON_TARGET_SCHEMA = vol.Schema({
    **_GATEWAY,
    vol.Required(SERVICE_BUSPRO_ATTR_ADDRESS): _PANEL_ADDRESS,
    vol.Required("button"): vol.All(cv.positive_int, vol.Range(min=1, max=8)),
    vol.Optional("action", default="first"): _PANEL_ACTION,
    vol.Optional("position"): vol.All(cv.positive_int, vol.Range(min=1, max=49)),
    vol.Required("target_address"): _PANEL_ADDRESS,
    vol.Required("channel"): vol.All(cv.positive_int, vol.Range(min=1, max=255)),
    vol.Optional("level", default=100): vol.All(cv.positive_int, vol.Range(max=100)),
})

"""{ "address": [2,103], "button": 1, "action": "first", "position": 2 }"""
SERVICE_BUSPRO_CLEAR_PANEL_BUTTON_TARGET_SCHEMA = vol.Schema({
    **_GATEWAY,
    vol.Required(SERVICE_BUSPRO_ATTR_ADDRESS): _PANEL_ADDRESS,
    vol.Required("button"): vol.All(cv.positive_int, vol.Range(min=1, max=8)),
    vol.Optional("action", default="first"): _PANEL_ACTION,
    vol.Optional("position"): vol.All(cv.positive_int, vol.Range(min=1, max=49)),
})


async def async_activate_scene(module, call):
    """Run a scene on a Buspro device."""
    from .pybuspro.devices.scene import Scene

    attr_address = call.data.get(SERVICE_BUSPRO_ATTR_ADDRESS)
    attr_scene_address = call.data.get(SERVICE_BUSPRO_ATTR_SCENE_ADDRESS)
    scene = Scene(module.hdl, attr_address, attr_scene_address, DEFAULT_SCENE_NAME)
    await scene.run()


async def async_send_message(module, call):
    """Send an arbitrary telegram."""
    from .pybuspro.devices.generic import Generic

    attr_address = call.data.get(SERVICE_BUSPRO_ATTR_ADDRESS)
    attr_payload = call.data.get(SERVICE_BUSPRO_ATTR_PAYLOAD)
    attr_operate_code = call.data.get(SERVICE_BUSPRO_ATTR_OPERATE_CODE)
    generic = Generic(
        module.hdl, attr_address, attr_payload, attr_operate_code,
        DEFAULT_SEND_MESSAGE_NAME,
    )
    await generic.run()


async def async_set_universal_switch(module, call):
    """Switch a universal switch on a Buspro device on or off."""
    from .pybuspro.devices.universal_switch import UniversalSwitch

    attr_address = call.data.get(SERVICE_BUSPRO_ATTR_ADDRESS)
    attr_switch_number = call.data.get(SERVICE_BUSPRO_ATTR_SWITCH_NUMBER)
    universal_switch = UniversalSwitch(module.hdl, attr_address, attr_switch_number)

    try:
        status = call.data.get(SERVICE_BUSPRO_ATTR_STATUS)
        if status == 1:
            await universal_switch.set_on()
        else:
            await universal_switch.set_off()
    finally:
        # This is a throwaway device; detach its bus callback so each
        # service call does not leak a registered listener.
        universal_switch.close()


def _panel_settings_for_call(module, call):
    from homeassistant.exceptions import HomeAssistantError

    address = tuple(call.data[SERVICE_BUSPRO_ATTR_ADDRESS])
    settings = module.find_panel_settings(address)
    if settings is None or not settings.has_field(
        "button_mode_%d" % call.data["button"]
    ):
        raise HomeAssistantError(
            f"{address[0]}.{address[1]} is not a smart panel with settings "
            f"or has no button {call.data['button']}"
        )
    return settings


async def _panel_target_call(module, call, operation):
    from homeassistant.exceptions import HomeAssistantError
    from .pybuspro.devices.panel import FIRST_ACTION, SECOND_ACTION

    settings = _panel_settings_for_call(module, call)
    action = SECOND_ACTION if call.data["action"] == "second" else FIRST_ACTION
    try:
        ok = await operation(settings, action)
    except (ValueError, RuntimeError) as err:
        raise HomeAssistantError(str(err)) from err
    if not ok:
        raise HomeAssistantError("The panel did not confirm the change")


async def async_set_panel_button_target(module, call):
    """Point a smart-panel button action slot at a channel."""
    data = call.data
    await _panel_target_call(
        module,
        call,
        lambda settings, action: settings.set_button_target(
            data["button"],
            action,
            data.get("position"),
            tuple(data["target_address"]),
            data["channel"],
            data["level"],
        ),
    )


async def async_clear_panel_button_target(module, call):
    """Clear one (or the last used) target of a smart-panel button action."""
    data = call.data
    await _panel_target_call(
        module,
        call,
        lambda settings, action: settings.clear_button_target(
            data["button"], action, data.get("position")
        ),
    )


_SERVICES = (
    (SERVICE_BUSPRO_ACTIVATE_SCENE, async_activate_scene,
     SERVICE_BUSPRO_ACTIVATE_SCENE_SCHEMA),
    (SERVICE_BUSPRO_SEND_MESSAGE, async_send_message,
     SERVICE_BUSPRO_SEND_MESSAGE_SCHEMA),
    (SERVICE_BUSPRO_UNIVERSAL_SWITCH, async_set_universal_switch,
     SERVICE_BUSPRO_UNIVERSAL_SWITCH_SCHEMA),
    (SERVICE_BUSPRO_SET_PANEL_BUTTON_TARGET, async_set_panel_button_target,
     SERVICE_BUSPRO_SET_PANEL_BUTTON_TARGET_SCHEMA),
    (SERVICE_BUSPRO_CLEAR_PANEL_BUTTON_TARGET, async_clear_panel_button_target,
     SERVICE_BUSPRO_CLEAR_PANEL_BUTTON_TARGET_SCHEMA),
)


def _loaded_gateways(hass):
    """(module, selectors) for every loaded gateway: entries first, then YAML."""
    data = hass.data.get(DATA_BUSPRO_CONFIG, {})
    gateways = []
    for entry_id, module in data.get("entry_modules", {}).items():
        selectors = {entry_id, module.gateway_host}
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is not None and entry.title:
            selectors.add(entry.title)
        gateways.append((module, selectors))
    yaml_module = data.get("yaml_module")
    if yaml_module is not None:
        gateways.append((yaml_module, {YAML_GATEWAY, yaml_module.gateway_host}))
    return gateways


def _service_error(message):
    from homeassistant.exceptions import ServiceValidationError

    return ServiceValidationError(message)


def resolve_service_module(hass, call):
    """Return the gateway a service call is meant for.

    ``gateway`` may be a config entry ID, an entry title, a gateway host or
    ``yaml``. Without it the call is accepted when exactly one gateway is
    loaded; panel services also accept the only gateway that has the panel.
    Nothing is sent for an unknown or ambiguous gateway.
    """
    gateways = _loaded_gateways(hass)
    selector = call.data.get(SERVICE_BUSPRO_ATTR_GATEWAY)
    if selector:
        selector = str(selector).strip()
        matches = [module for module, selectors in gateways if selector in selectors]
        if len(matches) == 1:
            return matches[0]
        if not matches:
            raise _service_error(f"Unknown Buspro gateway '{selector}'")
        raise _service_error(
            f"Buspro gateway '{selector}' is ambiguous; use the config entry ID"
        )
    if len(gateways) == 1:
        return gateways[0][0]
    if not gateways:
        raise _service_error("No Buspro gateway is loaded")
    if call.service in _PANEL_SERVICES:
        address = tuple(call.data[SERVICE_BUSPRO_ATTR_ADDRESS])
        owners = [
            module for module, _selectors in gateways
            if module.find_panel_settings(address) is not None
        ]
        if len(owners) == 1:
            return owners[0]
    raise _service_error(
        "Several Buspro gateways are loaded; set 'gateway' to the config "
        "entry ID, title or host of the target gateway"
    )


def register_services(hass: HomeAssistant, module=None, force=False):
    """Register the services once; each call resolves its gateway.

    Binding the handlers to one module sent every call through the gateway
    set up last, whatever the user meant. ``module`` is kept for callers.
    """
    if force:
        unregister_services(hass)
    elif hass.services.has_service(DOMAIN, SERVICE_BUSPRO_ACTIVATE_SCENE):
        return

    for service, handler, schema in _SERVICES:
        async def _handle(call, _handler=handler):
            await _handler(resolve_service_module(hass, call), call)

        hass.services.async_register(DOMAIN, service, _handle, schema=schema)


_PANEL_SERVICES = (
    SERVICE_BUSPRO_SET_PANEL_BUTTON_TARGET,
    SERVICE_BUSPRO_CLEAR_PANEL_BUTTON_TARGET,
)


def unregister_services(hass: HomeAssistant):
    """Remove every Buspro service."""
    for service, _handler, _schema in _SERVICES:
        if hass.services.has_service(DOMAIN, service):
            hass.services.async_remove(DOMAIN, service)
