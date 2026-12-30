"""Tests for the request/acknowledgement plumbing shared by the settings
devices (dimmer, panel, granite, sensor settings), in ``settings_base.py``.
"""

import asyncio
import sys
import time
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).parents[2]))

from pybuspro.devices.settings_base import SettingsDevice  # noqa: E402


class _Network:
    def __init__(self):
        self.telegrams = []

    async def send_telegram(self, telegram):
        self.telegrams.append(telegram)


class _Bus:
    def __init__(self):
        self.client_address = (200, 200)
        self.network_interface = _Network()
        self.callbacks = []

    def register_telegram_received_device_cb(self, callback, address, postfix=None):
        self.callbacks.append((callback, address, postfix))

    def unregister_telegram_received_device_cb(self, callback, address, postfix=None):
        self.callbacks.remove((callback, address, postfix))


class _FakeSettings(SettingsDevice):
    """Minimal settings device for exercising the shared plumbing directly,
    standing in for DimmerSettings/PanelSettings/GraniteSettings/
    SensorSettings (which all add their own block-specific logic on top)."""

    def __init__(self, buspro, device_address):
        super().__init__(buspro, device_address)
        self.read_calls = []
        self.register_telegram_received_cb(self._telegram_received_cb)

    def _telegram_received_cb(self, telegram):
        pass

    async def read(self, key=None):
        self.read_calls.append(key)


def _sent(bus):
    return [(t.operate_code, list(t.payload)) for t in bus.network_interface.telegrams]


class SendTest(unittest.IsolatedAsyncioTestCase):
    async def test_builds_a_generic_control_telegram(self):
        bus = _Bus()
        device = _FakeSettings(bus, (2, 5))
        self.addCleanup(device.close)
        await device._send(0x1234, [1, 2, 3])
        self.assertEqual(_sent(bus), [(0x1234, [1, 2, 3])])
        self.assertEqual(bus.network_interface.telegrams[0].target_address, (2, 5))


class ReadSpacedTest(unittest.IsolatedAsyncioTestCase):
    async def test_sends_one_request_per_name_in_order(self):
        bus = _Bus()
        device = _FakeSettings(bus, (2, 5))
        self.addCleanup(device.close)
        await device._read_spaced(["a", "b", "c"], lambda name: (name, [ord(name)]), 0)
        self.assertEqual(_sent(bus), [("a", [97]), ("b", [98]), ("c", [99])])

    async def test_a_single_name_needs_no_wait(self):
        bus = _Bus()
        device = _FakeSettings(bus, (2, 5))
        self.addCleanup(device.close)
        start = time.monotonic()
        await device._read_spaced(["only"], lambda name: (name, []), 10)
        self.assertLess(time.monotonic() - start, 1)

    async def test_waits_between_requests(self):
        bus = _Bus()
        device = _FakeSettings(bus, (2, 5))
        self.addCleanup(device.close)
        start = time.monotonic()
        await device._read_spaced(["a", "b", "c"], lambda name: (name, []), 0.02)
        # Two waits between three requests, none before the first.
        self.assertGreaterEqual(time.monotonic() - start, 0.04)


class WriteWithAckTest(unittest.IsolatedAsyncioTestCase):
    async def test_future_is_registered_before_send_runs(self):
        bus = _Bus()
        device = _FakeSettings(bus, (2, 5))
        self.addCleanup(device.close)
        acks = {}
        seen = {}

        async def send():
            seen["registered"] = "x" in acks
            acks["x"].set_result("the result")

        result = await device._write_with_ack(acks, "x", send, 1)
        self.assertTrue(seen["registered"])
        self.assertEqual(result, "the result")
        self.assertNotIn("x", acks)  # removed once resolved

    async def test_timeout_raises_and_still_removes_the_pending_future(self):
        bus = _Bus()
        device = _FakeSettings(bus, (2, 5))
        self.addCleanup(device.close)
        acks = {}

        async def send():
            pass  # nobody ever resolves the ack

        with self.assertRaises(asyncio.TimeoutError):
            await device._write_with_ack(acks, "x", send, 0.01)
        self.assertNotIn("x", acks)

    async def test_a_failing_send_still_removes_the_pending_future(self):
        bus = _Bus()
        device = _FakeSettings(bus, (2, 5))
        self.addCleanup(device.close)
        acks = {}

        async def send():
            raise RuntimeError("boom")

        with self.assertRaises(RuntimeError):
            await device._write_with_ack(acks, "x", send, 1)
        self.assertNotIn("x", acks)


class ResolveAckTest(unittest.IsolatedAsyncioTestCase):
    async def test_success_resolves_the_future_and_spawns_a_reread(self):
        bus = _Bus()
        device = _FakeSettings(bus, (2, 5))
        self.addCleanup(device.close)
        acks = {"x": asyncio.get_running_loop().create_future()}
        device._resolve_ack(acks, "x", True)
        self.assertTrue(acks["x"].result())
        await asyncio.sleep(0)
        self.assertEqual(device.read_calls, ["x"])

    async def test_failure_resolves_the_future_without_a_reread(self):
        bus = _Bus()
        device = _FakeSettings(bus, (2, 5))
        self.addCleanup(device.close)
        acks = {"x": asyncio.get_running_loop().create_future()}
        device._resolve_ack(acks, "x", False)
        self.assertFalse(acks["x"].result())
        await asyncio.sleep(0)
        self.assertEqual(device.read_calls, [])

    async def test_a_missing_future_is_ignored(self):
        bus = _Bus()
        device = _FakeSettings(bus, (2, 5))
        self.addCleanup(device.close)
        device._resolve_ack({}, "x", True)  # must not raise
        await asyncio.sleep(0)
        self.assertEqual(device.read_calls, ["x"])  # still re-reads on success

    async def test_an_already_resolved_future_is_not_overwritten(self):
        bus = _Bus()
        device = _FakeSettings(bus, (2, 5))
        self.addCleanup(device.close)
        acks = {"x": asyncio.get_running_loop().create_future()}
        acks["x"].set_result("first")
        device._resolve_ack(acks, "x", "second")
        self.assertEqual(acks["x"].result(), "first")


class CloseSettingsTest(unittest.IsolatedAsyncioTestCase):
    async def test_cancels_the_given_tasks_and_detaches_the_callback(self):
        bus = _Bus()
        device = _FakeSettings(bus, (2, 5))

        async def forever():
            await asyncio.sleep(100)

        task_a = asyncio.ensure_future(forever())
        task_b = asyncio.ensure_future(forever())
        self.assertEqual(len(bus.callbacks), 1)

        device._close_settings(task_a, None, task_b)
        await asyncio.sleep(0)

        self.assertTrue(task_a.cancelled())
        self.assertTrue(task_b.cancelled())
        self.assertEqual(bus.callbacks, [])
        self.assertTrue(device._closed)

    async def test_an_already_finished_task_is_left_alone(self):
        bus = _Bus()
        device = _FakeSettings(bus, (2, 5))

        async def quick():
            return "done"

        task = asyncio.ensure_future(quick())
        await task
        device._close_settings(task)  # must not raise or re-cancel
        self.assertEqual(task.result(), "done")

    async def test_closing_twice_does_not_raise(self):
        bus = _Bus()
        device = _FakeSettings(bus, (2, 5))
        device._close_settings()
        device._close_settings()  # second close: callback already removed


if __name__ == "__main__":
    unittest.main()
