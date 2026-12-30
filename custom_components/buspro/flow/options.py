"""Options flow: gateway settings and managed device editing."""

import logging
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_ADDRESS, CONF_MODEL, CONF_NAME
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers import selector

from ..const import (
    CONF_AC_HVAC_MODES,
    CONF_CHANNEL_COUNT,
    CONF_CLIENT_ADDRESS,
    CONF_CHANNEL_NUMBER,
    CONF_CHANNELS,
    CONF_COLOR_GROUPS,
    CONF_DEVICE_TYPE,
    CONF_MAX_TEMP,
    CONF_MIN_TEMP,
    CONF_STATE_RECONCILE_INTERVAL,
    DATA_BUSPRO_CONFIG,
    DEFAULT_AC_MAX_TEMP,
    DEFAULT_AC_MIN_TEMP,
    DEFAULT_STATE_RECONCILE_INTERVAL_SECONDS,
    DEVICE_TYPE_AC,
    DEVICE_TYPE_DIMMER,
    DOMAIN,
    CONF_HOST,
    CONF_MANAGED_DEVICES,
    CONF_PORT,
    CONF_SEND_PORT,
    CONF_RECEIVE_PORT,
    DEFAULT_CLIENT_ADDRESS,
)
from ..catalog import DEVICE_CATALOG
from ..pybuspro.helpers.enums import PanelACMode
from ..managed import (
    DEVICE_TYPE_LABELS,
    build_channels,
    build_color_groups,
    format_color_groups,
    parse_color_groups,
    managed_devices,
    models_for_type,
    validate_physical_address,
    fixed_channel_count,
    removed_managed_unique_ids,
)
from ..helpers.entity import channel_number_from_unique_id, physical_address_of

from .helpers import (
    CannotConnect,
    InvalidClientAddress,
    InvalidHost,
    async_validate_connectivity,
    build_managed_device,
    channel_type_hint,
    device_type_label,
    flow_translations,
    gateway_schema,
    infer_device_type,
    pick_model,
    scan_device_label,
)

_LOGGER = logging.getLogger(__name__)
CONF_REMOVE_DEVICE = "remove_device"
_UNKNOWN_MODEL = "Unknown device"
_ALL_AC_MODE_NAMES = {mode.name for mode in PanelACMode}


