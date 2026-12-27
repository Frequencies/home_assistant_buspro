"""Config flow: gateway discovery, manual setup and reconfigure."""

import logging
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_CLIENT_ADDRESS,
    DOMAIN,
    CONF_HOST,
    CONF_MANAGED_DEVICES,
    CONF_PORT,
    CONF_SEND_PORT,
    CONF_RECEIVE_PORT,
    DEFAULT_CLIENT_ADDRESS,
)
from .managed import (
    validate_physical_address,
)

from .flow.helpers import (
    CannotConnect,
    InvalidClientAddress,
    InvalidHost,
    async_validate_connectivity,
    flow_translations,
    gateway_schema,
    translate,
)
from .flow.options import BusproOptionsFlow

_LOGGER = logging.getLogger(__name__)
_MANUAL_ENTRY = "__manual__"


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return BusproOptionsFlow(config_entry)

    async def async_step_user(self, user_input=None):
        """Discover gateways on the LAN and let the user pick one or enter manually."""
        if not hasattr(self, "_discovered_gateways"):
            from .gateway_discovery import async_discover_gateways
            try:
                self._discovered_gateways = await async_discover_gateways(self.hass)
            except Exception:  # noqa: BLE001
                _LOGGER.debug("Gateway discovery failed", exc_info=True)
                self._discovered_gateways = []

        if not self._discovered_gateways:
            return await self.async_step_manual()

        if user_input is not None:
            selected = user_input.get("gateway", _MANUAL_ENTRY)
            if selected != _MANUAL_ENTRY:
                self._prefill_host = selected
            return await self.async_step_manual()

        t = await flow_translations(self.hass, "selector")
        manual_label = translate(t, "selector.gateway_selection.options.manual", "Enter IP manually")
        options = [
            selector.SelectOptionDict(value=gw.ip, label=gw.label)
            for gw in self._discovered_gateways
        ]
        options.append(
            selector.SelectOptionDict(value=_MANUAL_ENTRY, label=manual_label)
        )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        "gateway", default=self._discovered_gateways[0].ip
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=options,
                            mode=selector.SelectSelectorMode.LIST,
                        )
                    )
                }
            ),
            description_placeholders={
                "count": str(len(self._discovered_gateways))
            },
        )

    async def async_step_manual(self, user_input=None):
        """Handle manual gateway address entry."""
        errors = {}
        prefill_host = getattr(self, "_prefill_host", "")
        try:
            if user_input is not None:
                host = user_input[CONF_HOST].strip()
                if not host:
                    errors["base"] = "invalid_host"
                port = user_input[CONF_PORT]
                send_port = user_input.get(CONF_SEND_PORT, port)
                receive_port = user_input.get(CONF_RECEIVE_PORT, port)
                client_address = validate_physical_address(
                    user_input[CONF_CLIENT_ADDRESS]
                )
                if client_address is None:
                    errors[CONF_CLIENT_ADDRESS] = "invalid_client_address"

                data = {
                    CONF_HOST: host,
                    CONF_PORT: port,
                    CONF_SEND_PORT: send_port,
                    CONF_RECEIVE_PORT: receive_port,
                    CONF_CLIENT_ADDRESS: client_address
                    or user_input[CONF_CLIENT_ADDRESS],
                }

                if not errors:
                    try:
                        await async_validate_connectivity(self.hass, data)
                    except CannotConnect:
                        errors["base"] = "cannot_connect"
                    except InvalidHost:
                        errors["base"] = "invalid_host"
                    except InvalidClientAddress:
                        errors[CONF_CLIENT_ADDRESS] = "invalid_client_address"
                    except Exception:  # pragma: no cover - unexpected
                        _LOGGER.exception("Unexpected exception")
                        errors["base"] = "unknown"

                if not errors:
                    await self.async_set_unique_id(f"{host.lower()}:{port}")
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(title=f"Buspro ({host})", data=data)

            default_port = user_input.get(CONF_PORT, 6000) if user_input else 6000
            return self.async_show_form(
                step_id="manual",
                data_schema=gateway_schema(
                    default_host=user_input.get(CONF_HOST, prefill_host) if user_input else prefill_host,
                    default_port=default_port,
                    default_send_port=user_input.get(CONF_SEND_PORT, default_port) if user_input else default_port,
                    default_receive_port=user_input.get(CONF_RECEIVE_PORT, default_port) if user_input else default_port,
                    default_client_address=user_input.get(CONF_CLIENT_ADDRESS, DEFAULT_CLIENT_ADDRESS) if user_input else DEFAULT_CLIENT_ADDRESS,
                ),
                errors=errors,
            )
        except Exception:  # pragma: no cover - last-resort guard for HA UI stability
            _LOGGER.exception("Failed to render Buspro manual config step")
            return self.async_show_form(
                step_id="manual",
                data_schema=gateway_schema(default_host=prefill_host),
                errors={"base": "unknown"},
            )

    async def async_step_reconfigure(self, user_input=None):
        """Handle reconfiguration of an existing entry."""
        entry_id = self.context.get("entry_id")
        entry = self.hass.config_entries.async_get_entry(entry_id) if entry_id else None
        if entry is None:
            return self.async_abort(reason="reconfigure_not_supported")

        current = {**entry.data, **entry.options}
        default_host = current.get(CONF_HOST, "")
        default_port = current.get(CONF_PORT, 6000)
        default_send_port = current.get(CONF_SEND_PORT, default_port)
        default_receive_port = current.get(CONF_RECEIVE_PORT, default_port)
        default_client_address = current.get(
            CONF_CLIENT_ADDRESS, DEFAULT_CLIENT_ADDRESS
        )

        try:
            if user_input is not None:
                host = user_input[CONF_HOST].strip()
                port = user_input[CONF_PORT]
                send_port = user_input.get(CONF_SEND_PORT, port)
                receive_port = user_input.get(CONF_RECEIVE_PORT, port)
                client_address = validate_physical_address(
                    user_input[CONF_CLIENT_ADDRESS]
                )

                data = {
                    CONF_HOST: host,
                    CONF_PORT: port,
                    CONF_SEND_PORT: send_port,
                    CONF_RECEIVE_PORT: receive_port,
                    CONF_CLIENT_ADDRESS: client_address
                    or user_input[CONF_CLIENT_ADDRESS],
                }

                if not host:
                    return self.async_show_form(
                        step_id="reconfigure",
                        data_schema=gateway_schema(
                            host, port, send_port, receive_port,
                            user_input[CONF_CLIENT_ADDRESS],
                        ),
                        errors={"base": "invalid_host"},
                    )
                if client_address is None:
                    return self.async_show_form(
                        step_id="reconfigure",
                        data_schema=gateway_schema(
                            host, port, send_port, receive_port,
                            user_input[CONF_CLIENT_ADDRESS],
                        ),
                        errors={CONF_CLIENT_ADDRESS: "invalid_client_address"},
                    )

                try:
                    # Skip UDP socket probe when entry is loaded — binding the
                    # same receive port twice would fail, but host/client validation
                    # is always safe and useful to run.
                    await async_validate_connectivity(
                        self.hass,
                        data,
                        probe_socket=entry.state
                        != config_entries.ConfigEntryState.LOADED,
                    )
                except CannotConnect:
                    return self.async_show_form(
                        step_id="reconfigure",
                        data_schema=gateway_schema(
                            host, port, send_port, receive_port, client_address
                        ),
                        errors={"base": "cannot_connect"},
                    )
                except InvalidHost:
                    return self.async_show_form(
                        step_id="reconfigure",
                        data_schema=gateway_schema(
                            host, port, send_port, receive_port, client_address
                        ),
                        errors={"base": "invalid_host"},
                    )
                except InvalidClientAddress:
                    return self.async_show_form(
                        step_id="reconfigure",
                        data_schema=gateway_schema(
                            host, port, send_port, receive_port, client_address
                        ),
                        errors={CONF_CLIENT_ADDRESS: "invalid_client_address"},
                    )
                except Exception:  # pragma: no cover - unexpected
                    _LOGGER.exception("Unexpected exception")
                    return self.async_show_form(
                        step_id="reconfigure",
                        data_schema=gateway_schema(
                            host, port, send_port, receive_port, client_address
                        ),
                        errors={"base": "unknown"},
                    )

                preserved_options = {
                    key: value
                    for key, value in entry.options.items()
                    if key == CONF_MANAGED_DEVICES
                }
                new_unique_id = f"{host.lower()}:{port}"
                if entry.unique_id != new_unique_id:
                    await self.async_set_unique_id(new_unique_id)
                    self._abort_if_unique_id_configured()
                self.hass.config_entries.async_update_entry(
                    entry,
                    title=f"Buspro ({host})",
                    unique_id=new_unique_id,
                    data=data,
                    options=preserved_options,
                )
                await self.hass.config_entries.async_reload(entry.entry_id)
                return self.async_abort(reason="reconfigure_successful")

            return self.async_show_form(
                step_id="reconfigure",
                data_schema=gateway_schema(
                    default_host,
                    default_port,
                    default_send_port,
                    default_receive_port,
                    default_client_address,
                ),
            )
        except Exception:  # pragma: no cover - last-resort guard for HA UI stability
            _LOGGER.exception("Failed to render Buspro reconfigure step")
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=gateway_schema(
                    default_host,
                    default_port,
                    default_send_port,
                    default_receive_port,
                    default_client_address,
                ),
                errors={"base": "unknown"},
            )

