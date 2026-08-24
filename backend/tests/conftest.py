from __future__ import annotations

import json

import pytest
from shapely.geometry import Polygon

from app.core.config import Settings, get_settings
from app.geospatial.geometry import BuildingGeometry, geojson_feature_to_geometry
from app.solar.assessment import CityAssessmentContext
from app.solar.climatology import load_climatology


@pytest.fixture(scope="session")
def settings() -> Settings:
    return get_settings()


@pytest.fixture(scope="session")
def climatology(settings: Settings):
    return load_climatology(settings.nasa_power_climatology_path)


@pytest.fixture(scope="session")
def assessment_ctx(climatology, settings: Settings) -> CityAssessmentContext:
    return CityAssessmentContext(climatology, settings.solar)


def make_square_building(building_id: str, center_lon: float, center_lat: float, side_deg: float, height_m: float) -> BuildingGeometry:
    h = side_deg / 2
    poly = Polygon(
        [
            (center_lon - h, center_lat - h),
            (center_lon + h, center_lat - h),
            (center_lon + h, center_lat + h),
            (center_lon - h, center_lat + h),
        ]
    )
    return BuildingGeometry(building_id=building_id, polygon=poly, height_m=height_m)


@pytest.fixture
def demo_buildings(settings: Settings) -> list[BuildingGeometry]:
    data = json.loads(settings.buildings_geojson_path.read_text(encoding="utf-8"))
    return [geojson_feature_to_geometry(f) for f in data["features"][:40]]
