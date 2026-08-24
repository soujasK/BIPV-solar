"""
Repository interface: the one seam between "how buildings + assessments are
stored" and "everything the API does with them". Two implementations exist
(in_memory_repository.py, postgis_repository.py); every route depends only
on this Protocol, via app.api.dependencies.get_repository.
"""
from __future__ import annotations

from typing import Protocol

from app.services.domain import AssessedBuilding


class BuildingRepository(Protocol):
    def list_buildings(
        self,
        bbox: tuple[float, float, float, float] | None = None,
        city_code: str | None = None,
        neighborhood: str | None = None,
        building_type: str | None = None,
        min_suitability: float | None = None,
        min_capacity_kwp: float | None = None,
        max_payback_years: float | None = None,
        search: str | None = None,
        sort_by: str | None = None,
        sort_desc: bool = True,
        limit: int = 500,
        offset: int = 0,
    ) -> list[AssessedBuilding]: ...

    def count_buildings(
        self,
        city_code: str | None = None,
        neighborhood: str | None = None,
        building_type: str | None = None,
        min_suitability: float | None = None,
        min_capacity_kwp: float | None = None,
        max_payback_years: float | None = None,
    ) -> int: ...

    def get_building(self, building_id: str) -> AssessedBuilding | None: ...

    def all_buildings(self, city_code: str | None = None) -> list[AssessedBuilding]: ...

    def neighborhoods(self, city_code: str | None = None) -> list[dict]: ...

    def neighborhood_boundaries(self) -> dict: ...

    def cities(self) -> list[dict]: ...
