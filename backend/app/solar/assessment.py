"""
Orchestrates the full pipeline for a single building:

  footprint -> usable roof area -> POA irradiance -> shading -> PV capacity
  -> annual/monthly energy -> CO2 -> financials -> suitability score

This is the single place that stitches together every module in
app.geospatial / app.solar. It has no database dependency: it consumes a
BuildingGeometry plus a pre-computed climatology/shading context and
returns a plain-data BuildingAssessment. The seeding script
(scripts/generate_demo_data.py) and the import script
(scripts/import_buildings.py) both call `assess_building` for every
building once, and persist the result -- the API layer serves those
persisted results rather than recomputing physics per request.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.core.config import SolarAssumptions
from app.geospatial.geometry import BuildingGeometry
from app.solar.climatology import SiteClimatology
from app.solar.emissions import co2_avoided_kg_per_year
from app.solar.financial import FinancialResult, compute_financials
from app.solar.irradiance import MonthlyPOA, annual_poa_kwh_m2, compute_monthly_poa
from app.solar.pv_potential import PVYieldResult, compute_pv_yield
from app.solar.shading import ShadingResult, estimate_shading
from app.solar.solar_position import SolarPosition, intraday_positions, solar_noon_positions
from app.solar.suitability import SuitabilityBreakdown, compute_suitability


@dataclass(frozen=True)
class BuildingAssessment:
    building_id: str
    footprint_area_m2: float
    annual_poa_kwh_m2: float
    monthly_poa: list[MonthlyPOA]
    shading: ShadingResult
    pv: PVYieldResult
    financial: FinancialResult
    co2_avoided_kg_per_year: float
    suitability: SuitabilityBreakdown = field(repr=False)


class CityAssessmentContext:
    """
    Precomputes the pieces that are shared by every building in the city
    (climatology-derived POA profile and sun positions), so assessing N
    buildings does the expensive pvlib work once, not N times.
    """

    def __init__(self, climatology: SiteClimatology, assumptions: SolarAssumptions):
        self.assumptions = assumptions
        self.monthly_poa = compute_monthly_poa(
            climatology,
            tilt_deg=assumptions.mounting_tilt_deg,
            azimuth_deg=assumptions.mounting_azimuth_deg,
        )
        self.annual_poa = annual_poa_kwh_m2(self.monthly_poa)
        self.noon_sun_positions: dict[str, SolarPosition] = solar_noon_positions(
            climatology.lat, climatology.lon
        )
        self.intraday_sun_positions: dict[str, list[SolarPosition]] = intraday_positions(
            climatology.lat, climatology.lon
        )


def assess_building(
    building: BuildingGeometry,
    all_buildings: list[BuildingGeometry],
    ctx: CityAssessmentContext,
) -> BuildingAssessment:
    a = ctx.assumptions

    shading = estimate_shading(
        subject=building,
        all_buildings=all_buildings,
        intraday_solar_positions=ctx.intraday_sun_positions,
        search_radius_m=a.shading_search_radius_m,
        azimuth_tolerance_deg=a.shading_azimuth_tolerance_deg,
        max_monthly_loss=a.max_monthly_shading_loss,
    )

    pv = compute_pv_yield(
        footprint_area_m2=building.footprint_area_m2,
        roof_usable_fraction=a.roof_usable_fraction,
        module_efficiency=a.module_efficiency,
        packing_factor=a.packing_factor,
        performance_ratio=a.performance_ratio,
        monthly_poa=ctx.monthly_poa,
        monthly_shading_factors=shading.monthly_factors,
    )

    financial = compute_financials(
        capacity_kwp=pv.capacity_kwp,
        annual_energy_kwh=pv.annual_energy_kwh,
        capex_inr_per_kwp=a.capex_inr_per_kwp,
        om_cost_fraction_of_capex_per_year=a.om_cost_fraction_of_capex_per_year,
        electricity_price_inr_per_kwh=a.electricity_price_inr_per_kwh,
    )

    co2 = co2_avoided_kg_per_year(pv.annual_energy_kwh, a.grid_emission_factor_kg_per_kwh)

    suitability = compute_suitability(
        annual_poa_kwh_m2=ctx.annual_poa,
        usable_roof_area_m2=pv.usable_roof_area_m2,
        annual_avg_shading_factor=shading.annual_avg_factor,
        specific_yield_kwh_per_kwp=pv.specific_yield_kwh_per_kwp,
        simple_payback_years=financial.simple_payback_years,
        irradiation_min=a.suitability_irradiation_min_kwh_m2_yr,
        irradiation_max=a.suitability_irradiation_max_kwh_m2_yr,
        roof_area_full_score=a.suitability_roof_area_full_score_m2,
        generation_min=a.suitability_generation_min_specific_yield,
        generation_max=a.suitability_generation_max_specific_yield,
        payback_best=a.suitability_payback_best_years,
        payback_worst=a.suitability_payback_worst_years,
    )

    return BuildingAssessment(
        building_id=building.building_id,
        footprint_area_m2=building.footprint_area_m2,
        annual_poa_kwh_m2=ctx.annual_poa,
        monthly_poa=ctx.monthly_poa,
        shading=shading,
        pv=pv,
        financial=financial,
        co2_avoided_kg_per_year=co2,
        suitability=suitability,
    )
