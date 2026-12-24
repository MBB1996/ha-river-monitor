"""Pure domain logic, intentionally independent of Home Assistant."""
import csv
from datetime import datetime, timedelta
import io
import math


def parse_numeric(value: object) -> float | None:
    """Return a finite number, never substitute zero for missing data."""
    if isinstance(value, bool):
        return None
    try:
        number = float(str(value))
    except (ValueError, TypeError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def calculate(values, datum, *, surveyed=False):
    """Use the local bed elevation only where no direct depth is configured."""
    result = dict(values)
    level = result.get("level")
    if "depth" not in result and level is not None and datum is not None:
        # Below a surveyed reference, the water may still occupy a deeper channel.
        if not surveyed or level >= datum:
            result["depth"] = round(max(0, (level - datum) * 100))
    depth = result.get("depth")
    average = result.get("average")
    if depth is not None and depth >= 0:
        depth = result["depth"] = math.floor(depth + 0.5)
    else:
        result["depth"] = depth = None
    if average is not None and average >= 0:
        average = result["average"] = math.floor(average + 0.5)
    else:
        result["average"] = average = None
    if depth is not None and average is not None:
        result["difference"] = depth - average
        if average > 0:
            result["relative"] = round(depth / average * 100)
    return result


def convert(value, unit, target):
    """Normalise compatible HA display units. Reject missing or unrelated units."""
    number = parse_numeric(value)
    if number is None:
        return None
    if unit == target:
        return number
    lengths = {"mm": 0.001, "cm": 0.01, "m": 1, "ft": 0.3048, "in": 0.0254}
    if target in lengths and unit in lengths:
        return number * lengths[unit] / lengths[target]
    if target == "°C" and unit == "°F":
        return (number - 32) / 1.8
    if target == "m³/s" and unit in ("m3/s", "L/s", "l/s"):
        return number if unit == "m3/s" else number / 1000
    return None


# Zürich-Unterhard 2099, monthly mean discharge in m³/s, 1938–2025.
MONTHLY_FLOW = (70, 74, 76, 93, 125, 145, 131, 109, 94, 76, 74, 74)


def seasonal_depth(month):
    """Local linear calibration for Werdhölzli only."""
    if not 1 <= month <= 12:
        raise ValueError("Invalid month")
    return round((0.528227 + 0.01070234 * MONTHLY_FLOW[month - 1]) * 100)


def parse_observation(text, now):
    """Use the latest timestamped row. Reject stale data and partial CSV headers."""
    rows = csv.DictReader(io.StringIO(text.lstrip("\ufeff").strip()))
    if not {"measurementTime", "discharge", "waterLevel"} <= set(rows.fieldnames or []):
        raise ValueError("Unexpected LINDAS headers")
    latest = None
    for row in rows:
        try:
            stamp = datetime.fromisoformat(row["measurementTime"] or "")
        except (ValueError, TypeError):
            continue
        if not stamp.tzinfo or not -timedelta(minutes=5) <= now - stamp <= timedelta(hours=2):
            continue
        if latest is None or stamp > latest[0]:
            latest = (stamp, row)
    if latest is None:
        raise ValueError("No fresh timestamped observation")
    row = latest[1]
    values = {"level": parse_numeric(row["waterLevel"]), "flow": parse_numeric(row["discharge"])}
    if "dangerLevel" in row and now - latest[0] <= timedelta(minutes=40):
        danger = parse_numeric(row["dangerLevel"])
        if danger in (1, 2, 3, 4, 5):
            values["danger"] = int(danger)
    if "waterTemperature" in row:
        values["temperature"] = parse_numeric(row["waterTemperature"])
    return values


def temperature_table(html):
    """Parse the Zurich table by exact station name, never by substring."""
    from html.parser import HTMLParser

    class Table(HTMLParser):
        def __init__(self):
            super().__init__()
            self.cells = []
            self.in_cell = False
            self.rows = {}

        def handle_starttag(self, tag, attrs):
            if tag == "tr":
                self.cells = []
                self.in_cell = False
            if tag == "br" and self.in_cell:
                self.cells[-1] += " "
            if tag == "td":
                self.cells.append("")
                self.in_cell = True

        def handle_data(self, data):
            if self.in_cell:
                self.cells[-1] += data

        def handle_endtag(self, tag):
            if tag in ("td", "tr"):
                self.in_cell = False
            if tag == "tr" and len(self.cells) >= 4:
                cells = [" ".join(c.split()) for c in self.cells]
                name = cells[0] if cells[1] == "°C" else cells[1]
                self.rows[name] = (cells[2], parse_numeric(cells[3].replace(",", ".")))

    parser = Table()
    parser.feed(html)
    parser.close()
    return parser.rows


def parse_temperature(html):
    return temperature_table(html).get("Limmat-Zch. KW Letten", ("", None))[1]


def zurich_temperature(rows, location, now):
    from zoneinfo import ZoneInfo
    stamp, value = rows.get(location, ("", None))
    try:
        date = datetime.strptime(stamp, "%H:%M %d.%m.%Y").replace(tzinfo=ZoneInfo("Europe/Zurich"))
    except ValueError:
        return None
    return value if -300 <= (now-date).total_seconds() <= 7200 else None


def basel_temperature(payload, now):
    try:
        row = payload["results"][0]
        date = datetime.fromisoformat(row["endezeitpunkt"])
        if -300 <= (now-date).total_seconds() <= 7200:
            return parse_numeric(row.get("rus_w_o_s3_te"))
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        pass
    return None


def monthly(rows, year):
    """Equal weight per distinct year. Ignore the current partial year."""
    from zoneinfo import ZoneInfo
    samples = {}
    for row in rows:
        value = parse_numeric(row.get("value"))
        try:
            date = datetime.fromisoformat(row["timestamp"]).astimezone(ZoneInfo("Europe/Zurich"))
        except (TypeError, ValueError, KeyError):
            continue
        if value is not None and year-10 <= date.year < year:
            samples.setdefault((row.get("parameterName"), date.month), {})[date.year] = value
    return {key: round(sum(values.values()) / len(values), 3)
            for key, values in samples.items() if len(values) >= 3}


def changes(samples, now, values):
    """Use a bounded, per-entry series. Missing endpoints stay unavailable."""
    while samples and samples[0][0] < now - 24*3600 - 720:
        samples.popleft()
    current = {key: values.get(key) for key in ("level", "flow")}
    if not samples or now - samples[-1][0] >= 300:
        samples.append((now, current))
    result = {}
    for hours in (1, 6, 24):
        target = now - hours*3600
        if samples[0][0] > target + 30:
            continue
        stamp, before = min(samples, key=lambda pair: abs(pair[0] - target))
        if abs(stamp - target) > 720:
            continue
        for key, value in current.items():
            if value is not None and before.get(key) is not None:
                factor = 100 if key == "level" else 1
                result[f"{key}_change_{hours}h"] = round((value-before[key])*factor, 3)
    return result


def thurgau_temperature(rows, source, now):
    """Use the portal's surface water layer and exact station number."""
    if not isinstance(rows, list):
        return None
    for row in rows:
        if not isinstance(row, dict) or row.get("metadata_station_no") != source.removeprefix("tg_"):
            continue
        if row.get("L1_stationparameter_no") != "WT" or row.get("L1_ts_unitsymbol") != "°C":
            continue
        try:
            age = (now - datetime.fromisoformat(row["L1_timestamp"])).total_seconds()
        except (KeyError, ValueError, TypeError):
            return None
        return parse_numeric(row.get("L1_ts_value")) if -300 <= age <= 7200 else None
    return None
