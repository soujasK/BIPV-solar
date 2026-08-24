# SolarCity 3D

**An interactive 3D geospatial platform that assesses building-level BIPV (Building-Integrated Photovoltaic) potential and helps cities identify the best locations for rooftop solar deployment.**

Built for **Prasunethon 2.0** (Sustainability & Climate Tech) by a 3-person team.

![status](https://img.shields.io/badge/status-hackathon--demo-orange) ![backend tests](https://img.shields.io/badge/backend%20tests-95%20passing-brightgreen) ![stack](https://img.shields.io/badge/stack-React%20%2B%20FastAPI%20%2B%20PostGIS-blue) ![coverage](https://img.shields.io/badge/coverage-28%20states-blueviolet)

---

## 1. What this is

The 2025-26 SIH problem statement **"Building Integrated Photo-voltaic (BIPV) potential assessment and visualisation using LOD-1 3D City Model"** asks: given a city's 3D building model, where should rooftop solar go first?

**SolarCity 3D is our independent implementation of that problem** — not the original SIH submission. It is a from-scratch geospatial + solar engineering + 3D visualization platform that:

1. Renders a real, interactive **LOD-1 3D city model** in the browser (CesiumJS), with every building extruded to its real height.
2. Runs a **scientifically grounded solar engine** (NASA POWER climatology + `pvlib` transposition + a documented shading approximation) for every building.
3. Computes a **transparent 0-100 solar suitability score** with a full, inspectable breakdown — never a black box.
4. Ranks every building, simulates **city-wide PV adoption scenarios**, and runs a **budget-constrained optimization** to answer "given ₹5 Crore, which roofs should we fund first?" — with the result highlighted live in the 3D city.
5. Discloses every assumption behind every number on a dedicated **Methodology** page.
6. **Covers 28 cities spanning every Indian state** out of the box, each assessed against its own real NASA POWER solar climatology — not one city's numbers copy-pasted 28 times. A city/state selector in the sidebar switches every page (3D city, dashboard, rankings, scenarios, optimization) between a single city and a nationwide aggregate view. See §7.
7. Shows a **live current-conditions panel** (GHI, temperature, wind, sky) per city on the Dashboard, polled from Open-Meteo every 60s -- genuinely real-time, and kept deliberately separate from the static 20-year climatology that drives every other number. See `docs/data-sources.md`.

The centerpiece is the 3D city. The backend exists to serve it.

---

## 2. Screenshots

| 3D City Explorer | Dashboard |
|---|---|
| Buildings colour-coded by solar suitability, real OSM basemap, click-to-inspect | City-wide KPIs, distributions, seasonal generation |

| Rankings | Optimization |
|---|---|
| Sortable/filterable building table | Budget-constrained selection, highlighted live in 3D |

*(Run it locally — see below — screenshots are best experienced live given the 3D interaction.)*

---

## 3. Architecture

```
                ┌─────────────────────┐
                │   React Frontend    │
                │  CesiumJS 3D City    │
                │  Dashboard / Charts  │
                └──────────┬──────────┘
                           │ REST (JSON)
                           ▼
                ┌─────────────────────┐
                │      FastAPI        │
                │ Buildings / Rankings │
                │ Scenarios / Optim.   │
                └──────────┬──────────┘
                           │
                ┌──────────▼──────────┐
                │  Geospatial Engine   │
                │ GeoPandas / Shapely  │
                │ pvlib / NumPy        │
                └──────────┬──────────┘
                           │
                ┌──────────▼──────────┐
                │ PostgreSQL / PostGIS │
                │  (or in-memory mode) │
                └─────────────────────┘
```

Two interchangeable **data backends** behind one repository interface (see `docs/architecture.md`):

- **`memory` (default)** — loads `data/buildings.geojson`, runs the full solar engine once at startup, serves everything from RAM. **Zero setup, no database.** This is what the "instant" quick start below uses.
- **`postgis`** — reads precomputed buildings + `solar_assessments` from PostgreSQL/PostGIS, seeded via `scripts/import_buildings.py`. This is what `docker compose up` uses, and is the production-shaped path (spatial indexes, Alembic migrations, real SQL).

Effort distribution matches the brief's priority: **45% frontend/3D, 35% geospatial/solar, 20% backend** — no microservices, no message queues, no bespoke auth. See `docs/architecture.md` for the full rationale.

---

## 4. Quick start (fastest — no Docker, no database)

Requires Python 3.11+ and Node 20+.

```bash
# 1. Backend (in-memory mode -- zero setup)
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
# -> http://localhost:8000/docs (OpenAPI) and /api/health

# 2. Frontend, in a second terminal
cd frontend
npm install
npm run dev
# -> http://localhost:5173
```

Open **http://localhost:5173** — the 3D city loads immediately with the bundled demo dataset (2,859 buildings across 28 cities spanning every Indian state; Bhubaneswar's 5 districts load by default, switch cities from the sidebar selector).

---

## 5. Full stack with PostGIS (production-shaped path)

```bash
cp .env.example .env
docker compose up --build
```

This starts Postgres/PostGIS, runs Alembic migrations, seeds the demo dataset (`scripts/import_buildings.py`), and starts both the API (`:8000`) and frontend (`:5173`). See `docs/architecture.md` for what the entrypoint does.

To import a different city's real building data instead of the demo set:

```bash
python scripts/import_buildings.py data/your_city_buildings.geojson
```

The importer normalizes common OpenStreetMap building tags (`building`, `height`, `building:levels`) automatically — see the script's docstring.

---

## 6. Project structure

```
solarcity/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI routers (buildings, rankings, scenarios, optimization, layers, ...)
│   │   ├── core/            # Settings & all editable assumptions (config.py)
│   │   ├── geospatial/       # Pure geometry helpers (area, distance, bearing, bbox)
│   │   ├── solar/            # The solar engine: climatology, irradiance, shading, PV yield,
│   │   │                     # financials, emissions, suitability score, orchestration
│   │   ├── optimization/     # Budget-constrained greedy knapsack
│   │   ├── models/            # SQLAlchemy + PostGIS ORM models
│   │   └── services/          # Repository pattern (in-memory & PostGIS), scenario/city-summary logic
│   ├── migrations/           # Alembic
│   └── tests/                # 86 pytest tests
├── frontend/
│   └── src/
│       ├── components/cesium/  # The 3D city (CesiumCityView.tsx)
│       ├── components/layers/  # Layer selector + legend
│       ├── components/charts/  # Recharts wrappers (dataviz-spec compliant)
│       ├── components/panels/  # Search, filters, building detail panel
│       ├── pages/               # Explorer, Dashboard, Rankings, Scenarios, Optimization, Solar Potential, Methodology
│       └── lib/                 # Color scales, formatting
├── data/                     # Real NASA POWER climatology + synthetic demo buildings
├── scripts/                  # generate_demo_data.py, import_buildings.py, verify_engine.py
├── docs/                     # architecture, methodology, data-sources, api, assumptions, demo
├── infra/                    # Postgres init SQL, docker entrypoint
└── docker-compose.yml
```

---

## 7. The demo data — read this before judging any number

The bundled dataset spans **28 cities — one per Indian state** (`data/cities.json` is the source of truth):

| City | State | Districts (real place names) | Buildings |
|---|---|---|---|
| Bhubaneswar | Odisha | Patia, Chandrasekharpur, Saheed Nagar, Old Town, Nayapalli | 433 |
| Jaipur | Rajasthan | Malviya Nagar, Vaishali Nagar | 154 |
| Ahmedabad | Gujarat | Satellite, Bopal | 175 |
| Bengaluru | Karnataka | Whitefield, Koramangala | 186 |
| Pune | Maharashtra | Hinjewadi, Kothrud | 167 |
| Visakhapatnam | Andhra Pradesh | MVP Colony | 94 |
| Itanagar | Arunachal Pradesh | Ganga Market | 63 |
| Guwahati | Assam | Fancy Bazar | 71 |
| Patna | Bihar | Boring Road | 70 |
| Raipur | Chhattisgarh | Shankar Nagar | 80 |
| Panaji | Goa | Altinho | 59 |
| Gurugram | Haryana | DLF Cyber City | 93 |
| Shimla | Himachal Pradesh | The Mall | 68 |
| Ranchi | Jharkhand | Lalpur | 82 |
| Kochi | Kerala | Marine Drive | 83 |
| Bhopal | Madhya Pradesh | MP Nagar | 82 |
| Imphal | Manipur | Thangal Bazar | 60 |
| Shillong | Meghalaya | Police Bazar | 53 |
| Aizawl | Mizoram | Dawrpui | 62 |
| Kohima | Nagaland | Midland | 60 |
| Ludhiana | Punjab | Model Town | 82 |
| Gangtok | Sikkim | MG Marg | 52 |
| Chennai | Tamil Nadu | T Nagar | 105 |
| Hyderabad | Telangana | Banjara Hills | 93 |
| Agartala | Tripura | Battala | 64 |
| Lucknow | Uttar Pradesh | Hazratganj | 78 |
| Dehradun | Uttarakhand | Rajpur Road | 75 |
| Kolkata | West Bengal | Salt Lake | 88 |

**2,859 buildings total.** Switch between them (or view "All India") with the city/state selector at the top of the sidebar — it scopes the 3D city, dashboard, rankings, scenario simulator and optimizer together.

Building **footprints, heights and neighbourhood boundaries** are **synthetic**: a procedurally generated street-grid layout centred on each city's approximate real district coordinates. They are realistic in scale and density but are **not** a survey, cadastral extract, or OpenStreetMap data. Every feature carries `"source": "synthetic_demo_v1"` for exactly this reason.

The **solar resource input is real, and genuinely different per city** — this is not five copies of one number. Each city's own 20-year (2001-2020) monthly NASA POWER climatology (GHI/DHI/DNI/temperature) was retrieved separately for that city's coordinates and committed at `data/nasa_power_climatology_<city>.json`. The result is physically consistent with India's actual solar resource map: Jaipur (Rajasthan) and Ahmedabad (Gujarat) — India's highest solar-resource states — show shorter average paybacks (~3.2-3.3 yrs) and higher average suitability (~91-92/100) than Bhubaneswar (Odisha) (~3.9 yrs, ~82/100), driven entirely by real climatology differences, not by anything hand-tuned per city.

Every other figure (PV capacity, generation, CO₂, cost, suitability score) is a **documented calculation** run over that geometry + that real per-city climatology — see `docs/methodology.md` and the in-app **Methodology** page, which lists every assumption live from the API.

**Adding another city** (real or another synthetic demo one) means adding one entry to `data/cities.json` with its own NASA POWER climatology file, and either running `scripts/generate_demo_data.py` (synthetic) or `scripts/import_buildings.py --city-code ... --climatology ...` (real OSM/municipal data) — no backend code changes required; see §12/`docs/architecture.md`.

---

## 8. Testing

```bash
cd backend
pytest              # 86 tests: solar physics, suitability score, financials, optimization, API, spatial queries
pytest --cov=app    # with coverage
```

```bash
cd frontend
npm run lint        # tsc --noEmit -- strict TypeScript, zero errors
npm run build        # production build
```

## 9. Deployment

- **Docker Compose** (recommended): `docker compose up --build` — see §5.
- **Manual**: run `backend/` with any ASGI server (`uvicorn`/`gunicorn`) behind a reverse proxy, and `frontend/` as a static build (`npm run build` → serve `dist/`) or `npm run preview`.
- Environment variables are documented in `.env.example` and `backend/.env.example`.

## 10. Known limitations

- Demo building geometry is synthetic (see §7) — the import pipeline for real data is ready and tested (`scripts/import_buildings.py`), but no live OSM extract ships by default to keep the demo dependency-free.
- Shading is a documented geometric approximation (3 sun-positions/month against neighbour heights), not ray-traced physics — appropriate for LOD-1 geometry, which carries no roof detail to ray-trace against anyway.
- Roof obstructions (HVAC units, vents, parapets) aren't individually mapped; a single configurable "usable roof fraction" stands in, honestly labeled as an assumption.
- The budget optimizer is a greedy value-density heuristic, not an exact 0/1 knapsack solve — chosen for interactive response times; documented tradeoff in `docs/methodology.md`.
- Base imagery is free OpenStreetMap raster tiles (no Cesium Ion account needed to run this) — subject to OSM's usage policy under normal, light demo traffic.

## 11. Recommended next improvements

- Real building-footprint ingestion for a second city, to demonstrate portability of the import pipeline end-to-end.
- Exact ILP-based budget optimization as an optional "precise mode" for smaller candidate sets.
- Rooftop obstruction detection from high-resolution aerial imagery (segmentation) to replace the flat usable-fraction assumption.
- Persisted, shareable scenario/optimization runs (the `scenarios` / `optimization_results` tables already exist for this in the PostGIS schema).
- 2D choropleth fallback rendering for very large (10,000+ building) imported cities, alongside the 3D view.

---

## 12. Documentation index

- [`docs/architecture.md`](docs/architecture.md) — system design, data backends, why it's simple on purpose
- [`docs/methodology.md`](docs/methodology.md) — the full solar/financial/suitability/optimization methodology
- [`docs/data-sources.md`](docs/data-sources.md) — exact data provenance and citations
- [`docs/api.md`](docs/api.md) — API reference
- [`docs/assumptions.md`](docs/assumptions.md) — every editable assumption, with defaults and reasoning
- [`docs/demo.md`](docs/demo.md) — the judge-facing demo script

---

## 13. Credits & scope note

This is a hackathon submission for **Prasunethon 2.0** (Sustainability & Climate Tech, with relevance to AI/ML, Smart Cities and Open Innovation). It is a **new, independent implementation** inspired by a prior SIH problem statement — see §7 and `docs/methodology.md` for the explicit distinction between the original problem direction and what this team built.
