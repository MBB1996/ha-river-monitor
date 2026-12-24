"""Offline Swiss station metadata plus live catalogue overlays."""
import math
import re

from .bafu_snapshot import SNAPSHOT
from .profiles import PROFILES

# Explicit proxy locations for the four original stations without a thermometer.
PROXIES = {"2289": "2613", "2020": "2068", "2087": "2056", "2011": "2009"}


def label(item):
    return " · ".join(filter(None, (item.get("river"), item.get("site"))))


def merge_catalogue(rows):
    result = {key: dict(row) for key, row in SNAPSHOT.items()}
    for row in rows:
        number = str(row.get("no", ""))
        if not re.fullmatch(r"2[0-9]{3}", number) or not row.get("riverName"):
            continue
        if number not in result and re.search(r"see$|^lac |^lago ", row["riverName"], re.I):
            continue
        item = result.setdefault(number, {})
        item.update(river=row["riverName"], site=row.get("siteName") or item.get("site") or row.get("name") or number)
        for source, target in (("elevation","elevation"), ("adminName","area"), ("latitude","lat"),
                               ("longitude","lon"), ("localX","x"), ("localY","y")):
            if row.get(source) is not None:
                item[target] = row[source]
        if item.get("x", 0) < 2_000_000 and item.get("y", 0) > 2_000_000:
            item["x"], item["y"] = item["y"], item["x"]
    return result


def temp_station(config):
    number = config["station"]
    choice = config.get("temp_station", "auto")
    if choice != "auto":
        return choice
    if number == "2099":
        return "letten"
    if number in PROXIES:
        return PROXIES[number]
    gauge = SNAPSHOT.get(number)
    if not gauge or gauge.get("temp"):
        return number
    candidates = [(math.hypot(row["x"] - gauge["x"], row["y"] - gauge["y"]), key)
                  for key, row in SNAPSHOT.items()
                  if row.get("temp") and row["river"] == gauge["river"]]
    distance, nearest_id = min(candidates, default=(math.inf, number))
    return nearest_id if distance <= 15000 else number


def temp_label(config):
    if config.get("temperature"):
        return ""
    number = temp_station(config)
    if number == "letten":
        return "Letten"
    if number != config["station"] and number in SNAPSHOT:
        return f"{label(SNAPSHOT[number])} ({number})"
    return SNAPSHOT.get(number, {}).get("site") or config.get("metadata", {}).get("site", number)


def nearest(items, latitude, longitude):
    """swisstopo WGS84 → LV95 approximation for ranking, never for altitudes."""
    a = (latitude * 3600 - 169028.66) / 10000
    b = (longitude * 3600 - 26782.5) / 10000
    east = 2600072.37 + 211455.93*b - 10938.51*b*a - 0.36*b*a*a - 44.54*b**3
    north = 1200147.07 + 308807.95*a + 3745.25*b*b + 76.63*a*a - 194.56*b*b*a + 119.79*a**3
    return sorted((math.hypot(east-row["x"], north-row["y"])/1000, key)
                  for key, row in items.items() if row.get("x") and row.get("y"))[:12]


def station_profile(number, metadata):
    """Keep a relocated gauge from silently reusing its old survey."""
    profile = PROFILES.get(number)
    if profile is None:
        return None
    if metadata.get("x") is None or metadata.get("y") is None:
        return None
    if math.hypot(metadata["x"] - profile["gauge_x"], metadata["y"] - profile["gauge_y"]) > 3:
        return None
    return dict(profile)
