from __future__ import annotations

from pydantic import BaseModel


class CityInfo(BaseModel):
    name: str
    state: str
    country: str
    center_lat: float
    center_lon: float
    timezone: str


class CitySummaryResponse(BaseModel):
    city: CityInfo
    total_buildings: int
    analyzed_buildings: int
    total_roof_area_m2: float
    total_usable_roof_area_m2: float
    total_pv_capacity_kwp: float
    total_annual_generation_kwh: float
    total_co2_avoided_kg_per_year: float
    total_investment_inr: float
    total_annual_savings_inr: float
    avg_suitability_score: float
    avg_payback_years: float | None


class NeighborhoodComparisonRow(BaseModel):
    neighborhood: str
    building_count: int
    total_pv_capacity_kwp: float
    total_annual_generation_kwh: float
    total_co2_avoided_kg_per_year: float
    avg_suitability_score: float
