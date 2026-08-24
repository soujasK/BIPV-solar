from __future__ import annotations

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.dependencies import get_repository
from app.services.live_weather import get_live_conditions
from app.services.repository import BuildingRepository

router = APIRouter(prefix="/api/city", tags=["live"])


@router.get("/live")
def live_conditions(
    city: str = Query(
        ...,
        description="City code, e.g. 'BBS'. Required: live conditions are "
        "per-location; there is no meaningful 'nationwide' live reading.",
    ),
    repo: BuildingRepository = Depends(get_repository),
):
    """
    Real-time-ish current weather/solar conditions for one city, fetched
    live from Open-Meteo (free, no API key, refreshed roughly every 15
    minutes upstream). This is separate from, and never a substitute
    for, the 20-year NASA POWER climatology that drives every
    suitability/PV/financial number elsewhere in the app; see
    app/services/live_weather.py and docs/data-sources.md for why those
    two data sources are kept apart.
    """
    all_cities = repo.cities()
    match = next((c for c in all_cities if c["code"] == city), None)
    if match is None:
        raise HTTPException(status_code=404, detail=f"Unknown city code '{city}'")

    try:
        conditions = get_live_conditions(
            city, match["center_lat"], match["center_lon"], match["timezone"]
        )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502, detail=f"Live weather provider unavailable: {exc}"
        ) from exc

    return {
        "city_code": city,
        "city_name": match["name"],
        "state": match["state"],
        "timezone": match["timezone"],
        "observed_at": conditions.observed_at,
        "ghi_w_m2": round(conditions.ghi_w_m2, 1),
        "temperature_c": round(conditions.temperature_c, 1),
        "wind_speed_kmh": round(conditions.wind_speed_kmh, 1),
        "is_day": conditions.is_day,
        "weather_code": conditions.weather_code,
        "weather_description": conditions.weather_description,
        "source": conditions.source,
    }
