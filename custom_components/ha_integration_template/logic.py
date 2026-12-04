"""Pure domain logic, intentionally independent of Home Assistant."""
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
