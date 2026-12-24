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
from test_gauge.logic import changes, calculate, monthly, parse_observation
from test_gauge.stations import reference
from test_gauge.catalogue import station_profile, PROFILES, CANTONAL, ZH


class BafuTests(unittest.TestCase):
    def test_catalogue(self):
        self.assertEqual(len(SNAPSHOT), 188)
        self.assertEqual(sum(bool(v.get("temp")) for v in SNAPSHOT.values()), 82)
        for key, row in SNAPSHOT.items():
            self.assertGreater(row["elevation"], 0)
            thermometer = temp_station({"station": key})
            if thermometer != key and thermometer not in CANTONAL:
                self.assertTrue(SNAPSHOT[thermometer]["temp"])
                names = {"Birse": "Birs", "Sarine": "Saane"}
                self.assertEqual(names.get(row["river"], row["river"]), SNAPSHOT[thermometer]["river"])
            if row.get("temp"):
                self.assertEqual(key, thermometer)
            for series in ("means", "tmeans"):
                if series in NORMALS.get(key, {}):
                    self.assertEqual(len(NORMALS[key][series]), 12)
        self.assertEqual(temp_station({"station":"2289", "temp_station":"2135"}), "2135")
        self.assertEqual(temp_station({"station":"2099"}), "letten")

    def test_temperature_coverage(self):
        self.assertEqual(len(ZH), 25)
        other = [n for n in SNAPSHOT if temp_station({"station": n}) != n]
        self.assertEqual(len(other), 35)
        for n in other:
            self.assertEqual(temp_station({"station": n, "temp_station": n}), n)
        for n in ("2305", "2471", "2418"):
            self.assertEqual(temp_station({"station": n}), n)

    def test_search(self):
        self.assertEqual(nearest(SNAPSHOT, 46.938, 7.449)[0][1], "2135")
        items = merge_catalogue([dict(no="2999", riverName="Test", localX=1200000, localY=2600000)])
        self.assertEqual(items["2999"]["x"], 2600000)
        self.assertNotIn("2999", SNAPSHOT)

    def test_bundled_profiles(self):
        self.assertEqual(len(PROFILES), 65)
        self.assertEqual(len(PROFILES.keys() & SNAPSHOT.keys()), 64)
        self.assertEqual(sum(p["lowest"] is not None for p in PROFILES.values()), 61)
        for n, bed in PROFILES.items():
            self.assertGreater(bed["datum"], 0)
            self.assertLessEqual(bed["distance"], 50)
            self.assertIsNone(station_profile(n, {"x": 0, "y": 0}))
            if n in SNAPSHOT:
                self.assertEqual(station_profile(n, SNAPSHOT[n]), bed)
            for key, method in (("datum", "profile"), ("lowest", "profile_low")):
                if bed[key] is None:
                    continue
                datum = reference(dict(method=method, profile=bed))
                self.assertEqual(datum, bed[key])
                self.assertEqual(calculate({"level":datum+1.25}, datum, surveyed=True)["depth"],125)
                self.assertIsNone(calculate({"level":datum-0.1}, datum, surveyed=True)["depth"])
                self.assertIsNone(calculate({}, datum, surveyed=True)["depth"])
            if bed["lowest"] is not None:
                self.assertLessEqual(bed["lowest"], bed["datum"])
        for n in ("2020", "2469", "2418", "2156", "2043"):
            self.assertNotIn(n, PROFILES)
        self.assertEqual(PROFILES["2099"]["datum"],398.59)
        self.assertEqual(reference(dict(method="werd",station="2099")),398.8)
        self.assertEqual(reference(dict(method="datum",datum=450)),450)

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
