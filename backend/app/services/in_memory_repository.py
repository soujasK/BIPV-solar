"""
Zero-setup repository: loads data/buildings.geojson (which may span several
cities/states -- see data/cities.json), runs the solar engine for every
building once at process startup against its OWN city's real climatology,
and serves every read from an in-memory list from then on.

This is the default backend (`SOLAR_DATA_BACKEND` unset or "memory"). It
exists so the whole platform -- API, 3D city, rankings, scenarios,
optimization -- runs correctly with a single `uvicorn app.main:app`, no
PostgreSQL required. For the docker-compose / PostGIS-backed production
path, see postgis_repository.py and scripts/import_buildings.py, which use
the exact same assessment engine and produce the exact same numbers.

Multi-city note: buildings are grouped by `city_code` before assessment, and
each building's shading neighbour search only considers *other buildings in
the same city* -- cities here are tens to hundreds of kilometres apart, so
this is both physically correct (no other city's buildings could possibly
shade a given roof) and keeps the O(n^2) neighbour search scoped to a few
hundred buildings per city rather than the whole national dataset.
"""
from __future__ import annotations

import json
import logging
import time
from collections import defaultdict
from functools import lru_cache

from app.core.config import Settings, get_settings
from app.geospatial.geometry import bboxes_intersect, geojson_feature_to_geometry
from app.services.cities import CityInfo, get_cities
from app.solar.assessment import CityAssessmentContext, assess_building
from app.solar.climatology import load_climatology
from app.services.domain import AssessedBuilding, build_assessed_building

logger = logging.getLogger(__name__)


