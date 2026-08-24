from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.dependencies import get_repository
from app.api.serializers import building_feature
from app.core.config import get_settings
from app.services.repository import BuildingRepository

router = APIRouter(prefix="/api/buildings", tags=["buildings"])


def _parse_bbox(bbox: str | None) -> tuple[float, float, float, float] | None:
    if not bbox:
        return None
    parts = bbox.split(",")
    if len(parts) != 4:
        raise HTTPException(status_code=400, detail="bbox must be 'min_lon,min_lat,max_lon,max_lat'")
    try:
        min_lon, min_lat, max_lon, max_lat = (float(p) for p in parts)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="bbox values must be numeric") from exc
    return (min_lon, min_lat, max_lon, max_lat)


@router.get("")
def list_buildings(
    bbox: str | None = Query(None, description="min_lon,min_lat,max_lon,max_lat"),
    city: str | None = Query(None, description="City code, e.g. 'BBS', 'JAI'. Omit for all cities."),
    neighborhood: str | None = None,
    building_type: str | None = None,
    min_suitability: float | None = None,
    min_capacity_kwp: float | None = None,
    max_payback_years: float | None = None,
    search: str | None = None,
    # Ceiling kept comfortably above the bundled dataset's current size
    # (2,859 buildings across 28 cities) rather than tied to that exact
    # number, so the demo can grow further without silently truncating
    # nationwide ("All India") requests again -- see docs/architecture.md,
    # "the demo dataset is small enough to send in full to the browser".
    limit: int = Query(1000, ge=1, le=5000),
    offset: int = Query(0, ge=0),
    repo: BuildingRepository = Depends(get_repository),
):
    parsed_bbox = _parse_bbox(bbox)
    results = repo.list_buildings(
        bbox=parsed_bbox,
        city_code=city,
        neighborhood=neighborhood,
        building_type=building_type,
        min_suitability=min_suitability,
        min_capacity_kwp=min_capacity_kwp,
        max_payback_years=max_payback_years,
        search=search,
        limit=limit,
        offset=offset,
    )
    total = repo.count_buildings(
        city_code=city,
        neighborhood=neighborhood,
        building_type=building_type,
        min_suitability=min_suitability,
        min_capacity_kwp=min_capacity_kwp,
        max_payback_years=max_payback_years,
    )
    return {
        "type": "FeatureCollection",
        "count": len(results),
        "total": total,
        "features": [building_feature(b) for b in results],
    }


@router.get("/{building_id}")
def get_building(building_id: str, repo: BuildingRepository = Depends(get_repository)):
    b = repo.get_building(building_id)
    if b is None:
        raise HTTPException(status_code=404, detail=f"Building '{building_id}' not found")
    return building_feature(b)


@router.get("/{building_id}/solar")
def get_building_solar(building_id: str, repo: BuildingRepository = Depends(get_repository)):
    b = repo.get_building(building_id)
    if b is None:
        raise HTTPException(status_code=404, detail=f"Building '{building_id}' not found")

    from app.solar.climatology import MONTH_KEYS

    monthly = [
        {
            "month": m,
            "energy_kwh": round(b.monthly_energy_kwh.get(m, 0.0), 0),
            "shading_factor": round(b.shading_monthly_factors.get(m, 1.0), 3),
        }
        for m in MONTH_KEYS
    ]

    shading_note = (
        "No meaningfully taller neighbouring buildings were found within the "
        "shading search radius. This roof is effectively unshaded in the model."
        if b.shading_annual_avg_factor >= 0.98
        else "Nearby taller buildings partially shade this roof during parts of "
        "the year, most commonly around the winter months when the sun sits "
        "lower in the sky."
    )

    return {
        "building_id": b.building_id,
        "annual_poa_kwh_m2": round(b.annual_poa_kwh_m2, 0),
        "monthly": monthly,
        "shading_annual_avg_factor": round(b.shading_annual_avg_factor, 3),
        "shading_neighbor_note": shading_note,
    }
