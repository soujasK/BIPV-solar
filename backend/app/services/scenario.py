"""
PV adoption scenario simulator.

Definition: at X% adoption, the X% of buildings with the highest solar
suitability score are assumed to install rooftop PV (i.e. deployment
follows suitability -- the most viable roofs get built first, which is
both a reasonable rollout assumption and keeps the scenario deterministic
and explainable). This is a transparent modelling choice, not a
prediction; see docs/methodology.md.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.services.city_summary import CitySummary, compute_city_summary
from app.services.domain import AssessedBuilding


@dataclass(frozen=True)
class ScenarioResult:
    adoption_pct: float
    buildings_adopted: int
    buildings_total: int
    summary: CitySummary


def _buildings_for_adoption(
    buildings: list[AssessedBuilding], adoption_pct: float
) -> list[AssessedBuilding]:
    if not buildings:
        return []
    adoption_pct = max(0.0, min(100.0, adoption_pct))
    ranked = sorted(buildings, key=lambda b: b.suitability_total, reverse=True)
    n_adopt = round(len(ranked) * adoption_pct / 100.0)
    return ranked[:n_adopt]


def simulate_scenario(buildings: list[AssessedBuilding], adoption_pct: float) -> ScenarioResult:
    adopted = _buildings_for_adoption(buildings, adoption_pct)
    return ScenarioResult(
        adoption_pct=adoption_pct,
        buildings_adopted=len(adopted),
        buildings_total=len(buildings),
        summary=compute_city_summary(adopted),
    )


def compare_scenarios(
    buildings: list[AssessedBuilding], adoption_pct: float, compare_to_pct: float = 0.0
) -> tuple[ScenarioResult, ScenarioResult]:
    return (
        simulate_scenario(buildings, compare_to_pct),
        simulate_scenario(buildings, adoption_pct),
    )
