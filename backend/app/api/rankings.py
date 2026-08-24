from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import get_repository
from app.api.serializers import building_properties
from app.services.repository import BuildingRepository

router = APIRouter(prefix="/api/rankings", tags=["rankings"])

SortBy = Literal["suitability", "capacity", "generation", "co2", "payback", "roof_area", "height", "savings"]


@router.get("")
def rankings(
    sort_by: SortBy = "suitability",
    sort_desc: bool = True,
    city: str | None = Query(None, description="City code, e.g. 'BBS', 'JAI'. Omit for all cities."),
    neighborhood: str | None = None,
    building_type: str | None = None,
    min_suitability: float | None = None,
    min_capacity_kwp: float | None = None,
    max_payback_years: float | None = None,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    repo: BuildingRepository = Depends(get_repository),
):
    # Note: for "payback", ascending (shortest first) is the meaningful
    # "best first" order -- the frontend defaults sort_desc=false when a
    # user switches to that column, rather than the API silently flipping it.
    results = repo.list_buildings(
        city_code=city,
        neighborhood=neighborhood,
        building_type=building_type,
        min_suitability=min_suitability,
        min_capacity_kwp=min_capacity_kwp,
        max_payback_years=max_payback_years,
        sort_by=sort_by,
        sort_desc=sort_desc,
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

    rows = []
    for i, b in enumerate(results):
        props = building_properties(b)
        props["rank"] = offset + i + 1
        rows.append(props)

    return {"count": len(rows), "total": total, "sort_by": sort_by, "results": rows}
