"""Read the selected public gauge and official cantonal temperatures."""
import asyncio
import csv
from datetime import datetime, timezone
import logging
from time import monotonic

from aiohttp import ClientError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .stations import query
from .logic import parse_observation, temperature_table, zurich_temperature, basel_temperature, thurgau_temperature
from .catalogue import ZH, TG

_LOGGER = logging.getLogger(__name__)


async def fetch_gauge(hass, station):
    session = async_get_clientsession(hass)
    try:
        async with asyncio.timeout(15):
            async with session.post(
                "https://ld.admin.ch/query", data={"query": query(station)},
                headers={"Accept": "text/csv"},
            ) as response:
                response.raise_for_status()
                return parse_observation(await response.text(), datetime.now(timezone.utc))
    except (TimeoutError, ClientError, ValueError, csv.Error) as err:
        _LOGGER.debug("LINDAS reading missing for %s (%s), trying FOEN", station, type(err).__name__)
        return {}


async def fetch_temperature(hass, source="letten"):
    """Share a short-lived Zurich response between all entries."""
    key = "tg" if source in TG else "bs" if source == "bs_weil" else "zh"
    cache = hass.data.setdefault("river_monitor_" + key, {})
    async with cache.setdefault("lock", asyncio.Lock()):
        if source in TG:
            if cache.get("until", 0) <= monotonic():
                try:
                    async with asyncio.timeout(15):
                        async with async_get_clientsession(hass).get(
                            "https://www.hydrodaten.tg.ch/data/internet/layers/30/index.json"
                        ) as response:
                            response.raise_for_status()
                            cache.update(rows=await response.json(content_type=None), until=monotonic()+300)
                except (TimeoutError, ClientError, ValueError):
                    return None
            return thurgau_temperature(cache["rows"], source, datetime.now(timezone.utc))
        if source == "bs_weil":
            try:
                async with asyncio.timeout(15):
                    async with async_get_clientsession(hass).get(
                        "https://data.bs.ch/api/explore/v2.1/catalog/datasets/100046/records",
                        params={"order_by": "startzeitpunkt desc", "limit": 1}
                    ) as response:
                        response.raise_for_status()
                        return basel_temperature(await response.json(content_type=None), datetime.now(timezone.utc))
            except (TimeoutError, ClientError, ValueError):
                return None
        if cache.get("until", 0) <= monotonic():
            rows = await _zurich(hass)
            cache.update(rows=rows, until=monotonic() + (300 if rows else 30))
        return zurich_temperature(cache["rows"], ZH[source], datetime.now(timezone.utc))


async def _zurich(hass):
    session = async_get_clientsession(hass)
    try:
        async with asyncio.timeout(20):
            async with session.get(
                "https://hydroproweb.zh.ch/Listen/AktuelleWerte/AktWassertemp.html",
                headers={"User-Agent": "Mozilla/5.0"},
            ) as response:
                response.raise_for_status()
                body = await response.read()
                try:
                    html = body.decode("utf-8")
                except (UnicodeError, LookupError):
                    html = body.decode("latin-1")
                return await hass.async_add_executor_job(temperature_table, html)
    except (TimeoutError, ClientError, ValueError) as err:
        _LOGGER.warning("Zurich temperature source unavailable (%s)", type(err).__name__)
        return {}
