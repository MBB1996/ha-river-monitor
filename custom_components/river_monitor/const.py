"""Source roles and their canonical units."""
DOMAIN = "river_monitor"
FRONTEND_URL = "/river-monitor/frontend.js"
DEFAULT_NAME = "Limmat"
UNITS = {
    "level": "m", "flow": "m³/s", "temperature": "°C",
    "depth": "cm", "average": "cm", "difference": "cm", "relative": "%",
}
PRESET = {
    "level": "sensor.limmat_unterhard_wasserstand",
    "flow": "sensor.limmat_unterhard_abfluss",
    "temperature": "sensor.limmat_wassertemperatur_letten",
    "depth": "sensor.limmat_oberengstringen_wassertiefe",
    "average": "sensor.limmat_oberengstringen_langzeitmittel_wassertiefe",
}
