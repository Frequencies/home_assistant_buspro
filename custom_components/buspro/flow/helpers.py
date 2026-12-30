"""Helpers shared by the Buspro config and options flows."""

import asyncio
import logging
import socket
import voluptuous as vol

from homeassistant.const import CONF_ADDRESS, CONF_MODEL, CONF_NAME
import homeassistant.helpers.config_validation as cv
from homeassistant.helpers import translation as ha_translation

from ..const import (
    CONF_CHANNEL_COUNT,
    CONF_CLIENT_ADDRESS,
    CONF_CHANNELS,
    CONF_DEVICE_TYPE,
    CONF_STATE_RECONCILE_INTERVAL,
    DEVICE_TYPE_AC,
    DEVICE_TYPE_COVER,
    DEVICE_TYPE_DIMMER,
    DEVICE_TYPE_DRY_CONTACT,
    DEVICE_TYPE_FLOOR_HEATING,
    DEVICE_TYPE_MIXED_OUTPUT,
    DEVICE_TYPE_MULTISENSOR,
    DEVICE_TYPE_RELAY,
    DEVICE_TYPE_UNIVERSAL_SWITCH,
    DOMAIN,
    CONF_HOST,
    CONF_PORT,
    CONF_SEND_PORT,
    CONF_RECEIVE_PORT,
    DEFAULT_CLIENT_ADDRESS,
)
from ..catalog import DEVICE_CATALOG
from ..managed import (
    DEVICE_TYPE_LABELS,
    build_channels,
    validate_physical_address,
)
from ..helpers.network import local_ip_for_gateway

_LOGGER = logging.getLogger(__name__)


async def flow_translations(hass, category: str) -> dict[str, str]:
    """Fetch flow translations for the active HA language."""
    return await ha_translation.async_get_translations(
        hass, hass.config.language, category, {DOMAIN}
    )


def translate(translations: dict[str, str], key: str, default: str) -> str:
    """Return translated string or English default."""
    return translations.get(f"component.{DOMAIN}.{key}", default)


def device_type_label(translations: dict[str, str], device_type: str) -> str:
    """Return the device-type label in the active language."""
    return translate(
        translations,
        f"selector.device_type.options.{device_type}",
        DEVICE_TYPE_LABELS.get(device_type, device_type),
    )



# --- bus-scan helpers --------------------------------------------------------

def infer_device_type(dev) -> str | None:
    """Map scan traffic patterns to a managed device type, or None if unknown."""
    op = dev.op_codes
    if "ReadStatusofCurtainSwitchResponse" in op or "CurtainSwitchControlResponse" in op:
        return DEVICE_TYPE_COVER
    if "ReadStatusOfUniversalSwitchResponse" in op:
        return DEVICE_TYPE_UNIVERSAL_SWITCH
    if "ReadFloorHeatingStatusResponse" in op:
        return DEVICE_TYPE_FLOOR_HEATING
    if "ReadDryContactStatusResponse" in op:
        return DEVICE_TYPE_DRY_CONTACT
    if "ReadSensorsInOneStatusResponse" in op:
        # Unambiguous: unlike bare ReadSensorStatusResponse (shared by
        # several unrelated device kinds, told apart only by a module's
        # *configured* profile, not by the opcode), this op is answered only
        # by a sensors-in-one profile device.
        return DEVICE_TYPE_MULTISENSOR
    if "ReadPanelACResponse" in op:
        return DEVICE_TYPE_AC
    if "ReadStatusOfChannelsResponse" in op or "SingleChannelControlResponse" in op:
        if not dev.dimmer_evidence:
            return DEVICE_TYPE_RELAY
        # A module whose channel count matches a mixed-output model but no
        # pure dimmer is a dimmer/relay mix (HDL-MHIOU). Dimmer evidence only
        # appears while a dimmer channel is lit, so an MHIOU scanned with its
        # dimmers off still looks like a relay module.
        if dev.channel_count in _mixed_output_channel_counts():
            return DEVICE_TYPE_MIXED_OUTPUT
        return DEVICE_TYPE_DIMMER
    return None


def _mixed_output_channel_counts() -> set[int]:
    """Return channel counts only mixed-output models have, not pure dimmers."""
    def counts(device_type):
        return {
            int(spec.channels)
            for spec in DEVICE_CATALOG.values()
            if spec.device_type == device_type
            and spec.channels is not None
            and not spec.configurable_channels
        }

    return counts(DEVICE_TYPE_MIXED_OUTPUT) - counts(DEVICE_TYPE_DIMMER)


def channel_type_hint(
    translations: dict[str, str],
    channel_keys: list,
    channel_types: dict | None,
) -> str:
    """Describe which channel ranges are which type, e.g. "1-2: Dimmer"."""
    if not channel_types:
        return ""
    ranges: list[list] = []  # [type, first, last]
    for key in channel_keys:
        channel_type = channel_types.get(key)
        if channel_type is None:
            continue
        if ranges and ranges[-1][0] == channel_type and ranges[-1][2] == key - 1:
            ranges[-1][2] = key
        else:
            ranges.append([channel_type, key, key])
    return "; ".join(
        f"{first}-{last}: {device_type_label(translations, channel_type)}"
        if first != last
        else f"{first}: {device_type_label(translations, channel_type)}"
        for channel_type, first, last in ranges
    )


