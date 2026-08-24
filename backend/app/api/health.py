from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_repository
from app.core.config import Settings, get_settings
from app.services.repository import BuildingRepository

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health(
    settings: Settings = Depends(get_settings),
    repo: BuildingRepository = Depends(get_repository),
):
    building_count = len(repo.all_buildings())
    return {
        "status": "ok",
        "data_backend": settings.data_backend,
        "city": settings.city_name,
        "buildings_loaded": building_count,
    }
