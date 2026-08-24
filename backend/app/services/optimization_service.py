"""Adapts AssessedBuilding records to the pure optimization/budget engine."""
from __future__ import annotations

from app.optimization.budget import Objective, OptimizationCandidate, OptimizationResult, optimize_budget
from app.services.domain import AssessedBuilding


def run_budget_optimization(
    buildings: list[AssessedBuilding], budget_inr: float, objective: Objective
) -> tuple[OptimizationResult, list[AssessedBuilding]]:
    candidates = [
        OptimizationCandidate(
            building_id=b.building_id,
            installation_cost_inr=b.installation_cost_inr,
            annual_energy_kwh=b.annual_energy_kwh,
            co2_avoided_kg_per_year=b.co2_avoided_kg_per_year,
            annual_savings_inr=b.annual_savings_inr,
        )
        for b in buildings
    ]
    capacity_by_building = {b.building_id: b.capacity_kwp for b in buildings}

    result = optimize_budget(candidates, budget_inr, objective, capacity_by_building)

    selected_ids = set(result.selected_building_ids)
    selected_buildings = [b for b in buildings if b.building_id in selected_ids]

    return result, selected_buildings
