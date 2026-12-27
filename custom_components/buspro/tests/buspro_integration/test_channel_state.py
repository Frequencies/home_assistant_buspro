"""managed_channel_state: one enable/disable rule for every managed channel."""

import unittest
from types import SimpleNamespace

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

import homeassistant.helpers.entity_registry as er  # noqa: E402

from custom_components.buspro.helpers.entity import managed_channel_state  # noqa: E402

if not hasattr(er, "RegistryEntryDisabler"):
    er.RegistryEntryDisabler = SimpleNamespace(INTEGRATION="integration")


class FakeRegistry:
    def __init__(self, disabled_by=None, registered=True):
        self.entry = SimpleNamespace(disabled_by=disabled_by) if registered else None
        self.updates = []

    def async_get_entity_id(self, domain, platform, unique_id):
        return f"{domain}.x" if self.entry is not None else None

    def async_get(self, entity_id):
        return self.entry

    def async_update_entity(self, entity_id, disabled_by=None):
        self.updates.append(disabled_by)
        self.entry = SimpleNamespace(disabled_by=disabled_by)
        return self.entry


CHANNEL = {"unique_id": "buspro-1.5-dimmer-2"}


class ManagedChannelStateTest(unittest.TestCase):
    def test_new_configured_and_unconfigured_channels(self):
        registry = FakeRegistry(registered=False)
        self.assertEqual(managed_channel_state(registry, "light", {**CHANNEL, "enabled": True}), (True, True))
        self.assertEqual(managed_channel_state(registry, "light", {**CHANNEL, "enabled": False}), (False, True))

    def test_unconfigured_channel_gets_disabled_by_integration(self):
        registry = FakeRegistry(disabled_by=None)
        self.assertEqual(managed_channel_state(registry, "light", {**CHANNEL, "enabled": False}), (False, True))
        self.assertEqual(registry.updates, ["integration"])

    def test_named_channel_is_enabled_again(self):
        registry = FakeRegistry(disabled_by="integration")
        self.assertEqual(managed_channel_state(registry, "light", {**CHANNEL, "enabled": True}), (True, True))
        self.assertEqual(registry.updates, [None])

    def test_user_disabled_entity_is_left_alone_and_not_created(self):
        registry = FakeRegistry(disabled_by="user")
        self.assertEqual(managed_channel_state(registry, "light", {**CHANNEL, "enabled": True}), (True, False))
        self.assertEqual(registry.updates, [])

    def test_missing_enabled_flag_means_enabled(self):
        registry = FakeRegistry(registered=False)
        self.assertEqual(managed_channel_state(registry, "light", dict(CHANNEL)), (True, True))


if __name__ == "__main__":
    unittest.main()
