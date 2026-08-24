"""initial schema: cities, neighborhoods, buildings, solar_assessments, scenarios, optimization_results

Revision ID: 0001
Revises:
Create Date: 2026-08-16
"""
from __future__ import annotations

from typing import Sequence, Union

import geoalchemy2
import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    op.create_table(
        "cities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("country", sa.String(120), nullable=False),
        sa.Column("center_lat", sa.Float(), nullable=False),
        sa.Column("center_lon", sa.Float(), nullable=False),
        sa.Column("timezone", sa.String(60), nullable=False),
    )

    op.create_table(
        "neighborhoods",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("city_id", sa.Integer(), sa.ForeignKey("cities.id"), nullable=True),
        sa.Column("code", sa.String(10), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("building_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("boundary_geom", geoalchemy2.Geometry("POLYGON", srid=4326), nullable=True),
        sa.UniqueConstraint("code", name="uq_neighborhood_code"),
    )
    op.create_index("ix_neighborhoods_code", "neighborhoods", ["code"])

    op.create_table(
        "buildings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("building_id", sa.String(40), nullable=False),
        sa.Column("neighborhood", sa.String(120), nullable=False),
        sa.Column("neighborhood_code", sa.String(10), nullable=False),
        sa.Column("building_type", sa.String(40), nullable=False),
        sa.Column("height_m", sa.Float(), nullable=False),
        sa.Column("levels", sa.Integer(), nullable=False),
        sa.Column("footprint_area_m2", sa.Float(), nullable=False),
        sa.Column("centroid_lon", sa.Float(), nullable=False),
        sa.Column("centroid_lat", sa.Float(), nullable=False),
        sa.Column("footprint_geojson", sa.JSON(), nullable=False),
        sa.Column("geom", geoalchemy2.Geometry("POLYGON", srid=4326), nullable=False),
        sa.Column("source", sa.String(40), nullable=False, server_default="unknown"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_buildings_building_id", "buildings", ["building_id"], unique=True)
    op.create_index("ix_buildings_neighborhood", "buildings", ["neighborhood"])
    op.create_index("ix_buildings_neighborhood_code", "buildings", ["neighborhood_code"])
    op.create_index("ix_buildings_building_type", "buildings", ["building_type"])
    # Note: the GiST spatial index on `geom` (idx_buildings_geom) is created
    # automatically by GeoAlchemy2's column-level DDL event as part of
    # op.create_table above -- confirmed in `alembic upgrade head --sql`
    # output, no explicit op.execute needed here.

    op.create_table(
        "solar_assessments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("building_id", sa.String(40), sa.ForeignKey("buildings.building_id"), nullable=False),
        sa.Column("usable_roof_area_m2", sa.Float(), nullable=False),
        sa.Column("annual_poa_kwh_m2", sa.Float(), nullable=False),
        sa.Column("capacity_kwp", sa.Float(), nullable=False),
        sa.Column("annual_energy_kwh", sa.Float(), nullable=False),
        sa.Column("specific_yield_kwh_per_kwp", sa.Float(), nullable=False),
        sa.Column("monthly_energy_kwh", sa.JSON(), nullable=False),
        sa.Column("shading_annual_avg_factor", sa.Float(), nullable=False),
        sa.Column("shading_monthly_factors", sa.JSON(), nullable=False),
        sa.Column("co2_avoided_kg_per_year", sa.Float(), nullable=False),
        sa.Column("installation_cost_inr", sa.Float(), nullable=False),
        sa.Column("annual_om_cost_inr", sa.Float(), nullable=False),
        sa.Column("annual_savings_inr", sa.Float(), nullable=False),
        sa.Column("net_annual_savings_inr", sa.Float(), nullable=False),
        sa.Column("simple_payback_years", sa.Float(), nullable=True),
        sa.Column("suitability_total", sa.Float(), nullable=False),
        sa.Column("suitability_irradiation", sa.Float(), nullable=False),
        sa.Column("suitability_roof_availability", sa.Float(), nullable=False),
        sa.Column("suitability_shading", sa.Float(), nullable=False),
        sa.Column("suitability_generation", sa.Float(), nullable=False),
        sa.Column("suitability_economic", sa.Float(), nullable=False),
        sa.Column("assumptions_version", sa.String(64), nullable=False, server_default="v1"),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_solar_assessments_building_id", "solar_assessments", ["building_id"], unique=True)
    op.create_index("ix_solar_assessments_suitability_total", "solar_assessments", ["suitability_total"])

    op.create_table(
        "scenarios",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("adoption_pct", sa.Float(), nullable=False),
        sa.Column("compare_to_pct", sa.Float(), nullable=False, server_default="0"),
        sa.Column("result_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "optimization_results",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("budget_inr", sa.Float(), nullable=False),
        sa.Column("objective", sa.String(20), nullable=False),
        sa.Column("selected_building_ids", sa.JSON(), nullable=False),
        sa.Column("totals_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("optimization_results")
    op.drop_table("scenarios")
    op.drop_index("ix_solar_assessments_suitability_total", table_name="solar_assessments")
    op.drop_index("ix_solar_assessments_building_id", table_name="solar_assessments")
    op.drop_table("solar_assessments")
    op.drop_index("ix_buildings_building_type", table_name="buildings")
    op.drop_index("ix_buildings_neighborhood_code", table_name="buildings")
    op.drop_index("ix_buildings_neighborhood", table_name="buildings")
    op.drop_index("ix_buildings_building_id", table_name="buildings")
    op.drop_table("buildings")
    op.drop_index("ix_neighborhoods_code", table_name="neighborhoods")
    op.drop_table("neighborhoods")
    op.drop_table("cities")
