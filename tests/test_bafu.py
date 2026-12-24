"""Fixture checks without Home Assistant or network access."""
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
import sys
import types
import unittest

pkg = types.ModuleType("test_gauge")
pkg.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components/river_monitor")]
sys.modules["test_gauge"] = pkg
from test_gauge.catalogue import SNAPSHOT, temp_station, nearest, merge_catalogue, label
from test_gauge.climate import NORMALS
from test_gauge.logic import changes, closest_section, match_bed, monthly, parse_observation
from test_gauge.stations import reference


class BafuTests(unittest.TestCase):
    def test_catalogue(self):
        self.assertEqual(len(SNAPSHOT), 188)
        self.assertEqual(sum(bool(v.get("temp")) for v in SNAPSHOT.values()), 82)
        for key, row in SNAPSHOT.items():
            self.assertGreater(row["elevation"], 0)
            thermometer = temp_station({"station": key})
            if thermometer not in (key, "letten"):
                self.assertTrue(SNAPSHOT[thermometer]["temp"])
                self.assertEqual(row["river"], SNAPSHOT[thermometer]["river"])
            for series in ("means", "tmeans"):
                if series in NORMALS.get(key, {}):
                    self.assertEqual(len(NORMALS[key][series]), 12)
        self.assertEqual(temp_station({"station":"2289", "temp_station":"2135"}), "2135")
        self.assertEqual(temp_station({"station":"2099"}), "letten")

    def test_search(self):
        self.assertEqual(nearest(SNAPSHOT, 46.938, 7.449)[0][1], "2135")
        items = merge_catalogue([dict(no="2999", riverName="Test", localX=1200000, localY=2600000)])
        self.assertEqual(items["2999"]["x"], 2600000)
        self.assertNotIn("2999", SNAPSHOT)

    def test_profile(self):
        gauge = dict(x=2600000, y=1200000, river="Aare", elevation=505)
        point = dict(easting=2600030, northing=1200000, riverName="Aare",
                     gwlNo="1", gewissAddress=100, surveyDate="2024-01-31")
        self.assertIsNone(closest_section([dict(point, riverName="B"), dict(point,easting=2600051)],gauge))
        self.assertIsNone(closest_section([point, dict(point,gwlNo="2")], gauge))
        section = closest_section([point],gauge)
        self.assertIsNone(match_bed(section,[dict(point,surveyDate="2020",meanBedLevel=450)]))
        profile = match_bed(section,[dict(point,meanBedLevel=499.2)])
        self.assertEqual(reference(dict(method="profile",profile=profile)),499.2)
        self.assertEqual(reference(dict(method="datum",profile=profile,datum=460)),460)

    def test_archive(self):
        rows = [dict(parameterName="W", timestamp=f"{y}-12-31T23:00:00Z", value=y-2000)
                for y in range(2022,2026)]
        self.assertEqual(monthly(rows,2026),{("W",1):23})
        self.assertEqual(monthly(rows[1:],2026),{})

    def test_trends(self):
        samples = deque()
        self.assertEqual(changes(samples, 0, {"level":400,"flow":25}), {})
        for h in (1,6,24):
            delta = changes(samples,h*3600,{"level":399.92,"flow":26})
            self.assertEqual(delta[f"level_change_{h}h"],-8)
            self.assertEqual(delta[f"flow_change_{h}h"],1)
        self.assertEqual(changes(samples, 26*3600, {"level":400}), {})

    def test_danger(self):
        now = datetime(2026,1,1,12,tzinfo=timezone.utc)
        csv = "measurementTime,waterLevel,discharge,dangerLevel\n2026-01-01T11:{}:00Z,400,50,{}"
        for minute, value, expected in [(55,3,3),(55,"Undefined",None),(55,6,None),(11,1,None)]:
            self.assertEqual(parse_observation(csv.format(minute,value),now).get("danger"),expected)