class BusproOptionsFlow(config_entries.OptionsFlow):
    """Handle Buspro options."""

    def __init__(self, config_entry):
        # Keep local reference for compatibility across HA versions where
        # OptionsFlow may or may not expose/accept config_entry handling
        # in the base class.
        self._config_entry = config_entry
        self._device_type = None
        self._device_draft = None
        self._editing_address = None
        self._legacy_device = None
        self._legacy_entities = []
        self._legacy_channel_entities = {}

    async def async_step_init(self, user_input=None):
        """Show the Buspro management menu."""
        menu_options = ["gateway", "add_device", "scan_bus"]
        if managed_devices(self._config_entry) or self._registry_devices():
            menu_options.append("edit_device")
        return self.async_show_menu(step_id="init", menu_options=menu_options)

    async def async_step_scan_bus(self, user_input=None):
        """Scan the HDL bus and offer discovered devices for import."""
        if user_input is None:
            # Discard stale candidates when the user navigates back to this step.
            self.__dict__.pop("_scan_candidates", None)
        if not hasattr(self, "_scan_candidates"):
            modules = self.hass.data.get(DATA_BUSPRO_CONFIG, {}).get("entry_modules", {})
            module = modules.get(self._config_entry.entry_id)
            if module is None or module.hdl is None:
                return self.async_abort(reason="not_loaded")

            from ..bus_scanner import BusScanner
            try:
                discovered = await BusScanner(module.hdl).scan(duration=12.0)
            except Exception:
                _LOGGER.exception("Bus scan failed")
                return self.async_abort(reason="scan_failed")

            # Collect all addresses already known (managed + YAML registry + raw YAML config)
            existing: set[str] = {
                d[CONF_ADDRESS] for d in managed_devices(self._config_entry)
            }
            for dev in self._registry_devices():
                addr = self._device_address(dev)
                if addr:
                    existing.add(addr)
            # Belt-and-suspenders: also exclude YAML-configured addresses even if
            # their entities haven't been loaded into the device registry yet.
            for yaml_dev in self.hass.data.get(DATA_BUSPRO_CONFIG, {}).get("configured_devices", []):
                addr = yaml_dev.get(CONF_ADDRESS)
                if addr:
                    existing.add(addr)

            candidates = []
            for dev in discovered:
                if dev.address in existing or dev.looks_like_keypad:
                    continue
                device_type = infer_device_type(dev)
                if device_type is None:
                    continue
                model = pick_model(device_type, dev.channel_count)
                if model is None:
                    continue
                candidates.append((dev, device_type, model))

            self._scan_candidates = candidates

        candidates = self._scan_candidates
        if not candidates:
            return self.async_abort(reason="scan_no_new_devices")

        t = await flow_translations(self.hass, "selector")
        ch_fmt = "{count} ch"

        if user_input is not None:
            selected_keys = set(user_input.get("devices") or [])
            if selected_keys:
                new_devices = [
                    build_managed_device(dev, device_type, model, device_type_label(t, device_type))
                    for dev, device_type, model in candidates
                    if dev.key in selected_keys
                ]
                return self._save_devices(managed_devices(self._config_entry) + new_devices)
            return self.async_abort(reason="scan_no_new_devices")

        options = [
            selector.SelectOptionDict(
                value=dev.key,
                label=scan_device_label(dev, device_type_label(t, device_type), model, ch_fmt),
            )
            for dev, device_type, model in candidates
        ]
        return self.async_show_form(
            step_id="scan_bus",
            data_schema=vol.Schema({
                vol.Optional("devices", default=list): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=options,
                        multiple=True,
                        mode=selector.SelectSelectorMode.LIST,
                    )
                )
            }),
            description_placeholders={"count": str(len(candidates))},
        )

    async def async_step_gateway(self, user_input=None):
        """Update gateway network settings."""
        errors = {}
        current = {**self._config_entry.data, **self._config_entry.options}
        default_host = current.get(CONF_HOST, "")
        default_port = current.get(CONF_PORT, 6000)
        default_send_port = current.get(CONF_SEND_PORT, default_port)
        default_receive_port = current.get(CONF_RECEIVE_PORT, default_port)
        default_client_address = current.get(
            CONF_CLIENT_ADDRESS, DEFAULT_CLIENT_ADDRESS
        )
        default_reconcile_interval = current.get(
            CONF_STATE_RECONCILE_INTERVAL, DEFAULT_STATE_RECONCILE_INTERVAL_SECONDS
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
                reconcile_interval = user_input.get(
                    CONF_STATE_RECONCILE_INTERVAL, default_reconcile_interval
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
                    errors["base"] = "invalid_host"
                if client_address is None:
                    errors[CONF_CLIENT_ADDRESS] = "invalid_client_address"
                if not errors:
                    try:
                        await async_validate_connectivity(
                            self.hass,
                            data,
                            probe_socket=self._config_entry.state
                            != config_entries.ConfigEntryState.LOADED,
                        )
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
                    entry = self._config_entry
                    new_data = {**entry.data, **data}
                    network_keys = {
                        CONF_HOST, CONF_PORT, CONF_SEND_PORT,
                        CONF_RECEIVE_PORT, CONF_CLIENT_ADDRESS,
                    }
                    clean_options = {
                        k: v for k, v in entry.options.items()
                        if k not in network_keys
                    }
                    clean_options[CONF_STATE_RECONCILE_INTERVAL] = reconcile_interval
                    self.hass.config_entries.async_update_entry(
                        entry, data=new_data, title=f"Buspro ({host})",
                        options=clean_options,
                    )
                    return self.async_create_entry(title="", data=clean_options)

            return self.async_show_form(
                step_id="gateway",
                data_schema=gateway_schema(
                    default_host,
                    default_port,
                    default_send_port,
                    default_receive_port,
                    default_client_address,
                    default_reconcile_interval,
                ),
                errors=errors,
            )
        except Exception:  # pragma: no cover - last-resort guard for HA UI stability
            _LOGGER.exception("Failed to render Buspro options step")
            return self.async_show_form(
                step_id="gateway",
                data_schema=gateway_schema(
                    default_host,
                    default_port,
                    default_send_port,
                    default_receive_port,
                    default_client_address,
                    default_reconcile_interval,
                ),
                errors={"base": "unknown"},
            )

    async def async_step_add_device(self, user_input=None):
        """Select the type of device to add."""
        if user_input is not None:
            self._device_type = user_input[CONF_DEVICE_TYPE]
            self._device_draft = None
            self._editing_address = None
            return await self.async_step_device_details()

        return self.async_show_form(
            step_id="add_device",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_DEVICE_TYPE): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=list(DEVICE_TYPE_LABELS.keys()),
                            translation_key="device_type",
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    )
                }
            ),
        )

    async def async_step_device_details(self, user_input=None):
        """Configure device identity and channel count."""
        errors = {}
        draft = self._device_draft or {}
        device_type = self._device_type or draft.get(CONF_DEVICE_TYPE)
        models = models_for_type(device_type)
        ac_capable = device_type == DEVICE_TYPE_AC

        if user_input is not None:
            if self._editing_address and user_input.get(CONF_REMOVE_DEVICE):
                devices = [
                    item
                    for item in managed_devices(self._config_entry)
                    if item[CONF_ADDRESS] != self._editing_address
                ]
                return self._save_devices(devices)

            address = validate_physical_address(user_input[CONF_ADDRESS])
            if address is None:
                errors[CONF_ADDRESS] = "invalid_address"
            elif self._address_in_use(address):
                errors[CONF_ADDRESS] = "address_in_use"

            model = user_input[CONF_MODEL]
            if model not in models:
                errors[CONF_MODEL] = "unsupported_model"
            if not user_input[CONF_NAME].strip():
                errors[CONF_NAME] = "name_required"

            if not errors:
                spec = DEVICE_CATALOG[model]
                channel_count = len(spec.get("capabilities", ()))
                if "capabilities" not in spec:
                    channel_count = fixed_channel_count(DEVICE_CATALOG, model)
                    if channel_count is None:
                        channel_count = int(user_input[CONF_CHANNEL_COUNT])
                        if not 1 <= channel_count <= int(spec["channels"]):
                            errors[CONF_CHANNEL_COUNT] = "invalid_channel_count"

            if not errors:
                self._device_draft = {
                    CONF_ADDRESS: address,
                    CONF_NAME: user_input[CONF_NAME].strip(),
                    CONF_MODEL: model,
                    CONF_DEVICE_TYPE: device_type,
                    CONF_CHANNEL_COUNT: channel_count,
                    CONF_CHANNELS: draft.get(CONF_CHANNELS, []),
                }
                if draft.get(CONF_COLOR_GROUPS):
                    self._device_draft[CONF_COLOR_GROUPS] = draft[CONF_COLOR_GROUPS]
                if ac_capable:
                    # Storing "every mode" (an empty selection, which would
                    # otherwise leave the unit with no mode but Off, counts
                    # as the same thing) is identical to leaving this unset.
                    selected_modes = set(user_input.get(CONF_AC_HVAC_MODES) or ())
                    if selected_modes and selected_modes != _ALL_AC_MODE_NAMES:
                        self._device_draft[CONF_AC_HVAC_MODES] = sorted(
                            selected_modes, key=lambda name: PanelACMode[name].value
                        )
                    self._device_draft[CONF_MIN_TEMP] = user_input.get(
                        CONF_MIN_TEMP, DEFAULT_AC_MIN_TEMP
                    )
                    self._device_draft[CONF_MAX_TEMP] = user_input.get(
                        CONF_MAX_TEMP, DEFAULT_AC_MAX_TEMP
                    )
                return await self.async_step_device_channels()

        form_values = user_input or draft
        default_model = form_values.get(CONF_MODEL, models[0])
        if default_model not in models:
            default_model = models[0]
        spec = DEVICE_CATALOG[default_model]
        t = await flow_translations(self.hass, "selector")
        schema = {
            vol.Required(
                CONF_NAME,
                default=form_values.get(
                    CONF_NAME, device_type_label(t, device_type)
                ),
            ): selector.TextSelector(),
            vol.Required(
                CONF_ADDRESS, default=form_values.get(CONF_ADDRESS, "")
            ): selector.TextSelector(),
            vol.Required(CONF_MODEL, default=default_model): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=models,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
        }
        if (
            "capabilities" not in spec
            and fixed_channel_count(DEVICE_CATALOG, default_model) is None
        ):
            schema[
                vol.Required(
                    CONF_CHANNEL_COUNT,
                    default=int(
                        form_values.get(CONF_CHANNEL_COUNT, spec["channels"])
                    ),
                )
            ] = selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1,
                    max=max(
                        int(DEVICE_CATALOG[candidate]["channels"])
                        for candidate in models
                    ),
                    step=1,
                    mode=selector.NumberSelectorMode.BOX,
                )
            )
        if ac_capable:
            schema[
                vol.Optional(
                    CONF_AC_HVAC_MODES,
                    default=form_values.get(
                        CONF_AC_HVAC_MODES, [mode.name for mode in PanelACMode]
                    ),
                )
            ] = selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[mode.name for mode in PanelACMode],
                    multiple=True,
                    translation_key="ac_hvac_mode",
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            )
            schema[
                vol.Optional(
                    CONF_MIN_TEMP,
                    default=form_values.get(CONF_MIN_TEMP, DEFAULT_AC_MIN_TEMP),
                )
            ] = selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=-20, max=60, step=1, mode=selector.NumberSelectorMode.BOX
                )
            )
            schema[
                vol.Optional(
                    CONF_MAX_TEMP,
                    default=form_values.get(CONF_MAX_TEMP, DEFAULT_AC_MAX_TEMP),
                )
            ] = selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=-20, max=60, step=1, mode=selector.NumberSelectorMode.BOX
                )
            )
        if self._editing_address is not None:
            schema[vol.Optional(CONF_REMOVE_DEVICE, default=False)] = (
                selector.BooleanSelector()
            )

        return self.async_show_form(
            step_id="device_details",
            data_schema=vol.Schema(schema),
            errors=errors,
        )

    async def async_step_device_channels(self, user_input=None):
        """Configure the user-visible name of each channel or capability."""
        draft = self._device_draft
        spec = DEVICE_CATALOG[draft[CONF_MODEL]]
        if "capabilities" in spec:
            channel_keys = list(spec["capabilities"])
        else:
            channel_keys = list(range(1, draft[CONF_CHANNEL_COUNT] + 1))

        existing = {
            channel[CONF_CHANNEL_NUMBER]: channel
            for channel in draft.get(CONF_CHANNELS, [])
        }
        # Plain dimmers can drive an RGB / RGBW strip from 3-4 channels.
        colour_capable = (
            draft[CONF_DEVICE_TYPE] == DEVICE_TYPE_DIMMER
            and "capabilities" not in spec
            and len(channel_keys) >= 3
        )
        errors = {}
        color_groups = None
        if user_input is not None and colour_capable:
            try:
                color_groups = parse_color_groups(
                    user_input.get(CONF_COLOR_GROUPS, ""), len(channel_keys)
                )
            except ValueError:
                errors[CONF_COLOR_GROUPS] = "invalid_color_groups"
        if user_input is not None and not errors:
            names = {
                key: user_input[f"channel_{key}"].strip() for key in channel_keys
            }
            draft[CONF_CHANNELS] = build_channels(
                draft[CONF_ADDRESS],
                draft[CONF_DEVICE_TYPE],
                draft[CONF_NAME],
                channel_keys,
                names,
                existing,
                spec.get("channel_types"),
            )
            if color_groups:
                draft[CONF_COLOR_GROUPS] = build_color_groups(
                    DOMAIN,
                    draft[CONF_ADDRESS],
                    draft[CONF_NAME],
                    color_groups,
                    draft.get(CONF_COLOR_GROUPS),
                )
            else:
                draft.pop(CONF_COLOR_GROUPS, None)
            devices = managed_devices(self._config_entry)
            if self._editing_address is None:
                devices.append(draft)
            else:
                devices = [
                    draft if item[CONF_ADDRESS] == self._editing_address else item
                    for item in devices
                ]
            return self._save_devices(devices)

        schema = {}
        for key in channel_keys:
            current = existing.get(key, {})
            default = current.get(CONF_NAME, "")
            if user_input is not None:
                default = user_input.get(f"channel_{key}", default)
            if not current and isinstance(key, str):
                default = (
                    f"{draft[CONF_NAME]} "
                    f"{str(key).replace('_', ' ').title()}"
                )
            schema[vol.Optional(f"channel_{key}", default=default)] = (
                selector.TextSelector()
            )
        if colour_capable:
            current_groups = format_color_groups(draft.get(CONF_COLOR_GROUPS, ()))
            if user_input is not None:
                current_groups = user_input.get(CONF_COLOR_GROUPS, current_groups)
            schema[
                vol.Optional(CONF_COLOR_GROUPS, default=current_groups)
            ] = selector.TextSelector()
        t = await flow_translations(self.hass, "selector")
        return self.async_show_form(
            step_id="device_channels",
            data_schema=vol.Schema(schema),
            errors=errors,
            description_placeholders={
                "device_name": draft[CONF_NAME],
                "channel_hint": channel_type_hint(
                    t, channel_keys, spec.get("channel_types")
                ),
            },
        )

    async def async_step_edit_device(self, user_input=None):
        """Select an existing managed or legacy device to edit."""
        choices = []
        for device in managed_devices(self._config_entry):
            choices.append(
                selector.SelectOptionDict(
                    value=f"managed:{device[CONF_ADDRESS]}",
                    label=f"{device[CONF_NAME]} ({device[CONF_ADDRESS]})",
                )
            )
        for device in self._registry_devices():
            address = self._device_address(device)
            if any(choice["value"] == f"managed:{address}" for choice in choices):
                continue
            choices.append(
                selector.SelectOptionDict(
                    value=f"registry:{device.id}",
                    label=f"{device.name_by_user or device.name or address} ({address})",
                )
            )

        if user_input is not None:
            selection = user_input["device"]
            source, identifier = selection.split(":", 1)
            if source == "managed":
                device = next(
                    item
                    for item in managed_devices(self._config_entry)
                    if item[CONF_ADDRESS] == identifier
                )
                self._device_draft = device
                self._device_type = device[CONF_DEVICE_TYPE]
                self._editing_address = identifier
                return await self.async_step_device_details()

            registry = dr.async_get(self.hass)
            self._legacy_device = registry.async_get(identifier)
            entity_registry = er.async_get(self.hass)
            self._legacy_entities = sorted(
                (
                    entry
                    for entry in entity_registry.entities.values()
                    if entry.device_id == identifier
                ),
                key=lambda entry: entry.entity_id,
            )
            address = self._device_address(self._legacy_device)
            self._legacy_channel_entities = {
                channel: entry
                for entry in self._legacy_entities
                if (
                    channel := channel_number_from_unique_id(
                        entry.unique_id, address
                    )
                )
                is not None
            }
            return await self.async_step_edit_legacy_device()

        return self.async_show_form(
            step_id="edit_device",
            data_schema=vol.Schema(
                {
                    vol.Required("device"): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=choices,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    )
                }
            ),
        )

    async def async_step_edit_legacy_device(self, user_input=None):
        """Edit display names of a device still defined through YAML."""
        if user_input is not None:
            device_registry = dr.async_get(self.hass)
            updated_device = device_registry.async_get_or_create(
                config_entry_id=self._config_entry.entry_id,
                identifiers=self._legacy_device.identifiers,
                connections=self._legacy_device.connections,
                manufacturer=self._legacy_device.manufacturer or "HDL",
                model=user_input[CONF_MODEL],
                name=self._legacy_device.name
                or self._device_address(self._legacy_device),
                serial_number=self._device_address(self._legacy_device),
            )
            self._legacy_device = device_registry.async_update_device(
                updated_device.id,
                name_by_user=user_input[CONF_NAME].strip(),
            )
            entity_registry = er.async_get(self.hass)
            channel_entity_ids = {
                entry.entity_id for entry in self._legacy_channel_entities.values()
            }
            for channel, entry in self._legacy_channel_entities.items():
                entity_registry.async_update_entity(
                    entry.entity_id,
                    name=user_input[f"channel_{channel}"].strip(),
                )
            for entry in self._legacy_entities:
                if entry.entity_id in channel_entity_ids:
                    continue
                entity_registry.async_update_entity(
                    entry.entity_id, name=user_input[entry.entity_id].strip()
                )

            return self.async_create_entry(
                title="", data=dict(self._config_entry.options)
            )

        current_model = self._legacy_device.model or _UNKNOWN_MODEL
        current_spec = DEVICE_CATALOG.get(current_model, {})
        device_type = current_spec.get(CONF_DEVICE_TYPE)
        model_options = (
            models_for_type(device_type) if device_type is not None else []
        )
        if current_model not in model_options:
            model_options.append(current_model)
        schema = {
            vol.Required(
                CONF_NAME,
                default=self._legacy_device.name_by_user
                or self._legacy_device.name
                or self._device_address(self._legacy_device),
            ): selector.TextSelector(),
            vol.Required(CONF_MODEL, default=current_model): (
                selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=model_options,
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                )
            ),
        }
        channel_entity_ids = {
            entry.entity_id for entry in self._legacy_channel_entities.values()
        }
        for channel, entry in sorted(self._legacy_channel_entities.items()):
            schema[
                vol.Required(
                    f"channel_{channel}",
                    default=entry.name or entry.original_name or entry.entity_id,
                )
            ] = selector.TextSelector()
        for entry in self._legacy_entities:
            if entry.entity_id in channel_entity_ids:
                continue
            schema[
                vol.Required(
                    entry.entity_id,
                    default=entry.name or entry.original_name or entry.entity_id,
                )
            ] = selector.TextSelector()
        return self.async_show_form(
            step_id="edit_legacy_device",
            data_schema=vol.Schema(schema),
        )

    def _address_in_use(self, address):
        if address == self._editing_address:
            return False
        if any(
            self._device_address(device) == address
            for device in self._registry_devices()
        ):
            return True
        return any(
            item[CONF_ADDRESS] == address
            for item in managed_devices(self._config_entry)
        )

    def _registry_devices(self):
        registry = dr.async_get(self.hass)
        return sorted(
            (
                device
                for device in registry.devices
                if self._device_address(device) is not None
                # Any buspro-domain identifier already implies this entry's
                # ownership check would have passed too (every device this
                # integration creates carries one); dropped the redundant
                # (and deprecated) `config_entries` membership check.
                and any(
                    len(identifier) >= 1 and identifier[0] == DOMAIN
                    for identifier in device.identifiers
                )
            ),
            key=lambda device: tuple(
                int(part) for part in self._device_address(device).split(".")
            ),
        )

    @staticmethod
    def _device_address(device):
        """The device's physical subnet.device address.

        A device_group entry's identifier carries a "-{group}" suffix
        (see managed_device_info); stripped here so address-in-use checks,
        the sort key below, and the edit-device UI all see the real
        address regardless of whether this device was split into groups.
        """
        for identifier in device.identifiers:
            if len(identifier) >= 2 and identifier[0] == DOMAIN:
                return physical_address_of(identifier[1])
        return None

    def _save_devices(self, devices):
        old_devices = managed_devices(self._config_entry)
        removed_unique_ids = removed_managed_unique_ids(old_devices, devices)
        entity_registry = er.async_get(self.hass)
        for entry in list(entity_registry.entities.values()):
            if (
                entry.platform == DOMAIN
                and entry.config_entry_id == self._config_entry.entry_id
                and entry.unique_id in removed_unique_ids
            ):
                entity_registry.async_remove(entry.entity_id)

        old_addresses = {device[CONF_ADDRESS] for device in old_devices}
        active_addresses = {device[CONF_ADDRESS] for device in devices}
        device_registry = dr.async_get(self.hass)
        for address in old_addresses - active_addresses:
            matches = device_registry.async_get_devices(
                identifiers={(DOMAIN, address)}, config_entry_id=None
            )
            device = matches[0] if matches else None
            if device is None:
                continue
            for entry in list(entity_registry.entities.values()):
                if (
                    entry.device_id == device.id
                    and entry.platform == DOMAIN
                    and entry.config_entry_id == self._config_entry.entry_id
                ):
                    entity_registry.async_remove(entry.entity_id)
            if not any(
                entry.device_id == device.id
                for entry in entity_registry.entities.values()
            ):
                device_registry.async_remove_device(device.id)

        options = dict(self._config_entry.options)
        options[CONF_MANAGED_DEVICES] = devices
        return self.async_create_entry(title="", data=options)
