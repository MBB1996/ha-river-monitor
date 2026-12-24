"""One local subscription per river, with independent availability per metric."""
import asyncio
from collections import deque
from time import monotonic
from datetime import datetime, timedelta
import logging
from zoneinfo import ZoneInfo

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, CoordinatorEntity

from .api import fetch_gauge, fetch_temperature
from .const import DOMAIN, SOURCE_KEYS, UNITS
from .catalogue import CANTONAL, SNAPSHOT, label, temp_station, temp_label
from .public_data import live, history
from .climate import NORMALS
from .stations import normalise, metrics, reference, seasonal
from .logic import changes, calculate, convert, seasonal_depth

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry, async_add_entities):
    config = normalise(entry.options or entry.data)
    if "source_entity" in config:
        # Preserve the 0.1 demo until the user configures actual river inputs.
        from .legacy import async_setup_entry as setup_demo
        await setup_demo(hass, entry, async_add_entities)
        return
    sources = {key: config[key] for key in SOURCE_KEYS if config.get(key)}
    station = config["station"]
    datum = reference(config)
    keys = metrics(config)
    samples = deque(maxlen=300)
    keys.update(f"{k}_change_{h}h" for k in ("level", "flow") if k in keys for h in (1, 6, 24))
    network_keys = {"level", "flow"}
    thermometer = temp_station(config)
    if station == thermometer:
        network_keys.add("temperature")
    remote = station != "local"
    coordinator = DataUpdateCoordinator(hass, _LOGGER, name=entry.title, config_entry=entry)
    observation = {}
    temperature = None
    metadata = config.get("metadata") or SNAPSHOT.get(station, {})
    normals = NORMALS.get(station, {})
    thermal = NORMALS.get(thermometer, {})
    archive = {}
    if thermometer in CANTONAL:
        keys.discard("temp_mean")
    remote_temp = thermometer in CANTONAL and "temperature" not in sources

    @callback
    def update(event=None):
        values = dict(observation)
        if remote_temp:
            values["temperature"] = temperature
        month = datetime.now(ZoneInfo("Europe/Zurich")).month
        values["height"] = config.get("height", metadata.get("elevation"))
        values["datum"] = datum
        values["flow_mean"] = (normals["means"][month-1] if "means" in normals else archive.get(("Q", month)))
        values["temp_mean"] = (thermal["tmeans"][month-1] if "tmeans" in thermal else
                               archive.get(("WT", month)) if station == thermometer else None)
        mean = values["level_mean"] = config.get("level_ref", archive.get(("W", month)))
        if mean is not None and datum is not None and mean >= datum:
            values["average"] = round((mean - datum)*100)
        if seasonal(config):
            values["average"] = seasonal_depth(month)
        for key, entity_id in sources.items():
            state = hass.states.get(entity_id)
            values[key] = convert(state.state, state.attributes.get("unit_of_measurement"),
                                  UNITS[key]) if state else None
        if values.get("level") is not None and mean is not None:
            values["level_delta"] = round((values["level"] - mean)*100, 1)
        values.update(changes(samples, monotonic(), values))
        coordinator.async_set_updated_data(calculate(
            values, datum, surveyed=config["method"] in ("profile", "profile_low")
        ))

    unavailable = set()

    async def read_station(number, requested):
        readings = await fetch_gauge(hass, number)
        if any(readings.get(key) is None for key in requested):
            backup = await live(hass, number)
            for key in requested:
                if readings.get(key) is None:
                    readings[key] = backup.get(key)
        if requested and all(readings.get(key) is None for key in requested):
            if number not in unavailable:
                _LOGGER.warning("Station %s has no requested readings from LINDAS or FOEN", number)
                unavailable.add(number)
        else:
            unavailable.discard(number)
        return readings

    async def refresh(now=None):
        nonlocal observation
        fresh = await read_station(station, network_keys - sources.keys()) if remote else {}
        if station != "local" and thermometer != station and thermometer not in CANTONAL and "temperature" not in sources:
            other = await read_station(thermometer, {"temperature"})
            fresh["temperature"] = other.get("temperature")
        observation = fresh
        update()

    async def refresh_temperature(now=None):
        nonlocal temperature
        temperature = await fetch_temperature(hass, thermometer)
        update()

    async def refresh_history(now=None):
        year = datetime.now(ZoneInfo("Europe/Zurich")).year
        result = await history(hass, station, year)
        if result:
            archive.clear()
            archive.update(result)
            update()

    if sources:
        entry.async_on_unload(async_track_state_change_event(hass, list(sources.values()), update))
    if remote_temp:
        await asyncio.gather(refresh(), refresh_temperature())
        entry.async_on_unload(async_track_time_interval(hass, refresh_temperature, timedelta(minutes=15)))
    else:
        await refresh()
    entry.async_on_unload(async_track_time_interval(hass, refresh, timedelta(minutes=10)))
    if station != "local":
        entry.async_create_background_task(hass, refresh_history(), "River monthly means")
        entry.async_on_unload(async_track_time_interval(hass, refresh_history, timedelta(days=1)))
    async_add_entities(RiverSensor(coordinator, entry, key) for key in UNITS if key in keys)


class RiverSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:waves"

    def __init__(self, coordinator, entry, key):
        super().__init__(coordinator)
        if key == "danger":
            self._attr_state_class = None
            self._attr_icon = "mdi:alert-outline"
        self.key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name=entry.title)
        self._attr_native_unit_of_measurement = UNITS[key]
        config = normalise(entry.options or entry.data)
        # Only public gauge coordinates. Never send a home location or search point.
        station = config["station"]
        location = {} if station == "local" else (config.get("metadata") or SNAPSHOT.get(station, {}))
        self._attr_extra_state_attributes = {
            "river_easting": location.get("x"),
            "river_northing": location.get("y"),
            "river_temperature_station": None if config.get("temperature") else temp_station(config),
            "river_profile": config.get("profile"),
            "river_depth_method": config["method"],
            "river_reference": config.get("level_ref"),
            "river_period": (NORMALS.get(config["station"], {}).get("period") if key == "flow_mean"
                             else NORMALS.get(temp_station(config), {}).get("tperiod") if key == "temp_mean" else None),
            "river_station": config["station"],
            "river_label": label(config.get("metadata") or SNAPSHOT.get(config["station"], {})),
            "river_site": "Werdhölzli" if config["method"] == "werd" else config.get("site", ""),
            "river_limmat": seasonal(config),
            "river_temperature_site": temp_label(config) if config["station"] != "local" else "",
            "river_modelled": "depth" not in config,
            "river_source": config.get(key) if key in SOURCE_KEYS else None,
            "river_monitor_id": entry.entry_id, "river_metric": key, "river_name": entry.title,
        }

    @property
    def available(self):
        return super().available and self.native_value is not None

    @property
    def native_value(self):
        return self.coordinator.data.get(self.key)
