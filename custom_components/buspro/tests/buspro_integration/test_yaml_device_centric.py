"""Device-centric YAML devices become managed-device records."""

import logging
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

from custom_components.buspro.catalog import DEVICE_CATALOG  # noqa: E402
from custom_components.buspro.const import DATA_BUSPRO_CONFIG  # noqa: E402
from custom_components.buspro.managed import (  # noqa: E402
    managed_device_info,
    runtime_managed_devices,
)
from custom_components.buspro.yaml_compat import is_device_centric  # noqa: E402
from custom_components.buspro.yaml_compat.devices import (  # noqa: E402
    device_record,
    device_records,
)
from custom_components.buspro.yaml_compat.dual_mode import (  # noqa: E402
    normalize_dual_mode,
)

LOGGER = logging.getLogger("test")


def _channels(record):
    return {c["number"]: c for c in record["channels"]}


class DeviceRecordTest(unittest.TestCase):
    def test_relay_channels_names_identity_and_disabled(self):
        record = device_record(
            {
                "address": "1.10",
                "name": "Relays",
                "model": "HDL-MR0410.431",
                "device_type": "relay",
                "channels": [
                    {"number": 1, "name": "Ceiling"},
                    {"number": "2", "name": "Lamp", "enabled": False},
                    {"number": 3, "name": "Pump", "object_id": "my_pump", "unique_id": "pump"},
                ],
            },
            DEVICE_CATALOG,
            LOGGER,
        )
        channels = _channels(record)
        self.assertEqual(record["channel_count"], 4)
        self.assertEqual(sorted(channels), [1, 2, 3, 4])
        self.assertTrue(channels[1]["enabled"])
        self.assertEqual(channels[1]["unique_id"], "buspro-1.10-relay-1")
        self.assertEqual(channels[1]["object_id"], "hdl_buspro_relay_1_10_1")
        self.assertFalse(channels[2]["enabled"])  # named but disabled
        self.assertEqual(channels[3]["object_id"], "my_pump")
        self.assertEqual(channels[3]["unique_id"], "pump")
        self.assertFalse(channels[4]["enabled"])  # not listed

    def test_same_ids_as_a_device_added_in_the_ui(self):
        record = device_record(
            {"address": "01.010", "name": "R", "model": "HDL-MR0410.431",
             "device_type": "relay", "channels": [{"number": 1, "name": "A"}]},
            DEVICE_CATALOG,
            LOGGER,
        )
        self.assertEqual(record["address"], "1.10")
        self.assertEqual(_channels(record)[1]["unique_id"], "buspro-1.10-relay-1")

    def test_mixed_output_keeps_channel_types(self):
        record = device_record(
            {"address": "1.20", "name": "M", "model": "HDL-MHIOU.432",
             "device_type": "mixed_output",
             "channels": [{"number": 1, "name": "Dim"}, {"number": 3, "name": "Rel"}]},
            DEVICE_CATALOG,
            LOGGER,
        )
        channels = _channels(record)
        self.assertEqual(channels[1]["device_type"], "dimmer")
        self.assertEqual(channels[3]["device_type"], "relay")
        self.assertEqual(channels[3]["unique_id"], "buspro-1.20-relay-3")

    def test_generic_mixed_output_uses_each_channels_own_load_type(self):
        # 48 channels, relay and dimmer mixed at positions matching no fixed
        # HDL-MHIOU 1-2/3-12 split.
        relay_channels = {1, 5, 10, 17, 22, 30, 41, 48}
        dimmer_channels = {2, 3, 11, 18, 23, 24, 29, 40}
        channels = [
            {
                "number": n,
                "name": f"Ch{n}",
                "load_type": "relay" if n in relay_channels else "dimmer",
            }
            for n in sorted(relay_channels | dimmer_channels)
        ]
        record = device_record(
            {
                "address": "4.1",
                "name": "Mixed48",
                "model": "HDL Buspro Mixed Output",
                "device_type": "mixed_output",
                "channels": channels,
            },
            DEVICE_CATALOG,
            LOGGER,
        )
        self.assertIsNotNone(record)
        built = _channels(record)
        self.assertEqual(record["channel_count"], 16)
        for n in relay_channels:
            self.assertEqual(built[n]["device_type"], "relay")
        for n in dimmer_channels:
            self.assertEqual(built[n]["device_type"], "dimmer")

    def test_generic_mixed_output_small_arbitrary_layout(self):
        # 6 physical channels, not a 1-2/3-12 style split at all.
        record = device_record(
            {
                "address": "4.2",
                "name": "Mixed6",
                "model": "HDL Buspro Mixed Output",
                "device_type": "mixed_output",
                "channels": [
                    {"number": 1, "name": "A", "load_type": "dimmer"},
                    {"number": 2, "name": "B", "load_type": "relay"},
                    {"number": 3, "name": "C", "load_type": "relay"},
                    {"number": 4, "name": "D", "load_type": "dimmer"},
                    {"number": 5, "name": "E", "load_type": "relay"},
                    {"number": 6, "name": "F", "load_type": "dimmer"},
                ],
            },
            DEVICE_CATALOG,
            LOGGER,
        )
        built = _channels(record)
        self.assertEqual(
            {n: c["device_type"] for n, c in built.items()},
            {1: "dimmer", 2: "relay", 3: "relay", 4: "dimmer", 5: "relay", 6: "dimmer"},
        )

    def test_generic_mixed_output_missing_load_type_is_rejected(self):
        device = {
            "address": "4.3",
            "name": "Bad",
            "model": "HDL Buspro Mixed Output",
            "device_type": "mixed_output",
            "channels": [
                {"number": 1, "name": "Has type", "load_type": "relay"},
                {"number": 2, "name": "No type"},
            ],
        }
        with self.assertLogs(LOGGER, "WARNING") as logs:
            self.assertIsNone(device_record(device, DEVICE_CATALOG, LOGGER))
        self.assertTrue(any("load_type" in msg for msg in logs.output))

    def test_generic_mixed_output_invalid_load_type_is_rejected(self):
        device = {
            "address": "4.4",
            "name": "Bad",
            "model": "HDL Buspro Mixed Output",
            "device_type": "mixed_output",
            "channels": [{"number": 1, "name": "x", "load_type": "fan"}],
        }
        with self.assertLogs(LOGGER, "WARNING"):
            self.assertIsNone(device_record(device, DEVICE_CATALOG, LOGGER))

    def test_generic_mixed_output_load_type_survives_yaml_normalization(self):
        # The real YAML pipeline normalizes device-centric entries before
        # device_record() ever sees them; load_type must not be dropped.
        raw = [
            {
                "address": "4.5",
                "name": "Norm",
                "model": "HDL Buspro Mixed Output",
                "device_type": "mixed_output",
                "channels": [
                    {"number": 1, "name": "Rel", "load_type": "relay"},
                    {"number": 2, "name": "Dim", "load_type": "dimmer"},
                ],
            }
        ]
        normalized = normalize_dual_mode(raw, DEVICE_CATALOG, LOGGER)
        record = device_record(normalized[0], DEVICE_CATALOG, LOGGER)
        built = _channels(record)
        self.assertEqual(built[1]["device_type"], "relay")
        self.assertEqual(built[2]["device_type"], "dimmer")

    def test_capabilities_and_no_channel_list(self):
        record = device_record(
            {"address": "3.1", "name": "AC", "model": "HDL-M/HVAC8.1", "device_type": "ac"},
            DEVICE_CATALOG,
            LOGGER,
        )
        channels = _channels(record)
        self.assertEqual(list(channels), ["climate"])
        self.assertTrue(channels["climate"]["enabled"])
        self.assertEqual(channels["climate"]["name"], "AC Climate")

    def test_ac_hvac_modes_and_temp_limits_pass_through(self):
        record = device_record(
            {
                "address": "3.1",
                "name": "AC",
                "model": "HDL-M/HVAC8.1",
                "device_type": "ac",
                "hvac_modes": ["COOL", "DRY"],
                "min_temp": 18,
                "max_temp": 26,
            },
            DEVICE_CATALOG,
            LOGGER,
        )
        self.assertEqual(record["hvac_modes"], ["COOL", "DRY"])
        self.assertEqual(record["min_temp"], 18)
        self.assertEqual(record["max_temp"], 26)

    def test_ac_hvac_modes_and_temp_limits_unset_by_default(self):
        """Backward compatibility: a plain entry carries none of these keys,
        so runtime setup falls back to the pre-existing defaults."""
        record = device_record(
            {"address": "3.1", "name": "AC", "model": "HDL-M/HVAC8.1", "device_type": "ac"},
            DEVICE_CATALOG,
            LOGGER,
        )
        self.assertNotIn("hvac_modes", record)
        self.assertNotIn("min_temp", record)
        self.assertNotIn("max_temp", record)

    def test_configurable_outputs_use_listed_numbers(self):
        record = device_record(
            {"address": "3.5", "name": "Fan", "device_type": "fan",
             "model": "HDL Buspro Variable-speed Fan Output",
             "channels": [{"number": 2, "name": "Exhaust"}, {"number": 5, "name": "Bath"}]},
            DEVICE_CATALOG,
            LOGGER,
        )
        self.assertEqual(sorted(_channels(record)), [2, 5])
        self.assertEqual(record["channel_count"], 2)

    def test_rejected_entries(self):
        cases = [
            {"address": "1.40", "name": "x", "model": "HDL-MR0410.431", "device_type": "dimmer"},
            {"address": "1.41", "name": "x", "model": "HDL-XYZ", "device_type": "relay"},
            {"address": "1", "name": "x", "model": "HDL-MR0410.431", "device_type": "relay"},
            {"address": "3.5", "name": "x", "device_type": "fan",
             "model": "HDL Buspro Variable-speed Fan Output",
             "channels": [{"number": 99, "name": "too high"}]},
        ]
        for case in cases:
            with self.subTest(case=case), self.assertLogs(LOGGER, "WARNING"):
                self.assertIsNone(device_record(case, DEVICE_CATALOG, LOGGER))

    def test_unknown_channel_is_ignored(self):
        with self.assertLogs(LOGGER, "WARNING"):
            record = device_record(
                {"address": "1.10", "name": "R", "model": "HDL-MR0410.431",
                 "device_type": "relay", "channels": [{"number": 9, "name": "No"}]},
                DEVICE_CATALOG,
                LOGGER,
            )
        self.assertFalse(any(c["enabled"] for c in record["channels"]))

    def test_device_records_takes_device_centric_entries_last_wins(self):
        records = device_records(
            [
                {"address": "2.5", "name": "S", "entities": [{"type": "temperature"}]},
                {"address": "1.10", "name": "First", "model": "HDL-MR0410.431",
                 "device_type": "relay"},
                {"address": "1.10", "name": "Second", "model": "HDL-MR0410.431",
                 "device_type": "relay"},
            ],
            DEVICE_CATALOG,
            LOGGER,
        )
        self.assertEqual([r["name"] for r in records], ["Second"])

    def test_is_device_centric(self):
        self.assertTrue(is_device_centric({"device_type": "relay"}))
        self.assertFalse(is_device_centric({"entities": []}))

    def test_device_group_splits_one_address_with_no_cross_contamination(self):
        records = device_records(
            [
                {"address": "1.10", "name": "Bedroom A", "model": "HDL-MR0410.431",
                 "device_type": "relay", "device_group": "bedroom_a",
                 "channels": [{"number": 1, "name": "A Light"},
                              {"number": 2, "name": "A Fan"}]},
                {"address": "1.10", "name": "Bedroom B", "model": "HDL-MR0410.431",
                 "device_type": "relay", "device_group": "bedroom_b",
                 "channels": [{"number": 3, "name": "B Light"},
                              {"number": 4, "name": "B Fan"}]},
            ],
            DEVICE_CATALOG,
            LOGGER,
        )
        self.assertEqual(len(records), 2)
        by_group = {record["device_group"]: record for record in records}
        self.assertEqual(sorted(by_group), ["bedroom_a", "bedroom_b"])

        a_channels = _channels(by_group["bedroom_a"])
        self.assertEqual(sorted(a_channels), [1, 2])
        self.assertTrue(all(c["enabled"] for c in a_channels.values()))

        b_channels = _channels(by_group["bedroom_b"])
        self.assertEqual(sorted(b_channels), [3, 4])
        self.assertTrue(all(c["enabled"] for c in b_channels.values()))

        # Each group only carries its own address bookkeeping/channels, no
        # placeholder entries leak in from the sibling group.
        self.assertEqual(by_group["bedroom_a"]["address"], "1.10")
        self.assertEqual(by_group["bedroom_b"]["address"], "1.10")

    def test_device_group_overlapping_channels_rejected(self):
        with self.assertLogs(LOGGER, "WARNING"):
            records = device_records(
                [
                    {"address": "1.11", "name": "A", "model": "HDL-MR0410.431",
                     "device_type": "relay", "device_group": "a",
                     "channels": [{"number": 1, "name": "A1"},
                                  {"number": 3, "name": "A3"}]},
                    {"address": "1.11", "name": "B", "model": "HDL-MR0410.431",
                     "device_type": "relay", "device_group": "b",
                     "channels": [{"number": 3, "name": "B3"},
                                  {"number": 4, "name": "B4"}]},
                ],
                DEVICE_CATALOG,
                LOGGER,
            )
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["device_group"], "a")
        self.assertEqual(sorted(_channels(records[0])), [1, 3])

    def test_device_group_requires_explicit_channels(self):
        with self.assertLogs(LOGGER, "WARNING"):
            record = device_record(
                {"address": "1.12", "name": "A", "model": "HDL-MR0410.431",
                 "device_type": "relay", "device_group": "a"},
                DEVICE_CATALOG,
                LOGGER,
            )
        self.assertIsNone(record)

    def test_no_device_group_keeps_default_identity_fields(self):
        record = device_record(
            {"address": "1.13", "name": "Plain", "model": "HDL-MR0410.431",
             "device_type": "relay", "channels": [{"number": 1, "name": "A"}]},
            DEVICE_CATALOG,
            LOGGER,
        )
        self.assertNotIn("device_group", record)
        self.assertEqual(record["channel_count"], 4)

    def test_device_group_can_have_its_own_suggested_area(self):
        record = device_record(
            {"address": "1.14", "name": "Bedroom A", "model": "HDL-MR0410.431",
             "device_type": "relay", "device_group": "bedroom_a",
             "suggested_area": "Bedroom A",
             "channels": [{"number": 1, "name": "A Light"}]},
            DEVICE_CATALOG,
            LOGGER,
        )
        self.assertEqual(record["suggested_area"], "Bedroom A")

    def test_normalize_dual_mode_does_not_warn_for_distinct_device_groups(self):
        # A module split into several device_group entries is not a
        # "redefined, last wins" conflict - normalize_dual_mode() must not
        # log the generic "defined multiple times" warning for it.
        raw = [
            {"address": "1.15", "name": "A", "model": "HDL-MR0410.431",
             "device_type": "relay", "device_group": "a",
             "channels": [{"number": 1, "name": "A1"}]},
            {"address": "1.15", "name": "B", "model": "HDL-MR0410.431",
             "device_type": "relay", "device_group": "b",
             "channels": [{"number": 2, "name": "B2"}]},
            {"address": "1.15", "name": "C", "model": "HDL-MR0410.431",
             "device_type": "relay", "device_group": "c",
             "channels": [{"number": 3, "name": "C3"}]},
        ]
        with self.assertNoLogs(LOGGER, "WARNING"):
            normalize_dual_mode(raw, DEVICE_CATALOG, LOGGER)

    def test_normalize_dual_mode_still_warns_for_same_group_redefinition(self):
        # Two entries at one address with the *same* device_group (or both
        # ungrouped) really is "last one wins" - still worth the warning.
        raw = [
            {"address": "1.16", "name": "A", "model": "HDL-MR0410.431",
             "device_type": "relay", "device_group": "a",
             "channels": [{"number": 1, "name": "A1"}]},
            {"address": "1.16", "name": "A again", "model": "HDL-MR0410.431",
             "device_type": "relay", "device_group": "a",
             "channels": [{"number": 2, "name": "A2"}]},
        ]
        with self.assertLogs(LOGGER, "WARNING") as cm:
            normalize_dual_mode(raw, DEVICE_CATALOG, LOGGER)
        self.assertTrue(any("defined multiple times" in m for m in cm.output))

    def test_normalize_dual_mode_still_warns_mixing_entity_and_device_centric(self):
        # Mixing formats at one address is unrelated to device_group and
        # must keep warning regardless.
        raw = [
            {"address": "1.17", "name": "Sensor", "model": "HDL-MSP02.4C",
             "entities": [{"type": "temperature", "name": "T", "object_id": "t"}]},
            {"address": "1.17", "name": "Relay", "model": "HDL-MR0410.431",
             "device_type": "relay", "channels": [{"number": 1, "name": "R1"}]},
        ]
        with self.assertLogs(LOGGER, "WARNING") as cm:
            normalize_dual_mode(raw, DEVICE_CATALOG, LOGGER)
        self.assertTrue(any("defined multiple times" in m for m in cm.output))


