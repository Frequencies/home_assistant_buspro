"""Runtime state of one Buspro gateway connection."""

import asyncio
import logging
from datetime import timedelta

from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import HomeAssistant

from . import services
from .const import DEFAULT_STATE_RECONCILE_INTERVAL_SECONDS
from .helpers.network import (
    broadcast_addresses_of,
    gateway_source_ips,
    local_ip_for_gateway,
)

_LOGGER = logging.getLogger(__name__)


class BusproModule:
    """Representation of Buspro Object."""

    def __init__(
        self,
        hass,
        host,
        port,
        send_port=None,
        receive_port=None,
        client_address=None,
        state_reconcile_interval_seconds=DEFAULT_STATE_RECONCILE_INTERVAL_SECONDS,
    ):
        """Initialize of Buspro module."""
        self.hass = hass
        self.connected = False
        self.hdl = None
        # Safety-net re-poll interval for push-based entities (light/switch/
        # cover/climate); user-configurable via the gateway options step.
        self.state_reconcile_interval = timedelta(
            seconds=float(state_reconcile_interval_seconds)
        )
        if send_port is None:
            send_port = port
        if receive_port is None:
            receive_port = port
        self.gateway_address_send_receive = ((host, send_port), ('', receive_port))
        self._gateway_host = host
        self._gateway_port = send_port
        if client_address is None:
            raise ValueError("Buspro client_address is required")
        self._client_address = tuple(client_address)
        self._stop_listener = None
        self._sensor_devices = {}
        self._dimmer_diagnostics = {}
        self._sensor_settings = {}
        self._dimmer_settings = {}
        self._panel_settings = {}
        self._granite_settings = {}
        self._logic_controllers = {}
        self._diagnostics = None  # Initialize diagnostics
        self.init_hdl()

    def get_sensor(
        self,
        device_address,
        *,
        profile=None,
        universal_switch_number=None,
        channel_number=None,
        switch_number=None,
        motion_uv_switch=None,
        name="",
    ):
        """Return one shared protocol object for a physical sensor endpoint."""
        from .pybuspro.devices import Sensor

        protocol_profile = None if profile in (None, "12in1", "sensor_status") else profile
        key = (
            tuple(device_address),
            protocol_profile,
            universal_switch_number,
            channel_number,
            switch_number,
        )
        if key not in self._sensor_devices:
            self._sensor_devices[key] = Sensor(
                self.hdl,
                tuple(device_address),
                universal_switch_number=universal_switch_number,
                channel_number=channel_number,
                device=protocol_profile,
                switch_number=switch_number,
                motion_uv_switch=motion_uv_switch,
                name=name,
            )
        sensor = self._sensor_devices[key]
        # motion_uv_switch is not part of the key: it enables an extra
        # real-time source on the same endpoint, so a caller that knows it
        # (catalog-driven setup) must be able to enable it on an object that
        # an earlier caller (e.g. legacy YAML) created without it.
        if motion_uv_switch is not None:
            if sensor.motion_uv_switch is None:
                sensor.motion_uv_switch = motion_uv_switch
            elif sensor.motion_uv_switch != motion_uv_switch:
                _LOGGER.warning(
                    "Sensor %s already tracks motion UV switch %s; ignoring %s",
                    tuple(device_address),
                    sensor.motion_uv_switch,
                    motion_uv_switch,
                )
        return sensor

    def get_dimmer_diagnostics(self, device_address, channel_count=6):
        """Return shared diagnostics for a physical dimmer."""
        from .pybuspro.devices import DimmerDiagnostics

        key = tuple(device_address)
        if key not in self._dimmer_diagnostics:
            self._dimmer_diagnostics[key] = DimmerDiagnostics(
                self.hdl,
                key,
                channel_count,
                # The settings object owns the limit blocks; the legacy
                # untyped limit read would only confuse it.
                read_limits=key not in self._dimmer_settings,
            )
        return self._dimmer_diagnostics[key]

    def get_dimmer_settings(self, device_address, channel_count, blocks=None):
        """Return the shared per-channel configuration of a dimmer."""
        from .pybuspro.devices import DimmerSettings

        key = tuple(device_address)
        if key not in self._dimmer_settings:
            self._dimmer_settings[key] = DimmerSettings(
                self.hdl, key, channel_count, blocks
            )
            diagnostics = self._dimmer_diagnostics.get(key)
            if diagnostics is not None:
                diagnostics.read_limits = False
        return self._dimmer_settings[key]

    def get_sensor_settings(self, device_address, write_flag=0):
        """Return the shared configuration reader/writer for a multisensor."""
        from .pybuspro.devices import SensorSettings

        key = tuple(device_address)
        if key not in self._sensor_settings:
            self._sensor_settings[key] = SensorSettings(
                self.hdl, key, write_flag=write_flag
            )
        return self._sensor_settings[key]

    def get_panel_settings(self, device_address, button_count=2):
        """Return the shared configuration reader/writer for a smart panel."""
        from .pybuspro.devices import PanelSettings

        key = tuple(device_address)
        if key not in self._panel_settings:
            self._panel_settings[key] = PanelSettings(
                self.hdl, key, button_count=button_count
            )
        return self._panel_settings[key]

    def get_granite_settings(self, device_address):
        """Return the shared configuration reader/writer for a Granite panel."""
        from .pybuspro.devices import GraniteSettings

        key = tuple(device_address)
        if key not in self._granite_settings:
            self._granite_settings[key] = GraniteSettings(self.hdl, key)
        return self._granite_settings[key]

    def find_panel_settings(self, device_address):
        """The panel settings object for an address, or None if it has none."""
        return self._panel_settings.get(tuple(device_address))

    def get_logic_controller(self, device_address):
        """Return shared diagnostics for a physical logic controller."""
        from .pybuspro.devices import LogicControllerDiagnostics

        key = tuple(device_address)
        if key not in self._logic_controllers:
            self._logic_controllers[key] = LogicControllerDiagnostics(
                self.hdl, key
            )
        return self._logic_controllers[key]

    def init_hdl(self):
        """Initialize of Buspro object with diagnostics."""
        # noinspection PyUnresolvedReferences
        from .pybuspro.buspro import Buspro
        from .pybuspro.diagnostics import (
            DiagnosticCapture,
            RelayDecoder,
            DimmerDecoder,
            ClimateDecoder,
            SensorDecoder,
            CoverDecoder,
            LogicControllerDecoder,
        )

        self.hdl = Buspro(
            self.gateway_address_send_receive,
            asyncio.get_running_loop(),
            client_address=self._client_address,
        )

        # Initialize diagnostic system
        self._diagnostics = DiagnosticCapture(
            max_records=5000,
            address_aliases={},
        )

        # Register all decoders
        self._diagnostics.register_decoder("relay", RelayDecoder())
        self._diagnostics.register_decoder("dimmer", DimmerDecoder())
        self._diagnostics.register_decoder("climate", ClimateDecoder())
        self._diagnostics.register_decoder("sensor", SensorDecoder())
        self._diagnostics.register_decoder("cover", CoverDecoder())
        self._diagnostics.register_decoder("logic_controller", LogicControllerDecoder())

        # Attach to buspro instance
        self.hdl.set_diagnostics(self._diagnostics)
        # self.hdl.register_telegram_received_all_messages_cb(self.telegram_received_cb)

    def get_diagnostics(self):
        """Return diagnostic capture instance."""
        return self._diagnostics

    @property
    def gateway_host(self):
        """Host the gateway was configured with (a service `gateway` value)."""
        return self._gateway_host

    async def _gateway_source_ips(self):
        """IPs this gateway's telegrams come from; None accepts every sender."""
        broadcasts = set()
        try:
            from homeassistant.components import network

            broadcasts = broadcast_addresses_of(
                await network.async_get_adapters(self.hass)
            )
        except Exception:  # noqa: BLE001 - filtering is best effort
            _LOGGER.debug("Could not read network adapters", exc_info=True)
        allowed = await self.hass.async_add_executor_job(
            gateway_source_ips, self._gateway_host, broadcasts
        )
        if allowed is None:
            _LOGGER.debug(
                "Gateway %s is a broadcast or unresolved address; "
                "accepting telegrams from every sender",
                self._gateway_host,
            )
        return allowed

    async def start(self):
        """Start Buspro object. Connect to tunneling device."""
        self.hdl.advertised_ip = await self.hass.async_add_executor_job(
            local_ip_for_gateway, self._gateway_host, self._gateway_port
        )
        self.hdl.allowed_source_ips = await self._gateway_source_ips()
        await self.hdl.start(state_updater=False)
        self._stop_listener = self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, self.stop)
        self.connected = True

    # noinspection PyUnusedLocal
    async def stop(self, event):
        """Stop Buspro object. Disconnect from tunneling device.

        Reached two ways: called directly with ``event=None`` (entry
        unload/reload) or as the ``EVENT_HOMEASSISTANT_STOP`` listener
        itself. The event bus already removes a one-time listener from
        its own list before invoking it, so unsubscribing again here on
        that path would remove it a second time; only the direct call
        still needs to.
        """
        if event is None and self._stop_listener is not None:
            self._stop_listener()
        self._stop_listener = None
        # A single failing close() must not leave the remaining devices attached
        # or, worse, skip the gateway shutdown and leak the UDP socket.
        try:
            for collection in (
                self._sensor_devices,
                self._dimmer_diagnostics,
                self._sensor_settings,
                self._dimmer_settings,
                self._panel_settings,
                self._granite_settings,
                self._logic_controllers,
            ):
                for device in collection.values():
                    try:
                        device.close()
                    except Exception:
                        _LOGGER.exception("Error closing Buspro device on stop")
                collection.clear()
        finally:
            await self.hdl.stop()
            self.connected = False

    def register_services(self, force=False):
        """Register the Buspro services bound to this module."""
        services.register_services(self.hass, self, force=force)

    @staticmethod
    def unregister_services(hass: HomeAssistant):
        services.unregister_services(hass)
