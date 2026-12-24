"""Reference measurements, the local calibration and failure modes."""
from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/river_monitor"))
import logic

HEADER = "measurementTime,discharge,waterLevel\r\n"
NOW = datetime(2020, 12, 15, 12, 10, tzinfo=timezone.utc)


class RiverTest(unittest.TestCase):
    def test_snapshot(self):
        values = logic.parse_observation(HEADER + '"2020-12-15T13:00:00+01:00","50.125","399.940"', NOW)
        values["average"] = logic.seasonal_depth(12)
        self.assertEqual(logic.calculate(values, 398.8), {
            "level": 399.940, "flow": 50.125, "depth": 114, "average": 132,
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
        values = logic.parse_observation(HEADER + "2020-12-15T12:00:00Z,0,", NOW)
        self.assertEqual(values, {"flow":0, "level":None})
        self.assertIsNone(logic.calculate(values,398.8)["depth"])

    def test_reject_stale_or_malformed(self):
        for text in ("<html>", HEADER, HEADER+"2020-12-12T12:00:00Z,3,400", HEADER+"invalid,3,400"):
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


class TemperatureTest(unittest.TestCase):
    def test_regional_sources(self):
        stamp = datetime(2026,12,24,14,10,tzinfo=timezone.utc)
        table = logic.temperature_table("<tr><td>Töss-Freienstein</td><td>°C</td>"
            "<td>15:00<br>24.12.2026</td><td>8,4&nbsp;</td></tr>")
        self.assertEqual(logic.zurich_temperature(table, "Töss-Freienstein", stamp), 8.4)
        self.assertIsNone(logic.zurich_temperature(table, "Töss", stamp))
        self.assertIsNone(logic.zurich_temperature(table, "Töss-Freienstein", stamp.replace(hour=17)))
        data = {"results":[{"endezeitpunkt":"2026-12-24T14:00:00Z", "rus_w_o_s3_te":7.99}]}
        self.assertEqual(logic.basel_temperature(data, stamp), 7.99)
        self.assertIsNone(logic.basel_temperature(data, stamp.replace(hour=17)))
        self.assertIsNone(logic.basel_temperature({"results":[]}, stamp))

    def test_thurgau_surface_layer(self):
        now = datetime(2026,12,24,14,10,tzinfo=timezone.utc)
        row = dict(metadata_station_no="F1042", L1_stationparameter_no="WT", L1_ts_unitsymbol="°C",
                   L1_timestamp="2026-12-24T15:00:00+01:00", L1_ts_value="5.59")
        self.assertEqual(logic.thurgau_temperature([row], "tg_F1042", now), 5.59)
        self.assertIsNone(logic.thurgau_temperature([row], "tg_F1043", now))
        self.assertIsNone(logic.thurgau_temperature([row], "tg_F1042", now.replace(hour=18)))
        row["L1_stationparameter_no"] = "air"
        self.assertIsNone(logic.thurgau_temperature([row], "tg_F1042", now))