class InMemoryBuildingRepository:
    def __init__(self, settings: Settings):
        t0 = time.time()
        data = json.loads(settings.buildings_geojson_path.read_text(encoding="utf-8"))
        features = data["features"]

        cities = self._load_city_registry(settings)

        # Group raw features by city_code so each city is assessed against
        # its own climatology and its own neighbour pool.
        features_by_city: dict[str, list[dict]] = defaultdict(list)
        for f in features:
            code = f["properties"].get("city_code") or "UNK"
            features_by_city[code].append(f)

        self._buildings: list[AssessedBuilding] = []
        self._city_meta: dict[str, CityInfo] = {}

        for city_code, city_features in features_by_city.items():
            city_info = cities.get(city_code)
            if city_info is None:
                logger.warning(
                    "Buildings tagged city_code=%s have no entry in cities.json; skipping "
                    "solar assessment for %d building(s).", city_code, len(city_features),
                )
                continue
            self._city_meta[city_code] = city_info

            climatology = load_climatology(city_info.climatology_path)
            ctx = CityAssessmentContext(climatology, settings.solar)

            geometries = [geojson_feature_to_geometry(f) for f in city_features]
            props_by_id = {str(f["properties"]["building_id"]): f["properties"] for f in city_features}

            for geom in geometries:
                assessment = assess_building(geom, geometries, ctx)
                props = props_by_id[geom.building_id]
                self._buildings.append(build_assessed_building(geom, props, assessment))

        self._by_id = {b.building_id: b for b in self._buildings}

        neighborhoods_path = settings.buildings_geojson_path.parent / "neighborhoods.geojson"
        self._neighborhood_boundaries = (
            json.loads(neighborhoods_path.read_text(encoding="utf-8"))
            if neighborhoods_path.exists()
            else {"type": "FeatureCollection", "features": []}
        )

        elapsed = time.time() - t0
        logger.info(
            "InMemoryBuildingRepository: assessed %d buildings across %d cities in %.2fs",
            len(self._buildings), len(self._city_meta), elapsed,
        )

    @staticmethod
    def _load_city_registry(settings: Settings) -> dict[str, CityInfo]:
        if settings.cities_json_path.exists():
            return get_cities(settings.cities_json_path)
        # Legacy single-city fallback, kept for any deployment that hasn't
        # adopted data/cities.json yet.
        return {
            "LEGACY": CityInfo(
                code="LEGACY",
                name=settings.city_name,
                state="",
                country=settings.city_country,
                center_lat=settings.city_center_lat,
                center_lon=settings.city_center_lon,
                timezone=settings.city_timezone,
                climatology_path=settings.nasa_power_climatology_path,
            )
        }

    # -- filtering -----------------------------------------------------
    def _matches(
        self,
        b: AssessedBuilding,
        city_code: str | None,
        neighborhood: str | None,
        building_type: str | None,
        min_suitability: float | None,
        min_capacity_kwp: float | None,
        max_payback_years: float | None,
        search: str | None,
        bbox: tuple[float, float, float, float] | None,
    ) -> bool:
        if city_code and b.city_code != city_code:
            return False
        if neighborhood and b.neighborhood != neighborhood:
            return False
        if building_type and b.building_type != building_type:
            return False
        if min_suitability is not None and b.suitability_total < min_suitability:
            return False
        if min_capacity_kwp is not None and b.capacity_kwp < min_capacity_kwp:
            return False
        if max_payback_years is not None:
            if b.simple_payback_years is None or b.simple_payback_years > max_payback_years:
                return False
        if search:
            q = search.lower()
            if (
                q not in b.building_id.lower()
                and q not in b.neighborhood.lower()
                and q not in b.city.lower()
                and q not in b.state.lower()
            ):
                return False
        if bbox is not None and not bboxes_intersect(b.bbox, bbox):
            return False
        return True

    def _filtered(
        self,
        bbox=None, city_code=None, neighborhood=None, building_type=None, min_suitability=None,
        min_capacity_kwp=None, max_payback_years=None, search=None,
    ) -> list[AssessedBuilding]:
        return [
            b for b in self._buildings
            if self._matches(
                b, city_code, neighborhood, building_type, min_suitability, min_capacity_kwp,
                max_payback_years, search, bbox,
            )
        ]

    def list_buildings(
        self,
        bbox=None, city_code=None, neighborhood=None, building_type=None, min_suitability=None,
        min_capacity_kwp=None, max_payback_years=None, search=None,
        sort_by=None, sort_desc=True, limit=500, offset=0,
    ) -> list[AssessedBuilding]:
        results = self._filtered(
            bbox, city_code, neighborhood, building_type, min_suitability, min_capacity_kwp,
            max_payback_years, search,
        )
        if sort_by:
            key = _SORT_KEYS.get(sort_by, _SORT_KEYS["suitability"])
            results = sorted(results, key=key, reverse=sort_desc)
        return results[offset: offset + limit]

    def count_buildings(
        self, city_code=None, neighborhood=None, building_type=None, min_suitability=None,
        min_capacity_kwp=None, max_payback_years=None,
    ) -> int:
        return len(
            self._filtered(
                None, city_code, neighborhood, building_type, min_suitability, min_capacity_kwp,
                max_payback_years, None,
            )
        )

    def get_building(self, building_id: str) -> AssessedBuilding | None:
        return self._by_id.get(building_id)

    def all_buildings(self, city_code: str | None = None) -> list[AssessedBuilding]:
        if city_code is None:
            return list(self._buildings)
        return [b for b in self._buildings if b.city_code == city_code]

    def neighborhoods(self, city_code: str | None = None) -> list[dict]:
        out: dict[str, dict] = {}
        for b in self._buildings:
            if city_code and b.city_code != city_code:
                continue
            n = out.setdefault(
                b.neighborhood,
                {
                    "neighborhood": b.neighborhood,
                    "neighborhood_code": b.neighborhood_code,
                    "city": b.city,
                    "city_code": b.city_code,
                    "state": b.state,
                    "building_count": 0,
                },
            )
            n["building_count"] += 1
        return list(out.values())

    def neighborhood_boundaries(self) -> dict:
        return self._neighborhood_boundaries

    def cities(self) -> list[dict]:
        counts: dict[str, int] = defaultdict(int)
        for b in self._buildings:
            counts[b.city_code] += 1
        out = []
        for code, info in self._city_meta.items():
            out.append(
                {
                    "code": code,
                    "name": info.name,
                    "state": info.state,
                    "country": info.country,
                    "center_lat": info.center_lat,
                    "center_lon": info.center_lon,
                    "timezone": info.timezone,
                    "building_count": counts.get(code, 0),
                }
            )
        return sorted(out, key=lambda c: c["name"])


_SORT_KEYS = {
    "suitability": lambda b: b.suitability_total,
    "capacity": lambda b: b.capacity_kwp,
    "generation": lambda b: b.annual_energy_kwh,
    "co2": lambda b: b.co2_avoided_kg_per_year,
    "payback": lambda b: b.simple_payback_years if b.simple_payback_years is not None else float("inf"),
    "roof_area": lambda b: b.usable_roof_area_m2,
    "height": lambda b: b.height_m,
    "savings": lambda b: b.annual_savings_inr,
}


@lru_cache
def get_in_memory_repository() -> InMemoryBuildingRepository:
    return InMemoryBuildingRepository(get_settings())
