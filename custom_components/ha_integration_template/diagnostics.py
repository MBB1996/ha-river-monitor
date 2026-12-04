"""Privacy-minimising example diagnostics."""
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_SOURCE


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict:
    source = entry.options.get(CONF_SOURCE, entry.data[CONF_SOURCE])
    state = hass.states.get(source)
    return {"entry_version": entry.version, "source_exists": state is not None,
            "source_available": state is not None and state.state not in ("unknown", "unavailable")}
