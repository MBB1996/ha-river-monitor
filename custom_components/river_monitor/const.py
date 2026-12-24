"""Source roles and their canonical units."""
DOMAIN = "river_monitor"
FRONTEND_URL = "/river-monitor/frontend.js"
DEFAULT_NAME = "Limmat"
UNITS = {
    "level": "m", "flow": "m³/s", "temperature": "°C",
    "depth": "cm", "average": "cm", "difference": "cm", "relative": "%",
}
SOURCE_KEYS = ("level", "flow", "temperature", "depth", "average")

UNITS.update(height="m", datum="m", level_mean="m", level_delta="cm",
             flow_mean="m³/s", temp_mean="°C")

for hours in (1, 6, 24):
    UNITS[f"level_change_{hours}h"] = "cm"
    UNITS[f"flow_change_{hours}h"] = "m³/s"

UNITS["danger"] = None
