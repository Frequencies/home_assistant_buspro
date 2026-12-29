"""Tests for the shared periodic state-reconcile safety net (entity.py).

Covers: BusproDeviceEntity._reconcile_interval (reads the user-configurable
module option, falls back to the default), the immediate on-start reconcile
and the periodic timer that follows it through
BusproDeviceEntity._schedule_polling, the timer being cancelled on removal,
and that the existing push (broadcast-triggered) update path is unaffected.
"""

import asyncio
import sys
import unittest
from datetime import timedelta
from unittest.mock import patch

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

from custom_components.buspro.entity import BusproDeviceEntity  # noqa: E402
from custom_components.buspro.const import (  # noqa: E402
    DEFAULT_STATE_RECONCILE_INTERVAL_SECONDS,
)


class _FakeEvent:
    """Deterministic stand-in for homeassistant.helpers.event.

    Records registrations instead of scheduling real timers so a test can
    fire them manually and assert they were cancelled.
    """

    def __init__(self):
        self.call_later_calls = []
        self.track_interval_calls = []
        self.call_later_cancelled = 0
        self.track_interval_cancelled = 0

    def async_call_later(self, hass, delay, action):
        self.call_later_calls.append((hass, delay, action))

        def _cancel():
            self.call_later_cancelled += 1

        return _cancel

    def async_track_time_interval(self, hass, action, interval):
        self.track_interval_calls.append((hass, action, interval))

        def _cancel():
            self.track_interval_cancelled += 1

        return _cancel


class _FakeHass:
    """Stand-in for the bits of HomeAssistant that _schedule_polling uses.

    ``async_create_task`` actually runs the coroutine (via the test's own
    event loop) instead of recording it, so a test can await the returned
    task and observe its effect deterministically.
    """

    def __init__(self):
        self.created_tasks = []

    def async_create_task(self, coro):
        task = asyncio.ensure_future(coro)
        self.created_tasks.append(task)
        return task


class _FakeDevice:
    def __init__(self, address=(1, 2), channel=None):
        self._address = address
        self._channel = channel
        self.update_cbs = []
        self.closed = False
        self.read_status_calls = 0

    def register_device_updated_cb(self, cb):
        self.update_cbs.append(cb)

    def unregister_device_updated_cb(self, cb):
        self.update_cbs.remove(cb)

    async def read_status(self):
        self.read_status_calls += 1

    @property
    def device_address(self):
        return self._address

    @property
    def device_identifier(self):
        # Mirrors the real device classes: a physical address shared by
        # several channels, disambiguated by appending the channel number.
        if self._channel is None:
            return str(self._address)
        return f"{self._address}-{self._channel}"

    def close(self):
        self.closed = True


class _HaEntityStub:
    """Stands in for the real LightEntity/CoverEntity/SwitchEntity base."""

    async def async_added_to_hass(self):
        pass

    async def async_will_remove_from_hass(self):
        pass


class _FakeEntity(BusproDeviceEntity, _HaEntityStub):
    """Minimal concrete entity: just the state BusproDeviceEntity needs."""

    def __init__(self, hass, device, module=None):
        self._hass = hass
        self._device = device
        self._module = module
        self._polling_interval = self._reconcile_interval(module)
        self.write_count = 0

    async def async_update(self, *args):
        await self._device.read_status()

    def async_write_ha_state(self):
        self.write_count += 1


class ReconcileIntervalTest(unittest.TestCase):
    """The effective interval is sourced from the module, not a literal."""

    def test_uses_module_configured_interval(self):
        module = type("Module", (), {})()
        module.state_reconcile_interval = timedelta(seconds=120)
        self.assertEqual(
            BusproDeviceEntity._reconcile_interval(module), timedelta(seconds=120)
        )

    def test_falls_back_to_default_when_module_is_none(self):
        self.assertEqual(
            BusproDeviceEntity._reconcile_interval(None),
            timedelta(seconds=DEFAULT_STATE_RECONCILE_INTERVAL_SECONDS),
        )

    def test_falls_back_to_default_when_module_has_no_interval(self):
        module = type("Module", (), {})()  # legacy stand-in without the field
        self.assertEqual(
            BusproDeviceEntity._reconcile_interval(module),
            timedelta(seconds=DEFAULT_STATE_RECONCILE_INTERVAL_SECONDS),
        )


