"""
Visualization layers for the 3D city: one value per building, plus legend
metadata, so the frontend can colour every extruded footprint by whichever
metric the user has selected.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.dependencies import get_repository
from app.services.domain import AssessedBuilding
from app.services.repository import BuildingRepository

router = APIRouter(prefix="/api/layers", tags=["layers"])


def _suitability(b: AssessedBuilding) -> float:
    return b.suitability_total


LAYER_DEFS = {
    "suitability": {
        "label": "Solar Suitability",
        "unit": "score / 100",
        "description": "Transparent 0-100 composite score combining solar resource, "
        "usable roof area, shading exposure, realized generation efficiency and "
        "payback economics. See the Methodology page for the full breakdown.",
        "value_fn": lambda b: round(b.suitability_total, 1),
        "decimals": 1,
    },
    "capacity": {
        "label": "PV Capacity",
        "unit": "kWp",
        "description": "Estimated installable rooftop PV capacity, from usable roof "
        "area x module efficiency x packing factor.",
        "value_fn": lambda b: round(b.capacity_kwp, 1),
        "decimals": 1,
    },
    "generation": {
        "label": "Annual Generation",
        "unit": "MWh/year",
        "description": "Estimated annual energy yield, from PV capacity x plane-of-array "
        "insolation x performance ratio x shading factor.",
        "value_fn": lambda b: round(b.annual_energy_kwh / 1000, 1),
        "decimals": 1,
    },
    "co2": {
        "label": "CO2 Reduction",
        "unit": "tonnes/year",
        "description": "Estimated annual CO2 emissions avoided by displacing grid "
        "electricity with the estimated PV generation.",
        "value_fn": lambda b: round(b.co2_avoided_kg_per_year / 1000, 1),
        "decimals": 1,
    },
    "roof_area": {
        "label": "Usable Roof Area",
        "unit": "m2",
        "description": "Estimated usable rooftop area available for PV, after the "
        "configured unusable-area assumption is applied to the raw footprint.",
        "value_fn": lambda b: round(b.usable_roof_area_m2, 0),
        "decimals": 0,
    },
    "height": {
        "label": "Building Height",
        "unit": "m",
        "description": "LOD-1 extrusion height used for the 3D city model.",
        "value_fn": lambda b: round(b.height_m, 1),
        "decimals": 1,
    },
}
LAYER_DEFS["solar"] = LAYER_DEFS["suitability"]  # alias matching the brief's example endpoint


@router.get("/{layer_key}")
def get_layer(
    layer_key: str,
    city: str | None = Query(None, description="City code, e.g. 'BBS', 'JAI'. Omit for all cities."),
    repo: BuildingRepository = Depends(get_repository),
):
    layer_def = LAYER_DEFS.get(layer_key)
    if layer_def is None:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown layer '{layer_key}'. Available: {sorted(set(LAYER_DEFS) - {'solar'})}",
        )

    buildings = repo.all_buildings(city_code=city)
    value_fn = layer_def["value_fn"]
    values = [value_fn(b) for b in buildings]

    features = [
        {
            "type": "Feature",
            "geometry": b.footprint_geojson,
            "properties": {
                "building_id": b.building_id,
                "value": value_fn(b),
                "height_m": round(b.height_m, 1),
            },
        }
        for b in buildings
    ]

    return {
        "layer": layer_key,
        "label": layer_def["label"],
        "unit": layer_def["unit"],
        "description": layer_def["description"],
        "min": min(values) if values else 0,
        "max": max(values) if values else 0,
        "type": "FeatureCollection",
        "features": features,
    }
