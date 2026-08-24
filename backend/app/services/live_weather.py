"""
Live (near-real-time) weather/solar conditions per city, via the free
Open-Meteo Forecast API -- no API key required.

This is deliberately separate from app.solar.climatology, which loads the
REAL but STATIC 20-year (2001-2020) NASA POWER monthly climatology that
drives every suitability/PV/financial calculation in the app (see
docs/data-sources.md). Those are long-term ANNUAL estimates and are
correctly computed from a long-term average, not from today's weather --
feeding live conditions into them would make a single cloudy week make a
perfectly good roof look non-viable. This module exists purely to answer
"what's the sky doing right now", surfaced as its own clearly-labelled
live layer in the frontend, alongside (never instead of) the climatology
numbers.

Open-Meteo's `current` block reflects the most recent ~15-minute model
analysis, not a live sensor reading, but it is refreshed continuously and
is the closest real-time signal practical to add without a paid API key
(Solcast, etc. do live-measured/satellite-nowcast irradiance but require
one). See https://open-meteo.com/en/docs for the full API.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass

import httpx

logger = logging.getLogger(__name__)

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

# Open-Meteo's own current-conditions cadence is ~15 minutes, so polling
# the upstream API more often than this would only ever re-serve the same
# reading -- this cache just avoids doing that redundant round-trip for
# every frontend tab/poll.
CACHE_TTL_SECONDS = 600

# WMO weather interpretation codes returned by `weather_code` -- see
# https://open-meteo.com/en/docs#weathervariables
_WMO_CODES: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow fall",
    73: "Moderate snow fall",
    75: "Heavy snow fall",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


@dataclass(frozen=True)
class LiveConditions:
    observed_at: str
    ghi_w_m2: float
    temperature_c: float
    wind_speed_kmh: float
    is_day: bool
    weather_code: int
    weather_description: str
    source: str = "open-meteo.com (current conditions, ~15 min cadence)"


_cache: dict[str, tuple[float, LiveConditions]] = {}


def _fetch(lat: float, lon: float, timezone: str) -> LiveConditions:
    resp = httpx.get(
        OPEN_METEO_URL,
        params={
            "latitude": lat,
            "longitude": lon,
            "current": "shortwave_radiation,temperature_2m,wind_speed_10m,weather_code,is_day",
            "timezone": timezone,
        },
        timeout=8.0,
    )
    resp.raise_for_status()
    current = resp.json()["current"]
    code = int(current["weather_code"])
    return LiveConditions(
        observed_at=current["time"],
        ghi_w_m2=float(current["shortwave_radiation"]),
        temperature_c=float(current["temperature_2m"]),
        wind_speed_kmh=float(current["wind_speed_10m"]),
        is_day=bool(current["is_day"]),
        weather_code=code,
        weather_description=_WMO_CODES.get(code, "Unknown"),
    )


def get_live_conditions(city_code: str, lat: float, lon: float, timezone: str) -> LiveConditions:
    """Cached per city for CACHE_TTL_SECONDS. Also serves the last good
    reading if a fresh fetch fails and a cached one exists, so a transient
    upstream hiccup doesn't take the widget down -- only a cold-cache
    failure (first request for a city, upstream already down) propagates."""
    now = time.monotonic()
    cached = _cache.get(city_code)
    if cached and now - cached[0] < CACHE_TTL_SECONDS:
        return cached[1]
    try:
        conditions = _fetch(lat, lon, timezone)
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        if cached:
            logger.warning(
                "Live weather refresh failed for %s, serving cached reading: %s", city_code, exc
            )
            return cached[1]
        raise
    _cache[city_code] = (now, conditions)
    return conditions
