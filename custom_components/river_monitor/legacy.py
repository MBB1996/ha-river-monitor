"""Event-driven example sensor. Replace with your product's domain logic."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event

from .const import DOMAIN

CONF_SOURCE = "source_entity"
from .logic import parse_numeric


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    source = entry.options.get(CONF_SOURCE, entry.data[CONF_SOURCE])
    async_add_entities([ReferenceSensor(entry, source)])


class ReferenceSensor(SensorEntity):
    """Mirror one numeric state; do not control physical devices."""

    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry, source: str) -> None:
        self._source = source
        self._attr_name = f"{entry.title} Reference"
        self._attr_unique_id = f"{entry.entry_id}_reference"
        self._attr_available = False
        self._attr_extra_state_attributes = {"reference_integration": DOMAIN, "reference_source": source}

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(async_track_state_change_event(self.hass, [self._source], self._source_changed))
        self._update_from_source()

    @callback
    def _source_changed(self, event) -> None:
        self._update_from_source()
        self.async_write_ha_state()

    @callback
    def _update_from_source(self) -> None:
        state = self.hass.states.get(self._source)
        value = parse_numeric(state.state) if state else None
        self._attr_available = value is not None
        self._attr_native_value = value
        self._attr_native_unit_of_measurement = state.attributes.get("unit_of_measurement") if state else None
