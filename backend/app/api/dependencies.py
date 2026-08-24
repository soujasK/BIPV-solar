from __future__ import annotations

from functools import lru_cache

from app.core.config import Settings, get_settings
from app.services.repository import BuildingRepository


@lru_cache
def _build_repository(data_backend: str) -> BuildingRepository:
    if data_backend == "postgis":
        from app.services.postgis_repository import get_postgis_repository

        return get_postgis_repository()

    from app.services.in_memory_repository import get_in_memory_repository

    return get_in_memory_repository()


def get_repository() -> BuildingRepository:
    settings: Settings = get_settings()
    return _build_repository(settings.data_backend)
