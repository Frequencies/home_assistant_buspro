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
    attach_entity_to_physical_device,
    physical_address_of,
    registry_device_definitions,
    registry_device_metadata,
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


def _entries_for_config_entry(registry, entry_id):
    """Mirror of dr.async_entries_for_config_entry, filtering by the
    fixtures' own `_FakeDevice.config_entries` the way the real function
    filters by DeviceEntry.config_entry_id.
    """
    return [
        d for d in registry.devices.values() if entry_id in d.config_entries
    ]


class RegistryDeviceDefinitionsTest(unittest.TestCase):
    def test_includes_and_dedupes_device_group_entries(self):
        entry_id = "entry1"
        devices = {
            "d1": _FakeDevice("1.10-bedroom_a", config_entries={entry_id}, name="A"),
            "d2": _FakeDevice("1.10-bedroom_b", config_entries={entry_id}, name="B"),
            "d3": _FakeDevice("1.11", config_entries={entry_id}, name="C"),
        }
        fake_registry = type(
            "R", (), {"devices": devices, "async_get_devices": staticmethod(lambda **k: [])}
        )()
        config_entry = type("E", (), {"entry_id": entry_id})()

        with patch(
            "custom_components.buspro.helpers.entity.dr.async_get",
            return_value=fake_registry,
        ), patch(
            "custom_components.buspro.helpers.entity.dr.async_entries_for_config_entry",
            side_effect=_entries_for_config_entry,
        ):
            definitions = registry_device_definitions(None, config_entry)

        addresses = sorted(d["address"] for d in definitions)
        # 1.10 appears once despite two device_group entries at that address.
        self.assertEqual(addresses, ["1.10", "1.11"])

    def test_skips_devices_of_a_different_config_entry(self):
        devices = {
            "d1": _FakeDevice("1.10", config_entries={"other"}),
        }
        fake_registry = type(
            "R", (), {"devices": devices, "async_get_devices": staticmethod(lambda **k: [])}
        )()
        config_entry = type("E", (), {"entry_id": "mine"})()

        with patch(
            "custom_components.buspro.helpers.entity.dr.async_get",
            return_value=fake_registry,
        ), patch(
            "custom_components.buspro.helpers.entity.dr.async_entries_for_config_entry",
            side_effect=_entries_for_config_entry,
        ):
            definitions = registry_device_definitions(None, config_entry)

        self.assertEqual(definitions, [])


class AttachEntityToPhysicalDeviceTest(unittest.TestCase):
    """A device_group entity's own device_info identifies the right device -
    the bare-address lookup this used to do always missed it (see
    helpers/entity.py).
    """

    def test_finds_the_device_group_device_via_device_info(self):
        grouped_device = _FakeDevice("1.10-bedroom_a", name="Bedroom A")
        grouped_device.id = "device-1"
        bare_device = _FakeDevice("1.10", name="Plain")
        bare_device.id = "device-0"
        registry_by_identifiers = {
            frozenset(grouped_device.identifiers): grouped_device,
            frozenset(bare_device.identifiers): bare_device,
        }

        def async_get_devices(*, identifiers=None, connections=None, config_entry_id=None):
            match = registry_by_identifiers.get(frozenset(identifiers or ()))
            return [match] if match is not None else []

        fake_device_registry = type(
            "R", (), {"async_get_devices": staticmethod(async_get_devices)}
        )()

        registry_entry = type("RE", (), {"device_id": None})()
        updates = []
        fake_entity_registry = type(
            "ER",
            (),
            {
                "async_get": staticmethod(lambda entity_id: registry_entry),
                "async_update_entity": staticmethod(
                    lambda entity_id, device_id: updates.append((entity_id, device_id))
                ),
            },
        )()

        entity = type(
            "E",
            (),
            {
                "entity_id": "light.a",
                "device_info": type(
                    "DI", (), {"identifiers": {(DOMAIN, "1.10-bedroom_a")}}
                )(),
            },
        )()

        with patch(
            "custom_components.buspro.helpers.entity.dr.async_get",
            return_value=fake_device_registry,
        ), patch(
            "custom_components.buspro.helpers.entity.er.async_get",
            return_value=fake_entity_registry,
        ):
            attach_entity_to_physical_device(None, entity, "1.10")

        # Attached to the bedroom_a device (device-1), not the bare-address
        # one (device-0) that a plain "1.10" lookup would have found.
        self.assertEqual(updates, [("light.a", "device-1")])

    def test_falls_back_to_bare_address_with_no_device_info(self):
        bare_device = _FakeDevice("1.10", name="Plain")
        bare_device.id = "device-0"
        fake_device_registry = type(
            "R",
            (),
            {
                "async_get_devices": staticmethod(
                    lambda *, identifiers=None, connections=None, config_entry_id=None: (
                        [bare_device] if identifiers and (DOMAIN, "1.10") in identifiers else []
                    )
                )
            },
        )()
        registry_entry = type("RE", (), {"device_id": None})()
        updates = []
        fake_entity_registry = type(
            "ER",
            (),
            {
                "async_get": staticmethod(lambda entity_id: registry_entry),
                "async_update_entity": staticmethod(
                    lambda entity_id, device_id: updates.append((entity_id, device_id))
                ),
            },
        )()
        entity = type("E", (), {"entity_id": "light.legacy", "device_info": None})()

        with patch(
            "custom_components.buspro.helpers.entity.dr.async_get",
            return_value=fake_device_registry,
        ), patch(
            "custom_components.buspro.helpers.entity.er.async_get",
            return_value=fake_entity_registry,
        ):
            attach_entity_to_physical_device(None, entity, "1.10")

        self.assertEqual(updates, [("light.legacy", "device-0")])


class RegistryDeviceMetadataTest(unittest.TestCase):
    """registry_device_metadata() used to call the deprecated
    device_registry.async_get_device - migrated to async_get_devices.
    """

    def test_returns_the_matching_device_name_and_model(self):
        device = _FakeDevice("1.10", name="Hallway dimmer", model="SB-DN-1527")
        device.name_by_user = "Hallway"

        def async_get_devices(*, identifiers=None, connections=None, config_entry_id=None):
            return [device] if identifiers and (DOMAIN, "1.10") in identifiers else []

        fake_registry = type(
            "R", (), {"async_get_devices": staticmethod(async_get_devices)}
        )()

        with patch(
            "custom_components.buspro.helpers.entity.dr.async_get",
            return_value=fake_registry,
        ):
            metadata = registry_device_metadata(None, (1, 10))

        self.assertEqual(
            metadata,
            {"address": "1.10", "name": "Hallway", "model": "SB-DN-1527"},
        )

    def test_falls_back_to_a_generic_name_with_no_registered_device(self):
        fake_registry = type(
            "R", (), {"async_get_devices": staticmethod(lambda **k: [])}
        )()

        with patch(
            "custom_components.buspro.helpers.entity.dr.async_get",
            return_value=fake_registry,
        ):
            metadata = registry_device_metadata(None, (1, 10))

        self.assertEqual(
            metadata,
            {"address": "1.10", "name": "HDL Buspro 1.10", "model": "Buspro device"},
        )


if __name__ == "__main__":
    unittest.main()
