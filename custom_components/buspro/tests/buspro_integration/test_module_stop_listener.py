"""BusproModule.stop() unsubscribing its own EVENT_HOMEASSISTANT_STOP
listener (module.py).

A real event bus removes a one-time listener from its own list *before*
invoking it, so stop() must not try to unsubscribe again when it is
reached that way - only when called directly (entry unload/reload, with
event=None), where the listener is still registered.
"""

import unittest

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

from custom_components.buspro.module import BusproModule  # noqa: E402


class _FakeHdl:
    def __init__(self):
        self.stopped = False

    async def stop(self):
        self.stopped = True


def _bare_module():
    """A BusproModule with just the state stop() touches, skipping the
    real __init__ (which needs a live hass/host/etc.)."""
    module = BusproModule.__new__(BusproModule)
    module.hdl = _FakeHdl()
    module.connected = True
    module._sensor_devices = {}
    module._dimmer_diagnostics = {}
    module._sensor_settings = {}
    module._dimmer_settings = {}
    module._panel_settings = {}
    module._granite_settings = {}
    module._logic_controllers = {}
    return module


class ModuleStopListenerTest(unittest.IsolatedAsyncioTestCase):
    async def test_direct_call_unsubscribes_the_listener(self):
        """entry unload/reload calls stop(None) while the listener is
        still registered - it must be cancelled."""
        module = _bare_module()
        unsub_calls = []
        module._stop_listener = lambda: unsub_calls.append(1)

        await module.stop(None)

        self.assertEqual(unsub_calls, [1])
        self.assertIsNone(module._stop_listener)
        self.assertTrue(module.hdl.stopped)

    async def test_event_triggered_call_does_not_unsubscribe_again(self):
        """Reached as the listener itself (a real Event, never None): the
        event bus already removed it, so calling the stored unsub again
        must not happen - that's the ValueError seen in production."""
        module = _bare_module()

        def _unsub_already_removed():
            raise ValueError("list.remove(x): x not in list")

        module._stop_listener = _unsub_already_removed

        await module.stop(event=object())

        self.assertIsNone(module._stop_listener)
        self.assertTrue(module.hdl.stopped)


if __name__ == "__main__":
    unittest.main()
