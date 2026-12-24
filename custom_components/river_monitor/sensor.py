"""One local subscription per river, with independent availability per metric."""
import asyncio
from datetime import datetime, timedelta
import logging
from zoneinfo import ZoneInfo

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, CoordinatorEntity

from .api import fetch_limmat, fetch_temperature
from .const import DOMAIN, SOURCE_KEYS, UNITS
from .logic import calculate, convert, seasonal_depth

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry, async_add_entities):
    config = entry.options or entry.data
    if "source_entity" in config:
        # Preserve the 0.1 demo until the user configures actual river inputs.
        from .legacy import async_setup_entry as setup_demo
        await setup_demo(hass, entry, async_add_entities)
        return
    sources = {key: config[key] for key in SOURCE_KEYS if config.get(key)}
    limmat = config.get("limmat", False)
    datum = config.get("datum", 398.80 if limmat else None)
    remote = limmat and not {"level", "flow"} <= sources.keys()
    coordinator = DataUpdateCoordinator(hass, _LOGGER, name=entry.title, config_entry=entry)
    observation = {}
    temperature = None
    remote_temp = limmat and "temperature" not in sources

    @callback
    def update(event=None):
        values = dict(observation)
        if limmat:
            values["temperature"] = temperature
            values["average"] = seasonal_depth(datetime.now(ZoneInfo("Europe/Zurich")).month)
        for key, entity_id in sources.items():
            state = hass.states.get(entity_id)
            values[key] = convert(state.state, state.attributes.get("unit_of_measurement"),
                                  UNITS[key]) if state else None
        coordinator.async_set_updated_data(calculate(values, datum))

    async def refresh(now=None):
        nonlocal observation
        if remote:
            observation = await fetch_limmat(hass)
        update()

    async def refresh_temperature(now=None):
        nonlocal temperature
        temperature = await fetch_temperature(hass)
        update()

    if sources:
        entry.async_on_unload(async_track_state_change_event(hass, list(sources.values()), update))
    if remote_temp:
        await asyncio.gather(refresh(), refresh_temperature())
        entry.async_on_unload(async_track_time_interval(hass, refresh_temperature, timedelta(minutes=15)))
    else:
        await refresh()
    if limmat:
        entry.async_on_unload(async_track_time_interval(hass, refresh, timedelta(minutes=10)))
    keys = set(sources) | {"depth"}
    if limmat:
        keys.update(("level", "flow", "average", "temperature"))
    if "average" in keys:
        keys.update(("difference", "relative"))
    async_add_entities(RiverSensor(coordinator, entry, key) for key in UNITS if key in keys)


class RiverSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:waves"

    def __init__(self, coordinator, entry, key):
        super().__init__(coordinator)
        self.key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name=entry.title)
        self._attr_native_unit_of_measurement = UNITS[key]
        config = entry.options or entry.data
        self._attr_extra_state_attributes = {
            "river_limmat": config.get("limmat", False),
            "river_modelled": "depth" not in config,
            "river_source": config.get(key),
            "river_monitor_id": entry.entry_id, "river_metric": key, "river_name": entry.title,
        }

    @property
    def available(self):
        return super().available and self.native_value is not None

    @property
    def native_value(self):
        return self.coordinator.data.get(self.key)
