from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_repository
from app.services.repository import BuildingRepository

router = APIRouter(prefix="/api/cities", tags=["cities"])


@router.get("")
def list_cities(repo: BuildingRepository = Depends(get_repository)):
    """
    Every city/state this deployment currently covers, with its building
    count. Backs the city/state selector in the frontend. Each city was
    assessed against its own real NASA POWER solar climatology (see
    data/cities.json and docs/data-sources.md), not a shared national
    average, so suitability differences between cities in this list reflect
    real regional solar-resource variation.
    """
    return {"cities": repo.cities()}
