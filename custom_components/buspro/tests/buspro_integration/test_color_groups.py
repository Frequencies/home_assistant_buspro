"""Colour groups of dimmer channels: parsing, identities and YAML records."""

import logging
import unittest

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

from custom_components.buspro.catalog import DEVICE_CATALOG  # noqa: E402
from custom_components.buspro.managed.logic import (  # noqa: E402
    build_color_groups,
    format_color_groups,
    grouped_channels,
    managed_unique_ids,
    parse_color_groups,
    removed_managed_unique_ids,
)
from custom_components.buspro.yaml_compat.devices import device_record  # noqa: E402

LOGGER = logging.getLogger("test")


class ParseColorGroupsTest(unittest.TestCase):
    def test_groups_and_separators(self):
        self.assertEqual(parse_color_groups("1,2,3; 4 5 6 7", 8), [[1, 2, 3], [4, 5, 6, 7]])
        self.assertEqual(parse_color_groups("1,2,3\n4,5,6", 6), [[1, 2, 3], [4, 5, 6]])
        self.assertEqual(parse_color_groups("  ;  ", 6), [])
        self.assertEqual(parse_color_groups(None, 6), [])

    def test_invalid_groups(self):
        for text in ("1,2", "1,2,3,4,5", "1,2,x", "1,2,7", "0,1,2", "1,2,3; 3,4,5"):
            with self.assertRaises(ValueError, msg=text):
                parse_color_groups(text, 6)

    def test_format_round_trip(self):
        groups = build_color_groups("buspro", "1.40", "Kitchen", [[1, 2, 3], [4, 5, 6]])
        self.assertEqual(format_color_groups(groups), "1, 2, 3; 4, 5, 6")
        self.assertEqual(parse_color_groups(format_color_groups(groups), 6), [[1, 2, 3], [4, 5, 6]])


class BuildColorGroupsTest(unittest.TestCase):
    def test_defaults_and_kept_identity(self):
        groups = build_color_groups("buspro", "1.40", "Kitchen", [[1, 2, 3, 4]])
        self.assertEqual(groups, [{
            "channels": [1, 2, 3, 4],
            "name": "Kitchen RGBW",
            "object_id": "hdl_buspro_color_light_1_40_1_2_3_4",
            "unique_id": "buspro-1.40-color-1_2_3_4",
        }])
        groups[0]["name"] = "Under cabinet"
        rebuilt = build_color_groups(
            "buspro", "1.40", "Kitchen", [[1, 2, 3, 4], [5, 6, 7]], groups
        )
        self.assertEqual(rebuilt[0]["name"], "Under cabinet")
        self.assertEqual(rebuilt[1]["name"], "Kitchen RGB 2")

    def test_grouped_channel_lights_are_released(self):
        old = [{"address": "1.40", "channels": [
            {"number": n, "unique_id": f"ch{n}"} for n in range(1, 5)
        ]}]
        new = [dict(old[0], color_groups=build_color_groups(
            "buspro", "1.40", "Kitchen", [[1, 2, 3]]
        ))]
        self.assertEqual(grouped_channels(new[0]), {1, 2, 3})
        self.assertEqual(
            managed_unique_ids(new), {"ch4", "buspro-1.40-color-1_2_3"}
        )
        self.assertEqual(removed_managed_unique_ids(old, new), {"ch1", "ch2", "ch3"})
        self.assertEqual(
            removed_managed_unique_ids(new, old), {"buspro-1.40-color-1_2_3"}
        )


class YamlColorGroupsTest(unittest.TestCase):
    def _device(self, **extra):
        device = {
            "address": "1.40",
            "name": "Kitchen",
            "model": "HDL-MDLED0605.432",
            "device_type": "dimmer",
            "color_groups": [
                {"channels": [1, 2, 3], "name": "Cabinet"},
                {"channels": [4, 5, 6], "unique_id": "my_strip"},
            ],
        }
        device.update(extra)
        return device

    def test_dimmer_groups(self):
        record = device_record(self._device(), DEVICE_CATALOG, LOGGER)
        groups = record["color_groups"]
        self.assertEqual([g["channels"] for g in groups], [[1, 2, 3], [4, 5, 6]])
        self.assertEqual(groups[0]["name"], "Cabinet")
        self.assertEqual(groups[0]["unique_id"], "buspro-1.40-color-1_2_3")
        self.assertEqual(groups[1]["unique_id"], "my_strip")
        self.assertEqual(groups[1]["name"], "Kitchen RGB 2")

    def test_invalid_groups_are_ignored_with_a_warning(self):
        bad = self._device(color_groups=[{"channels": [1, 2, 9]}])
        with self.assertLogs(LOGGER, "WARNING"):
            record = device_record(bad, DEVICE_CATALOG, LOGGER)
        self.assertNotIn("color_groups", record)

    def test_groups_need_a_dimmer(self):
        relay = self._device(model="HDL-MR0410.431", device_type="relay",
                             color_groups=[{"channels": [1, 2, 3]}])
        with self.assertLogs(LOGGER, "WARNING"):
            record = device_record(relay, DEVICE_CATALOG, LOGGER)
        self.assertNotIn("color_groups", record)


if __name__ == "__main__":
    unittest.main()
