"""
Production repository: reads precomputed buildings + solar_assessments from
PostgreSQL/PostGIS. Buildings are seeded (geometry + solar physics run
once, per city, against that city's own real climatology) by
scripts/import_buildings.py; this class only ever issues read queries,
using PostGIS spatial operators for bbox filtering and a GiST index on
buildings.geom (auto-created by GeoAlchemy2) to keep it fast.

Implements the same `BuildingRepository` protocol as
in_memory_repository.py, so app/api routes are backend-agnostic.
"""
from __future__ import annotations

from functools import lru_cache

from geoalchemy2.functions import ST_Intersects, ST_MakeEnvelope
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app.core.config import get_settings
from app.models.database import get_session
from app.models.orm import Building, Neighborhood, SolarAssessmentRow
from app.services.domain import AssessedBuilding

_SORT_COLUMNS = {
    "suitability": lambda: SolarAssessmentRow.suitability_total,
    "capacity": lambda: SolarAssessmentRow.capacity_kwp,
    "generation": lambda: SolarAssessmentRow.annual_energy_kwh,
    "co2": lambda: SolarAssessmentRow.co2_avoided_kg_per_year,
    "payback": lambda: SolarAssessmentRow.simple_payback_years,
    "roof_area": lambda: SolarAssessmentRow.usable_roof_area_m2,
    "height": lambda: Building.height_m,
    "savings": lambda: SolarAssessmentRow.annual_savings_inr,
}


def _row_to_domain(building: Building, sa: SolarAssessmentRow) -> AssessedBuilding:
    return AssessedBuilding(
        building_id=building.building_id,
        city=building.city,
        state=building.state,
        city_code=building.city_code,
        neighborhood=building.neighborhood,
        neighborhood_code=building.neighborhood_code,
        building_type=building.building_type,
        height_m=building.height_m,
        levels=building.levels,
        centroid_lon=building.centroid_lon,
        centroid_lat=building.centroid_lat,
        footprint_geojson=building.footprint_geojson,
        footprint_area_m2=building.footprint_area_m2,
        usable_roof_area_m2=sa.usable_roof_area_m2,
        annual_poa_kwh_m2=sa.annual_poa_kwh_m2,
        capacity_kwp=sa.capacity_kwp,
        annual_energy_kwh=sa.annual_energy_kwh,
        specific_yield_kwh_per_kwp=sa.specific_yield_kwh_per_kwp,
        monthly_energy_kwh=sa.monthly_energy_kwh,
        shading_annual_avg_factor=sa.shading_annual_avg_factor,
        shading_monthly_factors=sa.shading_monthly_factors,
        co2_avoided_kg_per_year=sa.co2_avoided_kg_per_year,
        installation_cost_inr=sa.installation_cost_inr,
        annual_om_cost_inr=sa.annual_om_cost_inr,
        annual_savings_inr=sa.annual_savings_inr,
        net_annual_savings_inr=sa.net_annual_savings_inr,
        simple_payback_years=sa.simple_payback_years,
        suitability_total=sa.suitability_total,
        suitability_irradiation=sa.suitability_irradiation,
        suitability_roof_availability=sa.suitability_roof_availability,
        suitability_shading=sa.suitability_shading,
        suitability_generation=sa.suitability_generation,
        suitability_economic=sa.suitability_economic,
    )


