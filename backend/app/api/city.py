from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import get_repository
from app.services.city_summary import (
    city_comparison,
    city_monthly_generation,
    compute_city_summary,
    neighborhood_comparison,
)
from app.services.repository import BuildingRepository

router = APIRouter(prefix="/api/city", tags=["city"])

CityParam = Query(None, description="City code, e.g. 'BBS', 'JAI'. Omit to aggregate across every city.")


def _city_info_block(repo: BuildingRepository, city_code: str | None) -> dict:
    all_cities = repo.cities()
    if city_code:
        match = next((c for c in all_cities if c["code"] == city_code), None)
        if match:
            return {
                "name": match["name"],
                "state": match["state"],
                "country": match["country"],
                "center_lat": match["center_lat"],
                "center_lon": match["center_lon"],
                "timezone": match["timezone"],
            }
        return {"name": city_code, "state": "", "country": "India", "center_lat": 0, "center_lon": 0, "timezone": "Asia/Kolkata"}

    if not all_cities:
        return {"name": "Unknown", "state": "", "country": "India", "center_lat": 0, "center_lon": 0, "timezone": "Asia/Kolkata"}
    return {
        "name": f"All India ({len(all_cities)} cities)",
        "state": ", ".join(c["state"] for c in all_cities),
        "country": "India",
        "center_lat": sum(c["center_lat"] for c in all_cities) / len(all_cities),
        "center_lon": sum(c["center_lon"] for c in all_cities) / len(all_cities),
        "timezone": "Asia/Kolkata",
    }


@router.get("/summary")
def city_summary(
    city: str | None = CityParam,
    repo: BuildingRepository = Depends(get_repository),
):
    buildings = repo.all_buildings(city_code=city)
    s = compute_city_summary(buildings)
    return {
        "city": _city_info_block(repo, city),
        "total_buildings": s.total_buildings,
        "analyzed_buildings": s.analyzed_buildings,
        "total_roof_area_m2": round(s.total_roof_area_m2, 0),
        "total_usable_roof_area_m2": round(s.total_usable_roof_area_m2, 0),
        "total_pv_capacity_kwp": round(s.total_pv_capacity_kwp, 1),
        "total_annual_generation_kwh": round(s.total_annual_generation_kwh, 0),
        "total_annual_generation_mwh": round(s.total_annual_generation_kwh / 1000, 1),
        "total_co2_avoided_kg_per_year": round(s.total_co2_avoided_kg_per_year, 0),
        "total_co2_avoided_tonnes_per_year": round(s.total_co2_avoided_kg_per_year / 1000, 1),
        "total_investment_inr": round(s.total_investment_inr, 0),
        "total_investment_cr": round(s.total_investment_inr / 1e7, 2),
        "total_annual_savings_inr": round(s.total_annual_savings_inr, 0),
        "total_annual_savings_cr": round(s.total_annual_savings_inr / 1e7, 2),
        "avg_suitability_score": round(s.avg_suitability_score, 1),
        "avg_payback_years": round(s.avg_payback_years, 1) if s.avg_payback_years else None,
    }


@router.get("/neighborhoods")
def neighborhoods(
    city: str | None = CityParam,
    repo: BuildingRepository = Depends(get_repository),
):
    buildings = repo.all_buildings(city_code=city)
    rows = neighborhood_comparison(buildings)
    for r in rows:
        r["total_pv_capacity_kwp"] = round(r["total_pv_capacity_kwp"], 1)
        r["total_annual_generation_kwh"] = round(r["total_annual_generation_kwh"], 0)
        r["total_co2_avoided_kg_per_year"] = round(r["total_co2_avoided_kg_per_year"], 0)
        r["avg_suitability_score"] = round(r["avg_suitability_score"], 1)
    return {"neighborhoods": rows}


@router.get("/comparison")
def comparison(repo: BuildingRepository = Depends(get_repository)):
    """Cross-city/state comparison: every city's totals side by side."""
    rows = city_comparison(repo.all_buildings())
    for r in rows:
        r["total_pv_capacity_kwp"] = round(r["total_pv_capacity_kwp"], 1)
        r["total_annual_generation_kwh"] = round(r["total_annual_generation_kwh"], 0)
        r["total_co2_avoided_kg_per_year"] = round(r["total_co2_avoided_kg_per_year"], 0)
        r["avg_suitability_score"] = round(r["avg_suitability_score"], 1)
        r["avg_payback_years"] = round(r["avg_payback_years"], 1) if r["avg_payback_years"] else None
    return {"cities": rows}


@router.get("/neighborhoods/boundaries")
def neighborhood_boundaries(repo: BuildingRepository = Depends(get_repository)):
    return repo.neighborhood_boundaries()


@router.get("/monthly-generation")
def monthly_generation(
    city: str | None = CityParam,
    repo: BuildingRepository = Depends(get_repository),
):
    buildings = repo.all_buildings(city_code=city)
    return {"months": city_monthly_generation(buildings)}
