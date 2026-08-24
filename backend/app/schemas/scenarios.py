from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.city import CitySummaryResponse


class ScenarioRequest(BaseModel):
    adoption_pct: float = Field(..., ge=0, le=100, description="Target % of buildings adopting PV, ranked by suitability.")
    compare_to_pct: float = Field(0.0, ge=0, le=100, description="Baseline adoption % to compare against.")
    city: str | None = Field(None, description="City code to scope the scenario to, e.g. 'BBS'. Omit for all cities.")


class ScenarioSummary(BaseModel):
    adoption_pct: float
    buildings_adopted: int
    buildings_total: int
    total_pv_capacity_kwp: float
    total_annual_generation_kwh: float
    total_co2_avoided_kg_per_year: float
    total_investment_inr: float
    total_annual_savings_inr: float


class ScenarioResponse(BaseModel):
    baseline: ScenarioSummary
    selected: ScenarioSummary
    delta_pv_capacity_kwp: float
    delta_annual_generation_kwh: float
    delta_co2_avoided_kg_per_year: float
    delta_investment_inr: float
    delta_annual_savings_inr: float