class RuntimeManagedDevicesTest(unittest.TestCase):
    def _hass(self, entry_ids, yaml_devices, disabled=(), ignored=()):
        entries = [
            SimpleNamespace(
                entry_id=i,
                disabled_by="user" if i in disabled else None,
                source="ignore" if i in ignored else "user",
            )
            for i in entry_ids
        ]
        return SimpleNamespace(
            data={DATA_BUSPRO_CONFIG: {"yaml_managed_devices": yaml_devices}},
            config_entries=SimpleNamespace(async_entries=lambda domain: entries),
        )

    def test_first_entry_gets_yaml_devices_ui_wins(self):
        yaml_devices = [{"address": "1.10"}, {"address": "1.50"}]
        hass = self._hass(["e1", "e2"], yaml_devices)
        first = SimpleNamespace(entry_id="e1", options={"managed_devices": [{"address": "1.50"}]})
        second = SimpleNamespace(entry_id="e2", options={})
        self.assertEqual(
            [d["address"] for d in runtime_managed_devices(hass, first)], ["1.50", "1.10"]
        )
        self.assertEqual(runtime_managed_devices(hass, second), [])

    def test_disabled_and_ignored_entries_never_own_yaml_devices(self):
        yaml_devices = [{"address": "1.10"}]
        hass = self._hass(["old", "skip", "e2"], yaml_devices, disabled={"old"}, ignored={"skip"})
        active = SimpleNamespace(entry_id="e2", options={})
        self.assertEqual(
            [d["address"] for d in runtime_managed_devices(hass, active)], ["1.10"]
        )
        disabled = SimpleNamespace(entry_id="old", options={})
        self.assertEqual(runtime_managed_devices(hass, disabled), [])

    def test_hass_without_data_dict(self):
        entry = SimpleNamespace(entry_id="e1", options={"managed_devices": [{"address": "1"}]})
        self.assertEqual(runtime_managed_devices(MagicMock(), entry), [{"address": "1"}])


