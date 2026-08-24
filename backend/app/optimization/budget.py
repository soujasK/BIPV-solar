"""
Budget-constrained building selection ("which roofs should the city fund
first?").

Algorithm: greedy by value-density (objective metric / installation cost),
continuing past any single item that doesn't fit so smaller, high-density
items later in the ranking still get picked up ("greedy with continuation").
This is a 0/1 knapsack -- a building is either fully funded or not, there
are no partial installs -- and exact 0/1 knapsack is NP-hard in general.
Greedy-by-density is the standard, well-justified polynomial-time
approximation (it is optimal for the *fractional* knapsack relaxation, and
in practice sits within a few percent of optimal when, as here, item costs
are small relative to the total budget). This keeps optimization requests
fast enough to be interactive. See docs/methodology.md for the tradeoff
discussion and a note on exact DP as a future improvement.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Objective = Literal["energy", "co2", "economic"]


@dataclass(frozen=True)
class OptimizationCandidate:
    building_id: str
    installation_cost_inr: float
    annual_energy_kwh: float
    co2_avoided_kg_per_year: float
    annual_savings_inr: float


@dataclass(frozen=True)
class OptimizationResult:
    objective: Objective
    budget_inr: float
    selected_building_ids: list[str]
    total_investment_inr: float
    total_capacity_kwp: float
    total_annual_energy_kwh: float
    total_co2_avoided_kg_per_year: float
    total_annual_savings_inr: float
    buildings_considered: int
    buildings_selected: int


def _objective_value(c: OptimizationCandidate, objective: Objective) -> float:
    if objective == "energy":
        return c.annual_energy_kwh
    if objective == "co2":
        return c.co2_avoided_kg_per_year
    if objective == "economic":
        return c.annual_savings_inr
    raise ValueError(f"Unknown objective: {objective}")


def optimize_budget(
    candidates: list[OptimizationCandidate],
    budget_inr: float,
    objective: Objective,
    capacity_by_building: dict[str, float] | None = None,
) -> OptimizationResult:
    scored = [
        (c, _objective_value(c, objective) / c.installation_cost_inr)
        for c in candidates
        if c.installation_cost_inr > 0
    ]
    scored.sort(key=lambda t: t[1], reverse=True)

    selected: list[OptimizationCandidate] = []
    remaining_budget = budget_inr
    for candidate, _density in scored:
        if candidate.installation_cost_inr <= remaining_budget:
            selected.append(candidate)
            remaining_budget -= candidate.installation_cost_inr

    capacity_by_building = capacity_by_building or {}
    total_investment = sum(c.installation_cost_inr for c in selected)
    total_capacity = sum(capacity_by_building.get(c.building_id, 0.0) for c in selected)
    total_energy = sum(c.annual_energy_kwh for c in selected)
    total_co2 = sum(c.co2_avoided_kg_per_year for c in selected)
    total_savings = sum(c.annual_savings_inr for c in selected)

    return OptimizationResult(
        objective=objective,
        budget_inr=budget_inr,
        selected_building_ids=[c.building_id for c in selected],
        total_investment_inr=total_investment,
        total_capacity_kwp=total_capacity,
        total_annual_energy_kwh=total_energy,
        total_co2_avoided_kg_per_year=total_co2,
        total_annual_savings_inr=total_savings,
        buildings_considered=len(candidates),
        buildings_selected=len(selected),
    )
