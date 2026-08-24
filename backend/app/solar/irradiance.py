"""
Plane-of-array (POA) irradiance estimation.

Method
------
1. Start from NASA POWER monthly climatology: horizontal GHI, DHI and DNI
   (kWh/m2/day), which are already decomposed into beam/diffuse components
   by NASA POWER -- we do not need to re-derive them with a decomposition
   model such as Erbs.
2. For each month, compute the sun position at local solar noon on a
   representative day (see solar_position.py).
3. Feed the monthly-average DNI/GHI/DHI values into pvlib's
   `get_total_irradiance` (isotropic sky-diffuse model) at that sun
   position, for the assumed roof tilt/azimuth, to get a plane-of-array
   irradiance value.
4. The ratio POA / GHI at that representative moment is the month's
   "transposition factor" -- a documented approximation for extending an
   instantaneous transposition ratio to the monthly average. This is a
   standard simplification for monthly-resolution rooftop-solar screening
   studies where hourly irradiance series are unavailable.
"""
from __future__ import annotations

from dataclasses import dataclass

import pvlib

from app.solar.climatology import DAYS_IN_MONTH, MONTH_KEYS, SiteClimatology
from app.solar.solar_position import SolarPosition, solar_noon_positions


@dataclass(frozen=True)
class MonthlyPOA:
    month: str
    poa_kwh_m2_day: float
    transposition_factor: float


def transposition_factor(
    sun: SolarPosition, ghi: float, dni: float, dhi: float, tilt_deg: float, azimuth_deg: float
) -> float:
    if sun.altitude_deg <= 0 or ghi <= 0:
        # Sun below horizon at solar noon representative sample never
        # happens for this latitude, but guard defensively.
        return 1.0
    total = pvlib.irradiance.get_total_irradiance(
        surface_tilt=tilt_deg,
        surface_azimuth=azimuth_deg,
        solar_zenith=sun.zenith_deg,
        solar_azimuth=sun.azimuth_deg,
        dni=dni,
        ghi=ghi,
        dhi=dhi,
        model="isotropic",
    )
    poa = float(total["poa_global"])
    if ghi <= 0:
        return 1.0
    ratio = poa / ghi
    # Clamp to a physically sane range: a 10-30 deg tilt at this latitude
    # should never swing irradiance by more than roughly +/-25%.
    return max(0.6, min(1.4, ratio))


def compute_monthly_poa(
    climatology: SiteClimatology, tilt_deg: float, azimuth_deg: float
) -> list[MonthlyPOA]:
    sun_positions = solar_noon_positions(climatology.lat, climatology.lon)
    by_month = climatology.by_month()
    out = []
    for month in MONTH_KEYS:
        res = by_month[month]
        sun = sun_positions[month]
        factor = transposition_factor(
            sun, res.ghi, res.dni, res.dhi, tilt_deg, azimuth_deg
        )
        out.append(
            MonthlyPOA(
                month=month,
                poa_kwh_m2_day=res.ghi * factor,
                transposition_factor=factor,
            )
        )
    return out


def annual_poa_kwh_m2(monthly: list[MonthlyPOA]) -> float:
    return sum(m.poa_kwh_m2_day * d for m, d in zip(monthly, DAYS_IN_MONTH))
