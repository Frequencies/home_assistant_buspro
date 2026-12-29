"""physical_address_of() and registry_device_definitions() with device_group
identifiers (e.g. "1.10-bedroom_a"), which plain address parsing can't
handle - see helpers/entity.py.
"""

import unittest
from unittest.mock import patch

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

from custom_components.buspro.const import DOMAIN  # noqa: E402
from custom_components.buspro.helpers.entity import (  # noqa: E402
    physical_address_of,
    registry_device_definitions,
)


class _FakeDevice:
    def __init__(self, identifier, config_entries=(), name=None, model=None):
        self.identifiers = {(DOMAIN, identifier)}
        self.config_entries = config_entries
        self.name_by_user = None
        self.name = name
        self.model = model


class PhysicalAddressOfTest(unittest.TestCase):
    def test_plain_address_is_unchanged(self):
        self.assertEqual(physical_address_of("1.10"), "1.10")

    def test_device_group_suffix_is_stripped(self):
        self.assertEqual(physical_address_of("1.10-bedroom_a"), "1.10")

    def test_group_names_containing_hyphens_still_split_at_the_first_one(self):
        self.assertEqual(physical_address_of("1.10-south-wing"), "1.10")


class RegistryDeviceDefinitionsTest(unittest.TestCase):
    def test_includes_and_dedupes_device_group_entries(self):
        entry_id = "entry1"
        devices = {
            "d1": _FakeDevice("1.10-bedroom_a", config_entries={entry_id}, name="A"),
            "d2": _FakeDevice("1.10-bedroom_b", config_entries={entry_id}, name="B"),
            "d3": _FakeDevice("1.11", config_entries={entry_id}, name="C"),
        }
        fake_registry = type("R", (), {"devices": devices, "async_get_device": lambda *a, **k: None})()
        config_entry = type("E", (), {"entry_id": entry_id})()

        with patch(
            "custom_components.buspro.helpers.entity.dr.async_get",
            return_value=fake_registry,
        ):
            definitions = registry_device_definitions(None, config_entry)

        addresses = sorted(d["address"] for d in definitions)
        # 1.10 appears once despite two device_group entries at that address.
        self.assertEqual(addresses, ["1.10", "1.11"])

    def test_skips_devices_of_a_different_config_entry(self):
        devices = {
            "d1": _FakeDevice("1.10", config_entries={"other"}),
        }
        fake_registry = type("R", (), {"devices": devices, "async_get_device": lambda *a, **k: None})()
        config_entry = type("E", (), {"entry_id": "mine"})()

        with patch(
            "custom_components.buspro.helpers.entity.dr.async_get",
            return_value=fake_registry,
        ):
            definitions = registry_device_definitions(None, config_entry)

        self.assertEqual(definitions, [])


if __name__ == "__main__":
    unittest.main()