class PostGISBuildingRepository:
    def _base_query(self):
        return (
            select(Building, SolarAssessmentRow)
            .join(SolarAssessmentRow, SolarAssessmentRow.building_id == Building.building_id)
            .options(joinedload(Building.assessment))
        )

    def _apply_filters(
        self, stmt,
        city_code=None, neighborhood=None, building_type=None, min_suitability=None,
        min_capacity_kwp=None, max_payback_years=None, search=None, bbox=None,
    ):
        if city_code:
            stmt = stmt.where(Building.city_code == city_code)
        if neighborhood:
            stmt = stmt.where(Building.neighborhood == neighborhood)
        if building_type:
            stmt = stmt.where(Building.building_type == building_type)
        if min_suitability is not None:
            stmt = stmt.where(SolarAssessmentRow.suitability_total >= min_suitability)
        if min_capacity_kwp is not None:
            stmt = stmt.where(SolarAssessmentRow.capacity_kwp >= min_capacity_kwp)
        if max_payback_years is not None:
            stmt = stmt.where(
                SolarAssessmentRow.simple_payback_years.is_not(None),
                SolarAssessmentRow.simple_payback_years <= max_payback_years,
            )
        if search:
            like = f"%{search}%"
            stmt = stmt.where(
                Building.building_id.ilike(like)
                | Building.neighborhood.ilike(like)
                | Building.city.ilike(like)
                | Building.state.ilike(like)
            )
        if bbox is not None:
            min_lon, min_lat, max_lon, max_lat = bbox
            envelope = ST_MakeEnvelope(min_lon, min_lat, max_lon, max_lat, 4326)
            stmt = stmt.where(ST_Intersects(Building.geom, envelope))
        return stmt

    def list_buildings(
        self,
        bbox=None, city_code=None, neighborhood=None, building_type=None, min_suitability=None,
        min_capacity_kwp=None, max_payback_years=None, search=None,
        sort_by=None, sort_desc=True, limit=500, offset=0,
    ) -> list[AssessedBuilding]:
        stmt = self._apply_filters(
            self._base_query(), city_code, neighborhood, building_type, min_suitability,
            min_capacity_kwp, max_payback_years, search, bbox,
        )
        if sort_by:
            col = _SORT_COLUMNS.get(sort_by, _SORT_COLUMNS["suitability"])()
            stmt = stmt.order_by(col.desc() if sort_desc else col.asc())
        stmt = stmt.limit(limit).offset(offset)

        with get_session() as session:
            rows = session.execute(stmt).all()
            return [_row_to_domain(b, sa) for b, sa in rows]

    def count_buildings(
        self, city_code=None, neighborhood=None, building_type=None, min_suitability=None,
        min_capacity_kwp=None, max_payback_years=None,
    ) -> int:
        stmt = self._apply_filters(
            select(func.count(Building.id)).join(
                SolarAssessmentRow, SolarAssessmentRow.building_id == Building.building_id
            ),
            city_code, neighborhood, building_type, min_suitability, min_capacity_kwp, max_payback_years,
            None, None,
        )
        with get_session() as session:
            return session.execute(stmt).scalar_one()

    def get_building(self, building_id: str) -> AssessedBuilding | None:
        stmt = self._base_query().where(Building.building_id == building_id)
        with get_session() as session:
            row = session.execute(stmt).first()
            return _row_to_domain(row[0], row[1]) if row else None

    def all_buildings(self, city_code: str | None = None) -> list[AssessedBuilding]:
        stmt = self._base_query()
        if city_code:
            stmt = stmt.where(Building.city_code == city_code)
        with get_session() as session:
            rows = session.execute(stmt).all()
            return [_row_to_domain(b, sa) for b, sa in rows]

    def neighborhoods(self, city_code: str | None = None) -> list[dict]:
        stmt = select(Neighborhood)
        if city_code:
            stmt = stmt.where(Neighborhood.city_code == city_code)
        with get_session() as session:
            rows = session.execute(stmt).scalars().all()
            return [
                {
                    "neighborhood": n.name,
                    "neighborhood_code": n.code,
                    "city_code": n.city_code,
                    "building_count": n.building_count,
                }
                for n in rows
            ]

    def neighborhood_boundaries(self) -> dict:
        settings = get_settings()
        neighborhoods_path = settings.buildings_geojson_path.parent / "neighborhoods.geojson"
        if not neighborhoods_path.exists():
            return {"type": "FeatureCollection", "features": []}
        import json

        return json.loads(neighborhoods_path.read_text(encoding="utf-8"))

    def cities(self) -> list[dict]:
        stmt = select(
            Building.city_code,
            Building.city,
            Building.state,
            func.count(Building.id).label("building_count"),
            func.avg(Building.centroid_lat).label("center_lat"),
            func.avg(Building.centroid_lon).label("center_lon"),
        ).group_by(Building.city_code, Building.city, Building.state)
        with get_session() as session:
            rows = session.execute(stmt).all()
            return [
                {
                    "code": r.city_code,
                    "name": r.city,
                    "state": r.state,
                    "country": "India",
                    "center_lat": float(r.center_lat),
                    "center_lon": float(r.center_lon),
                    "timezone": "Asia/Kolkata",
                    "building_count": r.building_count,
                }
                for r in rows
            ]


@lru_cache
def get_postgis_repository() -> PostGISBuildingRepository:
    return PostGISBuildingRepository()
