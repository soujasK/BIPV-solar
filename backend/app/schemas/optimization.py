from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class OptimizationRequest(BaseModel):
    budget_inr: float = Field(..., gt=0, description="Available budget, INR.")
    objective: Literal["energy", "co2", "economic"] = "energy"
    city: str | None = Field(None, description="City code to scope the optimization to, e.g. 'BBS'. Omit for all cities.")


class OptimizationResponse(BaseModel):
    objective: str
    budget_inr: float
    buildings_considered: int
    buildings_selected: int
    selected_building_ids: list[str]
    total_investment_inr: float
    total_capacity_kwp: float
    total_annual_energy_kwh: float
    total_co2_avoided_kg_per_year: float
    total_annual_savings_inr: float
    budget_utilization_pct: float
