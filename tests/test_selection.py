"""Exercise both station search paths without a running HA frontend."""
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch


class Flow:
    def __init_subclass__(cls, **kwargs):
        pass

    def async_show_form(self, **data):
        return data


def module(name, **attrs):
    result = ModuleType(name)
    vars(result).update(attrs)
    return result


class SelectionTests(unittest.IsolatedAsyncioTestCase):
    async def test_location_and_coordinates(self):
        package = Path(__file__).resolve().parents[1] / "custom_components/river_monitor"
        identity = lambda value: value
        selector = SimpleNamespace(LocationSelector=identity, LocationSelectorConfig=dict,
                                   SelectSelector=identity, SelectSelectorConfig=dict,
                                   SelectSelectorMode=SimpleNamespace(DROPDOWN="dropdown"))
        modules = {
            "selection": module("selection", __path__=[str(package)]),
            "selection.public_data": module("selection.public_data", get_catalogue=AsyncMock()),
            "homeassistant": module("homeassistant", config_entries=SimpleNamespace(ConfigFlow=Flow, OptionsFlow=Flow)),
            "homeassistant.core": module("homeassistant.core", callback=identity),
            "homeassistant.helpers": module("homeassistant.helpers", entity_registry=None, selector=selector),
            "voluptuous": module("voluptuous", Schema=identity, Required=lambda key, **kw: (key, str(kw.get("default"))),
                                 Coerce=identity, All=lambda *args: args, Range=dict),
        }
        with patch.dict(sys.modules, modules):
            from selection.config_flow import RiverFlow, SNAPSHOT
            flow = RiverFlow()
            flow.hass = SimpleNamespace(config=SimpleNamespace(language="de"))
            flow.items = SNAPSHOT
            form = await flow.async_step_user({"station": "pick_location"})
            self.assertEqual(form["step_id"], "pick_location")
            self.assertIn("latitude", next(iter(form["data_schema"]))[1])
            point = {"latitude": 46.938, "longitude": 7.449}
            result = await flow.async_step_pick_location({"location": point})
            self.assertEqual(result["step_id"], "nearby")
            self.assertEqual(len(flow.nearby), 12)
            self.assertEqual(next(iter(flow.nearby)), "2135")
            form = await flow.async_step_user({"station": "coordinates"})
            self.assertEqual(form["step_id"], "coordinates")
            self.assertEqual(result, await flow.async_step_coordinates(point))
            form = await flow.async_step_nearby({"station": "2135"})
            self.assertEqual(form["step_id"], "method")
            self.assertEqual(flow.station, "2135")
            self.assertNotIn("location", flow.metadata)

            for number, default in (("2016", "profile"), ("2099", "werd"), ("2086", "profile_low"),
                                    ("2418", "off"), ("2113", "off")):
                form = await flow.async_step_user({"station":number})
                self.assertEqual(next(iter(form["data_schema"])), ("method", default))
            flow.previous = {"method":"off"}
            flow.station = "2016"
            flow.metadata = SNAPSHOT["2016"]
            form = await flow.async_step_method()
            self.assertEqual(next(iter(form["data_schema"])), ("method", "off"))