class ManagedDeviceInfoTest(unittest.TestCase):
    def test_plain_device_keeps_the_pre_existing_bare_address_identity(self):
        info = managed_device_info(
            {"address": "1.10", "name": "Relays", "model": "HDL-MR0410.431"}
        )
        self.assertEqual(info["identifiers"], {("buspro", "1.10")})
        self.assertEqual(info["serial_number"], "1.10")

    def test_device_group_gets_its_own_identity_and_suggested_area(self):
        info = managed_device_info(
            {
                "address": "1.10",
                "name": "Bedroom A",
                "model": "HDL-MR0410.431",
                "device_group": "bedroom_a",
                "suggested_area": "Bedroom A",
            }
        )
        self.assertEqual(info["identifiers"], {("buspro", "1.10-bedroom_a")})
        # The physical address, not the per-group identifier, is preserved
        # for diagnostics (it still identifies the real bus module).
        self.assertEqual(info["serial_number"], "1.10")
        self.assertEqual(info["suggested_area"], "Bedroom A")

    def test_two_groups_of_one_address_get_distinct_identities(self):
        a = managed_device_info(
            {"address": "1.10", "name": "A", "model": "m", "device_group": "a"}
        )
        b = managed_device_info(
            {"address": "1.10", "name": "B", "model": "m", "device_group": "b"}
        )
        self.assertNotEqual(a["identifiers"], b["identifiers"])


if __name__ == "__main__":
    unittest.main()
