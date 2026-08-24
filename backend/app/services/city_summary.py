"""City-wide dashboard aggregation -- pure summation over assessed buildings."""
from __future__ import annotations

from dataclasses import dataclass

from app.services.domain import AssessedBuilding


@dataclass(frozen=True)
class CitySummary:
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


def compute_city_summary(buildings: list[AssessedBuilding]) -> CitySummary:
    if not buildings:
        return CitySummary(0, 0, 0, 0, 0, 0, 0, 0, 0, 0.0, None)

    paybacks = [b.simple_payback_years for b in buildings if b.simple_payback_years is not None]

    return CitySummary(
        total_buildings=len(buildings),
        analyzed_buildings=len(buildings),
        total_roof_area_m2=sum(b.footprint_area_m2 for b in buildings),
        total_usable_roof_area_m2=sum(b.usable_roof_area_m2 for b in buildings),
        total_pv_capacity_kwp=sum(b.capacity_kwp for b in buildings),
        total_annual_generation_kwh=sum(b.annual_energy_kwh for b in buildings),
        total_co2_avoided_kg_per_year=sum(b.co2_avoided_kg_per_year for b in buildings),
        total_investment_inr=sum(b.installation_cost_inr for b in buildings),
        total_annual_savings_inr=sum(b.annual_savings_inr for b in buildings),
        avg_suitability_score=sum(b.suitability_total for b in buildings) / len(buildings),
        avg_payback_years=(sum(paybacks) / len(paybacks)) if paybacks else None,
    )


def city_monthly_generation(buildings: list[AssessedBuilding]) -> list[dict]:
    """
    City-wide monthly generation trend -- sums every building's monthly
    energy yield (see app.solar.pv_potential) so the frontend can chart
    seasonal variation across the whole city, not just per-building.
    Supports brief section 15 ("Solar Time Analysis" at city scale).
    """
    from app.solar.climatology import MONTH_KEYS

    totals = {m: 0.0 for m in MONTH_KEYS}
    for b in buildings:
        for m, kwh in b.monthly_energy_kwh.items():
            totals[m] = totals.get(m, 0.0) + kwh

    return [{"month": m, "total_energy_kwh": round(totals[m], 0)} for m in MONTH_KEYS]


def neighborhood_comparison(buildings: list[AssessedBuilding]) -> list[dict]:
    # Keyed by (city_code, neighborhood_code) rather than neighbourhood name
    # alone -- once the dataset spans multiple cities, two different cities
    # could in principle reuse a district name, and this must not merge them.
    groups: dict[tuple[str, str], list[AssessedBuilding]] = {}
    for b in buildings:
        groups.setdefault((b.city_code, b.neighborhood_code), []).append(b)

    out = []
    for (_, _), group in groups.items():
        summary = compute_city_summary(group)
        sample = group[0]
        out.append(
            {
                "neighborhood": sample.neighborhood,
                "city": sample.city,
                "city_code": sample.city_code,
                "state": sample.state,
                "building_count": summary.total_buildings,
                "total_pv_capacity_kwp": summary.total_pv_capacity_kwp,
                "total_annual_generation_kwh": summary.total_annual_generation_kwh,
                "total_co2_avoided_kg_per_year": summary.total_co2_avoided_kg_per_year,
                "avg_suitability_score": summary.avg_suitability_score,
            }
        )
    return sorted(out, key=lambda r: r["total_pv_capacity_kwp"], reverse=True)


def city_comparison(buildings: list[AssessedBuilding]) -> list[dict]:
    """Aggregates by city/state -- the cross-state comparison view."""
    groups: dict[str, list[AssessedBuilding]] = {}
    for b in buildings:
        groups.setdefault(b.city_code, []).append(b)

    out = []
    for group in groups.values():
        summary = compute_city_summary(group)
        sample = group[0]
        out.append(
            {
                "city": sample.city,
                "city_code": sample.city_code,
                "state": sample.state,
                "building_count": summary.total_buildings,
                "total_pv_capacity_kwp": summary.total_pv_capacity_kwp,
                "total_annual_generation_kwh": summary.total_annual_generation_kwh,
                "total_co2_avoided_kg_per_year": summary.total_co2_avoided_kg_per_year,
                "avg_suitability_score": summary.avg_suitability_score,
                "avg_payback_years": summary.avg_payback_years,
            }
        )
    return sorted(out, key=lambda r: r["total_pv_capacity_kwp"], reverse=True)
