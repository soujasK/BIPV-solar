# Methodology

This document is the detailed technical companion to the in-app **Methodology** page (`GET /api/assumptions` backs its live assumptions table). Every number the application shows is either (1) real retrieved data, (2) a documented calculation from that data, or (3) an explicitly labeled, editable assumption. This page is about (2) and (3) in full detail.

## Pipeline

```
Building footprint + height (LOD-1)
        │
        ▼
Usable roof area  = footprint_area × roof_usable_fraction
        │
        ▼
Plane-of-array (POA) solar irradiance  (NASA POWER climatology × pvlib transposition)
        │
        ▼
Shading factor  (geometric approximation vs. neighbouring buildings)
        │
        ▼
PV capacity  = usable_area × module_efficiency × packing_factor × 1000 (Wp/m²)
        │
        ▼
Annual/monthly energy  = capacity × POA_insolation × performance_ratio × shading_factor
        │
        ▼
CO₂ avoided = energy × grid_emission_factor
Financials  = capex, annual savings, simple payback
        │
        ▼
Suitability score (0-100, five weighted sub-scores)
```

Implemented across `backend/app/solar/{climatology,solar_position,irradiance,shading,pv_potential,financial,emissions,suitability,assessment}.py`; `assessment.py::assess_building` is the orchestrator that runs the whole pipeline for one building.

## 1. Solar irradiance (`irradiance.py`, `solar_position.py`, `climatology.py`)

**Input:** NASA POWER's monthly climatology for the site -- `ALLSKY_SFC_SW_DWN` (GHI), `ALLSKY_SFC_SW_DIFF` (DHI), `ALLSKY_SFC_SW_DNI` (DNI), all in kWh/m²/day, already decomposed into beam and diffuse components by NASA POWER (no Erbs-style re-decomposition needed).

**Transposition to the roof plane:** the assumed roof mounting has a configurable tilt (default 10°, since LOD-1 has no roof-shape data -- see §6) and azimuth (default 180°, due south, optimal in the northern hemisphere). For each month:

1. Compute the sun's position (`pvlib.solarposition.get_solarposition`) at local solar noon on a representative day (the 15th) -- the standard simplification for monthly-resolution studies where hourly series aren't available.
2. Feed that sun position plus the month's GHI/DHI/DNI into `pvlib.irradiance.get_total_irradiance` (isotropic sky-diffuse model) for the mounting tilt/azimuth, giving a plane-of-array irradiance at that moment.
3. The ratio POA/GHI at that moment becomes the month's *transposition factor*, applied to the whole month's GHI to estimate monthly POA insolation (kWh/m²/day).

This is a real, if intentionally simplified, use of `pvlib` -- not a placeholder. The simplification (one representative sun-position per month rather than an hourly series) is documented, not hidden.

## 2. Shading (`shading.py`)

LOD-1 geometry has **no roof detail** to ray-trace against -- the model is an extruded footprint with a flat top. Full 3D ray-tracing against neighbouring extruded footprints would therefore buy little accuracy for real computational cost, so the shading model is an explicit geometric approximation:

For **three representative times per month** (09:00, 12:00, 15:00 local solar time -- not just solar noon, since a noon-only model would only ever detect shadows from neighbours due north/south, missing the common case of east/west neighbours shading mornings/afternoons):

1. Find every building within `shading_search_radius_m` (default 60 m) that is taller than the subject.
2. A neighbour can only shade the subject if it sits roughly between the subject and the sun (compass bearing to the neighbour within `shading_azimuth_tolerance_deg`, default 22.5°, of the sun's azimuth).
3. If so, its shadow length = `(height_difference) / tan(solar_altitude)`. If that reaches past the distance between the buildings, it penetrates the subject's footprint; the penetration depth (capped at the footprint's characteristic depth) becomes that time-slot's irradiance loss, capped overall by `max_monthly_shading_loss` (default 0.65) to keep the model from producing unphysical results.
4. The three time-slots are averaged (equal weight) into one monthly shading factor in `[1 - max_monthly_shading_loss, 1.0]`.

Verified behaviour (see `backend/tests/test_shading.py`): a close, taller southern neighbour shades a subject building more in winter months (low, southerly sun at this latitude) than in summer (near-overhead sun) -- physically correct, not just plausible-looking output.

## 3. PV capacity and energy yield (`pv_potential.py`)

Matches the brief's headline formula exactly, decomposed so every intermediate quantity is inspectable:

