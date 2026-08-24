"""
SQLAlchemy ORM models for the PostGIS-backed production data path
(SOLAR_DATA_BACKEND=postgis, used by docker-compose).

Buildings and their solar assessments are computed once by
scripts/import_buildings.py (using the exact same app.solar engine that
backs the zero-setup in-memory mode) and persisted here; the API then only
ever *reads* these tables -- no solar physics run on the request path.

Multi-city note: `city_code` is denormalized directly onto `buildings` and
`neighborhoods` (not looked up via a join every query) since it is a
read-heavy filter used on nearly every request once more than one city is
loaded -- `cities` remains the authoritative one-row-per-city metadata
table (one row per data/cities.json entry), joined only when a route needs
full city metadata rather than just the code.
"""
from __future__ import annotations

import datetime as dt

from geoalchemy2 import Geometry
from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.database import Base


class City(Base):
    __tablename__ = "cities"
    __table_args__ = (UniqueConstraint("code", name="uq_city_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(10), index=True)
    name: Mapped[str] = mapped_column(String(120))
    state: Mapped[str] = mapped_column(String(120), server_default="Unknown")
    country: Mapped[str] = mapped_column(String(120))
    center_lat: Mapped[float] = mapped_column(Float)
    center_lon: Mapped[float] = mapped_column(Float)
    timezone: Mapped[str] = mapped_column(String(60))


class Neighborhood(Base):
    __tablename__ = "neighborhoods"
    __table_args__ = (UniqueConstraint("code", name="uq_neighborhood_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id"), nullable=True)
    city_code: Mapped[str] = mapped_column(String(10), index=True, server_default="UNK")
    code: Mapped[str] = mapped_column(String(10), index=True)
    name: Mapped[str] = mapped_column(String(120))
    building_count: Mapped[int] = mapped_column(Integer, default=0)
    boundary_geom = mapped_column(Geometry("POLYGON", srid=4326), nullable=True)


class Building(Base):
    __tablename__ = "buildings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    building_id: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    city: Mapped[str] = mapped_column(String(80), index=True, server_default="Unknown")
    state: Mapped[str] = mapped_column(String(80), server_default="Unknown")
    city_code: Mapped[str] = mapped_column(String(10), index=True, server_default="UNK")
    neighborhood: Mapped[str] = mapped_column(String(120), index=True)
    neighborhood_code: Mapped[str] = mapped_column(String(10), index=True)
    building_type: Mapped[str] = mapped_column(String(40), index=True)
    height_m: Mapped[float] = mapped_column(Float)
    levels: Mapped[int] = mapped_column(Integer)
    footprint_area_m2: Mapped[float] = mapped_column(Float)
    centroid_lon: Mapped[float] = mapped_column(Float)
    centroid_lat: Mapped[float] = mapped_column(Float)
    # Portable GeoJSON geometry -- what the API actually serves to the
    # frontend (no ST_AsGeoJSON round-trip needed on every request).
    footprint_geojson: Mapped[dict] = mapped_column(JSON)
    # True PostGIS geometry column, spatial-indexed (GiST, added
    # automatically by GeoAlchemy2) -- used for bbox / ST_Intersects
    # spatial queries. Kept in sync with footprint_geojson at write time.
    geom = mapped_column(Geometry("POLYGON", srid=4326), nullable=False)
    source: Mapped[str] = mapped_column(String(40), default="unknown")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    assessment: Mapped["SolarAssessmentRow"] = relationship(
        back_populates="building", uselist=False, cascade="all, delete-orphan"
    )


class SolarAssessmentRow(Base):
    __tablename__ = "solar_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    building_id: Mapped[str] = mapped_column(ForeignKey("buildings.building_id"), unique=True, index=True)

    usable_roof_area_m2: Mapped[float] = mapped_column(Float)
    annual_poa_kwh_m2: Mapped[float] = mapped_column(Float)
    capacity_kwp: Mapped[float] = mapped_column(Float)
    annual_energy_kwh: Mapped[float] = mapped_column(Float)
    specific_yield_kwh_per_kwp: Mapped[float] = mapped_column(Float)
    monthly_energy_kwh: Mapped[dict] = mapped_column(JSON)

    shading_annual_avg_factor: Mapped[float] = mapped_column(Float)
    shading_monthly_factors: Mapped[dict] = mapped_column(JSON)

    co2_avoided_kg_per_year: Mapped[float] = mapped_column(Float)

    installation_cost_inr: Mapped[float] = mapped_column(Float)
    annual_om_cost_inr: Mapped[float] = mapped_column(Float)
    annual_savings_inr: Mapped[float] = mapped_column(Float)
    net_annual_savings_inr: Mapped[float] = mapped_column(Float)
    simple_payback_years: Mapped[float | None] = mapped_column(Float, nullable=True)

    suitability_total: Mapped[float] = mapped_column(Float, index=True)
    suitability_irradiation: Mapped[float] = mapped_column(Float)
    suitability_roof_availability: Mapped[float] = mapped_column(Float)
    suitability_shading: Mapped[float] = mapped_column(Float)
    suitability_generation: Mapped[float] = mapped_column(Float)
    suitability_economic: Mapped[float] = mapped_column(Float)

    assumptions_version: Mapped[str] = mapped_column(String(64), default="v1")
    computed_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    building: Mapped["Building"] = relationship(back_populates="assessment")


class Scenario(Base):
    __tablename__ = "scenarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    adoption_pct: Mapped[float] = mapped_column(Float)
    compare_to_pct: Mapped[float] = mapped_column(Float, default=0.0)
    result_json: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class OptimizationResultRow(Base):
    __tablename__ = "optimization_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    budget_inr: Mapped[float] = mapped_column(Float)
    objective: Mapped[str] = mapped_column(String(20))
    selected_building_ids: Mapped[list] = mapped_column(JSON)
    totals_json: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
