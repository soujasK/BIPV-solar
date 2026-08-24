"""
Inter-building shading approximation.

This is explicitly NOT a 3D ray-tracer. For a hackathon-scale, real-time
system, full ray-tracing against every neighbouring extruded footprint is
unnecessary computational cost for the accuracy it would buy on LOD-1
geometry (which has no roof detail to trace against in the first place).

Instead, for each of three representative times per month (09:00, 12:00,
15:00 local solar time -- see solar_position.py) we use simple trigonometry:

  - A neighbouring building of height H_n taller than the subject roof,
    at ground distance d and compass bearing theta from the subject,
    can only shade the subject if it sits roughly between the subject and
    the sun (bearing theta close to the sun's azimuth).
  - If so, it casts a shadow of length  L = (H_n - H_subject) / tan(altitude)
    back onto the subject. If L >= d, the shadow reaches the subject's
    footprint.
  - The fraction of the footprint depth the shadow penetrates (capped at
    1.0) becomes that time-slot's irradiance-loss contribution; the worst
    single neighbour dominates (shadows from different directions cannot
    both fall on the same sun position).

The three time-slots are averaged with equal weight into a single monthly
shading factor in [1 - max_monthly_shading_loss, 1.0], where 1.0 means "no
shading loss this month". This is a transparent, explainable,
O(buildings x neighbours) approximation -- documented as such in
docs/methodology.md, not a measurement.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from app.geospatial.geometry import (
    BuildingGeometry,
    angular_difference_deg,
    buildings_within_radius,
)
from app.solar.solar_position import SolarPosition


@dataclass(frozen=True)
class ShadingResult:
    monthly_factors: dict[str, float]  # month -> [0..1], 1 = unshaded
    annual_avg_factor: float
    shading_neighbor_count: int


def _slot_shading_factor(
    subject: BuildingGeometry,
    taller_neighbors: list[tuple[BuildingGeometry, float, float]],
    sun: SolarPosition,
    footprint_depth: float,
    azimuth_tolerance_deg: float,
    max_loss: float,
) -> float:
    if sun.altitude_deg <= 1.0:
        return 1.0 - max_loss

    worst_penetration = 0.0
    for neighbor, distance_m, bearing_to_neighbor in taller_neighbors:
        # A neighbour can only shade the subject if it sits roughly between
        # the subject and the sun -- i.e. the compass bearing from subject
        # to neighbour is close to the sun's azimuth. (The shadow falls the
        # opposite way, back onto the subject, standing on the far side of
        # the neighbour from the sun.)
        angle_diff = angular_difference_deg(bearing_to_neighbor, sun.azimuth_deg)
        if angle_diff > azimuth_tolerance_deg:
            continue

        height_diff = neighbor.height_m - subject.height_m
        shadow_length = height_diff / math.tan(math.radians(sun.altitude_deg))
        reach = shadow_length - distance_m
        if reach <= 0:
            continue

        penetration = min(1.0, reach / max(footprint_depth, 1.0))
        alignment_weight = 1.0 - (angle_diff / azimuth_tolerance_deg) * 0.5
        worst_penetration = max(worst_penetration, penetration * alignment_weight)

    loss = min(worst_penetration, max_loss)
    return 1.0 - loss


def estimate_shading(
    subject: BuildingGeometry,
    all_buildings: list[BuildingGeometry],
    intraday_solar_positions: dict[str, list[SolarPosition]],
    search_radius_m: float,
    azimuth_tolerance_deg: float,
    max_monthly_loss: float,
) -> ShadingResult:
    neighbors = buildings_within_radius(subject, all_buildings, search_radius_m)
    taller_neighbors = [
        (n, d, b) for (n, d, b) in neighbors if n.height_m > subject.height_m + 1.0
    ]
    footprint_depth = subject.characteristic_depth_m

    monthly_factors: dict[str, float] = {}
    for month, sun_samples in intraday_solar_positions.items():
        slot_factors = [
            _slot_shading_factor(
                subject,
                taller_neighbors,
                sun,
                footprint_depth,
                azimuth_tolerance_deg,
                max_monthly_loss,
            )
            for sun in sun_samples
        ]
        monthly_factors[month] = sum(slot_factors) / len(slot_factors)

    annual_avg = sum(monthly_factors.values()) / len(monthly_factors)
    return ShadingResult(
        monthly_factors=monthly_factors,
        annual_avg_factor=annual_avg,
        shading_neighbor_count=len(taller_neighbors),
    )
