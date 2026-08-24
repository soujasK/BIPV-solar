from app.solar.financial import compute_financials


def test_installation_cost_is_capacity_times_capex():
    r = compute_financials(
        capacity_kwp=10.0,
        annual_energy_kwh=15000.0,
        capex_inr_per_kwp=45000.0,
        om_cost_fraction_of_capex_per_year=0.01,
        electricity_price_inr_per_kwh=7.5,
    )
    assert r.installation_cost_inr == 450_000.0


def test_annual_savings_is_energy_times_price():
    r = compute_financials(10.0, 15000.0, 45000.0, 0.01, 7.5)
    assert r.annual_savings_inr == 112_500.0


def test_om_cost_reduces_net_savings():
    r = compute_financials(10.0, 15000.0, 45000.0, 0.01, 7.5)
    assert r.annual_om_cost_inr == 4_500.0
    assert r.net_annual_savings_inr == r.annual_savings_inr - r.annual_om_cost_inr


def test_payback_matches_cost_over_net_savings():
    r = compute_financials(10.0, 15000.0, 45000.0, 0.01, 7.5)
    expected = r.installation_cost_inr / r.net_annual_savings_inr
    assert abs(r.simple_payback_years - expected) < 1e-9


def test_payback_is_none_when_no_energy_generated():
    r = compute_financials(10.0, 0.0, 45000.0, 0.01, 7.5)
    assert r.simple_payback_years is None


def test_higher_electricity_price_shortens_payback():
    cheap = compute_financials(10.0, 15000.0, 45000.0, 0.01, 5.0)
    expensive = compute_financials(10.0, 15000.0, 45000.0, 0.01, 10.0)
    assert expensive.simple_payback_years < cheap.simple_payback_years
