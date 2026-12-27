"""The integration package imports pybuspro itself (import-deadlock guard)."""

import subprocess
import sys
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[3]


class PyBusproPreimportTest(unittest.TestCase):
    def test_importing_the_integration_loads_the_protocol_library(self):
        # A fresh interpreter: nothing else may have imported pybuspro yet.
        code = textwrap.dedent(
            """
            import sys
            from tests.bootstrap import ensure_homeassistant_stubs
            ensure_homeassistant_stubs()
            import custom_components.buspro  # noqa
            base = "custom_components.buspro.pybuspro"
            missing = [m for m in (
                base + ".buspro",
                base + ".devices",
                base + ".devices.panel_settings",
                base + ".devices.sensor_settings",
                base + ".devices.climate",
            ) if m not in sys.modules]
            print(missing)
            """
        )
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=ROOT / "custom_components" / "buspro",
            env={"PYTHONPATH": f"{ROOT}:{ROOT / 'custom_components' / 'buspro'}"},
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "[]")


if __name__ == "__main__":
    unittest.main()
