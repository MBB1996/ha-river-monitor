"""Read only the public LINDAS observation for station 2099."""
import asyncio
import csv
from datetime import datetime, timezone
import logging

from aiohttp import ClientError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .logic import parse_observation, parse_temperature

_LOGGER = logging.getLogger(__name__)
QUERY = """
PREFIX hd: <https://environment.ld.admin.ch/foen/hydro/dimension/>
PREFIX obs: <https://environment.ld.admin.ch/foen/hydro/river/observation/>
SELECT ?measurementTime ?discharge ?waterLevel
WHERE {
  obs:2099 hd:measurementTime ?measurementTime .
  OPTIONAL { obs:2099 hd:discharge ?discharge . }
  OPTIONAL { obs:2099 hd:waterLevel ?waterLevel . }
}
"""


async def fetch_limmat(hass):
    session = async_get_clientsession(hass)
    try:
        async with asyncio.timeout(15):
            async with session.post(
                "https://ld.admin.ch/query", data={"query": QUERY},
                headers={"Accept": "text/csv"},
            ) as response:
                response.raise_for_status()
                return parse_observation(await response.text(), datetime.now(timezone.utc))
    except (TimeoutError, ClientError, ValueError, csv.Error) as err:
        _LOGGER.warning("Station 2099 unavailable (%s)", type(err).__name__)
        return {}


async def fetch_temperature(hass):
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
                    html = body.decode(response.charset or "utf-8")
                except (UnicodeError, LookupError):
                    html = body.decode("latin-1")
                return await hass.async_add_executor_job(parse_temperature, html)
    except (TimeoutError, ClientError, ValueError) as err:
        _LOGGER.warning("Letten unavailable (%s)", type(err).__name__)
        return None
