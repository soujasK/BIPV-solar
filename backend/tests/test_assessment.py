from app.solar.assessment import assess_building


def test_assess_building_produces_internally_consistent_result(demo_buildings, assessment_ctx):
    subject = demo_buildings[0]
    result = assess_building(subject, demo_buildings, assessment_ctx)

    assert result.building_id == subject.building_id
    assert result.footprint_area_m2 > 0
    assert result.pv.usable_roof_area_m2 <= result.footprint_area_m2
    assert result.pv.capacity_kwp > 0
    assert result.pv.annual_energy_kwh > 0
    assert result.co2_avoided_kg_per_year > 0
    assert result.financial.installation_cost_inr > 0
    assert 0 <= result.suitability.total <= 100
    assert 0.0 <= result.shading.annual_avg_factor <= 1.0


def test_larger_footprint_yields_more_capacity_all_else_equal(demo_buildings, assessment_ctx):
    results = [assess_building(b, demo_buildings, assessment_ctx) for b in demo_buildings]
    by_area = sorted(results, key=lambda r: r.footprint_area_m2)
    smallest, largest = by_area[0], by_area[-1]
    assert largest.pv.capacity_kwp >= smallest.pv.capacity_kwp


def test_monthly_energy_values_sum_to_annual_energy(demo_buildings, assessment_ctx):
    result = assess_building(demo_buildings[0], demo_buildings, assessment_ctx)
    assert abs(sum(result.pv.monthly_energy_kwh.values()) - result.pv.annual_energy_kwh) < 1e-6


def test_batch_assessment_is_deterministic(demo_buildings, assessment_ctx):
    r1 = assess_building(demo_buildings[3], demo_buildings, assessment_ctx)
    r2 = assess_building(demo_buildings[3], demo_buildings, assessment_ctx)
    assert r1.pv.annual_energy_kwh == r2.pv.annual_energy_kwh
    assert r1.suitability.total == r2.suitability.total
