# Architecture

## Design priorities

Per the brief, effort is weighted **45% frontend/3D visualization, 35% geospatial + solar analysis, 20% backend**. Every architectural decision below follows from that: the backend is a thin, boring REST layer over a scientifically real engine, and complexity budget goes to the 3D city and the solar physics, not to distributed-systems machinery.

Explicitly **not** used, on purpose: microservices, message queues (Kafka/Redis), a custom auth system, background job schedulers, GraphQL, server-side rendering. A hackathon judge should spend their time looking at the 3D city and the numbers, not the plumbing.

## The three layers

```
React + CesiumJS + Recharts  (frontend/)
        │  REST/JSON
FastAPI                       (backend/app/api/)
        │  in-process calls
Geospatial + Solar Engine     (backend/app/geospatial/, backend/app/solar/)
        │  reads
PostgreSQL/PostGIS  -- or --  in-memory (data/*.geojson)
```

### Frontend

React 19 + TypeScript + Vite + Tailwind v4 + CesiumJS + Recharts + react-router. No client-side state library beyond React's own state/context -- the data volume (a few hundred buildings, a handful of endpoints) doesn't justify Redux/Zustand/React Query; a small `useApi` hook (`frontend/src/hooks/useApi.ts`) covers fetch-on-mount needs.

The 3D city (`frontend/src/components/cesium/CesiumCityView.tsx`) is the most complex single file in the project by design. It owns the Cesium `Viewer` lifecycle imperatively (Cesium is not a React-idiomatic library), exposes an imperative handle (`flyToBuilding`, `flyToBuildings`, `resetView`) so other components (search, scenario/optimization pages) can drive the camera, and recolors ~433 extruded polygon entities per active layer using a client-side sequential color ramp (`frontend/src/lib/colorScales.ts`).

### Backend

FastAPI with one router file per resource (`backend/app/api/*.py`). Every route is a thin adapter: parse query params → call a service function → serialize with `backend/app/api/serializers.py` (which also handles the "no fake precision" rounding rule from the brief). No route contains business logic.

### Geospatial + solar engine

`backend/app/geospatial/` and `backend/app/solar/` are **pure Python, dependency-free of any web framework or database** -- every function takes plain data (Shapely geometries, dataclasses, floats) and returns plain data. This is deliberate: it means

1. The engine is unit-testable without a server or database (see `backend/tests/test_*.py` -- 86 tests, most of them here).
2. The exact same engine runs in three places with identical results: the FastAPI in-memory repository, the PostGIS seeding script (`scripts/import_buildings.py`), and the standalone demo-data generator/verifier (`scripts/generate_demo_data.py`, `scripts/verify_engine.py`).
3. There is no duplicated "the API recomputes what the seed script computed slightly differently" class of bug.

See `docs/methodology.md` for what the engine actually computes.

### Two interchangeable data backends

The API never talks to storage directly -- every route depends on `app.services.repository.BuildingRepository`, a `Protocol` with one method contract. Two implementations exist behind `app/api/dependencies.py::get_repository()`, selected by `SOLAR_DATA_BACKEND` (env var, default `memory`):

| | `memory` (default) | `postgis` |
|---|---|---|
| Storage | Python list in RAM | PostgreSQL + PostGIS |
| Setup | none | Docker/Postgres + Alembic migration + seed |
| Startup cost | ~5-10s (runs the full solar engine for every building once) | instant reads; engine ran once at seed time |
| Spatial queries | pure-Python bbox intersection (`app/geospatial/geometry.py::bboxes_intersect`) | `ST_Intersects` against a GiST-indexed `geom` column |
| Used by | `uvicorn app.main:app` directly -- the "just clone and run" path | `docker compose up` -- the production-shaped path |

This is the single most important simplicity decision in the project: a judge (or anyone evaluating this repo) never needs Docker or Postgres installed to see the whole system work, while the PostGIS path is still fully real (Alembic migrations, spatial index, `ST_Intersects` bbox filtering) for anyone who wants to see the "real GIS" story end to end.

## Database schema (PostGIS mode)

```
cities              -- one row PER city/state covered (code, name, state, centre point)
neighborhoods        -- per-district summary + optional boundary polygon, tagged with city_code
buildings             -- footprint (GeoJSON + true PostGIS geometry), height, type, source, city/state/city_code
solar_assessments     -- FK to buildings; every computed metric, 1:1
scenarios              -- optional persisted scenario runs
optimization_results    -- optional persisted optimization runs
```

`buildings.geom` is a `Geometry('POLYGON', srid=4326)` column with a GiST spatial index (auto-created by GeoAlchemy2, confirmed via `alembic upgrade head --sql`). `buildings.footprint_geojson` duplicates the same geometry as portable JSON so the API never needs an `ST_AsGeoJSON` round-trip per request. Migrations live in `backend/migrations/` (Alembic): `0001_initial_schema.py` is the base schema, `0002_add_city_state_columns.py` adds multi-city support (`city`/`state`/`city_code` on `buildings` and `neighborhoods`, `code`/`state` on `cities`) -- both hand-written and verified to compile to correct PostgreSQL DDL offline (no live database needed to check them).

**Multi-city is denormalized on purpose.** `city_code` lives directly on `buildings` and `neighborhoods` (indexed), not looked up via a join every request, since it is the single most common filter once more than one city is loaded (every list/rankings/summary/layer endpoint accepts an optional `city` query param). `cities` stays the authoritative one-row-per-city metadata table, joined only when a route needs full city info (name, state, centre point, timezone) rather than just the code. The same pattern holds in the in-memory backend: `app/services/in_memory_repository.py` groups buildings by `city_code` and builds one `CityAssessmentContext` per city (its own real NASA POWER climatology, its own shading-neighbour pool), rather than one context shared across every city.

## Performance choices

- The demo dataset (2,859 buildings across 28 cities) is small enough to send in full to the browser once; `/api/buildings` still supports `bbox`, `limit`/`offset` and field filters so the same endpoint scales to a larger imported city without a frontend rewrite.
- Solar physics (pvlib solar-position + transposition, the shading geometry) run **once per building at seed/startup time**, never on the request path -- API reads are just dict/row lookups.
- The 3D view colors entities client-side from data already in memory rather than re-fetching per layer switch; only legend min/max come from a small `/api/layers/{key}` call.
- Cesium's own render loop uses `requestRender`-triggering updates rather than a naive continuous loop wherever practical; the base terrain provider is the flat `EllipsoidTerrainProvider` (no Cesium World Terrain / Ion token needed) since BIPV potential depends on building/roof geometry, not regional terrain relief, for a flat coastal city.

## Security

Standard, unglamorous practices: all secrets/config via environment variables (`.env`, never committed), CORS restricted to the configured frontend origin, Pydantic request validation on every POST body, generic error responses (no stack traces leaked), read-only PostGIS repository (the API never runs arbitrary SQL). No bespoke authentication system was built -- out of scope for a public-data hackathon demo, called out explicitly as a non-goal in the brief.
