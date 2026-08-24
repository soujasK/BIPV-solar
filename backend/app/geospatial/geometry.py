"""
Pure geometry helpers for LOD-1 building footprints.

All footprint coordinates are handled as (lon, lat) WGS84 pairs, matching
GeoJSON convention. Areas and distances are computed in a local, metre-based
projection so results are in real square metres / metres, not degrees.

No database or web-framework dependency lives in this module -- it is
imported by both the FastAPI backend and the standalone data-generation /
import scripts under scripts/.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Sequence

from pyproj import Transformer
from shapely.geometry import Polygon, shape
from shapely.ops import transform as shapely_transform

EARTH_RADIUS_M = 6_371_008.8


def _utm_epsg_for(lon: float, lat: float) -> int:
    """Return the EPSG code of the UTM zone containing (lon, lat)."""
    zone = int((lon + 180) / 6) + 1
    return (32600 if lat >= 0 else 32700) + zone


def _to_local_metres(polygon: Polygon) -> Polygon:
    """Reproject a WGS84 polygon into its local UTM zone (metres)."""
    lon, lat = polygon.centroid.x, polygon.centroid.y
    epsg = _utm_epsg_for(lon, lat)
    transformer = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return shapely_transform(transformer.transform, polygon)


def footprint_area_m2(polygon: Polygon) -> float:
    """Planar area of a WGS84 footprint polygon, in square metres."""
    return abs(_to_local_metres(polygon).area)


def footprint_perimeter_m(polygon: Polygon) -> float:
    return abs(_to_local_metres(polygon).length)


def footprint_centroid(polygon: Polygon) -> tuple[float, float]:
    c = polygon.centroid
    return (c.x, c.y)


def characteristic_footprint_depth_m(polygon: Polygon) -> float:
    """
    A cheap proxy for "how far a shadow can penetrate the roof", using the
    minimum rotated bounding rectangle's shorter side. Good enough for a
    transparent shading approximation -- not a substitute for true 3D
    ray-tracing (see docs/methodology.md).
    """
    local = _to_local_metres(polygon)
    mrr = local.minimum_rotated_rectangle
    coords = list(mrr.exterior.coords)
    side_lengths = [
        math.dist(coords[i], coords[i + 1]) for i in range(len(coords) - 1)
    ]
    if len(side_lengths) < 2:
        return math.sqrt(footprint_area_m2(polygon))
    return min(side_lengths)


def haversine_distance_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Great-circle distance between two (lon, lat) points, in metres."""
    lon1, lat1 = math.radians(a[0]), math.radians(a[1])
    lon2, lat2 = math.radians(b[0]), math.radians(b[1])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    h = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    )
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(h))


def bearing_deg(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Compass bearing (0=N, 90=E, ...) from point a to point b, degrees."""
    lon1, lat1 = math.radians(a[0]), math.radians(a[1])
    lon2, lat2 = math.radians(b[0]), math.radians(b[1])
    dlon = lon2 - lon1
    x = math.sin(dlon) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(
        dlon
    )
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def angular_difference_deg(a: float, b: float) -> float:
    """Smallest absolute difference between two compass bearings, 0-180."""
    d = abs(a - b) % 360
    return min(d, 360 - d)


def bbox_of(points: Iterable[tuple[float, float]]) -> tuple[float, float, float, float]:
    lons = [p[0] for p in points]
    lats = [p[1] for p in points]
    return (min(lons), min(lats), max(lons), max(lats))


def bboxes_intersect(
    a: tuple[float, float, float, float], b: tuple[float, float, float, float]
) -> bool:
    """Dependency-free (min_lon, min_lat, max_lon, max_lat) intersection test."""
    a_min_lon, a_min_lat, a_max_lon, a_max_lat = a
    b_min_lon, b_min_lat, b_max_lon, b_max_lat = b
    return not (
        a_max_lon < b_min_lon
        or a_min_lon > b_max_lon
        or a_max_lat < b_min_lat
        or a_min_lat > b_max_lat
    )


def polygon_intersects_bbox(
    polygon: Polygon, bbox: tuple[float, float, float, float]
) -> bool:
    """
    Cheap, dependency-free bounding-box intersection test (min_lon, min_lat,
    max_lon, max_lat). Mirrors PostGIS's `ST_Intersects(geom, ST_MakeEnvelope(...))`
    used by the production repository -- kept here as a pure function so it
    is unit-testable without a database, and reusable by the in-memory
    repository used in API tests.
    """
    return bboxes_intersect(polygon.bounds, bbox)


@dataclass(frozen=True)
class BuildingGeometry:
    """Lightweight, DB-independent geometry summary for one building."""

    building_id: str
    polygon: Polygon
    height_m: float

    @property
    def footprint_area_m2(self) -> float:
        return footprint_area_m2(self.polygon)

    @property
    def centroid(self) -> tuple[float, float]:
        return footprint_centroid(self.polygon)

    @property
    def characteristic_depth_m(self) -> float:
        return characteristic_footprint_depth_m(self.polygon)


def geojson_feature_to_geometry(feature: dict) -> BuildingGeometry:
    geom = shape(feature["geometry"])
    props = feature["properties"]
    return BuildingGeometry(
        building_id=str(props["building_id"]),
        polygon=geom,
        height_m=float(props["height_m"]),
    )


def buildings_within_radius(
    subject: BuildingGeometry,
    candidates: Sequence[BuildingGeometry],
    radius_m: float,
) -> list[tuple[BuildingGeometry, float, float]]:
    """
    Return (neighbor, distance_m, bearing_deg) for every candidate building
    whose centroid lies within radius_m of the subject building's centroid,
    excluding the subject itself.
    """
    out = []
    for cand in candidates:
        if cand.building_id == subject.building_id:
            continue
        d = haversine_distance_m(subject.centroid, cand.centroid)
        if d <= radius_m:
            b = bearing_deg(subject.centroid, cand.centroid)
            out.append((cand, d, b))
    return out
