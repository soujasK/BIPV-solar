#!/usr/bin/env python
"""
Import a GeoJSON of building footprints into PostgreSQL/PostGIS: runs the
full solar assessment engine for every building -- against ITS OWN city's
real solar climatology, not a single shared number -- then writes
buildings + solar_assessments (+ cities/neighborhoods summary rows) to the
database configured by SOLAR_DATABASE_URL / .env.

Works with two kinds of input:

1. This project's own multi-city schema (as produced by
   scripts/generate_demo_data.py): properties already carry building_id,
   city, state, city_code, neighborhood, building_type, height_m, levels
   -- each city's climatology is looked up from data/cities.json
   automatically.

2. A single real city's OpenStreetMap-style building extract, where
   properties typically carry OSM tags like `height`, `building:levels`,
   `building` (=yes/residential/commercial/...) and no city/neighbourhood
   tags at all. Pass --city-code/--city-name/--state/--climatology to tag
   the whole batch as one city (the common case: you obtain one city's
   OSM extract at a time). A light normalization pass (see
   `normalize_properties`) fills in whatever's still missing, with
   printed warnings -- never a silent guess.

Usage:
    # Re-import the bundled multi-city demo set (looks up each city's
    # climatology from data/cities.json automatically):
    python scripts/import_buildings.py

    # Import a real single city's OSM extract:
    python scripts/import_buildings.py data/mumbai_buildings.geojson \\
        --city-code MUM --city-name Mumbai --state Maharashtra \\
        --climatology data/nasa_power_climatology_mumbai.json

Requires the database schema to already exist (`alembic upgrade head` in
backend/, or docker-compose's backend entrypoint, which runs it
automatically). Re-running this script replaces all existing buildings /
assessments -- it is a full reseed, not an incremental upsert (kept simple
on purpose; see docs/architecture.md).
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from shapely.geometry import mapping, shape  # noqa: E402
from sqlalchemy import delete  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.geospatial.geometry import BuildingGeometry, footprint_centroid  # noqa: E402
from app.models.database import Base, get_engine, get_session  # noqa: E402
from app.models import orm  # noqa: E402
from app.models.orm import Building, City, Neighborhood, SolarAssessmentRow  # noqa: E402
from app.services.cities import CityInfo, get_cities  # noqa: E402
from app.solar.assessment import CityAssessmentContext, assess_building  # noqa: E402
from app.solar.climatology import load_climatology  # noqa: E402
from app.services.domain import build_assessed_building  # noqa: E402

OSM_TYPE_MAP = {
    "residential": "residential_low",
    "apartments": "residential_mid",
    "house": "residential_low",
    "commercial": "commercial",
    "retail": "commercial",
    "office": "commercial",
    "industrial": "commercial",
    "school": "institutional",
    "university": "institutional",
    "hospital": "institutional",
    "civic": "institutional",
    "public": "institutional",
}
DEFAULT_BUILDING_TYPE = "residential_low"
DEFAULT_HEIGHT_M = 9.0  # ~3 storeys, used only when no height/levels tag exists
DEFAULT_NEIGHBORHOOD = "Imported"
DEFAULT_CITY_CODE = "UNK"
STOREY_HEIGHT_M = 3.2


def normalize_properties(
    props: dict,
    index: int,
    warnings: list[str],
    city_override: dict | None,
) -> dict:
    out = dict(props)

    if "building_id" not in out or not out["building_id"]:
        out["building_id"] = f"IMPORT-{index:05d}"

    if "height_m" not in out or not out["height_m"]:
        if "height" in out:
            try:
                out["height_m"] = float(str(out["height"]).replace("m", "").strip())
            except ValueError:
                out["height_m"] = None
        if not out.get("height_m") and "building:levels" in out:
            try:
                out["height_m"] = float(out["building:levels"]) * STOREY_HEIGHT_M
            except ValueError:
                out["height_m"] = None
        if not out.get("height_m"):
            out["height_m"] = DEFAULT_HEIGHT_M
            warnings.append(
                f"{out['building_id']}: no height/levels tag found, defaulted to "
                f"{DEFAULT_HEIGHT_M}m ({round(DEFAULT_HEIGHT_M / STOREY_HEIGHT_M)} storeys)."
            )

    if "levels" not in out or not out["levels"]:
        out["levels"] = max(1, round(out["height_m"] / STOREY_HEIGHT_M))

    if "building_type" not in out or not out["building_type"]:
        osm_tag = str(out.get("building", "")).lower()
        out["building_type"] = OSM_TYPE_MAP.get(osm_tag, DEFAULT_BUILDING_TYPE)
        if osm_tag not in OSM_TYPE_MAP:
            warnings.append(
                f"{out['building_id']}: unrecognized/missing building type "
                f"('{osm_tag}'), defaulted to '{DEFAULT_BUILDING_TYPE}'."
            )

    # City/state/city_code: a --city-code CLI override (the common case for
    # a single real-city OSM import) always wins; otherwise fall back to
    # whatever the GeoJSON itself carries (the multi-city demo schema
    # already has all three); otherwise an explicit "unknown" default.
    if city_override:
        out["city"] = city_override["name"]
        out["state"] = city_override["state"]
        out["city_code"] = city_override["code"]
    else:
        if "city_code" not in out or not out["city_code"]:
            out["city_code"] = DEFAULT_CITY_CODE
            out.setdefault("city", "Imported City")
            out.setdefault("state", "Unknown")
            warnings.append(
                f"{out['building_id']}: no city tag and no --city-code override -- "
                f"defaulted to city_code='{DEFAULT_CITY_CODE}'. Pass --city-code/--city-name/"
                "--state/--climatology to tag a real single-city import properly."
            )

    if "neighborhood" not in out or not out["neighborhood"]:
        out["neighborhood"] = DEFAULT_NEIGHBORHOOD
        warnings.append(
            f"{out['building_id']}: no neighbourhood tag found, defaulted to "
            f"'{DEFAULT_NEIGHBORHOOD}'. Real deployments should join against "
            "administrative boundary data to assign this properly."
        )
    if "neighborhood_code" not in out or not out["neighborhood_code"]:
        out["neighborhood_code"] = str(out["neighborhood"])[:3].upper()

    if "source" not in out:
        out["source"] = "imported"

    return out


def resolve_climatology_path(
    city_code: str,
    explicit_path: Path | None,
    cities_registry: dict[str, CityInfo],
    fallback_path: Path,
    warnings: list[str],
) -> Path:
    if explicit_path is not None:
        return explicit_path
    if city_code in cities_registry:
        return cities_registry[city_code].climatology_path
    warnings.append(
        f"No climatology file known for city_code='{city_code}' -- falling back to "
        f"{fallback_path.name}. Pass --climatology to supply this city's own real "
        "solar-resource data (see docs/data-sources.md for how to fetch it)."
    )
    return fallback_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("geojson_path", nargs="?", default=None, help="Path to buildings GeoJSON")
    parser.add_argument("--neighborhoods", default=None, help="Path to neighborhood boundaries GeoJSON (optional)")
    parser.add_argument("--city-code", default=None, help="Override/assign a single city code for every feature in this file")
    parser.add_argument("--city-name", default=None, help="City name, used with --city-code")
    parser.add_argument("--state", default=None, help="State/province, used with --city-code")
    parser.add_argument("--country", default="India", help="Country, used with --city-code")
    parser.add_argument("--climatology", type=Path, default=None, help="Path to this city's NASA POWER climatology JSON")
    args = parser.parse_args()

    settings = get_settings()
    geojson_path = Path(args.geojson_path) if args.geojson_path else settings.buildings_geojson_path

    city_override = None
    if args.city_code:
        city_override = {
            "code": args.city_code,
            "name": args.city_name or args.city_code,
            "state": args.state or "Unknown",
        }

    print(f"Loading buildings from {geojson_path}")
    data = json.loads(geojson_path.read_text(encoding="utf-8"))
    features = data["features"]
    print(f"Found {len(features)} building features")
    if "metadata" in data and "status" in data.get("metadata", {}):
        print(f"Dataset status: {data['metadata']['status']}")

    cities_registry = get_cities(settings.cities_json_path) if settings.cities_json_path.exists() else {}

    warnings: list[str] = []
    geometries: list[BuildingGeometry] = []
    props_by_id: dict[str, dict] = {}

    for i, feature in enumerate(features):
        props = normalize_properties(feature["properties"], i, warnings, city_override)
        polygon = shape(feature["geometry"])
        geom = BuildingGeometry(
            building_id=str(props["building_id"]), polygon=polygon, height_m=float(props["height_m"])
        )
        geometries.append(geom)
        props_by_id[geom.building_id] = props

    if warnings:
        print(f"\n{len(warnings)} normalization warning(s) (showing up to 10):")
        for w in warnings[:10]:
            print(f"  - {w}")

    print("\nEnsuring database schema exists (create_all, idempotent)...")
    Base.metadata.create_all(get_engine())

    # Group by city_code so each city is assessed against its own real
    # climatology and its own neighbour pool (same rationale as
    # app.services.in_memory_repository).
    geometries_by_city: dict[str, list[BuildingGeometry]] = defaultdict(list)
    for geom in geometries:
        geometries_by_city[props_by_id[geom.building_id]["city_code"]].append(geom)

    print(f"\nRunning solar assessment engine for {len(geometries_by_city)} city/cities...")
    assessed = []
    for city_code, city_geometries in geometries_by_city.items():
        climatology_path = resolve_climatology_path(
            city_code, args.climatology, cities_registry, settings.nasa_power_climatology_path, warnings
        )
        print(f"  {city_code}: {len(city_geometries)} buildings, climatology={climatology_path.name}")
        climatology = load_climatology(climatology_path)
        ctx = CityAssessmentContext(climatology, settings.solar)
        for geom in city_geometries:
            assessment = assess_building(geom, city_geometries, ctx)
            props = props_by_id[geom.building_id]
            assessed.append((geom, props, build_assessed_building(geom, props, assessment)))
    print(f"Assessed {len(assessed)} buildings total.")

    print("\nWriting to database (full reseed)...")
    with get_session() as session:
        session.execute(delete(SolarAssessmentRow))
        session.execute(delete(Building))
        session.execute(delete(Neighborhood))
        session.execute(delete(City))
        session.commit()

        city_rows: dict[str, City] = {}
        for geom, props, ab in assessed:
            if ab.city_code in city_rows:
                continue
            info = cities_registry.get(ab.city_code)
            city_rows[ab.city_code] = City(
                code=ab.city_code,
                name=ab.city,
                state=ab.state,
                country=info.country if info else args.country,
                center_lat=info.center_lat if info else 0.0,
                center_lon=info.center_lon if info else 0.0,
                timezone=info.timezone if info else "Asia/Kolkata",
            )
        for row in city_rows.values():
            session.add(row)
        session.flush()

        neighborhood_counts: dict[tuple[str, str], dict] = {}
        for geom, props, ab in assessed:
            key = (ab.city_code, ab.neighborhood_code)
            neighborhood_counts.setdefault(key, {"name": ab.neighborhood, "count": 0})
            neighborhood_counts[key]["count"] += 1

        for (city_code, code), info in neighborhood_counts.items():
            session.add(
                Neighborhood(
                    city_id=city_rows[city_code].id,
                    city_code=city_code,
                    code=code,
                    name=info["name"],
                    building_count=info["count"],
                )
            )

        for geom, props, ab in assessed:
            lon, lat = footprint_centroid(geom.polygon)
            b_row = Building(
                building_id=ab.building_id,
                city=ab.city,
                state=ab.state,
                city_code=ab.city_code,
                neighborhood=ab.neighborhood,
                neighborhood_code=ab.neighborhood_code,
                building_type=ab.building_type,
                height_m=ab.height_m,
                levels=ab.levels,
                footprint_area_m2=ab.footprint_area_m2,
                centroid_lon=lon,
                centroid_lat=lat,
                footprint_geojson=mapping(geom.polygon),
                geom=f"SRID=4326;{geom.polygon.wkt}",
                source=props.get("source", "imported"),
            )
            session.add(b_row)

            session.add(
                SolarAssessmentRow(
                    building_id=ab.building_id,
                    usable_roof_area_m2=ab.usable_roof_area_m2,
                    annual_poa_kwh_m2=ab.annual_poa_kwh_m2,
                    capacity_kwp=ab.capacity_kwp,
                    annual_energy_kwh=ab.annual_energy_kwh,
                    specific_yield_kwh_per_kwp=ab.specific_yield_kwh_per_kwp,
                    monthly_energy_kwh=ab.monthly_energy_kwh,
                    shading_annual_avg_factor=ab.shading_annual_avg_factor,
                    shading_monthly_factors=ab.shading_monthly_factors,
                    co2_avoided_kg_per_year=ab.co2_avoided_kg_per_year,
                    installation_cost_inr=ab.installation_cost_inr,
                    annual_om_cost_inr=ab.annual_om_cost_inr,
                    annual_savings_inr=ab.annual_savings_inr,
                    net_annual_savings_inr=ab.net_annual_savings_inr,
                    simple_payback_years=ab.simple_payback_years,
                    suitability_total=ab.suitability_total,
                    suitability_irradiation=ab.suitability_irradiation,
                    suitability_roof_availability=ab.suitability_roof_availability,
                    suitability_shading=ab.suitability_shading,
                    suitability_generation=ab.suitability_generation,
                    suitability_economic=ab.suitability_economic,
                )
            )

        session.commit()

    print(f"\nDone. Imported {len(assessed)} buildings across {len(city_rows)} cities into "
          f"{settings.database_url.split('@')[-1]}")


if __name__ == "__main__":
    main()
