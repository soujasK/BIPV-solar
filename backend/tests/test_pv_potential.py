from app.solar.pv_potential import compute_pv_yield, pv_capacity_kwp, usable_roof_area_m2
from app.solar.climatology import MONTH_KEYS
from app.solar.irradiance import MonthlyPOA


def test_usable_roof_area_applies_fraction():
    assert usable_roof_area_m2(1000.0, 0.7) == 700.0


def test_capacity_scales_with_efficiency_and_packing():
    cap = pv_capacity_kwp(usable_area_m2=100.0, module_efficiency=0.20, packing_factor=0.85)
    # 100 m2 * 0.20 * 0.85 * 1000 Wp/m2 / 1000 = 17 kWp
    assert abs(cap - 17.0) < 1e-9


def test_capacity_is_zero_for_zero_area():
    assert pv_capacity_kwp(0.0, 0.20, 0.85) == 0.0


def _flat_monthly_poa(value_kwh_m2_day: float) -> list[MonthlyPOA]:
    return [MonthlyPOA(month=m, poa_kwh_m2_day=value_kwh_m2_day, transposition_factor=1.0) for m in MONTH_KEYS]


def test_annual_energy_matches_area_irradiation_efficiency_pr_formula():
    """Directly verifies the brief's headline formula:
    Annual Energy = Usable Roof Area x Solar Irradiation x PV Efficiency x Performance Ratio
    """
    footprint = 200.0
    roof_fraction = 0.7
    module_eff = 0.20
    packing = 1.0  # isolate the formula -- no packing loss
    pr = 0.8
    poa_daily = 5.0  # kWh/m2/day, flat all year -> 365 * 5 = 1825 kWh/m2/yr
    monthly_poa = _flat_monthly_poa(poa_daily)
    no_shading = {m: 1.0 for m in MONTH_KEYS}

    result = compute_pv_yield(
        footprint_area_m2=footprint,
        roof_usable_fraction=roof_fraction,
        module_efficiency=module_eff,
        packing_factor=packing,
        performance_ratio=pr,
        monthly_poa=monthly_poa,
        monthly_shading_factors=no_shading,
    )

    usable_area = footprint * roof_fraction  # 140 m2
    annual_irradiation = poa_daily * 365  # 1825 kWh/m2/yr (uses 365 total days across DAYS_IN_MONTH)
    expected_energy = usable_area * annual_irradiation * module_eff * pr

    assert abs(result.annual_energy_kwh - expected_energy) / expected_energy < 0.01


def test_full_shading_loss_reduces_energy_proportionally():
    monthly_poa = _flat_monthly_poa(5.0)
    full_sun = {m: 1.0 for m in MONTH_KEYS}
    half_shaded = {m: 0.5 for m in MONTH_KEYS}

    unshaded = compute_pv_yield(200.0, 0.7, 0.2, 0.85, 0.8, monthly_poa, full_sun)
    shaded = compute_pv_yield(200.0, 0.7, 0.2, 0.85, 0.8, monthly_poa, half_shaded)

    assert abs(shaded.annual_energy_kwh - unshaded.annual_energy_kwh * 0.5) < 1.0


def test_specific_yield_is_energy_over_capacity():
    monthly_poa = _flat_monthly_poa(5.0)
    full_sun = {m: 1.0 for m in MONTH_KEYS}
    result = compute_pv_yield(200.0, 0.7, 0.2, 0.85, 0.8, monthly_poa, full_sun)
    assert abs(result.specific_yield_kwh_per_kwp - result.annual_energy_kwh / result.capacity_kwp) < 1e-6
