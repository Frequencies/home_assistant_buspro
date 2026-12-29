"""
Support for Buspro devices.

For more details about this component, please refer to the documentation at
https://home-assistant.io/...
"""

import logging

import homeassistant.helpers.config_validation as cv
import voluptuous as vol

# Import the whole protocol library here, once, while nothing else can import
# from this package. Home Assistant imports the platform modules in executor
# threads; several of them import ``pybuspro.devices.*`` at module level while
# config-entry setup imports ``pybuspro.buspro`` in another thread. The two
# imports take the package locks in opposite order and deadlock
# (``_DeadlockError ... pybuspro.devices``), failing the setup. A platform
# module cannot start importing before this package has finished importing.
from .pybuspro import buspro as _pybuspro  # noqa: F401
from .pybuspro import devices as _pybuspro_devices  # noqa: F401
from homeassistant.config_entries import ConfigEntry, ConfigEntryNotReady
from homeassistant.const import (
    CONF_ADDRESS,
    CONF_DEVICES,
    CONF_HOST,
    CONF_NAME,
    CONF_PORT,
    Platform,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from .catalog import DEVICE_CATALOG, MODEL_NOTES, emit_model_support_notes
from .const import (
    CONF_CLIENT_ADDRESS,
    CONF_MANAGED_DEVICES,
    CONF_MODEL,
    CONF_RECEIVE_PORT,
    CONF_SEND_PORT,
    CONF_STATE_RECONCILE_INTERVAL,
    DATA_BUSPRO,
    DATA_BUSPRO_CONFIG,
    DEFAULT_CLIENT_ADDRESS,
    DEFAULT_STATE_RECONCILE_INTERVAL_SECONDS,
    DOMAIN,
)
from .helpers.entity import physical_address_of, registry_device_definitions
from .module import BusproModule
from .schema import (
    COMPOUND_DEVICE_SCHEMA,
    MANAGED_YAML_DEVICE_SCHEMA,
    parse_client_address,
    validate_client_address,
)
from .managed import runtime_managed_devices, yaml_device_owner
from .yaml_compat import is_device_centric, normalize_dual_mode
from .yaml_compat.devices import device_records as yaml_device_records

_LOGGER = logging.getLogger(__name__)

DEPENDENCIES = []

DEFAULT_CONF_NAME = ""

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]
ENTRY_PLATFORMS = [
    Platform.SWITCH,
    Platform.LIGHT,
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.CLIMATE,
    Platform.COVER,
    Platform.EVENT,
    Platform.FAN,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.TEXT,
]


CONFIG_SCHEMA = vol.Schema({
    DOMAIN: vol.Schema({
        vol.Optional(CONF_HOST): cv.string,
        vol.Optional(CONF_PORT): cv.port,
        vol.Optional(CONF_NAME, default=DEFAULT_CONF_NAME): cv.string,
        vol.Optional(CONF_SEND_PORT): cv.port,
        vol.Optional(CONF_RECEIVE_PORT): cv.port,
        vol.Optional(
            CONF_CLIENT_ADDRESS, default=DEFAULT_CLIENT_ADDRESS
        ): vol.All(cv.string, validate_client_address),
        vol.Optional(CONF_DEVICES, default=[]): vol.All(cv.ensure_list, [
            vol.Any(COMPOUND_DEVICE_SCHEMA, MANAGED_YAML_DEVICE_SCHEMA)
        ]),
    })
}, extra=vol.ALLOW_EXTRA)


def _entry_modules(hass: HomeAssistant) -> dict:
    data = hass.data.setdefault(DATA_BUSPRO_CONFIG, {})
    return data.setdefault("entry_modules", {})


def _set_active_module(hass: HomeAssistant, module):
    if module is not None:
        hass.data[DATA_BUSPRO] = module
    elif DATA_BUSPRO in hass.data:
        del hass.data[DATA_BUSPRO]


