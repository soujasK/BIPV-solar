from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import assumptions, buildings, cities, city, health, layers, live, optimization, rankings, scenarios
from app.api.dependencies import get_repository
from app.core.config import get_settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Build the repository (in-memory: runs the full solar engine once for
    # every building; postgis: opens the connection pool) synchronously
    # during startup, before uvicorn ever accepts a connection -- not
    # lazily on whatever request happens to arrive first.
    #
    # Without this, the first real request pays the full build cost
    # (which can be well over a minute for the in-memory backend), and
    # -- worse -- any concurrent requests that arrive during that window
    # each independently trigger their own full rebuild racing under the
    # GIL, since a bare `@lru_cache` gives no protection against a
    # concurrent cache miss. That pile-up is exactly what turned a ~15s
    # cold start into a multi-minute hang during local testing of this
    # change. Doing it here means it happens exactly once, deterministically,
    # and a container orchestrator's readiness probe correctly sees the
    # app as "not yet ready" during the build instead of racing it.
    t0 = time.time()
    logger.info("Warming up repository (data_backend=%s)...", settings.data_backend)
    get_repository()
    logger.info("Repository ready in %.1fs", time.time() - t0)
    yield


app = FastAPI(
    title=settings.app_name,
    description=(
        "SolarCity 3D: BIPV potential assessment and visualisation API. "
        "Serves LOD-1 building geometry, solar/PV/financial/CO2 assessments, "
        "rankings, scenario simulation and budget optimization for a "
        "3D geospatial renewable-energy intelligence platform."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(cities.router)
app.include_router(city.router)
app.include_router(live.router)
app.include_router(buildings.router)
app.include_router(rankings.router)
app.include_router(scenarios.router)
app.include_router(optimization.router)
app.include_router(layers.router)
app.include_router(assumptions.router)


@app.get("/")
def root():
    return {
        "name": settings.app_name,
        "docs": "/docs",
        "health": "/api/health",
    }
