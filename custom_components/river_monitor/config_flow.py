"""Discover the Limmat preset locally and support arbitrary river gauges."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er, selector

from .const import DEFAULT_NAME, DOMAIN, PRESET, UNITS
from .logic import convert, parse_numeric


def form(flow, step, defaults, errors):
    fields = {}
    if step == "user":
        fields[vol.Required("name", default=defaults.get("name", "River Monitor"))] = str
    fields[vol.Required("limmat", default=defaults.get("limmat", False))] = bool
    for key in (*PRESET, "datum"):
        field = vol.Optional(key, description={"suggested_value": defaults[key]} if key in defaults else {})
        fields[field] = (vol.Coerce(float) if key == "datum" else
                         selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor")))
    return flow.async_show_form(step_id=step, data_schema=vol.Schema(fields), errors=errors)


def validate(hass, data):
    errors = {}
    if not data.get("limmat") and not data.get("depth") and (not data.get("level") or parse_numeric(data.get("datum")) is None):
        errors["base"] = "need_depth"
    registry = er.async_get(hass)
    for key in PRESET:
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


class RiverFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        defaults = {k: v for k, v in PRESET.items() if self.hass.states.get(v)}
        defaults.update(name=DEFAULT_NAME, limmat=True)
        errors = {}
        if user_input is not None:
            errors = validate(self.hass, user_input)
            if not errors:
                title = user_input.pop("name").strip() or "River Monitor"
                return self.async_create_entry(title=title, data=user_input)
        return form(self, "user", user_input or defaults, errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return RiverOptions()


class RiverOptions(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        defaults = self.config_entry.options or self.config_entry.data
        errors = {}
        if user_input is not None:
            errors = validate(self.hass, user_input)
            if not errors:
                return self.async_create_entry(title="", data=user_input)
        return form(self, "init", user_input if user_input is not None else defaults, errors)
