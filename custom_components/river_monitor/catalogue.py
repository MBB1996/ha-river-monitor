"""Offline Swiss station metadata plus live catalogue overlays."""
import math
import re

from .bafu_snapshot import SNAPSHOT
from .profiles import PROFILES

# Reviewed same-river references. Never match homonyms such as the two Murg rivers.
ZH = {
    "zh_moenchaltorf": "Aabach-Mönchaltorf",
    "zh_niederuster": "Aabach-Niederuster",
    "zh_winterthur": "Eulach-Winterthur",
    "zh_wuelflingen": "Eulach-Wülflingen",
    "zh_wuerenlos": "Furtbach-Würenlos",
    "zh_furtmueli": "Geisslibach-Furtmüli",
    "zh_duebendorf": "Glatt-Dübendorf",
    "zh_rheinsfelden": "Glatt-Rheinsfelden (BAFU)",
    "zh_ruemlang": "Glatt-Rümlang",
    "zh_wuhrbruecke": "Glatt-Wuhrbrücke",
    "zh_rueti": "Jona-Rüti",
    "zh_zwillikon": "Jonen-Zwillikon",
    "zh_illnau": "Kempt-Illnau",
    "zh_kempt": "Kempt-Winterthur",
    "zh_dietikon": "Limmatkanal-KW Dietikon",
    "letten": "Limmat-Zch. KW Letten",
    "zh_reppisch": "Reppisch-Dietikon",
    "zh_ellikon": "Rhein - Ellikon a.R.",
    "zh_ruedlingen": "Rhein Rüdlingen",
    "zh_blattwag": "Sihl-Blattwag",
    "zh_sihlhoelzli": "Sihl-Zch.Sihlhölzli",
    "zh_freienstein": "Töss-Freienstein",
    "zh_raemismuehle": "Töss-Rämismühle",
    "zh_tuerlersee": "Türlersee",
    "zh_oberrieden": "Zürichsee-Oberrieden",
}
TG = {
    "tg_U2288": "Rhein Neuhausen Flurlinger Bruecke",
    "tg_U2181": "Thur Halden",
    "tg_F1253": "Rhein Diessenhofen",
    "tg_U2112": "Sitter Appenzell",
    "tg_F2230": "Aspibach Wigoltingen",
    "tg_S2001": "Bommer Weiher",
    "tg_00040": "Rheinfall oben",
    "tg_F1255": "Rhein St. Katharinental",
    "tg_F1265": "Geisslibach Bruecke Willisdorf",
    "tg_F2100": "Giessen Buerglen",
    "tg_F1042": "Salmsacher Aach Hefenhofen NAWA GQ",
    "tg_00005": "Rhein Stein am Rhein",
    "tg_F2200": "Kemmenbach Gruebmuehle",
    "tg_F5120": "Lauche Matzingen",
    "tg_F6100": "Luetzelmurg Aadorf",
    "tg_F2095": "Furtbach Bussnang",
    "tg_U2386": "Murg Frauenfeld",
    "tg_F1050": "Geusenbach Guettingen",
    "tg_U2374": "Necker Mogelsberg",
    "tg_00020": "Fulach Morgerenweiher",
    "tg_F5040": "Lauche Affeltrangen",
    "tg_F1030": "Feilenbach Roggwil",
    "tg_00032": "Durach Merishausen",
    "tg_F1180": "Feldbach Steckborn",
    "tg_M1090": "Altnau Steg Meteomedia",
    "tg_U2044": "Thur Andelfingen",
    "tg_U2126": "Murg Waengi",
    "tg_U2308": "Goldach Bleiche",
    "tg_F1048": "Eschelisbach Guettingen NAWA GQ",
    "tg_F1150": "Seerhein Gottlieben",
}
CANTONAL = {**ZH, **TG, "bs_weil": "Rhein · Weil am Rhein (RÜS)"}
EXTRA = {"2356": "Riale di Calneggia · Cavergno, Pontit"}

PROXIES = {"2289": "2613", "2020": "2068", "2087": "2056", "2011": "2009"}


PROXIES.update({
    "2312": "tg_F1042", "2032": "tg_M1090", "2132": "zh_freienstein", "2209": "zh_oberrieden",
    "2024": "2009", "2063": "2016", "2105": "2462", "2110": "2152",
    "2155": "2070", "2247": "2210", "2346": "2623", "2352": "2372",
    "2364": "2068", "2370": "2210", "2480": "2290", "2487": "2634",
    "2494": "2068", "2639": "2265", "2119": "2467", "2160": "2467",
    "2122": "2106", "2478": "2106",
})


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
    if number in CANTONAL:
        return CANTONAL[number]
    if number in EXTRA:
        return EXTRA[number]
    if number != config["station"] and number in SNAPSHOT:
        source = SNAPSHOT[number]
        gauge = SNAPSHOT.get(config["station"])
        if gauge:
            distance = math.hypot(gauge["x"]-source["x"], gauge["y"]-source["y"])/1000
            return f"{label(source)} ({number}, {distance:.1f} km)"
        return f"{label(source)} ({number})"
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
