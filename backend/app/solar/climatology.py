"""
Loader for the NASA POWER solar-resource climatology used as the ground
truth solar input for the whole pipeline.

Data source
-----------
NASA POWER (Prediction Of Worldwide Energy Resources) Climatology API,
community="RE" (renewable energy), 20-year monthly long-term average
(Jan 2001 - Dec 2020), queried for the demo city centre point. Retrieved
with:

    GET https://power.larc.nasa.gov/api/temporal/climatology/point
        ?parameters=ALLSKY_SFC_SW_DWN,ALLSKY_SFC_SW_DIFF,ALLSKY_SFC_SW_DNI,T2M,WS2M
        &community=RE&longitude={lon}&latitude={lat}&format=JSON

The raw response is committed at data/nasa_power_climatology_bhubaneswar.json
so the demo has no runtime dependency on network access. See
docs/data-sources.md for the full citation and re-fetch instructions.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

MONTH_KEYS = [
    "JAN", "FEB", "MAR", "APR", "MAY", "JUN",
    "JUL", "AUG", "SEP", "OCT", "NOV", "DEC",
]
DAYS_IN_MONTH = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


@dataclass(frozen=True)
class MonthlySolarResource:
    """One month of horizontal solar-resource climatology, kWh/m2/day."""

    month: str
    ghi: float  # ALLSKY_SFC_SW_DWN
    dhi: float  # ALLSKY_SFC_SW_DIFF
    dni: float  # ALLSKY_SFC_SW_DNI
    temp_c: float  # T2M


@dataclass(frozen=True)
class SiteClimatology:
    lat: float
    lon: float
    source: str
    months: list[MonthlySolarResource]

    def by_month(self) -> dict[str, MonthlySolarResource]:
        return {m.month: m for m in self.months}

    @property
    def annual_ghi_kwh_m2(self) -> float:
        return sum(m.ghi * d for m, d in zip(self.months, DAYS_IN_MONTH))


def load_climatology(path: Path) -> SiteClimatology:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    params = raw["properties"]["parameter"]
    lon, lat = raw["geometry"]["coordinates"][:2]
    months = [
        MonthlySolarResource(
            month=m,
            ghi=params["ALLSKY_SFC_SW_DWN"][m],
            dhi=params["ALLSKY_SFC_SW_DIFF"][m],
            dni=params["ALLSKY_SFC_SW_DNI"][m],
            temp_c=params["T2M"][m],
        )
        for m in MONTH_KEYS
    ]
    return SiteClimatology(
        lat=lat,
        lon=lon,
        source="NASA POWER Climatology API (community=RE), 2001-2020 monthly average",
        months=months,
    )


@lru_cache
def _cached_climatology(path_str: str) -> SiteClimatology:
    return load_climatology(Path(path_str))


def get_climatology(path: Path) -> SiteClimatology:
    return _cached_climatology(str(path))
