"""Test site isolation and calibration independently of Home Assistant."""
from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/river_monitor"))
from logic import calculate, parse_observation
from stations import STATIONS, normalise, reference, metrics, seasonal, query


class StationTest(unittest.TestCase):
    def test_all_stations(self):
        self.assertEqual(len(STATIONS), 12)
        for station, (_, temp) in STATIONS.items():
            config = {"station": station, "method": "off"}
            self.assertIsNone(reference(config))
            self.assertFalse(seasonal(config))
            self.assertNotIn("depth", metrics(config))
            self.assertIn("temperature", metrics(config))
            self.assertIn(f"obs:{station} lake:{station}", query(station))
            if station != "2099":
                self.assertNotIn("2099", query(station))
                config["method"] = "werd"
                self.assertIsNone(reference(config))
                self.assertFalse(seasonal(config))

    def test_lake_without_discharge(self):
        self.assertIn("obs:2043 lake:2043", query("2043"))
        now = datetime(2026, 1, 2, 12, 5, tzinfo=timezone.utc)
        row = parse_observation("measurementTime,discharge,waterLevel,waterTemperature,dangerLevel\n"
                                "2026-01-02T12:00:00Z,,394.680,,", now)
        self.assertEqual(row["level"], 394.68)
        self.assertIsNone(row["flow"])

    def test_input_is_allowlisted(self):
        with self.assertRaises(ValueError):
            query("invalid")

    def test_pair(self):
        config = dict(station="2135", method="pair", ref_level=501.70, ref_depth=80)
        self.assertEqual(calculate({"level":501.85}, reference(config))["depth"],95)
        self.assertIn("average",metrics(config))
        self.assertIsNone(calculate({"level":None}, reference(config))["depth"])
        self.assertEqual(calculate({"level":500}, reference(config))["depth"],0)

    def test_previous_layout(self):
        data = normalise({"limmat":True})
        self.assertTrue({"level","flow","temperature","depth","average","relative","difference"} <= metrics(data))
        self.assertEqual(reference(data),398.80)
        self.assertTrue(seasonal(data))
        custom = normalise({"limmat":False,"level":"sensor.stage","datum":433.1})
        self.assertEqual(reference(custom),433.1)
        self.assertEqual(metrics(custom),{"level","depth","datum"})
        self.assertFalse(seasonal(custom))

    def test_temperature(self):
        text = "measurementTime,discharge,waterLevel,waterTemperature\n2026-01-02T12:00:00Z,25,500,3.5"
        now = datetime(2026,1,2,12,5,tzinfo=timezone.utc)
        self.assertEqual(parse_observation(text, now)["temperature"],3.5)
        self.assertIsNone(parse_observation(text[:-3], now)["temperature"])

    def test_direct(self):
        config = dict(station="2243",method="direct",depth="sensor.depth",average="sensor.mean")
        self.assertIsNone(reference(config))
        self.assertIn("relative",metrics(config))
        self.assertFalse(seasonal(config))
