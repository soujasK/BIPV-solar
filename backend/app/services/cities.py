"""
Loads data/cities.json -- the registry of every city/state this deployment
covers, and the path to each city's own REAL solar climatology file.

This is what makes the platform multi-city rather than hard-coded to one
demo city: `app.services.in_memory_repository` builds one
`CityAssessmentContext` (see app.solar.assessment) per entry here, so every
city is assessed against its own actual NASA POWER climatology, not a
single city's numbers copy-pasted for everyone.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


@dataclass(frozen=True)
class CityInfo:
    code: str
    name: str
    state: str
    country: str
    center_lat: float
    center_lon: float
    timezone: str
    climatology_path: Path


def load_cities(cities_json_path: Path) -> dict[str, CityInfo]:
    raw = json.loads(cities_json_path.read_text(encoding="utf-8"))
    data_dir = cities_json_path.parent
    out: dict[str, CityInfo] = {}
    for c in raw["cities"]:
        out[c["code"]] = CityInfo(
            code=c["code"],
            name=c["name"],
            state=c["state"],
            country=c["country"],
            center_lat=c["center_lat"],
            center_lon=c["center_lon"],
            timezone=c["timezone"],
            climatology_path=data_dir / c["climatology_file"],
        )
    return out


@lru_cache
def _cached_cities(cities_json_path_str: str) -> dict[str, CityInfo]:
    return load_cities(Path(cities_json_path_str))


def get_cities(cities_json_path: Path) -> dict[str, CityInfo]:
    return _cached_cities(str(cities_json_path))
