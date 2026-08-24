"""
Transparent 0-100 solar suitability score.

The score is a weighted sum of five independently-inspectable sub-scores.
Every sub-score is a simple linear interpolation between a documented
"worst realistic" and "best realistic" benchmark (see
core/config.py::SolarAssumptions and docs/assumptions.md) -- there is no
hidden model and no ML black box. The breakdown is returned alongside the
total so the frontend can show the judge/user exactly why a building
scored the way it did.
"""
from __future__ import annotations

from dataclasses import dataclass


def _linear_score(value: float, worst: float, best: float, max_points: float) -> float:
    """Linearly interpolate `value` between worst->0 and best->max_points."""
    if best == worst:
        return max_points
    frac = (value - worst) / (best - worst)
    frac = max(0.0, min(1.0, frac))
    return frac * max_points


@dataclass(frozen=True)
class SuitabilityBreakdown:
    irradiation_score: float  # out of 40
    roof_availability_score: float  # out of 20
    shading_score: float  # out of 20
    generation_score: float  # out of 10
    economic_score: float  # out of 10

    @property
    def total(self) -> float:
        return (
            self.irradiation_score
            + self.roof_availability_score
            + self.shading_score
            + self.generation_score
            + self.economic_score
        )


def compute_suitability(
    *,
    annual_poa_kwh_m2: float,
    usable_roof_area_m2: float,
    annual_avg_shading_factor: float,
    specific_yield_kwh_per_kwp: float,
    simple_payback_years: float | None,
    irradiation_min: float,
    irradiation_max: float,
    roof_area_full_score: float,
    generation_min: float,
    generation_max: float,
    payback_best: float,
    payback_worst: float,
) -> SuitabilityBreakdown:
    irradiation_score = _linear_score(
        annual_poa_kwh_m2, irradiation_min, irradiation_max, 40.0
    )
    roof_score = _linear_score(usable_roof_area_m2, 0.0, roof_area_full_score, 20.0)
    shading_score = max(0.0, min(1.0, annual_avg_shading_factor)) * 20.0
    generation_score = _linear_score(
        specific_yield_kwh_per_kwp, generation_min, generation_max, 10.0
    )

    if simple_payback_years is None:
        economic_score = 0.0
    else:
        # Inverted: shorter payback -> higher score.
        economic_score = _linear_score(
            simple_payback_years, payback_worst, payback_best, 10.0
        )

    return SuitabilityBreakdown(
        irradiation_score=round(irradiation_score, 1),
        roof_availability_score=round(roof_score, 1),
        shading_score=round(shading_score, 1),
        generation_score=round(generation_score, 1),
        economic_score=round(economic_score, 1),
    )