class PeriodicPollTest(unittest.IsolatedAsyncioTestCase):
    """The scheduled timer fires a refresh at the configured interval."""

    async def test_timer_fires_and_triggers_refresh(self):
        module = type("Module", (), {})()
        module.state_reconcile_interval = timedelta(seconds=42)
        device = _FakeDevice()
        hass = _FakeHass()
        entity = _FakeEntity(hass=hass, device=device, module=module)

        fake_event = _FakeEvent()
        with patch.dict(sys.modules, {"homeassistant.helpers.event": fake_event}):
            entity._schedule_polling()
            self.assertEqual(len(fake_event.call_later_calls), 1)
            _hass, _delay, start_cb = fake_event.call_later_calls[0]

            # Simulate the per-address stagger elapsing.
            self.assertEqual(device.read_status_calls, 0)
            start_cb(None)
            self.assertEqual(len(fake_event.track_interval_calls), 1)
            _hass, action, interval = fake_event.track_interval_calls[0]
            self.assertEqual(interval, timedelta(seconds=42))

            # It reconciles once immediately, without waiting a full
            # interval for async_track_time_interval's first call.
            self.assertEqual(len(hass.created_tasks), 1)
            await hass.created_tasks[0]
            self.assertEqual(device.read_status_calls, 1)

            # The recurring timer then keeps refreshing after that.
            await action(None)
            self.assertEqual(device.read_status_calls, 2)

            # A second tick keeps refreshing (it is periodic, not one-shot).
            await action(None)
            self.assertEqual(device.read_status_calls, 3)

    async def test_stagger_never_exceeds_the_configured_interval(self):
        """A short user-configured interval (e.g. 60s) must not be
        dominated by an unrelated, larger stagger window - the interval is
        the upper bound a user configured it to be, full stop.
        """
        module = type("Module", (), {})()
        module.state_reconcile_interval = timedelta(seconds=60)

        fake_event = _FakeEvent()
        with patch.dict(sys.modules, {"homeassistant.helpers.event": fake_event}):
            # Several addresses: the hash-based stagger must stay bounded
            # for every one of them, not just by luck for a particular hash.
            for address in [(1, 2), (1, 3), (100, 119), (100, 225), (5, 50)]:
                device = _FakeDevice(address=address)
                entity = _FakeEntity(hass=_FakeHass(), device=device, module=module)
                entity._schedule_polling()

            delays = [delay for _hass, delay, _cb in fake_event.call_later_calls]
            self.assertTrue(delays, "no stagger delays were recorded")
            for delay in delays:
                self.assertLess(delay, 60)

    async def test_sibling_channels_on_one_address_do_not_collide(self):
        """Channels on the same multi-channel module (e.g. a 6-way dimmer)
        share a ``device_address`` but must not share a stagger, or every
        channel's recurring timer fires in lockstep forever, not just once
        at startup.
        """
        module = type("Module", (), {})()
        module.state_reconcile_interval = timedelta(seconds=60)

        fake_event = _FakeEvent()
        with patch.dict(sys.modules, {"homeassistant.helpers.event": fake_event}):
            for channel in range(1, 7):
                device = _FakeDevice(address=(100, 101), channel=channel)
                entity = _FakeEntity(hass=_FakeHass(), device=device, module=module)
                entity._schedule_polling()

            delays = [delay for _hass, delay, _cb in fake_event.call_later_calls]
            self.assertEqual(len(delays), 6)
            self.assertGreater(
                len(set(delays)), 1, "all sibling channels staggered identically"
            )

    async def test_added_to_hass_skips_polling_when_interval_is_none(self):
        """An entity that never opts in to ``_polling_interval`` (e.g.
        binary_sensor/sensor) stays push-only, through the real
        ``async_added_to_hass`` gate - not a re-implementation of it here."""
        device = _FakeDevice()
        entity = _FakeEntity(hass=_FakeHass(), device=device, module=None)
        entity._polling_interval = None  # opt out, like a push-only platform

        fake_event = _FakeEvent()
        with patch.dict(sys.modules, {"homeassistant.helpers.event": fake_event}), patch(
            "custom_components.buspro.entity.attach_entity_to_physical_device"
        ):
            await entity.async_added_to_hass()

        self.assertEqual(fake_event.call_later_calls, [])
        self.assertEqual(len(device.update_cbs), 1)  # push path still wired up

    async def test_added_to_hass_schedules_polling_when_interval_is_set(self):
        """End-to-end through the real ``async_added_to_hass``."""
        module = type("Module", (), {})()
        module.state_reconcile_interval = timedelta(seconds=99)
        device = _FakeDevice()
        entity = _FakeEntity(hass=_FakeHass(), device=device, module=module)

        fake_event = _FakeEvent()
        with patch.dict(sys.modules, {"homeassistant.helpers.event": fake_event}), patch(
            "custom_components.buspro.entity.attach_entity_to_physical_device"
        ):
            await entity.async_added_to_hass()

        self.assertEqual(len(fake_event.call_later_calls), 1)


