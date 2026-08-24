"""add multi-city support: city/state/city_code columns on buildings and
neighborhoods, and code/state on cities

Revision ID: 0002
Revises: 0001
Create Date: 2026-08-19
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # buildings: denormalized city/state/city_code for fast filtering.
    op.add_column(
        "buildings",
        sa.Column("city", sa.String(80), nullable=False, server_default="Unknown"),
    )
    op.add_column(
        "buildings",
        sa.Column("state", sa.String(80), nullable=False, server_default="Unknown"),
    )
    op.add_column(
        "buildings",
        sa.Column("city_code", sa.String(10), nullable=False, server_default="UNK"),
    )
    op.create_index("ix_buildings_city", "buildings", ["city"])
    op.create_index("ix_buildings_city_code", "buildings", ["city_code"])

    # neighborhoods: denormalized city_code (avoids a join on every filtered query).
    op.add_column(
        "neighborhoods",
        sa.Column("city_code", sa.String(10), nullable=False, server_default="UNK"),
    )
    op.create_index("ix_neighborhoods_city_code", "neighborhoods", ["city_code"])

    # cities: now one row per city (was one row per deployment) -- needs a
    # code to key on, and a state.
    op.add_column("cities", sa.Column("code", sa.String(10), nullable=False, server_default="UNK"))
    op.add_column("cities", sa.Column("state", sa.String(120), nullable=False, server_default="Unknown"))
    op.create_index("ix_cities_code", "cities", ["code"])
    op.create_unique_constraint("uq_city_code", "cities", ["code"])


def downgrade() -> None:
    op.drop_constraint("uq_city_code", "cities", type_="unique")
    op.drop_index("ix_cities_code", table_name="cities")
    op.drop_column("cities", "state")
    op.drop_column("cities", "code")

    op.drop_index("ix_neighborhoods_city_code", table_name="neighborhoods")
    op.drop_column("neighborhoods", "city_code")

    op.drop_index("ix_buildings_city_code", table_name="buildings")
    op.drop_index("ix_buildings_city", table_name="buildings")
    op.drop_column("buildings", "city_code")
    op.drop_column("buildings", "state")
    op.drop_column("buildings", "city")
