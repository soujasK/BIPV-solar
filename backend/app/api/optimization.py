from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_repository
from app.api.serializers import building_feature
from app.schemas.optimization import OptimizationRequest
from app.services.optimization_service import run_budget_optimization
from app.services.repository import BuildingRepository

router = APIRouter(prefix="/api/optimization", tags=["optimization"])


@router.post("")
def optimize(req: OptimizationRequest, repo: BuildingRepository = Depends(get_repository)):
    buildings = repo.all_buildings(city_code=req.city)
    result, selected = run_budget_optimization(buildings, req.budget_inr, req.objective)

    utilization = (result.total_investment_inr / req.budget_inr * 100) if req.budget_inr > 0 else 0.0

    return {
        "objective": result.objective,
        "budget_inr": result.budget_inr,
        "buildings_considered": result.buildings_considered,
        "buildings_selected": result.buildings_selected,
        "selected_building_ids": result.selected_building_ids,
        "selected_buildings": [building_feature(b) for b in selected],
        "total_investment_inr": round(result.total_investment_inr, 0),
        "total_investment_cr": round(result.total_investment_inr / 1e7, 2),
        "total_capacity_kwp": round(result.total_capacity_kwp, 1),
        "total_annual_energy_kwh": round(result.total_annual_energy_kwh, 0),
        "total_annual_energy_mwh": round(result.total_annual_energy_kwh / 1000, 1),
        "total_co2_avoided_kg_per_year": round(result.total_co2_avoided_kg_per_year, 0),
        "total_co2_avoided_tonnes_per_year": round(result.total_co2_avoided_kg_per_year / 1000, 1),
        "total_annual_savings_inr": round(result.total_annual_savings_inr, 0),
        "total_annual_savings_cr": round(result.total_annual_savings_inr / 1e7, 2),
        "budget_utilization_pct": round(utilization, 1),
    }
