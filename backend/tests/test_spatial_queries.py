from app.geospatial.geometry import polygon_intersects_bbox
from tests.conftest import make_square_building


def test_polygon_fully_inside_bbox_intersects():
    b = make_square_building("A", 85.82, 20.30, 0.0005, height_m=10)
    bbox = (85.0, 20.0, 86.0, 21.0)
    assert polygon_intersects_bbox(b.polygon, bbox) is True


def test_polygon_fully_outside_bbox_does_not_intersect():
    b = make_square_building("A", 85.82, 20.30, 0.0005, height_m=10)
    bbox = (0.0, 0.0, 1.0, 1.0)
    assert polygon_intersects_bbox(b.polygon, bbox) is False


def test_polygon_straddling_bbox_edge_intersects():
    b = make_square_building("A", 85.82, 20.30, 0.01, height_m=10)  # large, ~1km
    bbox = (85.82, 20.0, 86.0, 20.30)  # overlaps only part of the building
    assert polygon_intersects_bbox(b.polygon, bbox) is True


def test_bbox_filtering_across_demo_dataset_returns_subset(demo_buildings):
    all_lons = [b.centroid[0] for b in demo_buildings]
    mid_lon = sorted(all_lons)[len(all_lons) // 2]
    narrow_bbox = (min(all_lons), 0.0, mid_lon, 90.0)

    matched = [b for b in demo_buildings if polygon_intersects_bbox(b.polygon, narrow_bbox)]
    assert 0 < len(matched) < len(demo_buildings)
