# API Reference

Base URL: `http://localhost:8000` (dev). Interactive OpenAPI docs at `/docs` when the server is running. All responses are JSON; all numbers are pre-rounded to a sensible precision (see `docs/methodology.md`, "Precision discipline").

**Multi-city:** almost every endpoint below accepts an optional `city` query param (or body field) — a city code from `GET /api/cities` (e.g. `BBS`, `JAI`, `AMD`, `BLR`, `PUN`). Omit it to get the nationwide aggregate across every city. This is how the frontend's city/state selector scopes every page.

## Health

### `GET /api/health`
```json
{ "status": "ok", "data_backend": "memory", "city": "Bhubaneswar", "buildings_loaded": 2859 }
```

## Cities

### `GET /api/cities`
Every city/state this deployment covers, with its building count -- backs the city/state selector: `{ cities: [{ code, name, state, country, center_lat, center_lon, timezone, building_count }] }`.

## City

### `GET /api/city/summary`
Query param: `city` (optional). City-wide (or nationwide) dashboard totals (total buildings, roof area, PV capacity, generation, CO₂, investment, savings, average suitability/payback) plus city metadata. With no `city` param, `city.name` reads `"All India (N cities)"` and totals are summed across every city.

### `GET /api/city/neighborhoods`
Query param: `city` (optional). Per-neighbourhood totals for the comparison chart: `{ neighborhoods: [{ neighborhood, city, city_code, state, building_count, total_pv_capacity_kwp, total_annual_generation_kwh, total_co2_avoided_kg_per_year, avg_suitability_score }] }`.

### `GET /api/city/comparison`
Cross-city/state comparison -- every city's totals side by side (always nationwide, ignores any city scoping): `{ cities: [{ city, city_code, state, building_count, total_pv_capacity_kwp, total_annual_generation_kwh, total_co2_avoided_kg_per_year, avg_suitability_score, avg_payback_years }] }`. Backs the Dashboard's "State/City Comparison" chart, shown when no single city is selected.

### `GET /api/city/live`
Query param: `city` (**required** -- live conditions are per-location, there's no meaningful nationwide reading). Real-time current weather/solar conditions for one city, fetched live from Open-Meteo (see `docs/data-sources.md`, "Live weather/solar conditions"): `{ city_code, city_name, state, timezone, observed_at, ghi_w_m2, temperature_c, wind_speed_kmh, is_day, weather_code, weather_description, source }`. Cached 10 min server-side per city. `404` for an unknown city code, `502` if Open-Meteo is unreachable and no cached reading exists yet. This is the one endpoint in the API whose response changes on its own between calls -- everything else is derived from the static climatology.

### `GET /api/city/neighborhoods/boundaries`
GeoJSON `FeatureCollection` of neighbourhood boundary polygons (convex hulls of their buildings) across every city, for optional map overlay.

### `GET /api/city/monthly-generation`
Query param: `city` (optional). City-wide (or nationwide) monthly generation series (sum of every building's monthly yield) for the seasonal chart: `{ months: [{ month: "JAN", total_energy_kwh }, ...] }`.

## Buildings

### `GET /api/buildings`
Returns a GeoJSON-shaped `FeatureCollection`. Query params (all optional):

| Param | Type | Meaning |
|---|---|---|
| `bbox` | `"min_lon,min_lat,max_lon,max_lat"` | spatial filter |
| `city` | string | city code, e.g. `JAI` -- omit for all cities |
| `neighborhood` | string | exact match |
| `building_type` | string | exact match (`residential_low`/`residential_mid`/`commercial`/`institutional`) |
| `min_suitability` | number | ≥ filter on suitability score |
| `min_capacity_kwp` | number | ≥ filter on PV capacity |
| `max_payback_years` | number | ≤ filter on payback (excludes buildings with no valid payback) |
| `search` | string | substring match on building ID, neighbourhood, city, or state |
| `limit` / `offset` | int | pagination, default limit 1000 |

Response: `{ type: "FeatureCollection", count, total, features: [{ type: "Feature", geometry, properties }] }` — `properties` carries every metric (see `docs/methodology.md` for what each field means) plus `city`, `city_code`, `state` and `centroid: [lon, lat]`.

### `GET /api/buildings/{building_id}`
One building's full feature (404 if not found).

### `GET /api/buildings/{building_id}/solar`
Per-building monthly solar detail for the building-detail chart: `{ building_id, annual_poa_kwh_m2, monthly: [{ month, energy_kwh, shading_factor }], shading_annual_avg_factor, shading_neighbor_note }`.

## Rankings

### `GET /api/rankings`
Same filters as `/api/buildings` (including `city`), plus:

| Param | Type | Meaning |
|---|---|---|
| `sort_by` | `suitability`\|`capacity`\|`generation`\|`co2`\|`payback`\|`roof_area`\|`height`\|`savings` | default `suitability` |
| `sort_desc` | bool | default `true` |

Response: `{ count, total, sort_by, results: [ {...building properties, rank} ] }`.

## Scenarios

### `POST /api/scenarios`
Body: `{ "adoption_pct": 50, "compare_to_pct": 0, "city": "JAI" }` (`adoption_pct`/`compare_to_pct` both 0-100, the latter defaults to 0; `city` optional, omit for a nationwide scenario across every city's buildings).

Response: `{ baseline: {...}, selected: {...}, delta_pv_capacity_kwp, delta_annual_generation_kwh, delta_co2_avoided_kg_per_year, delta_investment_inr, delta_annual_savings_inr }` — each of `baseline`/`selected` carries `adoption_pct, buildings_adopted, buildings_total`, and every city-level metric for that scenario. See `docs/methodology.md` §8 for how "X% adoption" is modelled.

## Optimization

### `POST /api/optimization`
Body: `{ "budget_inr": 50000000, "objective": "energy", "city": "JAI" }` (`objective` ∈ `energy`\|`co2`\|`economic`; `budget_inr` must be > 0; `city` optional, omit to optimize across every city's candidate buildings nationwide).

Response includes `selected_building_ids`, `selected_buildings` (full GeoJSON features, for the 3D highlight), totals (`total_investment_inr`, `total_capacity_kwp`, `total_annual_energy_kwh`, `total_co2_avoided_kg_per_year`, `total_annual_savings_inr`), and `budget_utilization_pct`. See `docs/methodology.md` §7 for the algorithm.

## Layers

### `GET /api/layers/{layer_key}`
`layer_key` ∈ `suitability` (alias `solar`) \| `capacity` \| `generation` \| `co2` \| `roof_area` \| `height`. Query param: `city` (optional).

Response: `{ layer, label, unit, description, min, max, type: "FeatureCollection", features: [{ geometry, properties: { building_id, value, height_m } }] }` — a lightweight per-building value set for coloring the 3D map, plus legend metadata (404 for an unknown key). `min`/`max` are scoped to whatever `city` filter was passed, so the legend scale adapts to the current view.

## Assumptions

### `GET /api/assumptions`
Every editable solar/financial assumption, live from the running config, with its current value and a human-readable description: `{ city, data_source_note, assumptions: [{ key, value, description }] }`. `city` lists every city/state this deployment covers. This is what backs the in-app Methodology page's assumptions table — see `docs/assumptions.md` for the full annotated list with defaults and citations.

## Error format

Validation errors return HTTP 422 with FastAPI's standard Pydantic error body. Not-found and malformed-input errors return `{ "detail": "..." }` with the appropriate 4xx status.
