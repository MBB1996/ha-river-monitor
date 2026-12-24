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


def calculate(values, datum):
    """Use the local bed elevation only where no direct depth is configured."""
    result = dict(values)
    level = result.get("level")
    if "depth" not in result and level is not None and datum is not None:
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
    if "waterTemperature" in row:
        values["temperature"] = parse_numeric(row["waterTemperature"])
    return values


def parse_temperature(html):
    """Read the fourth td of the Letten row, ignoring nested formatting."""
    from html.parser import HTMLParser

    class Table(HTMLParser):
        def __init__(self):
            super().__init__()
            self.cells = []
            self.in_cell = False
            self.value = None

        def handle_starttag(self, tag, attrs):
            if tag == "tr":
                self.cells = []
                self.in_cell = False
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
                label = " ".join(" ".join(self.cells).split())
                if "Limmat-Zch. KW Letten" in label:
                    self.value = parse_numeric(self.cells[3].replace("\xa0", "").strip().replace(",", "."))

    parser = Table()
    parser.feed(html)
    parser.close()
    return parser.value
