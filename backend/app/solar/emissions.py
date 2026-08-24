"""CO2 impact estimation from displaced grid electricity."""
from __future__ import annotations


def co2_avoided_kg_per_year(annual_energy_kwh: float, grid_emission_factor_kg_per_kwh: float) -> float:
    return annual_energy_kwh * grid_emission_factor_kg_per_kwh


def co2_avoided_tonnes_per_year(annual_energy_kwh: float, grid_emission_factor_kg_per_kwh: float) -> float:
    return co2_avoided_kg_per_year(annual_energy_kwh, grid_emission_factor_kg_per_kwh) / 1000.0
