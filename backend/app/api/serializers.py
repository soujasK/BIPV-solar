"""Converts internal AssessedBuilding dataclasses into the JSON shapes the
frontend consumes. Centralized here so every route (list, detail,
rankings, optimization results) reports the same fields the same way, with
sane rounding -- the brief is explicit that displayed numbers should not
carry fake precision (e.g. "186 MWh/year", not "186.384729 MWh/year")."""
from __future__ import annotations

from app.services.domain import AssessedBuilding


def round_or_none(value: float | None, digits: int) -> float | None:
    return None if value is None else round(value, digits)


def building_properties(b: AssessedBuilding) -> dict:
    return {
        "building_id": b.building_id,
        "city": b.city,
        "city_code": b.city_code,
        "state": b.state,
        "neighborhood": b.neighborhood,
        "neighborhood_code": b.neighborhood_code,
        "building_type": b.building_type,
        "height_m": round(b.height_m, 1),
        "levels": b.levels,
        "footprint_area_m2": round(b.footprint_area_m2, 0),
        "usable_roof_area_m2": round(b.usable_roof_area_m2, 0),
        "annual_poa_kwh_m2": round(b.annual_poa_kwh_m2, 0),
        "capacity_kwp": round(b.capacity_kwp, 1),
        "annual_energy_kwh": round(b.annual_energy_kwh, 0),
        "annual_energy_mwh": round(b.annual_energy_kwh / 1000, 1),
        "specific_yield_kwh_per_kwp": round(b.specific_yield_kwh_per_kwp, 0),
        "shading_annual_avg_factor": round(b.shading_annual_avg_factor, 3),
        "co2_avoided_kg_per_year": round(b.co2_avoided_kg_per_year, 0),
        "co2_avoided_tonnes_per_year": round(b.co2_avoided_kg_per_year / 1000, 1),
        "installation_cost_inr": round(b.installation_cost_inr, 0),
        "annual_savings_inr": round(b.annual_savings_inr, 0),
        "simple_payback_years": round_or_none(b.simple_payback_years, 1),
        "suitability_total": round(b.suitability_total, 1),
        "suitability_breakdown": {
            "irradiation": round(b.suitability_irradiation, 1),
            "roof_availability": round(b.suitability_roof_availability, 1),
            "shading": round(b.suitability_shading, 1),
            "generation": round(b.suitability_generation, 1),
            "economic": round(b.suitability_economic, 1),
        },
        "centroid": [round(b.centroid_lon, 6), round(b.centroid_lat, 6)],
    }


def building_feature(b: AssessedBuilding) -> dict:
    return {
        "type": "Feature",
        "geometry": b.footprint_geojson,
        "properties": building_properties(b),
    }
