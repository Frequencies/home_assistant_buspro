"""Sensor and dry-contact input models."""

from ..const import DEVICE_TYPE_DRY_CONTACT, DEVICE_TYPE_MULTISENSOR


SENSOR_MODELS = {
    "HDL-MS04.432": {
        "device_type": DEVICE_TYPE_DRY_CONTACT,
        "channels": 4,
    },
    "HDL-MS24.232": {
        "device_type": DEVICE_TYPE_DRY_CONTACT,
        "channels": 24,
    },
    "HDL-MSP02.4C": {
        "device_type": DEVICE_TYPE_MULTISENSOR,
        "profile": "sensors_in_one",
        "capabilities": ("temperature", "illuminance", "motion"),
        # Motion is also broadcast as UV switch #201 (0xC9) via 0xE01D;
        # subscribing to it gives real-time updates between polls.
        "motion_uv_switch": 201,
        # Configuration block (0x1600/0x1602), decoded from Setup Tool
        # captures. Ranges are the ones HDL Buspro Setup Tool allows.
        "sensor_settings": {
            "temperature_compensation": (-5, 5),
            "illuminance_compensation": (-100, 100),
            "write_flag": 0x01,
            # No dry contacts or working-status LED on this model.
            "switches": (
                "sensor_broadcast",
                "temperature_sensor",
                "illuminance_sensor",
                "pir_sensor",
                "uv_switch_1",
                "uv_switch_2",
                "logic_condition",
                "pir_led",
                "constant_lighting",
            ),
            "constant_lighting": True,
        },
    },
    "HDL-MSP07M.4C": {
        "device_type": DEVICE_TYPE_MULTISENSOR,
        "profile": "sensors_in_one",
        "capabilities": (
            "temperature",
            "illuminance",
            "humidity",
            "motion",
            "dry_contact_1",
            "dry_contact_2",
        ),
        "sensor_settings": {
            "temperature_compensation": (-10, 10),
            "illuminance_compensation": None,
            "write_flag": 0x00,
            "switches": (
                "sensor_broadcast",
                "temperature_sensor",
                "illuminance_sensor",
                "pir_sensor",
                "dry_contact_1",
                "dry_contact_2",
                "uv_switch_1",
                "uv_switch_2",
                "logic_condition",
                "status_led",
                "pir_led",
                "constant_lighting",
            ),
            "constant_lighting": True,
        },
    },
    "HDL-MS08M.4C": {
        "device_type": DEVICE_TYPE_MULTISENSOR,
        "profile": "12in1",
        "capabilities": ("temperature", "illuminance", "motion"),
    },
    "HDL-MS12M.4C": {
        "device_type": DEVICE_TYPE_MULTISENSOR,
        "profile": "sensors_in_one",
        "capabilities": (
            "temperature",
            "illuminance",
            "humidity",
            "motion",
            "dry_contact_1",
            "dry_contact_2",
        ),
    },
}
