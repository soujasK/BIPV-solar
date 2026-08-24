"""Financial estimates: installation cost, annual savings, simple payback."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FinancialResult:
    installation_cost_inr: float
    annual_om_cost_inr: float
    annual_savings_inr: float
    net_annual_savings_inr: float
    simple_payback_years: float | None


def compute_financials(
    capacity_kwp: float,
    annual_energy_kwh: float,
    capex_inr_per_kwp: float,
    om_cost_fraction_of_capex_per_year: float,
    electricity_price_inr_per_kwh: float,
) -> FinancialResult:
    installation_cost = capacity_kwp * capex_inr_per_kwp
    annual_om_cost = installation_cost * om_cost_fraction_of_capex_per_year
    annual_savings = annual_energy_kwh * electricity_price_inr_per_kwh
    net_annual_savings = annual_savings - annual_om_cost

    payback = (
        installation_cost / net_annual_savings
        if net_annual_savings > 0
        else None
    )

    return FinancialResult(
        installation_cost_inr=installation_cost,
        annual_om_cost_inr=annual_om_cost,
        annual_savings_inr=annual_savings,
        net_annual_savings_inr=net_annual_savings,
        simple_payback_years=payback,
    )
