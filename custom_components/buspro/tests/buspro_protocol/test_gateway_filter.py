"""Telegram routing: sender-only dispatch, gateway IP filter, relay de-duplication."""

import asyncio
import importlib.util
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[2]))

from pybuspro.buspro import Buspro  # noqa: E402
from pybuspro.core.telegram import Telegram  # noqa: E402
from pybuspro.devices.light import Light  # noqa: E402
from pybuspro.helpers.enums import OperateCode  # noqa: E402

# helpers/__init__ imports Home Assistant; load the plain module directly.
_spec = importlib.util.spec_from_file_location(
    "buspro_network", Path(__file__).parents[2] / "helpers" / "network.py"
)
network = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(network)

PANEL = (1, 30)   # e.g. a wireless panel with its own relay, configured in HA
RELAY = (1, 20)
GATEWAY_IP = "192.168.1.50"


CLIENT = (1, 254)


class _Network:
    async def send_telegram(self, telegram):
        pass


class FakeBus(Buspro):
    """The real dispatcher with an in-memory network."""

    def __init__(self, loop):
        super().__init__(("127.0.0.1", 6000), loop, client_address=CLIENT)
        self.network_interface = _Network()

    def deliver(self, telegram):
        self._callback_all_messages(telegram)


def reply(source, operate_code, payload, target=CLIENT):
    telegram = Telegram()
    telegram.source_address = tuple(source)
    telegram.target_address = tuple(target)
    telegram.operate_code = operate_code
    telegram.payload = list(payload)
    return telegram


def from_ip(telegram, ip):
    telegram.udp_address = (ip, 6000)
    return telegram


class SenderOnlyRoutingTest(unittest.IsolatedAsyncioTestCase):
    async def test_reply_to_commanding_device_is_not_its_state(self):
        bus = FakeBus(asyncio.get_running_loop())
        panel_light = Light(bus, PANEL, 1, name="panel relay")
        self.addCleanup(panel_light.close)
        updates = []

        async def on_update(device):
            updates.append(device)

        panel_light.register_device_updated_cb(on_update)

        # Relay 1.20 answers the panel that switched it: target = panel.
        bus.deliver(reply(RELAY, OperateCode.SingleChannelControlResponse, [1, 0xF8, 100], target=PANEL))
        self.assertFalse(panel_light.is_on)
        self.assertEqual(updates, [])

        bus.deliver(reply(PANEL, OperateCode.SingleChannelControlResponse, [1, 0xF8, 100]))
        self.assertTrue(panel_light.is_on)
        await asyncio.sleep(0)
        self.assertEqual(updates, [panel_light])


class GatewayFilterTest(unittest.IsolatedAsyncioTestCase):
    async def _light(self, bus):
        light = Light(bus, RELAY, 1, name="ceiling")
        self.addCleanup(light.close)
        return light

    async def test_other_gateway_is_ignored(self):
        bus = FakeBus(asyncio.get_running_loop())
        bus.allowed_source_ips = {GATEWAY_IP}
        light = await self._light(bus)

        bus.deliver(from_ip(reply(RELAY, OperateCode.SingleChannelControlResponse, [1, 0xF8, 100]), "192.168.1.99"))
        self.assertFalse(light.is_on)

        bus.deliver(from_ip(reply(RELAY, OperateCode.SingleChannelControlResponse, [1, 0xF8, 100]), GATEWAY_IP))
        self.assertTrue(light.is_on)

    async def test_frame_relayed_by_second_ip_is_dropped_once(self):
        bus = FakeBus(asyncio.get_running_loop())  # no filter: broadcast gateway
        seen = []
        bus.register_telegram_received_device_cb(seen.append, PANEL)

        press = lambda: reply(PANEL, OperateCode.UniversalSwitchControl, [5, 1], target=RELAY)  # noqa: E731
        bus.deliver(from_ip(press(), "192.168.1.50"))
        bus.deliver(from_ip(press(), "192.168.1.51"))
        self.assertEqual(len(seen), 1)

        # A real repeat through the same gateway is still delivered.
        bus.deliver(from_ip(press(), "192.168.1.50"))
        self.assertEqual(len(seen), 2)

    async def test_telegrams_without_udp_address_pass(self):
        bus = FakeBus(asyncio.get_running_loop())
        bus.allowed_source_ips = {GATEWAY_IP}
        light = await self._light(bus)
        bus.deliver(reply(RELAY, OperateCode.SingleChannelControlResponse, [1, 0xF8, 40]))
        self.assertTrue(light.is_on)


class GatewaySourceIpsTest(unittest.TestCase):
    def test_unicast_gateway_is_filtered(self):
        self.assertEqual(network.gateway_source_ips("192.168.1.50"), {"192.168.1.50"})

    def test_broadcast_gateways_accept_everyone(self):
        for host in ("255.255.255.255", "192.168.1.255", "224.0.0.1"):
            self.assertIsNone(network.gateway_source_ips(host), host)
        self.assertIsNone(network.gateway_source_ips("10.0.1.127", {"10.0.1.127"}))

    def test_unresolvable_host_accepts_everyone(self):
        with mock.patch.object(network.socket, "gethostbyname", side_effect=OSError):
            self.assertIsNone(network.gateway_source_ips("gateway.invalid"))

    def test_broadcast_addresses_of_adapters(self):
        adapters = [
            {"ipv4": [{"address": "10.0.1.20", "network_prefix": 25}]},
            {"ipv4": [{"address": "192.168.5.2", "network_prefix": 32}]},
            {"ipv4": []},
        ]
        self.assertEqual(network.broadcast_addresses_of(adapters), {"10.0.1.127"})


if __name__ == "__main__":
    unittest.main()
