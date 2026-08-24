from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_repository
from app.core.config import Settings, get_settings
from app.services.repository import BuildingRepository

router = APIRouter(prefix="/api/assumptions", tags=["assumptions"])


@router.get("")
def get_assumptions(
    settings: Settings = Depends(get_settings),
    repo: BuildingRepository = Depends(get_repository),
):
    """
    Every editable assumption behind every number in the app, with its
    description. This is the API backing the Methodology page's
    "Assumptions" panel; nothing in this system is a hidden constant.

    These physical/financial assumptions (module efficiency, capex, grid
    emission factor, etc.) apply uniformly across every city. What
    varies city to city is the real solar climatology input, not these.
    """
    schema = settings.solar.model_json_schema()
    properties = schema.get("properties", {})
    values = settings.solar.model_dump()

    cities = repo.cities()
    city_note = (
        f"{len(cities)} cities/states: " + ", ".join(f"{c['name']} ({c['state']})" for c in cities)
        if cities
        else settings.city_name
    )

    return {
        "city": city_note,
        "data_source_note": "NASA POWER Climatology API (community=RE), 2001-2020 "
        "monthly average, retrieved separately for each city's own centre point. "
        "Not one shared national number. See docs/data-sources.md.",
        "assumptions": [
            {
                "key": key,
                "value": values[key],
                "description": meta.get("description", ""),
            }
            for key, meta in properties.items()
        ],
    }
