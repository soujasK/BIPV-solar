"""
Rooftop PV capacity and energy-yield calculation.

Core relationship (matches the brief exactly):

    Annual Energy = Usable Roof Area x Solar Irradiation x PV Efficiency x Performance Ratio

Implemented as an explicit two-step decomposition so every intermediate
quantity (capacity, specific yield) is independently inspectable:

    effective_power_density_wp_m2 = module_efficiency * packing_factor * 1000
    capacity_kwp   = usable_roof_area_m2 * effective_power_density_wp_m2 / 1000
    annual_energy  = capacity_kwp * annual_poa_kwh_m2 * performance_ratio  [with shading applied per-month]
"""
from __future__ import annotations

from dataclasses import dataclass

from app.solar.climatology import DAYS_IN_MONTH, MONTH_KEYS
from app.solar.irradiance import MonthlyPOA


@dataclass(frozen=True)
class PVYieldResult:
    usable_roof_area_m2: float
    capacity_kwp: float
    annual_energy_kwh: float
    specific_yield_kwh_per_kwp: float
    monthly_energy_kwh: dict[str, float]


def usable_roof_area_m2(footprint_area_m2: float, roof_usable_fraction: float) -> float:
    return footprint_area_m2 * roof_usable_fraction


def pv_capacity_kwp(
    usable_area_m2: float, module_efficiency: float, packing_factor: float
) -> float:
    effective_power_density_wp_m2 = module_efficiency * packing_factor * 1000.0
    return usable_area_m2 * effective_power_density_wp_m2 / 1000.0


def compute_pv_yield(
    footprint_area_m2: float,
    roof_usable_fraction: float,
    module_efficiency: float,
    packing_factor: float,
    performance_ratio: float,
    monthly_poa: list[MonthlyPOA],
    monthly_shading_factors: dict[str, float],
) -> PVYieldResult:
    usable_area = usable_roof_area_m2(footprint_area_m2, roof_usable_fraction)
    capacity = pv_capacity_kwp(usable_area, module_efficiency, packing_factor)

    poa_by_month = {m.month: m.poa_kwh_m2_day for m in monthly_poa}
    monthly_energy: dict[str, float] = {}
    for month, days in zip(MONTH_KEYS, DAYS_IN_MONTH):
        poa_month_kwh_m2 = poa_by_month[month] * days
        shading = monthly_shading_factors.get(month, 1.0)
        # Energy(kWh) = capacity(kWp) * insolation(kWh/m2, i.e. "peak sun
        # hours" equivalent, since 1 kWp is defined as output at 1 kW/m2
        # STC irradiance) * performance ratio * shading factor.
        monthly_energy[month] = capacity * poa_month_kwh_m2 * performance_ratio * shading

    annual_energy = sum(monthly_energy.values())
    specific_yield = annual_energy / capacity if capacity > 0 else 0.0

    return PVYieldResult(
        usable_roof_area_m2=usable_area,
        capacity_kwp=capacity,
        annual_energy_kwh=annual_energy,
        specific_yield_kwh_per_kwp=specific_yield,
        monthly_energy_kwh=monthly_energy,
    )
