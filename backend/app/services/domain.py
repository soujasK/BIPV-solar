"""
Backend-agnostic, flat representation of "one building plus its solar
assessment". Both the in-memory repository and the PostGIS repository
produce/consume this same shape, so every service (rankings, scenarios,
optimization, city summary) is written once and works against either
storage backend.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.geospatial.geometry import BuildingGeometry
from app.solar.assessment import BuildingAssessment


@dataclass
class AssessedBuilding:
    building_id: str
    city: str
    state: str
    city_code: str
    neighborhood: str
    neighborhood_code: str
    building_type: str
    height_m: float
    levels: int
    centroid_lon: float
    centroid_lat: float
    footprint_geojson: dict

    footprint_area_m2: float
    usable_roof_area_m2: float
    annual_poa_kwh_m2: float
    capacity_kwp: float
    annual_energy_kwh: float
    specific_yield_kwh_per_kwp: float
    monthly_energy_kwh: dict[str, float]

    shading_annual_avg_factor: float
    shading_monthly_factors: dict[str, float]

    co2_avoided_kg_per_year: float

    installation_cost_inr: float
    annual_om_cost_inr: float
    annual_savings_inr: float
    net_annual_savings_inr: float
    simple_payback_years: float | None

    suitability_total: float
    suitability_irradiation: float
    suitability_roof_availability: float
    suitability_shading: float
    suitability_generation: float
    suitability_economic: float

    bbox: tuple[float, float, float, float] = field(default=(0, 0, 0, 0))


def build_assessed_building(
    geom: BuildingGeometry,
    props: dict,
    assessment: BuildingAssessment,
) -> AssessedBuilding:
    from shapely.geometry import mapping

    lon, lat = geom.centroid
    s = assessment.suitability
    return AssessedBuilding(
        building_id=geom.building_id,
        city=props.get("city", "Unknown"),
        state=props.get("state", "Unknown"),
        city_code=props.get("city_code", props.get("city", "UNK")[:3].upper()),
        neighborhood=props["neighborhood"],
        neighborhood_code=props.get("neighborhood_code", props["neighborhood"][:3].upper()),
        building_type=props["building_type"],
        height_m=geom.height_m,
        levels=int(props.get("levels", round(geom.height_m / 3.2))),
        centroid_lon=lon,
        centroid_lat=lat,
        footprint_geojson=mapping(geom.polygon),
        footprint_area_m2=assessment.footprint_area_m2,
        usable_roof_area_m2=assessment.pv.usable_roof_area_m2,
        annual_poa_kwh_m2=assessment.annual_poa_kwh_m2,
        capacity_kwp=assessment.pv.capacity_kwp,
        annual_energy_kwh=assessment.pv.annual_energy_kwh,
        specific_yield_kwh_per_kwp=assessment.pv.specific_yield_kwh_per_kwp,
        monthly_energy_kwh=assessment.pv.monthly_energy_kwh,
        shading_annual_avg_factor=assessment.shading.annual_avg_factor,
        shading_monthly_factors=assessment.shading.monthly_factors,
        co2_avoided_kg_per_year=assessment.co2_avoided_kg_per_year,
        installation_cost_inr=assessment.financial.installation_cost_inr,
        annual_om_cost_inr=assessment.financial.annual_om_cost_inr,
        annual_savings_inr=assessment.financial.annual_savings_inr,
        net_annual_savings_inr=assessment.financial.net_annual_savings_inr,
        simple_payback_years=assessment.financial.simple_payback_years,
        suitability_total=s.total,
        suitability_irradiation=s.irradiation_score,
        suitability_roof_availability=s.roof_availability_score,
        suitability_shading=s.shading_score,
        suitability_generation=s.generation_score,
        suitability_economic=s.economic_score,
        bbox=geom.polygon.bounds,
    )
