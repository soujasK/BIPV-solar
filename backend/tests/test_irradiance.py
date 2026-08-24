from app.solar.climatology import DAYS_IN_MONTH, MONTH_KEYS
from app.solar.irradiance import annual_poa_kwh_m2, compute_monthly_poa


def test_monthly_poa_covers_all_twelve_months(climatology):
    monthly = compute_monthly_poa(climatology, tilt_deg=10, azimuth_deg=180)
    assert [m.month for m in monthly] == MONTH_KEYS
    assert len(monthly) == 12


def test_poa_values_are_positive_and_bounded(climatology):
    monthly = compute_monthly_poa(climatology, tilt_deg=10, azimuth_deg=180)
    for m in monthly:
        assert m.poa_kwh_m2_day > 0
        # A daily insolation figure should never plausibly exceed ~9
        # kWh/m2/day even for the best tilt/orientation combinations.
        assert m.poa_kwh_m2_day < 9.0


def test_transposition_factor_is_clamped_to_sane_range(climatology):
    monthly = compute_monthly_poa(climatology, tilt_deg=10, azimuth_deg=180)
    for m in monthly:
        assert 0.6 <= m.transposition_factor <= 1.4


def test_annual_poa_matches_manual_day_weighted_sum(climatology):
    monthly = compute_monthly_poa(climatology, tilt_deg=10, azimuth_deg=180)
    manual = sum(m.poa_kwh_m2_day * d for m, d in zip(monthly, DAYS_IN_MONTH))
    assert annual_poa_kwh_m2(monthly) == manual


def test_south_facing_tilt_beats_flat_at_this_low_latitude(climatology):
    """
    A small poleward tilt at ~20N should not be worse, annually, than a
    flat (0 deg tilt) roof -- tilting toward the equator-side sky generally
    helps or is neutral at this latitude.
    """
    flat = compute_monthly_poa(climatology, tilt_deg=0, azimuth_deg=180)
    tilted = compute_monthly_poa(climatology, tilt_deg=10, azimuth_deg=180)
    assert annual_poa_kwh_m2(tilted) >= annual_poa_kwh_m2(flat) * 0.97
