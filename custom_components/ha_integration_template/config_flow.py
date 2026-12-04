"""UI setup and options flow."""
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_NAME, STATE_UNKNOWN, STATE_UNAVAILABLE
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er, selector

from .const import CONF_SOURCE, DEFAULT_NAME, DOMAIN
from .logic import parse_numeric


def _schema(source: str | None = None, *, include_name: bool = False) -> vol.Schema:
    fields = {}
    if include_name:
        fields[vol.Required(CONF_NAME, default=DEFAULT_NAME)] = selector.TextSelector()
    key = vol.Required(CONF_SOURCE, default=source) if source else vol.Required(CONF_SOURCE)
    fields[key] = selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor"))
    return vol.Schema(fields)


def _source_error(hass, entity_id: str) -> str | None:
    state = hass.states.get(entity_id)
    if not entity_id.startswith("sensor.") or state is None:
        return "missing_source"
    registry_entry = er.async_get(hass).async_get(entity_id)
    if registry_entry is not None and registry_entry.platform == DOMAIN:
        return "recursive_source"
    if state.state not in (STATE_UNKNOWN, STATE_UNAVAILABLE) and parse_numeric(state.state) is None:
        return "not_numeric"
    return None


class TemplateConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Create independently configurable entries."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors = {}
        if user_input is not None:
            error = _source_error(self.hass, user_input[CONF_SOURCE])
            if error is None:
                name = user_input[CONF_NAME].strip() or DEFAULT_NAME
                return self.async_create_entry(title=name, data={CONF_SOURCE: user_input[CONF_SOURCE]})
            errors[CONF_SOURCE] = error
        return self.async_show_form(step_id="user", data_schema=_schema(include_name=True), errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return TemplateOptionsFlow()


class TemplateOptionsFlow(config_entries.OptionsFlow):
    """Change the source without changing the generated entity identity."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        errors = {}
        source = self.config_entry.options.get(CONF_SOURCE, self.config_entry.data[CONF_SOURCE])
        if user_input is not None:
            error = _source_error(self.hass, user_input[CONF_SOURCE])
            if error is None:
                return self.async_create_entry(title="", data=user_input)
            errors[CONF_SOURCE] = error
        return self.async_show_form(step_id="init", data_schema=_schema(source), errors=errors)
