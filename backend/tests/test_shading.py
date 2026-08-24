from app.solar.shading import estimate_shading
from app.solar.solar_position import intraday_positions
from tests.conftest import make_square_building


def _positions(climatology):
    return intraday_positions(climatology.lat, climatology.lon)


def test_no_neighbors_means_no_shading(climatology):
    subject = make_square_building("SOLO", 85.8245, 20.2961, 0.0008, height_m=15)
    result = estimate_shading(
        subject, [subject], _positions(climatology),
        search_radius_m=60, azimuth_tolerance_deg=22.5, max_monthly_loss=0.65,
    )
    assert result.annual_avg_factor == 1.0
    assert all(f == 1.0 for f in result.monthly_factors.values())
    assert result.shading_neighbor_count == 0


def test_shorter_neighbor_never_shades(climatology):
    subject = make_square_building("A", 85.8245, 20.29615, 0.0008, height_m=30)
    shorter = make_square_building("B", 85.8245, 20.29585, 0.0008, height_m=10)  # due south, shorter
    result = estimate_shading(
        subject, [subject, shorter], _positions(climatology),
        search_radius_m=60, azimuth_tolerance_deg=22.5, max_monthly_loss=0.65,
    )
    assert result.shading_neighbor_count == 0
    assert result.annual_avg_factor == 1.0


def test_distant_taller_neighbor_outside_radius_does_not_shade(climatology):
    subject = make_square_building("A", 85.8245, 20.2965, 0.0008, height_m=10)
    far_tall = make_square_building("B", 85.8245, 20.2600, 0.0008, height_m=100)  # ~4km south
    result = estimate_shading(
        subject, [subject, far_tall], _positions(climatology),
        search_radius_m=60, azimuth_tolerance_deg=22.5, max_monthly_loss=0.65,
    )
    assert result.annual_avg_factor == 1.0


def test_close_tall_southern_neighbor_shades_more_in_winter_than_summer(climatology):
    subject = make_square_building("A", 85.8245, 20.29615, 0.00035, height_m=12)
    tall_south = make_square_building("B", 85.8245, 20.29580, 0.00035, height_m=90)
    result = estimate_shading(
        subject, [subject, tall_south], _positions(climatology),
        search_radius_m=60, azimuth_tolerance_deg=22.5, max_monthly_loss=0.65,
    )
    assert result.shading_neighbor_count == 1
    # Winter (low, southerly sun at this latitude) should show more loss
    # than the summer months (high/near-overhead sun).
    assert result.monthly_factors["DEC"] < result.monthly_factors["JUN"]
    assert result.monthly_factors["JAN"] < result.monthly_factors["JUN"]
    assert result.annual_avg_factor < 1.0


def test_shading_factor_never_below_the_configured_floor(climatology):
    subject = make_square_building("A", 85.8245, 20.29615, 0.0003, height_m=6)
    # An extremely tall, very close neighbour -- worst-case shading.
    tall_south = make_square_building("B", 85.8245, 20.29605, 0.0003, height_m=200)
    max_loss = 0.65
    result = estimate_shading(
        subject, [subject, tall_south], _positions(climatology),
        search_radius_m=60, azimuth_tolerance_deg=22.5, max_monthly_loss=max_loss,
    )
    for factor in result.monthly_factors.values():
        assert factor >= 1.0 - max_loss - 1e-9
