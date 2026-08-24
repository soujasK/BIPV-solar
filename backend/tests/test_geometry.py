import math

from shapely.geometry import Polygon

from app.geospatial.geometry import (
    angular_difference_deg,
    bearing_deg,
    footprint_area_m2,
    haversine_distance_m,
)
from tests.conftest import make_square_building


def test_footprint_area_of_known_square_is_approximately_correct():
    # ~0.0009 deg at the equator-ish latitude used here is close to 100m
    # per side; we just assert the area is in a sane ballpark, not exact,
    # since degrees-to-metres scale depends on latitude.
    b = make_square_building("T1", 85.8245, 20.2961, side_deg=0.0009, height_m=10)
    area = footprint_area_m2(b.polygon)
    assert 8000 < area < 12000


def test_footprint_area_scales_quadratically_with_side_length():
    small = make_square_building("S", 85.8245, 20.2961, side_deg=0.0005, height_m=10)
    big = make_square_building("B", 85.8245, 20.2961, side_deg=0.0010, height_m=10)
    ratio = footprint_area_m2(big.polygon) / footprint_area_m2(small.polygon)
    assert 3.8 < ratio < 4.2  # doubling side length ~quadruples area


def test_haversine_distance_zero_for_identical_points():
    assert haversine_distance_m((85.8245, 20.2961), (85.8245, 20.2961)) == 0


def test_haversine_distance_one_degree_longitude_near_equator():
    # 1 degree of longitude at low latitude is roughly 111km * cos(lat)
    d = haversine_distance_m((85.0, 20.0), (86.0, 20.0))
    expected = 111_320 * math.cos(math.radians(20.0))
    assert abs(d - expected) / expected < 0.02


def test_bearing_due_east_is_90():
    b = bearing_deg((85.0, 20.0), (86.0, 20.0))
    assert abs(b - 90.0) < 1.0


def test_bearing_due_north_is_0():
    b = bearing_deg((85.0, 20.0), (85.0, 21.0))
    assert abs(b - 0.0) < 1.0


def test_angular_difference_wraps_around_360():
    assert angular_difference_deg(350, 10) == 20
    assert angular_difference_deg(10, 350) == 20
    assert angular_difference_deg(0, 180) == 180


def test_invalid_polygon_area_is_still_non_negative():
    # A self-intersecting bowtie -- footprint_area_m2 should not raise.
    bowtie = Polygon([(85.0, 20.0), (85.001, 20.001), (85.001, 20.0), (85.0, 20.001)])
    assert footprint_area_m2(bowtie) >= 0
