"""Bus-scan results map to the right catalog model / platform split."""

import unittest

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

from custom_components.buspro.flow import helpers as fh
from custom_components.buspro.bus_scanner import (
    DiscoveredDevice,
    _decode_device_remark,
)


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


def _device_with_ops(op_codes, channel_count=None):
    return DiscoveredDevice(
        subnet_id=1,
        device_id=21,
        type_code="0x0000",
        type_name="Unknown",
        channel_count=channel_count,
        op_codes=set(op_codes),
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


class NewDeviceKindMappingTest(unittest.TestCase):
    def test_floor_heating_response_infers_floor_heating(self):
        dev = _device_with_ops({"ReadFloorHeatingStatusResponse"})
        device_type = fh.infer_device_type(dev)
        self.assertEqual(device_type, "floor_heating")
        self.assertEqual(fh.pick_model(device_type, dev.channel_count), "HDL-MFH04.432")

    def test_dry_contact_response_infers_dry_contact(self):
        dev = _device_with_ops({"ReadDryContactStatusResponse"})
        device_type = fh.infer_device_type(dev)
        self.assertEqual(device_type, "dry_contact")
        self.assertEqual(fh.pick_model(device_type, dev.channel_count), "HDL-MS04.432")

    def test_sensors_in_one_response_infers_multisensor(self):
        dev = _device_with_ops({"ReadSensorsInOneStatusResponse"})
        device_type = fh.infer_device_type(dev)
        self.assertEqual(device_type, "multisensor")
        # Channel-based picking can't apply (multisensor models have
        # channels=None); the conservative generic default is used instead.
        self.assertEqual(fh.pick_model(device_type, dev.channel_count), "HDL-MSP02.4C")

    def test_bare_sensor_status_response_stays_undetected(self):
        # ReadSensorStatusResponse alone is ambiguous between several device
        # kinds told apart only by configured profile, not by the opcode -
        # infer_device_type must not guess.
        dev = _device_with_ops({"ReadSensorStatusResponse"})
        self.assertIsNone(fh.infer_device_type(dev))

    def test_panel_ac_response_infers_ac(self):
        dev = _device_with_ops({"ReadPanelACResponse"})
        device_type = fh.infer_device_type(dev)
        self.assertEqual(device_type, "ac")
        self.assertEqual(
            fh.pick_model(device_type, dev.channel_count), "HDL Buspro AC Controller"
        )


class DeviceRemarkDecodeTest(unittest.TestCase):
    def test_decodes_null_padded_name(self):
        payload = list(b"Office AC\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00")
        self.assertEqual(_decode_device_remark(payload), "Office AC")

    def test_empty_payload_is_none(self):
        self.assertIsNone(_decode_device_remark([]))

    def test_shorter_than_name_length_does_not_crash(self):
        self.assertEqual(_decode_device_remark(list(b"Foo")), "Foo")

    def test_out_of_range_bytes_do_not_crash(self):
        # bytes() rejects ints outside 0..255; must be swallowed, not raised.
        self.assertIsNone(_decode_device_remark([300, 1, 2]))

    def test_non_printable_decode_is_treated_as_junk(self):
        # Control bytes have no null terminator and decode to non-printable
        # characters under cp1251 - must not surface as a label.
        self.assertIsNone(_decode_device_remark([0x01] * 20))

    def test_scanner_records_remark_and_label_shows_it(self):
        from custom_components.buspro.bus_scanner import BusScanner

        scanner = BusScanner.__new__(BusScanner)
        scanner._buspro = None
        scanner._found = {}

        class _Telegram:
            source_address = (1, 21)
            udp_address = None
            udp_data = None
            source_device_type = None

            class _Op:
                name = "RESPONSE_QUERY_12in1_FROM_SETUP_TOOL_1"

            operate_code = _Op()
            payload = list(b"Lounge AC\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00")

        scanner._on_telegram(_Telegram())
        dev = scanner._found[(1, 21)]
        self.assertEqual(dev.remark, "Lounge AC")
        self.assertIn('"Lounge AC"', dev.summary())
        label = fh.scan_device_label(dev, "AC", "HDL Buspro AC Controller", "{count} ch")
        self.assertIn('"Lounge AC"', label)


class ChannelTypeHintTest(unittest.TestCase):
    def test_mhiou_hint_groups_ranges_with_localized_labels(self):
        types = fh.DEVICE_CATALOG["HDL-MHIOU.432"].channel_types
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