def _get_any_module(hass: HomeAssistant):
    modules = _entry_modules(hass)
    if modules:
        return next(iter(modules.values()))
    return hass.data.get(DATA_BUSPRO_CONFIG, {}).get("yaml_module")


def _has_any_module(hass: HomeAssistant) -> bool:
    if _entry_modules(hass):
        return True
    return hass.data.get(DATA_BUSPRO_CONFIG, {}).get("yaml_module") is not None


async def async_setup(hass: HomeAssistant, config: dict):
    """Setup the Buspro component. """
    if DOMAIN not in config:
        return True

    domain_config = config[DOMAIN]
    runtime_data = hass.data.setdefault(DATA_BUSPRO_CONFIG, {})

    # Normalize both entity-centric and device-centric YAML formats
    raw_devices = domain_config.get(CONF_DEVICES, [])
    normalized_devices = normalize_dual_mode(
        raw_devices,
        DEVICE_CATALOG,
        _LOGGER,
    )

    runtime_data["configured_devices"] = normalized_devices
    runtime_data["device_config_source"] = "yaml"
    runtime_data["has_device_centric"] = any(
        is_device_centric(d) for d in normalized_devices
    )
    # Device-centric entries are set up like devices added in the UI.
    runtime_data["yaml_managed_devices"] = yaml_device_records(
        normalized_devices, DEVICE_CATALOG, _LOGGER
    )
    if runtime_data["yaml_managed_devices"] and not hass.config_entries.async_entries(DOMAIN):
        _LOGGER.warning(
            "Device-centric YAML devices are set up through the HDL Buspro "
            "gateway added in Settings > Devices & services; add the gateway "
            "there to create their entities"
        )

    # A config entry may own the gateway while YAML only describes devices.
    if CONF_HOST not in domain_config or CONF_PORT not in domain_config:
        return True

    host = domain_config[CONF_HOST]
    port = domain_config[CONF_PORT]
    send_port = domain_config.get(CONF_SEND_PORT, port)
    receive_port = domain_config.get(CONF_RECEIVE_PORT, port)
    client_address = parse_client_address(
        domain_config.get(CONF_CLIENT_ADDRESS, DEFAULT_CLIENT_ADDRESS)
    )

    module = BusproModule(
        hass, host, port, send_port, receive_port, client_address
    )
    runtime_data["yaml_module"] = module
    _set_active_module(hass, module)
    await module.start()
    module.register_services(force=True)

    if domain_config.get(CONF_DEVICES):
        from homeassistant.helpers import discovery

        for platform in PLATFORMS:
            hass.async_create_task(
                discovery.async_load_platform(hass, platform, DOMAIN, {}, config)
            )

    return True


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Setup the Buspro component. """
    if (
        CONF_CLIENT_ADDRESS not in config_entry.data
        and CONF_CLIENT_ADDRESS not in config_entry.options
    ):
        migrated_data = dict(config_entry.data)
        migrated_data[CONF_CLIENT_ADDRESS] = DEFAULT_CLIENT_ADDRESS
        hass.config_entries.async_update_entry(config_entry, data=migrated_data)

    cfg = {**config_entry.data, **config_entry.options}
    if CONF_HOST not in cfg or CONF_PORT not in cfg:
        _LOGGER.error("Buspro config entry is missing host or port")
        return False
    host = cfg[CONF_HOST]
    port = cfg[CONF_PORT]
    send_port = cfg.get(CONF_SEND_PORT, port)
    receive_port = cfg.get(CONF_RECEIVE_PORT, port)
    client_address = parse_client_address(
        cfg.get(CONF_CLIENT_ADDRESS, DEFAULT_CLIENT_ADDRESS)
    )
    reconcile_interval_seconds = cfg.get(
        CONF_STATE_RECONCILE_INTERVAL, DEFAULT_STATE_RECONCILE_INTERVAL_SECONDS
    )

    module = BusproModule(
        hass,
        host,
        port,
        send_port,
        receive_port,
        client_address,
        state_reconcile_interval_seconds=reconcile_interval_seconds,
    )
    _entry_modules(hass)[config_entry.entry_id] = module
    _set_active_module(hass, module)
    try:
        await module.start()
    except OSError as err:
        _entry_modules(hass).pop(config_entry.entry_id, None)
        _set_active_module(hass, _get_any_module(hass))
        raise ConfigEntryNotReady("Cannot connect to Buspro gateway") from err
    module.register_services(force=True)

    _log_yaml_device_conflicts(hass, config_entry)
    _set_device_addresses(hass, config_entry)
    _log_model_support_notes(hass, config_entry)

    await hass.config_entries.async_forward_entry_setups(
        config_entry, ENTRY_PLATFORMS
    )
    config_entry.async_on_unload(
        config_entry.add_update_listener(_async_reload_entry)
    )

    return True


def _log_model_support_notes(hass: HomeAssistant, config_entry: ConfigEntry) -> None:
    """Log configured models with explicit support-level notes."""
    model_addresses: dict[str, set[str]] = {}

    for device in registry_device_definitions(hass, config_entry):
        model = device.get("model")
        address = device.get("address")
        if not model:
            continue
        model_addresses.setdefault(model, set())
        if address:
            model_addresses[model].add(address)

    for device in runtime_managed_devices(hass, config_entry):
        model = device.get(CONF_MODEL)
        address = device.get(CONF_ADDRESS)
        if not model:
            continue
        model_addresses.setdefault(model, set())
        if address:
            model_addresses[model].add(address)

    emit_model_support_notes(_LOGGER, model_addresses, MODEL_NOTES)


def _log_yaml_device_conflicts(hass: HomeAssistant, config_entry: ConfigEntry) -> None:
    """Warn about device-centric YAML devices also added in the UI."""
    yaml_devices = hass.data.get(DATA_BUSPRO_CONFIG, {}).get("yaml_managed_devices", [])
    if not yaml_devices or yaml_device_owner(hass) != config_entry.entry_id:
        return
    ui_addresses = {
        device[CONF_ADDRESS]
        for device in config_entry.options.get(CONF_MANAGED_DEVICES, [])
    }
    for device in yaml_devices:
        if device[CONF_ADDRESS] in ui_addresses:
            _LOGGER.warning(
                "Buspro device %s is defined in YAML and in the UI; using the "
                "UI definition. Remove it from one of them",
                device[CONF_ADDRESS],
            )


def _set_device_addresses(hass: HomeAssistant, config_entry: ConfigEntry) -> None:
    """Expose each Buspro physical address in Device Registry metadata.

    A device_group entry's identifier carries a "-{group}" suffix (see
    managed_device_info); physical_address_of() strips it so the serial
    number set here stays the plain address instead of the full
    identifier.
    """
    registry = dr.async_get(hass)
    for device in registry.devices.values():
        if config_entry.entry_id not in device.config_entries:
            continue
        address = next(
            (
                physical_address_of(identifier[1])
                for identifier in device.identifiers
                if len(identifier) >= 2 and identifier[0] == DOMAIN
            ),
            None,
        )
        if address is not None and device.serial_number != address:
            registry.async_get_or_create(
                config_entry_id=config_entry.entry_id,
                identifiers=device.identifiers,
                connections=device.connections,
                serial_number=address,
            )


async def async_unload_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(
        config_entry, ENTRY_PLATFORMS
    )
    if not unload_ok:
        return False

    module = _entry_modules(hass).pop(config_entry.entry_id, None)
    if module is not None:
        await module.stop(None)

    next_module = _get_any_module(hass)
    _set_active_module(hass, next_module)

    if not _has_any_module(hass):
        BusproModule.unregister_services(hass)
    elif next_module is not None:
        next_module.register_services(force=True)

    return True


async def _async_reload_entry(hass: HomeAssistant, config_entry: ConfigEntry):
    """Reload Buspro after options change."""
    await hass.config_entries.async_reload(config_entry.entry_id)
