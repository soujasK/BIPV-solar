from app.solar.suitability import compute_suitability

BENCHMARKS = dict(
    irradiation_min=1500.0,
    irradiation_max=2100.0,
    roof_area_full_score=500.0,
    generation_min=1000.0,
    generation_max=1600.0,
    payback_best=3.0,
    payback_worst=15.0,
)


def _score(**overrides):
    kwargs = dict(
        annual_poa_kwh_m2=1800.0,
        usable_roof_area_m2=250.0,
        annual_avg_shading_factor=1.0,
        specific_yield_kwh_per_kwp=1300.0,
        simple_payback_years=6.0,
        **BENCHMARKS,
    )
    kwargs.update(overrides)
    return compute_suitability(**kwargs)


def test_total_is_never_above_100_or_below_0():
    best = _score(
        annual_poa_kwh_m2=3000, usable_roof_area_m2=10000,
        annual_avg_shading_factor=1.0, specific_yield_kwh_per_kwp=5000,
        simple_payback_years=0.1,
    )
    worst = _score(
        annual_poa_kwh_m2=0, usable_roof_area_m2=0,
        annual_avg_shading_factor=0.0, specific_yield_kwh_per_kwp=0,
        simple_payback_years=100,
    )
    assert 0 <= worst.total <= 100
    assert 0 <= best.total <= 100
    assert best.total > worst.total


def test_each_subscore_within_its_own_cap():
    s = _score()
    assert 0 <= s.irradiation_score <= 40
    assert 0 <= s.roof_availability_score <= 20
    assert 0 <= s.shading_score <= 20
    assert 0 <= s.generation_score <= 10
    assert 0 <= s.economic_score <= 10


def test_more_shading_loss_reduces_shading_score_monotonically():
    unshaded = _score(annual_avg_shading_factor=1.0)
    lightly_shaded = _score(annual_avg_shading_factor=0.8)
    heavily_shaded = _score(annual_avg_shading_factor=0.4)
    assert unshaded.shading_score > lightly_shaded.shading_score > heavily_shaded.shading_score
    assert unshaded.total > lightly_shaded.total > heavily_shaded.total


def test_larger_usable_roof_area_scores_higher_up_to_the_benchmark():
    small = _score(usable_roof_area_m2=50)
    medium = _score(usable_roof_area_m2=250)
    large = _score(usable_roof_area_m2=500)
    huge = _score(usable_roof_area_m2=5000)  # beyond benchmark, should cap
    assert small.roof_availability_score < medium.roof_availability_score < large.roof_availability_score
    assert large.roof_availability_score == huge.roof_availability_score == 20.0


def test_shorter_payback_scores_higher_economic_feasibility():
    fast = _score(simple_payback_years=2.0)
    slow = _score(simple_payback_years=12.0)
    assert fast.economic_score > slow.economic_score


def test_no_payback_scores_zero_economic_feasibility():
    s = _score(simple_payback_years=None)
    assert s.economic_score == 0.0


def test_breakdown_sums_to_total_property():
    s = _score()
    manual_sum = (
        s.irradiation_score + s.roof_availability_score + s.shading_score
        + s.generation_score + s.economic_score
    )
    assert s.total == manual_sum
