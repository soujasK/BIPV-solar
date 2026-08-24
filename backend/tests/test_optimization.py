from app.optimization.budget import OptimizationCandidate, optimize_budget


def _candidates() -> list[OptimizationCandidate]:
    return [
        OptimizationCandidate("A", installation_cost_inr=100_000, annual_energy_kwh=20_000, co2_avoided_kg_per_year=14_000, annual_savings_inr=150_000),
        OptimizationCandidate("B", installation_cost_inr=200_000, annual_energy_kwh=30_000, co2_avoided_kg_per_year=21_000, annual_savings_inr=225_000),
        OptimizationCandidate("C", installation_cost_inr=50_000, annual_energy_kwh=12_000, co2_avoided_kg_per_year=8_400, annual_savings_inr=90_000),
        OptimizationCandidate("D", installation_cost_inr=300_000, annual_energy_kwh=25_000, co2_avoided_kg_per_year=17_500, annual_savings_inr=187_500),
    ]


def test_selection_never_exceeds_budget():
    result = optimize_budget(_candidates(), budget_inr=250_000, objective="energy")
    assert result.total_investment_inr <= 250_000


def test_zero_budget_selects_nothing():
    result = optimize_budget(_candidates(), budget_inr=0, objective="energy")
    assert result.selected_building_ids == []
    assert result.total_investment_inr == 0


def test_unlimited_budget_selects_everything():
    result = optimize_budget(_candidates(), budget_inr=10_000_000, objective="energy")
    assert set(result.selected_building_ids) == {"A", "B", "C", "D"}
    assert result.buildings_selected == 4


def test_energy_objective_prefers_highest_kwh_per_rupee():
    # C has 12000/50000 = 0.24 kWh/INR (best density); A has 0.20; B has 0.15; D has 0.083
    result = optimize_budget(_candidates(), budget_inr=150_000, objective="energy")
    # Greedy should take C first (cheapest, best density), then A.
    assert "C" in result.selected_building_ids
    assert "A" in result.selected_building_ids


def test_co2_and_economic_objectives_produce_valid_results():
    for objective in ("co2", "economic"):
        result = optimize_budget(_candidates(), budget_inr=250_000, objective=objective)
        assert result.objective == objective
        assert result.total_investment_inr <= 250_000
        assert result.buildings_selected == len(result.selected_building_ids)


def test_greedy_continues_past_items_that_dont_fit():
    # Budget fits C+A (150k) with 100k left over -- but not B (200k) or D
    # (300k). The optimizer should still pick up C and A rather than
    # stopping after the first unaffordable item.
    result = optimize_budget(_candidates(), budget_inr=180_000, objective="energy")
    assert "C" in result.selected_building_ids
    assert "A" in result.selected_building_ids
    assert "B" not in result.selected_building_ids
    assert "D" not in result.selected_building_ids


def test_totals_are_sums_over_selected_buildings_only():
    result = optimize_budget(_candidates(), budget_inr=150_000, objective="energy")
    candidates_by_id = {c.building_id: c for c in _candidates()}
    expected_energy = sum(candidates_by_id[b].annual_energy_kwh for b in result.selected_building_ids)
    assert result.total_annual_energy_kwh == expected_energy


def test_free_buildings_are_excluded_to_avoid_division_by_zero():
    candidates = _candidates() + [
        OptimizationCandidate("FREE", installation_cost_inr=0, annual_energy_kwh=5000, co2_avoided_kg_per_year=3500, annual_savings_inr=40_000)
    ]
    result = optimize_budget(candidates, budget_inr=100_000, objective="energy")
    assert "FREE" not in result.selected_building_ids