class RemovalCancelsTimersTest(unittest.IsolatedAsyncioTestCase):
    """Removal cancels both timer stages and detaches the device."""

    async def test_will_remove_cancels_timers_and_closes_device(self):
        module = type("Module", (), {})()
        module.state_reconcile_interval = timedelta(seconds=5)
        device = _FakeDevice()
        hass = _FakeHass()
        entity = _FakeEntity(hass=hass, device=device, module=module)
        entity.async_register_callbacks()

        fake_event = _FakeEvent()
        with patch.dict(sys.modules, {"homeassistant.helpers.event": fake_event}):
            entity._schedule_polling()
            _hass, _delay, start_cb = fake_event.call_later_calls[0]
            start_cb(None)  # stagger elapses; the recurring timer is now active
            await hass.created_tasks[0]  # the immediate on-start reconcile
            _hass, action, _interval = fake_event.track_interval_calls[0]

            await entity.async_will_remove_from_hass()

            self.assertEqual(fake_event.track_interval_cancelled, 1)
            self.assertIsNone(entity._unsub_poll_interval)
            self.assertIsNone(entity._unsub_start_poll)
            self.assertTrue(device.closed)
            self.assertEqual(device.update_cbs, [])

            # The timer is gone; nothing re-subscribes it, and calling the
            # captured callback again is just calling a plain function - it
            # does not resurrect a subscription.
            read_status_calls_before = device.read_status_calls
            await action(None)
            self.assertEqual(device.read_status_calls, read_status_calls_before + 1)
            # (the fake doesn't simulate real unsubscription preventing the
            # call; it only proves the unsub callable was invoked once, which
            # is what async_track_time_interval's real unsub guarantees)

    async def test_removal_before_stagger_elapsed_cancels_start_poll(self):
        """Removed quickly enough that the recurring timer never started."""
        module = type("Module", (), {})()
        module.state_reconcile_interval = timedelta(seconds=5)
        device = _FakeDevice()
        entity = _FakeEntity(hass=_FakeHass(), device=device, module=module)

        fake_event = _FakeEvent()
        with patch.dict(sys.modules, {"homeassistant.helpers.event": fake_event}):
            entity._schedule_polling()

            await entity.async_will_remove_from_hass()

            self.assertEqual(fake_event.call_later_cancelled, 1)
            self.assertEqual(fake_event.track_interval_cancelled, 0)
            self.assertIsNone(entity._unsub_start_poll)
            self.assertIsNone(entity._unsub_poll_interval)
            self.assertTrue(device.closed)


class PushUpdateUnchangedTest(unittest.IsolatedAsyncioTestCase):
    """The existing broadcast-driven update path keeps working unmodified."""

    async def test_device_updated_callback_still_writes_state(self):
        device = _FakeDevice()
        entity = _FakeEntity(hass=_FakeHass(), device=device, module=None)
        entity.async_register_callbacks()

        self.assertEqual(len(device.update_cbs), 1)
        await device.update_cbs[0](device)

        self.assertEqual(entity.write_count, 1)


if __name__ == "__main__":
    unittest.main()
