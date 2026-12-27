"""Bus-scan results map to the right catalog model / platform split."""

import unittest

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

from custom_components.buspro.flow import helpers as fh
from custom_components.buspro.bus_scanner import DiscoveredDevice


def _device(channel_count, dimmer_evidence):
    return DiscoveredDevice(
        subnet_id=1,
        device_id=20,
        type_code="0x0000",
        type_name="Unknown",
        channel_count=channel_count,
        op_codes={"ReadStatusOfChannelsResponse"},
        dimmer_evidence=dimmer_evidence,
    )


class ScanMappingTest(unittest.TestCase):
    def test_regular_dimmer_stays_dimmer(self):
        self.assertEqual(fh.infer_device_type(_device(4, True)), "dimmer")

    def test_relay_stays_relay(self):
        self.assertEqual(fh.infer_device_type(_device(12, False)), "relay")

    def test_twelve_channels_with_dimmer_levels_is_mixed_output(self):
        dev = _device(12, True)
        device_type = fh.infer_device_type(dev)
        self.assertEqual(device_type, "mixed_output")
        self.assertEqual(fh.pick_model(device_type, 12), "HDL-MHIOU.432")

    def test_mixed_output_scan_record_routes_channels_per_platform(self):
        dev = _device(12, True)
        record = fh.build_managed_device(
            dev, "mixed_output", "HDL-MHIOU.432", "Mixed"
        )
        types = {c["number"]: c["device_type"] for c in record["channels"]}
        self.assertEqual(types[1], "dimmer")
        self.assertEqual(types[2], "dimmer")
        self.assertTrue(all(types[n] == "relay" for n in range(3, 13)))
        self.assertTrue(
            record["channels"][0]["unique_id"].endswith("-dimmer-1")
        )


class ChannelTypeHintTest(unittest.TestCase):
    def test_mhiou_hint_groups_ranges_with_localized_labels(self):
        types = fh.DEVICE_CATALOG["HDL-MHIOU.432"]["channel_types"]
        hint = fh.channel_type_hint(
            {"component.buspro.selector.device_type.options.dimmer": "Variateur"},
            list(range(1, 13)),
            types,
        )
        self.assertEqual(hint, "1-2: Variateur; 3-12: Relay")

    def test_no_channel_types_gives_empty_hint(self):
        self.assertEqual(fh.channel_type_hint({}, [1, 2], None), "")


if __name__ == "__main__":
    unittest.main()
