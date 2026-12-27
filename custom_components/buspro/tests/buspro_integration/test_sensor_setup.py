"""Tests for shared Sensor creation: get_sensor cache and catalog_sensor."""

import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from tests.bootstrap import ensure_homeassistant_stubs

ensure_homeassistant_stubs()

import custom_components.buspro as buspro_init
from custom_components.buspro.const import DEFAULT_SENSOR_PROFILE
from custom_components.buspro.helpers.entity import catalog_sensor

ADDRESS = (1, 10)


def _no_op_ensure_future(coro):
    try:
        coro.close()
    except AttributeError:
        pass
    return MagicMock(done=lambda: True, cancel=lambda: None)


class _Module:
    """Minimal stand-in exposing BusproModule.get_sensor."""

    get_sensor = buspro_init.BusproModule.get_sensor

    def __init__(self):
        self.hdl = MagicMock()
        self.hdl.client_address = (1, 100)
        self._sensor_devices = {}


class GetSensorCacheTest(unittest.TestCase):
    def setUp(self):
        patcher = patch("asyncio.ensure_future", side_effect=_no_op_ensure_future)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.module = _Module()

    def test_same_endpoint_returns_same_object(self):
        first = self.module.get_sensor(ADDRESS, profile="sensors_in_one")
        second = self.module.get_sensor(ADDRESS, profile="sensors_in_one")
        self.assertIs(first, second)

    def test_later_caller_enables_motion_uv_switch(self):
        legacy = self.module.get_sensor(ADDRESS, profile="sensors_in_one")
        managed = self.module.get_sensor(
            ADDRESS, profile="sensors_in_one", motion_uv_switch=201
        )
        self.assertIs(legacy, managed)
        self.assertEqual(legacy.motion_uv_switch, 201)

    def test_caller_without_switch_keeps_existing_switch(self):
        first = self.module.get_sensor(
            ADDRESS, profile="sensors_in_one", motion_uv_switch=201
        )
        self.module.get_sensor(ADDRESS, profile="sensors_in_one")
        self.assertEqual(first.motion_uv_switch, 201)

    def test_conflicting_switch_keeps_first_and_warns(self):
        first = self.module.get_sensor(
            ADDRESS, profile="sensors_in_one", motion_uv_switch=201
        )
        with self.assertLogs(buspro_init._LOGGER, level="WARNING"):
            self.module.get_sensor(
                ADDRESS, profile="sensors_in_one", motion_uv_switch=202
            )
        self.assertEqual(first.motion_uv_switch, 201)


class CatalogSensorTest(unittest.TestCase):
    def setUp(self):
        self.module = MagicMock()

    def _kwargs(self):
        return self.module.get_sensor.call_args.kwargs

    def test_missing_profile_uses_catalog(self):
        config = {"model": "HDL-MSP02.4C", "name": "Hall"}
        catalog_sensor(self.module, ADDRESS, config, None)
        self.assertEqual(self._kwargs()["profile"], "sensors_in_one")
        self.assertEqual(self._kwargs()["motion_uv_switch"], 201)

    def test_explicit_sensor_status_wins_over_catalog(self):
        config = {"model": "HDL-MSP02.4C", "name": "Hall"}
        catalog_sensor(self.module, ADDRESS, config, DEFAULT_SENSOR_PROFILE)
        self.assertEqual(self._kwargs()["profile"], DEFAULT_SENSOR_PROFILE)
        self.assertEqual(self._kwargs()["motion_uv_switch"], 201)

    def test_explicit_profile_wins_over_catalog(self):
        config = {"model": "HDL-MSP02.4C", "name": "Hall"}
        catalog_sensor(self.module, ADDRESS, config, "12in1")
        self.assertEqual(self._kwargs()["profile"], "12in1")
        self.assertEqual(self._kwargs()["motion_uv_switch"], 201)

    def test_managed_device_without_profile_uses_catalog(self):
        config = {"model": "HDL-MSP02.4C", "name": "Hall"}
        catalog_sensor(self.module, ADDRESS, config)
        self.assertEqual(self._kwargs()["profile"], "sensors_in_one")

    def test_unknown_model_keeps_configured_profile(self):
        config = {"model": "Buspro device", "name": "Hall"}
        catalog_sensor(self.module, ADDRESS, config, DEFAULT_SENSOR_PROFILE)
        self.assertEqual(self._kwargs()["profile"], DEFAULT_SENSOR_PROFILE)
        self.assertIsNone(self._kwargs()["motion_uv_switch"])


if __name__ == "__main__":
    unittest.main()