def pick_model(device_type: str, channel_count: int | None) -> str | None:
    """Pick the best-fit catalog model for a discovered device."""
    _GENERIC_MODELS = {
        DEVICE_TYPE_COVER: "HDL Buspro Curtain Controller",
        DEVICE_TYPE_UNIVERSAL_SWITCH: "HDL Buspro Universal Switch",
        DEVICE_TYPE_AC: "HDL Buspro AC Controller",
        # Every multisensor catalog model has channels=None (they're told
        # apart by profile, not channel count), so the channel-based picking
        # below never finds one. HDL-MSP02.4C is the narrowest sensors_in_one
        # model (temperature/illuminance/motion only, no dry contacts or
        # humidity) - a conservative best-effort default the user can still
        # correct on the device-details step.
        DEVICE_TYPE_MULTISENSOR: "HDL-MSP02.4C",
    }
    if device_type in _GENERIC_MODELS:
        return _GENERIC_MODELS[device_type]

    # For relay/dimmer: pick smallest fixed model with channels >= discovered count.
    candidates = [
        (model, spec)
        for model, spec in DEVICE_CATALOG.items()
        if spec.device_type == device_type
        and not spec.configurable_channels
        and not spec.generic
        and spec.channels is not None
    ]
    if not candidates:
        return None
    if channel_count:
        fitting = [
            (m, s) for m, s in candidates
            if int(s.channels) >= channel_count
        ]
        if fitting:
            return min(fitting, key=lambda ms: int(ms[1].channels))[0]
    return min(candidates, key=lambda ms: int(ms[1].channels))[0]


def scan_device_label(dev, type_label: str, model: str, ch_fmt: str) -> str:
    """One-line label for the scan checklist."""
    ch = f", {ch_fmt.format(count=dev.channel_count)}" if dev.channel_count else ""
    name = f' "{dev.remark}"' if dev.remark else ""
    return f"{dev.address}{name} — {type_label}{ch} ({model})"


def build_managed_device(dev, device_type: str, model: str, type_label: str) -> dict:
    """Build a managed-device record from a discovered device."""
    spec = DEVICE_CATALOG[model]
    name = f"{type_label} {dev.address}"

    if spec.capabilities:
        channel_keys = list(spec.capabilities)
        channel_count = len(channel_keys)
    elif spec.configurable_channels:
        channel_count = dev.channel_count or 1
        channel_keys = list(range(1, channel_count + 1))
    else:
        channel_count = int(spec.channels)
        channel_keys = list(range(1, channel_count + 1))

    names = {key: f"{name} {key}" for key in channel_keys}
    channels = build_channels(
        dev.address,
        device_type,
        name,
        channel_keys,
        names,
        {},
        spec.channel_types,
    )

    return {
        CONF_ADDRESS: dev.address,
        CONF_NAME: name,
        CONF_MODEL: model,
        CONF_DEVICE_TYPE: device_type,
        CONF_CHANNEL_COUNT: channel_count,
        CONF_CHANNELS: channels,
    }


def gateway_schema(
    default_host=None,
    default_port=6000,
    default_send_port=6000,
    default_receive_port=6000,
    default_client_address=DEFAULT_CLIENT_ADDRESS,
    default_reconcile_interval=None,
):
    schema = {
        vol.Required(CONF_HOST, default=default_host or ""): cv.string,
        vol.Required(CONF_PORT, default=default_port): cv.port,
        vol.Optional(CONF_SEND_PORT, default=default_send_port): cv.port,
        vol.Optional(CONF_RECEIVE_PORT, default=default_receive_port): cv.port,
        vol.Required(
            CONF_CLIENT_ADDRESS, default=default_client_address
        ): cv.string,
    }
    # Only the options flow (editing an existing entry) offers this; a brand
    # new entry has no reconcile interval to edit yet.
    if default_reconcile_interval is not None:
        schema[
            vol.Optional(
                CONF_STATE_RECONCILE_INTERVAL, default=default_reconcile_interval
            )
        ] = cv.positive_int
    return vol.Schema(schema)


async def async_validate_connectivity(hass, data, probe_socket=True):
    """Validate Buspro network settings without assuming a device address.

    When an entry is already loaded it holds the receive socket; binding a
    second one on the same port would falsely fail. Callers in that situation
    pass ``probe_socket=False`` to validate host/client only.
    """
    host = data[CONF_HOST]
    send_port = data.get(CONF_SEND_PORT, data[CONF_PORT])
    receive_port = data.get(CONF_RECEIVE_PORT, data[CONF_PORT])
    client_address = validate_physical_address(data[CONF_CLIENT_ADDRESS])
    if client_address is None:
        raise InvalidClientAddress

    try:
        await hass.async_add_executor_job(socket.gethostbyname, host)
    except socket.gaierror as err:
        raise InvalidHost from err

    if not probe_socket:
        return

    # UDP has no connection handshake. Validate that the local receive socket
    # can be created without assuming a physical device exists at any address.
    from ..pybuspro.buspro import Buspro

    buspro = None
    try:
        route_ip = await hass.async_add_executor_job(
            local_ip_for_gateway, host, send_port
        )
        buspro = Buspro(
            ((host, send_port), ("", receive_port)),
            asyncio.get_running_loop(),
            client_address=tuple(
                int(part) for part in client_address.split(".")
            ),
            advertised_ip=route_ip,
        )
        await buspro.start(state_updater=False)
        if buspro.network_interface.udp_client.transport is None:
            raise CannotConnect
    except OSError as err:
        raise CannotConnect from err
    finally:
        try:
            if buspro is not None:
                await buspro.stop()
        except Exception:
            _LOGGER.debug("Failed to stop validation Buspro transport", exc_info=True)


class CannotConnect(Exception):
    """Error to indicate we cannot connect."""


class InvalidHost(Exception):
    """Error to indicate host is invalid."""


class InvalidClientAddress(Exception):
    """Error to indicate the Buspro client identity is invalid."""

