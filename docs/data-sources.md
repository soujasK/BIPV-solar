# Data Sources

## Live weather/solar conditions — REAL-TIME

**Source:** [Open-Meteo](https://open-meteo.com) Forecast API, `current` block — free, no API key.

**Endpoint:** `GET /api/city/live?city=<code>` (backend: `app/services/live_weather.py`, `app/api/live.py`). Fetched fresh from Open-Meteo on demand, cached 10 minutes server-side per city (Open-Meteo's own current-conditions cadence is ~15 minutes upstream, so polling more often than that would just re-serve the same reading). Returns current GHI (`shortwave_radiation`), temperature, wind speed, day/night, and a decoded WMO sky condition, timestamped to when it was actually observed.

**This is genuinely live**, not a snapshot: two requests an hour apart return different numbers, reflecting the real sky over that city right now. The frontend's `LiveConditions` panel (`frontend/src/components/panels/LiveConditions.tsx`) polls it every 60 seconds while a city's Dashboard is open.

**Deliberately kept separate from the climatology below.** Every suitability/PV/financial number in this app is a long-term *annual* estimate, which is correctly computed from a 20-year average — feeding it live weather instead would make a single cloudy afternoon make a perfectly good roof look unviable. The live endpoint exists only to answer "what's the sky doing right now", shown as its own clearly-labelled panel, never blended into the assessment engine's numbers.

## Solar resource data — REAL (static climatology)

**Source:** NASA POWER (Prediction Of Worldwide Energy Resources) Climatology API, `community=RE` (renewable energy).

**Exact request pattern used** (re-run per city to refresh or retarget the data — `longitude`/`latitude` are that city's centre point):

```
GET https://power.larc.nasa.gov/api/temporal/climatology/point
    ?parameters=ALLSKY_SFC_SW_DWN,ALLSKY_SFC_SW_DIFF,ALLSKY_SFC_SW_DNI,T2M,WS2M
    &community=RE
    &longitude={lon}
    &latitude={lat}
    &format=JSON
```

This was fetched **separately for each of the 28 cities** the demo covers — one per Indian state, so every state in the country is represented — and every city is assessed against its own real climatology, not one city's numbers reused for the rest:

| City | State | Coordinates | Annual avg. GHI (kWh/m²/day) | File |
|---|---|---|---|---|
| Bhubaneswar | Odisha | 20.2961, 85.8245 | 4.84 | `nasa_power_climatology_bhubaneswar.json` |
| Jaipur | Rajasthan | 26.9124, 75.7873 | 5.44 | `nasa_power_climatology_jaipur.json` |
| Ahmedabad | Gujarat | 23.0225, 72.5714 | 5.53 | `nasa_power_climatology_ahmedabad.json` |
| Bengaluru | Karnataka | 12.9716, 77.5946 | 5.48 | `nasa_power_climatology_bengaluru.json` |
| Pune | Maharashtra | 18.5204, 73.8567 | 5.13 | `nasa_power_climatology_pune.json` |
| Visakhapatnam | Andhra Pradesh | 17.6868, 83.2185 | 5.00 | `nasa_power_climatology_visakhapatnam.json` |
| Itanagar | Arunachal Pradesh | 27.0844, 93.6053 | 3.65 | `nasa_power_climatology_itanagar.json` |
| Guwahati | Assam | 26.1445, 91.7362 | 4.39 | `nasa_power_climatology_guwahati.json` |
| Patna | Bihar | 25.5941, 85.1376 | 4.78 | `nasa_power_climatology_patna.json` |
| Raipur | Chhattisgarh | 21.2514, 81.6296 | 5.16 | `nasa_power_climatology_raipur.json` |
| Panaji | Goa | 15.4909, 73.8278 | 5.32 | `nasa_power_climatology_panaji.json` |
| Gurugram | Haryana | 28.4595, 77.0266 | 4.89 | `nasa_power_climatology_gurugram.json` |
| Shimla | Himachal Pradesh | 31.1048, 77.1734 | 4.70 | `nasa_power_climatology_shimla.json` |
| Ranchi | Jharkhand | 23.3441, 85.3096 | 4.75 | `nasa_power_climatology_ranchi.json` |
| Kochi | Kerala | 9.9312, 76.2673 | 5.25 | `nasa_power_climatology_kochi.json` |
| Bhopal | Madhya Pradesh | 23.2599, 77.4126 | 5.22 | `nasa_power_climatology_bhopal.json` |
| Imphal | Manipur | 24.8170, 93.9368 | 4.59 | `nasa_power_climatology_imphal.json` |
| Shillong | Meghalaya | 25.5788, 91.8933 | 4.29 | `nasa_power_climatology_shillong.json` |
| Aizawl | Mizoram | 23.7271, 92.7176 | 4.72 | `nasa_power_climatology_aizawl.json` |
| Kohima | Nagaland | 25.6751, 94.1086 | 4.31 | `nasa_power_climatology_kohima.json` |
| Ludhiana | Punjab | 30.9010, 75.8573 | 5.03 | `nasa_power_climatology_ludhiana.json` |
| Gangtok | Sikkim | 27.3389, 88.6065 | 4.07 | `nasa_power_climatology_gangtok.json` |
| Chennai | Tamil Nadu | 13.0827, 80.2707 | 5.22 | `nasa_power_climatology_chennai.json` |
| Hyderabad | Telangana | 17.3850, 78.4867 | 5.36 | `nasa_power_climatology_hyderabad.json` |
| Agartala | Tripura | 23.8315, 91.2868 | 4.73 | `nasa_power_climatology_agartala.json` |
| Lucknow | Uttar Pradesh | 26.8467, 80.9462 | 4.88 | `nasa_power_climatology_lucknow.json` |
| Dehradun | Uttarakhand | 30.3165, 78.0322 | 5.00 | `nasa_power_climatology_dehradun.json` |
| Kolkata | West Bengal | 22.5726, 88.3639 | 4.57 | `nasa_power_climatology_kolkata.json` |

These numbers are not incidental: Rajasthan, Gujarat and Telangana sit at the high end (the semi-arid/southern belt), while the northeastern hill states — Arunachal Pradesh, Sikkim, Meghalaya, Nagaland — sit meaningfully lower, matching the real-world Indian solar resource map, not asserted or hand-tuned. `data/cities.json` maps each city code to its climatology file; `app/services/cities.py` loads the registry.

**What it returns:** 20-year (January 2001 – December 2020) monthly long-term average climatology for:

| Parameter | Meaning | Units |
|---|---|---|
| `ALLSKY_SFC_SW_DWN` | All-sky global horizontal irradiance (GHI) | kWh/m²/day |
| `ALLSKY_SFC_SW_DIFF` | All-sky diffuse horizontal irradiance (DHI) | kWh/m²/day |
| `ALLSKY_SFC_SW_DNI` | All-sky direct normal irradiance (DNI) | kWh/m²/day |
| `T2M` | Air temperature at 2m | °C |
| `WS2M` | Wind speed at 2m | m/s |

**Committed at:** `data/nasa_power_climatology_<city>.json` per city (the raw API response, unmodified) — so the demo has no runtime dependency on network access to NASA's servers. Loaded per city by `backend/app/solar/climatology.py::load_climatology`, dispatched via `data/cities.json`.

**Citation:** NASA/POWER Source Native Resolution Climatology Climatologies, sources `MERRA2`, `SYN1DEG`, `POWER`. See https://power.larc.nasa.gov for the full API documentation and usage terms.

**To add another city:** run the same request with that city's centre coordinates, save the response as `data/nasa_power_climatology_<city>.json`, and add an entry to `data/cities.json` pointing at it. No backend code changes needed -- `app/services/in_memory_repository.py` and `scripts/import_buildings.py` both resolve climatology per city from that registry. (Only `scripts/generate_demo_data.py` needs a new `CitySpec`/`NeighborhoodSpec` if you also want synthetic demo buildings for it, as was done for all 28 cities currently bundled.)

## Building geometry — SIMULATED for the demo, real-data-ready for production

The bundled dataset (`data/buildings.geojson`, 2,859 features across 28 cities / 36 neighbourhoods) is **synthetic demo data**, generated by `scripts/generate_demo_data.py`:

- A procedurally generated street-grid layout (blocks, lots, occasional open space) with realistic size/height variation by assumed building type.
- Centred on the **approximate real coordinates** of real districts/localities in each city — e.g. Bhubaneswar's five (Patia, Chandrasekharpur, Saheed Nagar, Old Town, Nayapalli), Chennai's T Nagar, Hyderabad's Banjara Hills, Gangtok's MG Marg, and so on for every state — real place, synthetic buildings.
- Every feature is tagged `"source": "synthetic_demo_v1"` and the FeatureCollection carries a `metadata.status` field stating `"SIMULATED DEMO DATA -- not a survey or real cadastral extract"`.

This is **not** presented as measured reality anywhere in the app — the README, the in-app Methodology page, and the data file itself all disclose this.

### Real-data import path (built and tested, not a stub)

`scripts/import_buildings.py` ingests any GeoJSON of building footprints into the same schema and runs the identical solar engine over it. It specifically supports common **OpenStreetMap** building tags out of the box:

| OSM tag | Used for | Fallback if missing |
|---|---|---|
| `height` (metres) | building height | derived from `building:levels` × 3.2m, else a documented default (9m / 3 storeys) with a printed warning |
| `building:levels` | height (if no `height` tag) | as above |
| `building=residential/commercial/office/...` | building type classification | `residential_low`, with a printed warning |
| *(none — OSM rarely tags this)* | neighbourhood | `"Imported"`, with a printed warning recommending a join against administrative boundary data for a real deployment |

Realistic sources for a production city import: **OpenStreetMap** building extracts (via Overpass API or a regional `.osm.pbf` + `osmium`/`ogr2ogr`), municipal open-data GIS portals, or a licensed 3D building dataset. Every normalization fallback is logged with a warning, never silently assumed — see the importer's docstring for the full list.

## Satellite / terrain data — not used in this build

The brief lists Sentinel-2/Landsat/Google Earth Engine and SRTM/Copernicus DEM as *potential* sources. This build does not use them: LOD-1 building height already comes from the footprint dataset (or its `height`/`levels` tags for real data), and Bhubaneswar's terrain is flat enough at city scale that regional elevation relief is not material to rooftop solar potential — the base terrain provider is a flat ellipsoid (`Cesium.EllipsoidTerrainProvider`) rather than Cesium World Terrain, which would additionally require a Cesium Ion account. Adding true DEM-based terrain and satellite-derived roof-obstruction detection are listed as future improvements (README §11) for a hillier city or a higher-fidelity deployment.

## Basemap imagery

OpenStreetMap raster tiles (`Cesium.OpenStreetMapImageryProvider`, `https://tile.openstreetmap.org/`) — free, no API key or Cesium Ion account required. Subject to OSM's [Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/); appropriate for demo/light development use. A production deployment with meaningful traffic should switch to a commercial tile provider or self-hosted tile server.

## Financial / emissions assumptions — documented, not measured

Grid emission factor (0.716 kg CO₂/kWh), electricity price, and capex assumptions are documented, editable defaults, not live-fetched — see `docs/assumptions.md` for each value's default and reasoning, and `GET /api/assumptions` for the live, current values.
