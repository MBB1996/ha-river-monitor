"""Keep identifiers, readings and station names out of diagnostics."""
from .const import PRESET


async def async_get_config_entry_diagnostics(hass, entry):
    config = entry.options or entry.data
    return {"version": entry.version, "sources": {
        key: hass.states.get(config[key]) is not None
        for key in PRESET if config.get(key)
    }}
