from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_repository
from app.schemas.scenarios import ScenarioRequest
from app.services.repository import BuildingRepository
from app.services.scenario import ScenarioResult, compare_scenarios

router = APIRouter(prefix="/api/scenarios", tags=["scenarios"])


def _serialize(result: ScenarioResult) -> dict:
    s = result.summary
    return {
        "adoption_pct": result.adoption_pct,
        "buildings_adopted": result.buildings_adopted,
        "buildings_total": result.buildings_total,
        "total_pv_capacity_kwp": round(s.total_pv_capacity_kwp, 1),
        "total_annual_generation_kwh": round(s.total_annual_generation_kwh, 0),
        "total_annual_generation_mwh": round(s.total_annual_generation_kwh / 1000, 1),
        "total_co2_avoided_kg_per_year": round(s.total_co2_avoided_kg_per_year, 0),
        "total_co2_avoided_tonnes_per_year": round(s.total_co2_avoided_kg_per_year / 1000, 1),
        "total_investment_inr": round(s.total_investment_inr, 0),
        "total_investment_cr": round(s.total_investment_inr / 1e7, 2),
        "total_annual_savings_inr": round(s.total_annual_savings_inr, 0),
        "total_annual_savings_cr": round(s.total_annual_savings_inr / 1e7, 2),
    }


@router.post("")
def create_scenario(req: ScenarioRequest, repo: BuildingRepository = Depends(get_repository)):
    buildings = repo.all_buildings(city_code=req.city)
    baseline, selected = compare_scenarios(buildings, req.adoption_pct, req.compare_to_pct)

    baseline_json = _serialize(baseline)
    selected_json = _serialize(selected)

    return {
        "baseline": baseline_json,
        "selected": selected_json,
        "delta_pv_capacity_kwp": round(selected_json["total_pv_capacity_kwp"] - baseline_json["total_pv_capacity_kwp"], 1),
        "delta_annual_generation_kwh": round(selected_json["total_annual_generation_kwh"] - baseline_json["total_annual_generation_kwh"], 0),
        "delta_co2_avoided_kg_per_year": round(selected_json["total_co2_avoided_kg_per_year"] - baseline_json["total_co2_avoided_kg_per_year"], 0),
        "delta_investment_inr": round(selected_json["total_investment_inr"] - baseline_json["total_investment_inr"], 0),
        "delta_annual_savings_inr": round(selected_json["total_annual_savings_inr"] - baseline_json["total_annual_savings_inr"], 0),
    }
