"""
Sun-position helpers built on pvlib.

We work at *monthly* resolution (matching the NASA POWER climatology, which
is a monthly long-term average, not hourly). The standard, literature-backed
way to transpose monthly-average horizontal irradiance onto a tilted plane
is the "representative day" method: compute the sun position for a
representative day of each month (the 15th, a common convention that
closely approximates the month's mean solar declination). This module
provides two views of that representative day:

  - `solar_noon_positions`: a single solar-noon sample per month, used for
    the tilt/orientation transposition factor (irradiance.py), where the
    sun's elevation dominates and time-of-day detail matters less.

  - `intraday_positions`: three samples per month (09:00, 12:00, 15:00
    local solar time), used for the shading approximation (shading.py).
    A noon-only sample would only ever detect shadows from neighbours
    lying almost due north or south (shadows point along the meridian at
    solar noon); real streets have buildings on every side, so morning and
    afternoon sun angles are needed to catch east/west shading too. The
    three samples are averaged with equal weight -- a deliberate,
    documented simplification rather than a full hourly irradiance-weighted
    average (see docs/methodology.md).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import pandas as pd
import pvlib

REPRESENTATIVE_DAY = 15
INTRADAY_HOUR_OFFSETS = (-3.0, 0.0, 3.0)  # hours relative to solar noon


@dataclass(frozen=True)
class SolarPosition:
    month: str
    altitude_deg: float
    azimuth_deg: float
    zenith_deg: float


MONTH_NUMBERS = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12,
}


def _solar_noon_utc_timestamp(lon: float, month_num: int, year: int) -> pd.Timestamp:
    # Approximate local solar noon in UTC using longitude offset only
    # (ignores the equation of time, which is a few minutes at most --
    # negligible at monthly resolution).
    utc_hour_of_solar_noon = 12.0 - lon / 15.0
    return pd.Timestamp(
        datetime(year, month_num, REPRESENTATIVE_DAY, tzinfo=timezone.utc)
    ) + pd.Timedelta(hours=utc_hour_of_solar_noon)


def _position_at(lat: float, lon: float, ts: pd.Timestamp, month_key: str) -> SolarPosition:
    result = pvlib.solarposition.get_solarposition(
        pd.DatetimeIndex([ts]), latitude=lat, longitude=lon
    )
    row = result.iloc[0]
    return SolarPosition(
        month=month_key,
        altitude_deg=float(90.0 - row["apparent_zenith"]),
        azimuth_deg=float(row["azimuth"]),
        zenith_deg=float(row["apparent_zenith"]),
    )


def solar_noon_positions(lat: float, lon: float, year: int = 2024) -> dict[str, SolarPosition]:
    """Solar position at local solar-noon on the 15th of every month."""
    out: dict[str, SolarPosition] = {}
    for month_key, month_num in MONTH_NUMBERS.items():
        ts = _solar_noon_utc_timestamp(lon, month_num, year)
        out[month_key] = _position_at(lat, lon, ts, month_key)
    return out


def intraday_positions(
    lat: float, lon: float, year: int = 2024
) -> dict[str, list[SolarPosition]]:
    """Three sun-position samples per month: ~09:00, 12:00, ~15:00 local solar time."""
    out: dict[str, list[SolarPosition]] = {}
    for month_key, month_num in MONTH_NUMBERS.items():
        noon = _solar_noon_utc_timestamp(lon, month_num, year)
        samples = []
        for offset_hours in INTRADAY_HOUR_OFFSETS:
            ts = noon + pd.Timedelta(hours=offset_hours)
            samples.append(_position_at(lat, lon, ts, month_key))
        out[month_key] = samples
    return out
