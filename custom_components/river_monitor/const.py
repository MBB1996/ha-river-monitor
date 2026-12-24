"""Source roles and their canonical units."""
DOMAIN = "river_monitor"
FRONTEND_URL = "/river-monitor/frontend.js"
DEFAULT_NAME = "Limmat"
UNITS = {
    "level": "m", "flow": "m³/s", "temperature": "°C",
    "depth": "cm", "average": "cm", "difference": "cm", "relative": "%",
}
SOURCE_KEYS = ("level", "flow", "temperature", "depth", "average")