```
usable_roof_area_m2       = footprint_area_m2 × roof_usable_fraction
effective_power_density    = module_efficiency × packing_factor × 1000  (Wp/m²)
capacity_kWp               = usable_roof_area_m2 × effective_power_density / 1000
annual_energy_kWh          = Σ_month [ capacity_kWp × POA_insolation_month × performance_ratio × shading_factor_month ]
```

`capacity_kWp = usable_area × module_efficiency` (ignoring packing for a moment) falls directly out of "1 kWp is defined as the output at 1000 W/m² STC irradiance" -- i.e. at STC, a module covering 1 m² at `module_efficiency` produces `module_efficiency` kW. `packing_factor` (default 0.85) accounts for inter-row spacing and access ways within the usable area that aren't covered by active module.

## 4. Financials (`financial.py`)

```
installation_cost_INR   = capacity_kWp × capex_INR_per_kWp
annual_om_cost_INR      = installation_cost × om_cost_fraction_of_capex_per_year
annual_savings_INR      = annual_energy_kWh × electricity_price_INR_per_kWh
net_annual_savings       = annual_savings − annual_om_cost
simple_payback_years     = installation_cost / net_annual_savings   (None if net_annual_savings ≤ 0)
```

Simple payback, not discounted/NPV -- appropriate precision for a screening-level tool; a more detailed financial model is listed as a future improvement (README §11).

## 5. CO₂ impact (`emissions.py`)

```
co2_avoided_kg_per_year = annual_energy_kWh × grid_emission_factor_kg_per_kWh
```

## 6. Suitability score (`suitability.py`)

A transparent 0-100 score, the weighted sum of five sub-scores, each a **linear interpolation between a documented worst/best benchmark** -- not fitted to this demo's dataset, so scores stay meaningful if assumptions change or a different city is imported:

| Sub-score | Max | Driven by | Benchmark range (defaults) |
|---|---|---|---|
| Solar Irradiation | 40 | annual POA insolation | 1500 → 2100 kWh/m²/yr |
| Roof Availability | 20 | usable roof area | 0 → 500 m² |
| Shading | 20 | annual-average shading factor | linear in the factor itself (0→1) |
| Generation | 10 | specific yield (kWh/kWp/yr) | 1000 → 1600 |
| Economic Feasibility | 10 | simple payback | 15 → 3 years (inverted: shorter is better) |

The full breakdown is returned by every building endpoint and shown on every building detail panel (`frontend/src/components/charts/SuitabilityMeter.tsx`) -- there is no hidden model, and the exact formula is `backend/app/solar/suitability.py::compute_suitability` (30 lines, no ML, fully auditable).

## 7. Budget optimization (`optimization/budget.py`)

Selecting the best set of buildings under a fixed budget is a **0/1 knapsack problem** (each building is either fully funded or not -- no partial installs), which is NP-hard to solve exactly at scale. This system uses a **greedy value-density heuristic**:

1. For the chosen objective (`energy`, `co2`, or `economic`), compute each candidate's `objective_value / installation_cost` ratio.
2. Sort descending by that ratio.
3. Walk the sorted list, adding a building if its cost still fits the remaining budget -- **continuing past** any building that doesn't fit, so smaller high-density buildings further down the list still get picked up (not a naive "stop at the first one that doesn't fit").

This is optimal for the *fractional* knapsack relaxation and, in practice, close to optimal here because individual building costs are small relative to city-scale budgets. It was chosen over an exact DP/ILP solve specifically to keep optimization requests **interactive** (sub-second response for the demo's 2,859 buildings across 28 cities, and it stays fast for a much larger imported city). An exact DP/ILP "precise mode" for smaller candidate sets is listed as a future improvement.

## 8. Scenario simulation (`services/scenario.py`)

"X% PV adoption" is modelled as: **the X% of buildings with the highest suitability score adopt PV** (i.e. deployment follows viability -- the best roofs get built first). This is a transparent, deterministic modelling choice appropriate for a screening tool, not a market-adoption prediction. The Scenario Simulator page compares a 0%-adoption baseline against the selected percentage across every headline metric.

## Precision discipline

Per the brief's explicit instruction, the API rounds every figure to a sensible number of significant digits before it ever reaches the frontend (`backend/app/api/serializers.py`) -- e.g. `186 MWh/yr`, not `186.384729 MWh/yr`. Nothing in the UI displays more precision than the underlying model deserves.
