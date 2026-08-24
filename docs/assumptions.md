# Assumptions

Every value below is defined in `backend/app/core/config.py::SolarAssumptions`, overridable via `SOLAR_<NAME>` environment variables, and readable live at any time via `GET /api/assumptions` or the in-app **Methodology** page. Nothing here is hard-coded into a calculation function — every formula in `backend/app/solar/` takes these as parameters.

## PV system

| Assumption | Default | Reasoning |
|---|---|---|
| `module_efficiency` | 0.20 (20%) | Typical modern mono-PERC/TOPCon module efficiency. |
| `packing_factor` | 0.85 | Fraction of usable roof area actually covered by active module area after row spacing / access walkways — a rooftop array never tiles 100% of its footprint. |
| `performance_ratio` | 0.80 | Combined derate for inverter efficiency, wiring/mismatch losses, soiling, temperature and system availability. A representative PR breakdown for a well-designed rooftop system: ~6% temperature, ~2% soiling, ~3% wiring/mismatch, ~3% inverter, ~1% availability ⇒ PR ≈ 0.80. Applied as one combined factor rather than modelled per-component, for auditability. |

## Roof / mounting geometry

| Assumption | Default | Reasoning |
|---|---|---|
| `roof_usable_fraction` | 0.70 | LOD-1 geometry carries no obstruction data (HVAC units, vents, parapets, walkways) — this transparent, editable assumption stands in for it. **Never presented as measured.** |
| `mounting_tilt_deg` | 10° | LOD-1 buildings have no roof-shape data (flat-top extrusion only), so a standard flat-roof racking tilt is assumed uniformly. |
| `mounting_azimuth_deg` | 180° (due south) | Optimal orientation in the northern hemisphere; assumed uniformly since LOD-1 carries no roof-orientation data. |

## Shading model

| Assumption | Default | Reasoning |
|---|---|---|
| `shading_search_radius_m` | 60 m | Radius within which neighbouring buildings are considered as potential shade sources — beyond this, shadow lengths at realistic solar altitudes rarely reach a subject roof. |
| `shading_azimuth_tolerance_deg` | 22.5° | Angular tolerance for deciding a neighbour lies roughly between the subject and the sun. |
| `max_monthly_shading_loss` | 0.65 (65%) | Caps the shading approximation's worst-case monthly irradiance loss, keeping the deliberately simple geometric model from producing unphysical (near-100%-loss) results. |

## Financial

| Assumption | Default | Reasoning |
|---|---|---|
| `capex_inr_per_kwp` | ₹45,000/kWp | Indicative commercial-scale rooftop solar installed cost, India, 2025-26. Real quotes vary ~₹35,000–55,000/kWp by scale, state incentives and vendor. |
| `om_cost_fraction_of_capex_per_year` | 1% | Typical annual O&M as a fraction of installed capex for rooftop PV. |
| `electricity_price_inr_per_kwh` | ₹7.5/kWh | Indicative blended commercial/residential grid tariff avoided by self-generation; varies significantly by state and consumer category in India. |

## Environmental

| Assumption | Default | Reasoning |
|---|---|---|
| `grid_emission_factor_kg_per_kwh` | 0.716 kg CO₂/kWh | India CEA (Central Electricity Authority) CO2 Baseline Database, all-India average generic combined-margin emission factor (indicative figure; the CEA publishes updated baselines periodically — a production deployment should pull the current published value for the relevant grid region). |

## Solar suitability score benchmarks

Each pair below brackets a realistic **worst-to-best range for Indian rooftop PV in general** — deliberately *not* fitted to this demo's specific dataset, so scores stay meaningful if assumptions change or a different city is imported. See `docs/methodology.md` §6 for how each sub-score is computed from these.

| Assumption | Default | Reasoning |
|---|---|---|
| `suitability_irradiation_min_kwh_m2_yr` | 1500 | POA insolation at/below which the irradiation sub-score is 0/40 — roughly India's lower-resource northern/cloudier regions. |
| `suitability_irradiation_max_kwh_m2_yr` | 2100 | At/above which the irradiation sub-score is 40/40 — roughly India's best-resource semi-arid regions. |
| `suitability_roof_area_full_score_m2` | 500 m² | Usable roof area at/above which the roof-availability sub-score is 20/20 — a large commercial/institutional-scale rooftop. |
| `suitability_generation_min_specific_yield` | 1000 kWh/kWp/yr | At/below which the generation sub-score is 0/10 — a poorly oriented or heavily shaded roof. |
| `suitability_generation_max_specific_yield` | 1600 kWh/kWp/yr | At/above which the generation sub-score is 10/10 — an excellent, unshaded, well-oriented roof. |
| `suitability_payback_best_years` | 3 years | Simple payback at/below which the economic sub-score is 10/10 — an excellent-case result. |
| `suitability_payback_worst_years` | 15 years | At/above which the economic sub-score is 0/10 — a poor investment case. |

## How to change an assumption

**Locally (in-memory mode):** set an environment variable before starting the backend, e.g. `SOLAR_ELECTRICITY_PRICE_INR_PER_KWH=9.0 uvicorn app.main:app`, or add it to `backend/.env`.

**Docker Compose:** add the same variable to the `backend` service's `environment:` block in `docker-compose.yml` (or a `.env` file docker-compose reads automatically).

**PostGIS mode:** after changing an assumption, re-run `python scripts/import_buildings.py` to recompute every building's assessment with the new value and reseed the database — the API only ever reads precomputed values in that mode, it never recomputes physics per request.
