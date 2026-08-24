"""
Centralized, editable assumptions for the entire solar/geospatial pipeline.

Every number in this file that is not a physical constant is a documented
*assumption*, not a measurement. They are surfaced to the frontend verbatim
via GET /api/assumptions so a judge (or a real city planner) can see exactly
what went into every figure on screen. See docs/assumptions.md for citations
and reasoning behind each default.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_DIR.parent
DATA_DIR = REPO_ROOT / "data"


class SolarAssumptions(BaseSettings):
    """Physical / financial assumptions that drive every calculation.

    All are overridable via environment variables (prefix SOLAR_) so a
    deployment can be re-tuned without touching code, and all are exposed
    read-only through the API for transparency.
    """

    model_config = SettingsConfigDict(env_prefix="SOLAR_", extra="ignore")

    # --- PV system --------------------------------------------------------
    module_efficiency: float = Field(
        0.20, description="Module conversion efficiency (fraction), STC."
    )
    packing_factor: float = Field(
        0.85,
        description="Fraction of usable roof area actually covered by active "
        "module area, after row spacing / access walkways.",
    )
    performance_ratio: float = Field(
        0.80,
        description="System performance ratio: combined derate for inverter "
        "efficiency, wiring/mismatch losses, soiling, temperature and "
        "availability.",
    )

    # --- Roof / geometry ----------------------------------------------------
    roof_usable_fraction: float = Field(
        0.70,
        description="Fraction of raw footprint area assumed usable for PV "
        "after setbacks, parapets, HVAC and other obstructions. LOD-1 "
        "geometry carries no obstruction data, so this is a transparent, "
        "editable assumption, not a measurement.",
    )
    mounting_tilt_deg: float = Field(
        10.0,
        description="Assumed panel tilt for flat-roof mounting (degrees "
        "from horizontal). LOD-1 buildings have no roof-shape data, so a "
        "standard flat-roof racking tilt is assumed for every building.",
    )
    mounting_azimuth_deg: float = Field(
        180.0,
        description="Assumed panel azimuth, degrees clockwise from north "
        "(180 = due south, optimal orientation in the northern hemisphere).",
    )

    # --- Shading model ------------------------------------------------------
    shading_search_radius_m: float = Field(
        60.0,
        description="Radius within which neighbouring buildings are "
        "considered as potential shade sources.",
    )
    shading_azimuth_tolerance_deg: float = Field(
        22.5,
        description="Angular tolerance for deciding a neighbour lies "
        "roughly opposite the sun's azimuth (i.e. could cast a shadow).",
    )
    max_monthly_shading_loss: float = Field(
        0.65,
        description="Cap on the fraction of a building's irradiance that "
        "the shading approximation is allowed to remove in a single month, "
        "to keep the (deliberately simple) model from producing unphysical "
        "results.",
    )

    # --- Financial ------------------------------------------------------
    capex_inr_per_kwp: float = Field(
        45_000.0,
        description="Installed capital cost per kWp of rooftop PV, INR "
        "(commercial-scale rooftop solar, India, 2025-26 indicative).",
    )
    om_cost_fraction_of_capex_per_year: float = Field(
        0.01,
        description="Annual operations & maintenance cost as a fraction of "
        "installed capex.",
    )
    electricity_price_inr_per_kwh: float = Field(
        7.5,
        description="Blended commercial/residential grid electricity price "
        "avoided by self-generation, INR/kWh.",
    )

    # --- Environmental ----------------------------------------------------
    grid_emission_factor_kg_per_kwh: float = Field(
        0.716,
        description="CO2 emitted per kWh of grid electricity displaced. "
        "India CEA CO2 Baseline Database, all-India average generic "
        "combined margin emission factor (indicative).",
    )

    # --- Suitability score benchmarks --------------------------------------
    # Each pair brackets a realistic worst-to-best range for Indian rooftop
    # PV in general (not fitted to this specific demo dataset), so scores
    # stay meaningful if assumptions change or a different city is imported.
    suitability_irradiation_min_kwh_m2_yr: float = Field(
        1500.0, description="POA insolation below which irradiation scores 0/40 "
        "(roughly India's lower-resource northern/cloudier regions)."
    )
    suitability_irradiation_max_kwh_m2_yr: float = Field(
        2100.0, description="POA insolation at/above which irradiation scores 40/40 "
        "(roughly India's best-resource semi-arid regions)."
    )
    suitability_roof_area_full_score_m2: float = Field(
        500.0, description="Usable roof area at/above which roof-availability "
        "scores 20/20 (a large commercial/institutional-scale rooftop)."
    )
    suitability_generation_min_specific_yield: float = Field(
        1000.0, description="Specific yield (kWh/kWp/yr) at/below which the "
        "generation sub-score is 0/10 (a poorly oriented or heavily shaded roof)."
    )
    suitability_generation_max_specific_yield: float = Field(
        1600.0, description="Specific yield (kWh/kWp/yr) at/above which the "
        "generation sub-score is 10/10 (an excellent, unshaded, well-oriented roof)."
    )
    suitability_payback_best_years: float = Field(
        3.0, description="Simple payback at/below which economic feasibility "
        "scores 10/10 (an excellent-case result)."
    )
    suitability_payback_worst_years: float = Field(
        15.0, description="Simple payback at/above which economic feasibility "
        "scores 0/10 (a poor investment case)."
    )


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "SolarCity 3D API"
    environment: str = "development"
    api_v1_prefix: str = "/api"

    database_url: str = Field(
        default="postgresql+psycopg://solarcity:solarcity@localhost:5432/solarcity",
        description="SQLAlchemy connection string, used when data_backend=postgis.",
    )

    data_backend: str = Field(
        default="memory",
        description="'memory' (default): loads data/buildings.geojson and runs the "
        "solar engine once at startup, no database required -- the "
        "zero-setup path for local development and demos. "
        "'postgis': reads precomputed assessments from PostgreSQL/PostGIS, "
        "seeded via scripts/import_buildings.py -- the production-shaped path "
        "used by docker-compose.",
    )

    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    )

    # Legacy single-city fallback (used only if data/cities.json is
    # missing) -- the platform now covers multiple cities/states at once,
    # each assessed against its own real climatology; see
    # app.services.cities and data/cities.json.
    city_name: str = "Bhubaneswar"
    city_country: str = "India"
    city_center_lat: float = 20.2961
    city_center_lon: float = 85.8245
    city_timezone: str = "Asia/Kolkata"

    nasa_power_climatology_path: Path = (
        DATA_DIR / "nasa_power_climatology_bhubaneswar.json"
    )
    buildings_geojson_path: Path = DATA_DIR / "buildings.geojson"
    cities_json_path: Path = DATA_DIR / "cities.json"

    solar: SolarAssumptions = Field(default_factory=SolarAssumptions)


@lru_cache
def get_settings() -> Settings:
    return Settings()
