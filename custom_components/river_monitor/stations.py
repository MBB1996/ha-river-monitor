"""FOEN river gauges, labels and published water temperature availability."""
STATIONS = {
    "2135": ("Aare · Bern, Schönau", True),
    "2016": ("Aare · Brugg", True),
    "2030": ("Aare · Thun", True),
    "2243": ("Limmat · Baden, Limmatpromenade", True),
    "2099": ("Limmat · Zürich, Unterhard", False),
    "2087": ("Reuss · Andermatt", False),
    "2018": ("Reuss · Mellingen", True),
    "2289": ("Rhein · Basel, Rheinhalle", False),
    "2011": ("Rhône · Sion", False),
    "2176": ("Sihl · Zürich, Sihlhölzli", True),
    "2044": ("Thur · Andelfingen", True),
    "2020": ("Ticino · Bellinzona", False),
}


def normalise(config):
    """Read 0.2 entries without rewriting the entity registry or storage."""
    data = dict(config)
    if "station" not in data:
        data["station"] = "2099" if data.pop("limmat", False) else "local"
        if data.get("depth"):
            data["method"] = "direct"
        elif data["station"] == "2099" and data.get("datum", 398.8) == 398.8:
            data["method"] = "werd"
        else:
            data["method"] = "datum" if "datum" in data else "off"
        if data["station"] == "2099" and data["method"] == "direct":
            data["legacy_mean"] = True
    return data


def reference(config):
    """Return an effective level offset in metres for the chosen site."""
    method = config["method"]
    if method == "werd" and config["station"] == "2099":
        return 398.8
    if method == "profile_low":
        return config["profile"]["lowest"]
    if method == "profile":
        return config["profile"]["datum"]
    if method == "datum":
        return config["datum"]
    if method == "pair":
        return config["ref_level"] - config["ref_depth"] / 100
    return None


def seasonal(config):
    return config["station"] == "2099" and (
        config["method"] == "werd" or config.get("legacy_mean", False)
    )


def metrics(config):
    station = config["station"]
    keys = {key for key in ("temperature", "level", "flow") if config.get(key)}
    if station != "local":
        keys.update(("danger", "level", "flow", "temperature", "height", "level_mean", "level_delta", "flow_mean"))
        if not config.get("temperature") and config.get("temp_station", "auto" if station != "2099" else "letten") != "letten":
            keys.add("temp_mean")
    if reference(config) is not None:
        keys.add("datum")
    if config["method"] != "off":
        keys.add("depth")
        if seasonal(config) or config.get("average") or (station != "local" and reference(config) is not None):
            keys.update(("average", "relative", "difference"))
    return keys


def query(station):
    """Allow only catalogue IDs. Keep the station-specific query small."""
    if not (len(station) == 4 and station.startswith("2") and station.isascii() and station.isdigit()):
        raise ValueError("Unknown station")
    return f"""
PREFIX hd: <https://environment.ld.admin.ch/foen/hydro/dimension/>
PREFIX obs: <https://environment.ld.admin.ch/foen/hydro/river/observation/>
PREFIX lake: <https://environment.ld.admin.ch/foen/hydro/lake/observation/>
SELECT ?measurementTime ?discharge ?waterLevel ?waterTemperature ?dangerLevel
WHERE {{
  VALUES ?observation {{ obs:{station} lake:{station} }}
  ?observation hd:measurementTime ?measurementTime .
  OPTIONAL {{ ?observation hd:discharge ?discharge . }}
  OPTIONAL {{ ?observation hd:waterLevel ?waterLevel . }}
  OPTIONAL {{ ?observation hd:dangerLevel ?dangerLevel . }}
  OPTIONAL {{ ?observation hd:waterTemperature ?waterTemperature . }}
}}
"""
