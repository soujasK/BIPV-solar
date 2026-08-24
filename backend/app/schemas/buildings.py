from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class BuildingFeature(BaseModel):
    """One building as a GeoJSON-shaped feature, carrying every metric the
    3D layers / detail panel / rankings table need. The dataset is small
    (a few hundred buildings), so a single endpoint can serve full detail
    without a second round-trip -- see docs/architecture.md on scale
    limits and the bbox/pagination params that keep this workable for a
    larger imported city.
    """

    model_config = ConfigDict(from_attributes=True)

    type: str = "Feature"
    geometry: dict
    properties: dict


class BuildingListResponse(BaseModel):
    type: str = "FeatureCollection"
    count: int
    total: int
    features: list[BuildingFeature]


class MonthlySeriesPoint(BaseModel):
    month: str
    energy_kwh: float
    shading_factor: float
    poa_kwh_m2_day: float


class BuildingSolarDetail(BaseModel):
    building_id: str
    annual_poa_kwh_m2: float
    monthly: list[MonthlySeriesPoint]
    shading_annual_avg_factor: float
    shading_neighbor_note: str
