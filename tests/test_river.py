"""Reference measurements, the local calibration and failure modes."""
from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/river_monitor"))
import logic

HEADER = "measurementTime,discharge,waterLevel\r\n"
NOW = datetime(2026, 12, 24, 12, 10, tzinfo=timezone.utc)


class RiverTest(unittest.TestCase):
    def test_snapshot(self):
        values = logic.parse_observation(HEADER + '"2026-12-24T13:00:00+01:00","52.865","399.943"', NOW)
        values["average"] = logic.seasonal_depth(12)
        self.assertEqual(logic.calculate(values, 398.8), {
            "level": 399.943, "flow": 52.865, "depth": 114, "average": 132,
            "difference": -18, "relative": 86,
        })

    def test_months(self):
        self.assertEqual([logic.seasonal_depth(i) for i in range(1, 13)],
                         [128, 132, 134, 152, 187, 208, 193, 169, 153, 134, 132, 132])

    def test_below_datum(self):
        self.assertEqual(logic.calculate({"level":398, "average":128}, 398.8)["relative"], 0)

    def test_direct_depth_and_missing_average(self):
        out = logic.calculate({"level":400, "depth":55, "average":0}, 398.8)
        self.assertEqual(out["depth"], 55)
        self.assertNotIn("relative", out)

    def test_partial(self):
        values = logic.parse_observation(HEADER + "2026-12-24T12:00:00Z,0,", NOW)
        self.assertEqual(values, {"flow":0, "level":None})
        self.assertIsNone(logic.calculate(values,398.8)["depth"])

    def test_reject_stale_or_malformed(self):
        for text in ("<html>", HEADER, HEADER+"2026-12-22T12:00:00Z,3,400", HEADER+"invalid,3,400"):
            with self.assertRaises(ValueError):
                logic.parse_observation(text, NOW)

    def test_unit_conversion(self):
        self.assertEqual(logic.convert("1000", "L/s","m³/s"),1)
        self.assertEqual(logic.convert("1.3", "m","cm"),130)
        self.assertIsNone(logic.convert("3", "m","°C"))
        self.assertIsNone(logic.convert("unknown","m","m"))

    def test_letten(self):
        row = "<tr><td>1</td><td>Limmat-Zch. KW&nbsp;Letten</td><td>12:00</td><td><b>7,4</b>&nbsp;</td></tr>"
        self.assertEqual(logic.parse_temperature(row),7.4)
        self.assertIsNone(logic.parse_temperature(row.replace("Letten","Elsewhere")))
        self.assertIsNone(logic.parse_temperature(row.replace("7,4","---")))
