"""Public FOEN data adapters. Local site labels and user coordinates never leave HA."""
import asyncio
from datetime import datetime, timezone
import logging
import re
from time import monotonic

from aiohttp import ClientError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .catalogue import merge_catalogue

_LOGGER = logging.getLogger(__name__)
ENDPOINT = "https://data.bafu.admin.ch/api"
CATALOGUE = """
{ water { observations {
 stations(where:{status:{_eq:"Aufgebaut"}}, limit:10000) {
   no name riverName siteName latitude longitude localX localY elevation adminName
 }
} } }
"""


async def graphql(hass, query, variables=None):
    """Do not block device startup on a failed provider."""
    try:
        async with asyncio.timeout(10):
            async with async_get_clientsession(hass).post(
                ENDPOINT, json={"query": query, "variables": variables or {}}
            ) as response:
                response.raise_for_status()
                payload = await response.json(content_type=None)
                if payload.get("errors"):
                    _LOGGER.debug("FOEN returned GraphQL errors for %s", query.strip().split("{")[0])
                return payload.get("data") or {}
    except (TimeoutError, ClientError, ValueError, AttributeError) as exc:
        _LOGGER.debug("FOEN request unavailable (%s)", type(exc).__name__)
        return {}


async def get_catalogue(hass):
    cache = hass.data.setdefault("river_monitor_catalogue", {})
    if cache.get("until", 0) > monotonic():
        return cache["items"]
    response = await graphql(hass, CATALOGUE)
    rows = ((response.get("water") or {}).get("observations") or {}).get("stations") or []
    items = merge_catalogue(rows)
    cache.update(items=items, until=monotonic() + (86400 if rows else 600))
    return items


async def live(hass, station):
    if not re.fullmatch(r"2[0-9]{3}", station):
        return {}
    result = await graphql(hass, """
    query Live($n:String!) { water { observations {
      data_live(where:{stationNo:{_eq:$n}},limit:10000) {
        stationNo parameterName timestamp value
      }
    } } }""", {"n": station})
    rows = ((result.get("water") or {}).get("observations") or {}).get("data_live") or []
    return latest(rows, station, datetime.now(timezone.utc))


def latest(rows, station, now):
    from .logic import parse_numeric
    output = {}
    for row in rows:
        key = {"Q": "flow", "W": "level", "WT": "temperature"}.get(row.get("parameterName"))
        value = parse_numeric(row.get("value"))
        if not key or value is None or row.get("stationNo") != station:
            continue
        try:
            stamp = datetime.fromisoformat(row["timestamp"])
            age = (now - stamp).total_seconds()
        except (KeyError, TypeError, ValueError):
            continue
        if -300 <= age <= 7200 and (key not in output or stamp > output[key][0]):
            output[key] = stamp, value
    return {key: pair[1] for key, pair in output.items()}


async def history(hass, station, year):
    result = await graphql(hass, """
    query History($from:AWSDateTime!, $to:AWSDateTime!, $n:String!) {
      water { observations {
        data_1month_mean(where:{station:{no:{_eq:$n}},timestamp:{_gte:$from,_lt:$to}}) {
          parameterName timestamp value
        }
      } }
    }""", {"n": station, "from": f"{year-10}-01-01T00:00:00+01:00",
           "to": f"{year}-01-01T00:00:00+01:00"})
    rows = ((result.get("water") or {}).get("observations") or {}).get("data_1month_mean") or []
    from .logic import monthly
    return monthly(rows, year)
