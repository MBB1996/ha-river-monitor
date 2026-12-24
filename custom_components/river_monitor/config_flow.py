"""Choose one gauge per entry, then a depth method and local inputs."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er, selector

from .const import DOMAIN, SOURCE_KEYS, UNITS
from .logic import convert, parse_numeric
from .stations import normalise
from .catalogue import CANTONAL, EXTRA, SNAPSHOT, label, nearest, temp_label, station_profile
from .public_data import get_catalogue


def dropdown(items):
    return selector.SelectSelector(selector.SelectSelectorConfig(
        options=[{"value": key, "label": label} for key, label in items.items()],
        mode=selector.SelectSelectorMode.DROPDOWN,
    ))


def validate(hass, data):
    errors = {}
    if data["station"] == "local":
        if data["method"] in ("pair", "datum") and not data.get("level"):
            errors["level"] = "missing_source"
        elif not any(data.get(key) for key in ("depth", "flow", "level", "temperature")):
            errors["base"] = "missing_source"
    for key in ("site", "name"):
        if key in data and not data[key].strip():
            errors[key] = "empty"
    for key in ("ref_level", "ref_depth", "datum", "level_ref", "height"):
        if key in data and parse_numeric(data[key]) is None:
            errors[key] = "invalid_unit"
    registry = er.async_get(hass)
    for key in SOURCE_KEYS:
        if not (entity_id := data.get(key)):
            continue
        item = registry.async_get(entity_id)
        state = hass.states.get(entity_id)
        if item and item.platform == DOMAIN:
            errors[key] = "recursive_source"
        elif state is None:
            errors[key] = "missing_source"
        elif state.state not in ("unknown", "unavailable") and convert(
            state.state, state.attributes.get("unit_of_measurement"), UNITS[key]
        ) is None:
            errors[key] = "invalid_unit"
    return errors


class StationSteps:
    """Keep the station fixed when editing to preserve the meaning of history."""

    existing = False

    async def async_step_method(self, user_input=None):
        if user_input is not None:
            self.method = user_input["method"]
            return await self.async_step_site()
        de = self.hass.config.language.startswith("de")
        methods = {
            "off": "Nur Messwerte" if de else "Readings only",
            "pair": "Pegel und bekannte lokale Tiefe" if de else "Gauge level and known local depth",
            "datum": "Bekannte Bezugshöhe" if de else "Known reference elevation",
            "direct": "Eigener Tiefensensor" if de else "Local depth sensor",
        }
        language = self.hass.config.language[:2]
        if language in ("fr", "it"):
            choices = (["Mesures seules", "Niveau et profondeur connus", "Altitude de référence connue", "Capteur local"]
                       if language == "fr" else ["Solo misure", "Livello e profondità noti", "Quota nota", "Sensore locale"])
            methods = dict(zip(methods, choices))
        if self.station == "2099":
            methods["werd"] = "Werdhölzli · 398.80 m"
        self.profile = self.previous.get("profile") or station_profile(self.station, self.metadata)
        preferred = "off"
        if self.profile:
            bed = self.profile
            mean_label, low_label, check_label = {
                "de": ("Mittlere Sohle", "Tiefster Sohlenpunkt", "Pegelquelle prüfen"),
                "fr": ("Fond moyen", "Point le plus bas", "Vérifier la source du niveau"),
                "it": ("Fondo medio", "Punto più basso", "Verificare la fonte del livello"),
            }.get(language, ("Mean bed", "Lowest bed point", "Check level source"))
            suffix = f'{bed["date"]} · Δ {bed["distance"]} m'
            if bed.get("check_level"):
                suffix += " · " + check_label
            methods["profile"] = f'BAFU · {mean_label} · {bed["datum"]} m · {suffix}'
            if bed.get("lowest") is not None:
                methods["profile_low"] = f'BAFU · {low_label} · {bed["lowest"]} m · {suffix}'
            if not bed.get("check_level"):
                preferred = "profile_low" if bed.get("prefer_low") else "profile"
        default = self.previous.get("method", "werd" if self.station == "2099" else preferred)
        if default not in methods:
            default = preferred
        return self.async_show_form(step_id="method", data_schema=vol.Schema({
            vol.Required("method", default=default): dropdown(methods)
        }), description_placeholders={"station": self.label})

    async def async_step_site(self, user_input=None):
        errors = {}
        if user_input is not None:
            data = {**user_input, "station": self.station, "method": self.method}
            data["metadata"] = self.metadata
            if self.method in ("profile", "profile_low"):
                data["profile"] = self.profile
                data["site"] = self.label
            errors = validate(self.hass, data)
            if not errors:
                title = data.pop("name", "").strip()
                return self.async_create_entry(title=title, data=data)

        defaults = dict(self.previous if user_input is None else user_input)
        if self.method == "datum" and self.profile:
            key = "lowest" if self.previous.get("method") == "profile_low" else "datum"
            defaults.setdefault("datum", self.profile[key])
            defaults.setdefault("site", self.label)
        if "elevation" in self.metadata:
            defaults.setdefault("height", self.metadata["elevation"])
        fields = {}

        def field(key, kind, required=False):
            marker = vol.Required if required else vol.Optional
            hints = {"suggested_value": defaults[key]} if key in defaults else {}
            fields[marker(key, description=hints)] = kind

        if not self.existing:
            fields[vol.Required("name", default=defaults.get("name", self.label))] = str
        if self.method in ("pair", "datum", "direct"):
            field("site", str, True)
        if self.method == "pair":
            field("ref_level", vol.Coerce(float), True)
            field("ref_depth", vol.All(vol.Coerce(float), vol.Range(min=0)), True)
        elif self.method == "datum":
            field("datum", vol.Coerce(float), True)
        if self.station != "local":
            field("level_ref", vol.Coerce(float))
            field("height", vol.Coerce(float))
            choices = {"auto": "Auto · " + temp_label({"station": self.station, "metadata": self.metadata}),
                       self.station: self.label}
            choices.update({k: ("BS · " if k == "bs_weil" else "TG/SH · " if k.startswith("tg_") else "ZH · ") + v
                            for k, v in CANTONAL.items()})
            choices.update({k: f"{v} ({k})" for k, v in EXTRA.items()})
            choices.update({k: f"{label(v)} ({k})" for k, v in sorted(
                SNAPSHOT.items(), key=lambda t: label(t[1])) if v.get("temp")})
            fields[vol.Required("temp_station", default=defaults.get("temp_station", "auto"))] = dropdown(choices)
        for key in SOURCE_KEYS:
            if key == "depth" and self.method != "direct":
                continue
            if key == "average" and self.method == "off":
                continue
            field(key, selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor")),
                  key == "depth")
        return self.async_show_form(step_id="site", data_schema=vol.Schema(fields),
                                    errors=errors, description_placeholders={"station": self.label})

    @property
    def label(self):
        return label(self.metadata) or "Home Assistant"


class RiverFlow(StationSteps, config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            choice = user_input["station"]
            if choice == "pick_location":
                return await self.async_step_pick_location()
            if choice == "coordinates":
                return await self.async_step_coordinates()
            self.station = choice
            self.metadata = self.items.get(self.station, {})
            self.previous = {}
            return await self.async_step_method()
        self.items = await get_catalogue(self.hass)
        depth_label = {"de": "Tiefe", "fr": "Profondeur", "it": "Profondità"}.get(
            self.hass.config.language[:2], "Depth")
        items = {key: f"{label(info)} · {info.get('area', '')} ({key})"
                 + (f" · {depth_label}" if station_profile(key, info) or key == "2099" else "")
                 for key, info in sorted(self.items.items(), key=lambda t: label(t[1]))}
        map_label, coordinates_label = {
            "de": ("Karte", "Koordinaten"),
            "fr": ("Carte", "Coordonnées"),
            "it": ("Mappa", "Coordinate"),
        }.get(self.hass.config.language[:2], ("Map", "Coordinates"))
        items = {"pick_location": map_label, "coordinates": coordinates_label, **items}
        items["local"] = "Home Assistant · " + (
            "Eigene Sensoren" if self.hass.config.language.startswith("de") else "Local sensors")
        return self.async_show_form(step_id="user", data_schema=vol.Schema({
            vol.Required("station", default="2099"): dropdown(items)
        }))

    async def async_step_pick_location(self, user_input=None):
        if user_input is not None:
            return await self._show_nearest(user_input["location"])
        # Render an explicit initial marker even before the first map interaction.
        centre = {"latitude": 46.8, "longitude": 8.2}
        return self.async_show_form(step_id="pick_location", data_schema=vol.Schema({
            vol.Required("location", default=centre): selector.LocationSelector(
                selector.LocationSelectorConfig(radius=False, icon="mdi:map-marker")
            )
        }))

    async def async_step_coordinates(self, user_input=None):
        if user_input is not None:
            return await self._show_nearest(user_input)
        return self.async_show_form(step_id="coordinates", data_schema=vol.Schema({
            vol.Required("latitude"): vol.All(vol.Coerce(float), vol.Range(min=-90, max=90)),
            vol.Required("longitude"): vol.All(vol.Coerce(float), vol.Range(min=-180, max=180)),
        }))

    async def _show_nearest(self, point):
        distances = nearest(self.items, point["latitude"], point["longitude"])
        self.nearby = {k: f"{distance:.1f} km · {label(self.items[k])} ({k})"
                       for distance, k in distances}
        return await self.async_step_nearby()

    async def async_step_nearby(self, user_input=None):
        if user_input is not None:
            return await self.async_step_user(user_input)
        return self.async_show_form(step_id="nearby", data_schema=vol.Schema({
            vol.Required("station"): dropdown(self.nearby)
        }))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return RiverOptions()


class RiverOptions(StationSteps, config_entries.OptionsFlow):
    existing = True

    async def async_step_init(self, user_input=None):
        self.previous = normalise(self.config_entry.options or self.config_entry.data)
        self.station = self.previous["station"]
        self.metadata = self.previous.get("metadata") or SNAPSHOT.get(self.station, {})
        return await self.async_step_method()
