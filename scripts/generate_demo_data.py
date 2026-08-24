#!/usr/bin/env python
"""
Generate a synthetic-but-geographically-plausible LOD-1 building dataset for
the SolarCity 3D demo -- across MULTIPLE Indian cities/states, not just one.

IMPORTANT -- this is SIMULATED DEMO DATA, not a survey or real cadastral
/ OSM extract. Building footprints, heights and neighbourhood boundaries are
procedurally generated street-grid layouts centred on the approximate real
locations of real districts across 28 Indian cities (one per state -- every
state in the country is represented), so the demo *looks* and *behaves*
like real cities (plausible density, block structure, height mix per
district) without claiming to be one. Every building has
"source": "synthetic_demo_v1" in its properties for exactly this reason,
plus "city", "state" and "city_code" fields identifying which city it
belongs to.

The solar-resource input feeding the pipeline for each city (see
data/cities.json -> climatology_file, and the corresponding
data/nasa_power_climatology_<city>.json files) IS real, retrieved data --
see docs/data-sources.md. Only the building geometry is synthetic. This is
also why the cities span genuinely different climates -- Rajasthan/
Gujarat's semi-arid high solar resource vs. the northeastern hill states'
(Meghalaya, Arunachal Pradesh, Sikkim, ...) markedly lower resource, etc. --
rather than being arbitrary points: the demo's cross-state comparison is a
real signal, not 28 copies of the same number.

Real data can be substituted at any time without touching the rest of the
system: see scripts/import_buildings.py, which ingests any GeoJSON of
footprint polygons + heights (e.g. OpenStreetMap `building` + `height`/
`building:levels` tags) using the exact same schema this script writes.

Usage:
    python scripts/generate_demo_data.py [--seed 42] [--out data/buildings.geojson]
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from dataclasses import dataclass
from pathlib import Path

from pyproj import Transformer
from shapely.geometry import Polygon, mapping
from shapely.ops import unary_union

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.geospatial.geometry import footprint_area_m2  # noqa: E402

STOREY_HEIGHT_M = 3.2


@dataclass
class BuildingTypeSpec:
    name: str
    weight: float
    height_range_m: tuple[float, float]
    footprint_range_m: tuple[float, float]  # (min side, max side) in metres


BUILDING_TYPES: dict[str, BuildingTypeSpec] = {
    "residential_low": BuildingTypeSpec("residential_low", 0, (6.0, 12.0), (10.0, 18.0)),
    "residential_mid": BuildingTypeSpec("residential_mid", 0, (12.0, 24.0), (14.0, 24.0)),
    "commercial": BuildingTypeSpec("commercial", 0, (9.0, 42.0), (18.0, 40.0)),
    "institutional": BuildingTypeSpec("institutional", 0, (6.0, 18.0), (25.0, 55.0)),
}


@dataclass
class CitySpec:
    code: str
    name: str
    state: str
    country: str = "India"


@dataclass
class NeighborhoodSpec:
    city: CitySpec
    code: str
    name: str
    lat: float
    lon: float
    grid_rows: int
    grid_cols: int
    block_size_m: float
    street_width_m: float
    grid_rotation_deg: float
    type_weights: dict[str, float]


CITIES: dict[str, CitySpec] = {
    "BBS": CitySpec("BBS", "Bhubaneswar", "Odisha"),
    "JAI": CitySpec("JAI", "Jaipur", "Rajasthan"),
    "AMD": CitySpec("AMD", "Ahmedabad", "Gujarat"),
    "BLR": CitySpec("BLR", "Bengaluru", "Karnataka"),
    "PUN": CitySpec("PUN", "Pune", "Maharashtra"),
    "VSK": CitySpec("VSK", "Visakhapatnam", "Andhra Pradesh"),
    "ITN": CitySpec("ITN", "Itanagar", "Arunachal Pradesh"),
    "GUW": CitySpec("GUW", "Guwahati", "Assam"),
    "PTN": CitySpec("PTN", "Patna", "Bihar"),
    "RAI": CitySpec("RAI", "Raipur", "Chhattisgarh"),
    "PNJ": CitySpec("PNJ", "Panaji", "Goa"),
    "GGN": CitySpec("GGN", "Gurugram", "Haryana"),
    "SML": CitySpec("SML", "Shimla", "Himachal Pradesh"),
    "RNC": CitySpec("RNC", "Ranchi", "Jharkhand"),
    "KOC": CitySpec("KOC", "Kochi", "Kerala"),
    "BHO": CitySpec("BHO", "Bhopal", "Madhya Pradesh"),
    "IMP": CitySpec("IMP", "Imphal", "Manipur"),
    "SHL": CitySpec("SHL", "Shillong", "Meghalaya"),
    "AIZ": CitySpec("AIZ", "Aizawl", "Mizoram"),
    "KOH": CitySpec("KOH", "Kohima", "Nagaland"),
    "LUD": CitySpec("LUD", "Ludhiana", "Punjab"),
    "GTK": CitySpec("GTK", "Gangtok", "Sikkim"),
    "MAA": CitySpec("MAA", "Chennai", "Tamil Nadu"),
    "HYD": CitySpec("HYD", "Hyderabad", "Telangana"),
    "AGT": CitySpec("AGT", "Agartala", "Tripura"),
    "LKO": CitySpec("LKO", "Lucknow", "Uttar Pradesh"),
    "DDN": CitySpec("DDN", "Dehradun", "Uttarakhand"),
    "KOL": CitySpec("KOL", "Kolkata", "West Bengal"),
}

# Order matters for reproducibility: with a fixed --seed, each neighbourhood
# consumes the shared RNG in this order, so Bhubaneswar's five districts
# (first here, as in the original single-city dataset) regenerate
# byte-identical geometry to before -- only the added city/state tags are
# new. Keep new cities appended after existing ones if you extend this list
# again, for the same reason.
NEIGHBORHOODS: list[NeighborhoodSpec] = [
    # --- Bhubaneswar, Odisha ---------------------------------------------
    NeighborhoodSpec(
        city=CITIES["BBS"], code="PAT", name="Patia", lat=20.3560, lon=85.8180,
        grid_rows=8, grid_cols=8, block_size_m=95.0, street_width_m=14.0,
        grid_rotation_deg=8.0,
        type_weights={"commercial": 0.55, "institutional": 0.15, "residential_mid": 0.30},
    ),
    NeighborhoodSpec(
        city=CITIES["BBS"], code="CHN", name="Chandrasekharpur", lat=20.3440, lon=85.8185,
        grid_rows=7, grid_cols=7, block_size_m=90.0, street_width_m=13.0,
        grid_rotation_deg=-4.0,
        type_weights={"institutional": 0.28, "residential_mid": 0.42, "residential_low": 0.30},
    ),
    NeighborhoodSpec(
        city=CITIES["BBS"], code="SHN", name="Saheed Nagar", lat=20.2895, lon=85.8425,
        grid_rows=7, grid_cols=7, block_size_m=80.0, street_width_m=12.0,
        grid_rotation_deg=3.0,
        type_weights={"residential_mid": 0.45, "commercial": 0.30, "residential_low": 0.25},
    ),
    NeighborhoodSpec(
        city=CITIES["BBS"], code="OLT", name="Old Town", lat=20.2440, lon=85.8330,
        grid_rows=7, grid_cols=6, block_size_m=65.0, street_width_m=8.0,
        grid_rotation_deg=15.0,
        type_weights={"residential_low": 0.68, "commercial": 0.22, "institutional": 0.10},
    ),
    NeighborhoodSpec(
        city=CITIES["BBS"], code="NYP", name="Nayapalli", lat=20.2955, lon=85.8090,
        grid_rows=7, grid_cols=7, block_size_m=85.0, street_width_m=12.0,
        grid_rotation_deg=-8.0,
        type_weights={"residential_low": 0.48, "residential_mid": 0.37, "commercial": 0.15},
    ),
    # --- Jaipur, Rajasthan ------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["JAI"], code="MAL", name="Malviya Nagar", lat=26.8535, lon=75.8081,
        grid_rows=7, grid_cols=7, block_size_m=88.0, street_width_m=13.0,
        grid_rotation_deg=5.0,
        type_weights={"institutional": 0.20, "residential_mid": 0.40, "commercial": 0.40},
    ),
    NeighborhoodSpec(
        city=CITIES["JAI"], code="VAI", name="Vaishali Nagar", lat=26.9155, lon=75.7377,
        grid_rows=7, grid_cols=7, block_size_m=82.0, street_width_m=12.0,
        grid_rotation_deg=-6.0,
        type_weights={"residential_mid": 0.55, "residential_low": 0.25, "commercial": 0.20},
    ),
    # --- Ahmedabad, Gujarat ------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["AMD"], code="SAT", name="Satellite", lat=23.0270, lon=72.5150,
        grid_rows=8, grid_cols=7, block_size_m=90.0, street_width_m=14.0,
        grid_rotation_deg=10.0,
        type_weights={"commercial": 0.45, "residential_mid": 0.40, "institutional": 0.15},
    ),
    NeighborhoodSpec(
        city=CITIES["AMD"], code="BOP", name="Bopal", lat=23.0325, lon=72.4712,
        grid_rows=7, grid_cols=7, block_size_m=85.0, street_width_m=12.0,
        grid_rotation_deg=-3.0,
        type_weights={"residential_low": 0.50, "residential_mid": 0.35, "commercial": 0.15},
    ),
    # --- Bengaluru, Karnataka ----------------------------------------------
    NeighborhoodSpec(
        city=CITIES["BLR"], code="WHF", name="Whitefield", lat=12.9698, lon=77.7500,
        grid_rows=8, grid_cols=8, block_size_m=95.0, street_width_m=14.0,
        grid_rotation_deg=6.0,
        type_weights={"commercial": 0.60, "institutional": 0.15, "residential_mid": 0.25},
    ),
    NeighborhoodSpec(
        city=CITIES["BLR"], code="KOR", name="Koramangala", lat=12.9352, lon=77.6245,
        grid_rows=7, grid_cols=7, block_size_m=78.0, street_width_m=11.0,
        grid_rotation_deg=-9.0,
        type_weights={"commercial": 0.45, "residential_mid": 0.40, "residential_low": 0.15},
    ),
    # --- Pune, Maharashtra --------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["PUN"], code="HIN", name="Hinjewadi", lat=18.5913, lon=73.7389,
        grid_rows=8, grid_cols=7, block_size_m=92.0, street_width_m=14.0,
        grid_rotation_deg=4.0,
        type_weights={"commercial": 0.65, "institutional": 0.10, "residential_mid": 0.25},
    ),
    NeighborhoodSpec(
        city=CITIES["PUN"], code="KOT", name="Kothrud", lat=18.5074, lon=73.8077,
        grid_rows=7, grid_cols=7, block_size_m=80.0, street_width_m=12.0,
        grid_rotation_deg=-5.0,
        type_weights={"residential_low": 0.45, "residential_mid": 0.40, "commercial": 0.15},
    ),
    # --- Visakhapatnam, Andhra Pradesh --------------------------------------
    NeighborhoodSpec(
        city=CITIES["VSK"], code="MVP", name="MVP Colony", lat=17.7325, lon=83.3223,
        grid_rows=7, grid_cols=7, block_size_m=85.0, street_width_m=13.0,
        grid_rotation_deg=7.0,
        type_weights={"residential_mid": 0.45, "commercial": 0.35, "residential_low": 0.20},
    ),
    # --- Itanagar, Arunachal Pradesh -----------------------------------------
    NeighborhoodSpec(
        city=CITIES["ITN"], code="GNM", name="Ganga Market", lat=27.0910, lon=93.6180,
        grid_rows=6, grid_cols=6, block_size_m=70.0, street_width_m=10.0,
        grid_rotation_deg=-6.0,
        type_weights={"commercial": 0.50, "residential_low": 0.35, "institutional": 0.15},
    ),
    # --- Guwahati, Assam ------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["GUW"], code="FCB", name="Fancy Bazar", lat=26.1836, lon=91.7458,
        grid_rows=7, grid_cols=6, block_size_m=75.0, street_width_m=11.0,
        grid_rotation_deg=9.0,
        type_weights={"commercial": 0.60, "residential_low": 0.25, "institutional": 0.15},
    ),
    # --- Patna, Bihar -----------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["PTN"], code="BRR", name="Boring Road", lat=25.6127, lon=85.1197,
        grid_rows=7, grid_cols=7, block_size_m=82.0, street_width_m=12.0,
        grid_rotation_deg=-4.0,
        type_weights={"residential_mid": 0.45, "commercial": 0.35, "residential_low": 0.20},
    ),
    # --- Raipur, Chhattisgarh ----------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["RAI"], code="SHK", name="Shankar Nagar", lat=21.2380, lon=81.6296,
        grid_rows=7, grid_cols=7, block_size_m=84.0, street_width_m=12.0,
        grid_rotation_deg=5.0,
        type_weights={"residential_mid": 0.50, "residential_low": 0.30, "commercial": 0.20},
    ),
    # --- Panaji, Goa ---------------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["PNJ"], code="ALT", name="Altinho", lat=15.4989, lon=73.8232,
        grid_rows=6, grid_cols=6, block_size_m=75.0, street_width_m=11.0,
        grid_rotation_deg=12.0,
        type_weights={"residential_low": 0.55, "institutional": 0.25, "residential_mid": 0.20},
    ),
    # --- Gurugram, Haryana -------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["GGN"], code="DLF", name="DLF Cyber City", lat=28.4950, lon=77.0890,
        grid_rows=8, grid_cols=7, block_size_m=95.0, street_width_m=15.0,
        grid_rotation_deg=3.0,
        type_weights={"commercial": 0.75, "institutional": 0.10, "residential_mid": 0.15},
    ),
    # --- Shimla, Himachal Pradesh --------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["SML"], code="TML", name="The Mall", lat=31.1048, lon=77.1734,
        grid_rows=6, grid_cols=6, block_size_m=65.0, street_width_m=9.0,
        grid_rotation_deg=18.0,
        type_weights={"commercial": 0.40, "institutional": 0.35, "residential_low": 0.25},
    ),
    # --- Ranchi, Jharkhand -------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["RNC"], code="LAL", name="Lalpur", lat=23.3765, lon=85.3096,
        grid_rows=7, grid_cols=7, block_size_m=82.0, street_width_m=12.0,
        grid_rotation_deg=-7.0,
        type_weights={"residential_mid": 0.45, "commercial": 0.30, "residential_low": 0.25},
    ),
    # --- Kochi, Kerala -----------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["KOC"], code="MRD", name="Marine Drive", lat=9.9739, lon=76.2793,
        grid_rows=7, grid_cols=7, block_size_m=80.0, street_width_m=13.0,
        grid_rotation_deg=4.0,
        type_weights={"commercial": 0.45, "residential_mid": 0.40, "institutional": 0.15},
    ),
    # --- Bhopal, Madhya Pradesh --------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["BHO"], code="MPN", name="MP Nagar", lat=23.2332, lon=77.4326,
        grid_rows=7, grid_cols=7, block_size_m=85.0, street_width_m=13.0,
        grid_rotation_deg=-2.0,
        type_weights={"commercial": 0.55, "residential_mid": 0.30, "institutional": 0.15},
    ),
    # --- Imphal, Manipur ------------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["IMP"], code="THB", name="Thangal Bazar", lat=24.8060, lon=93.9412,
        grid_rows=6, grid_cols=6, block_size_m=72.0, street_width_m=10.0,
        grid_rotation_deg=8.0,
        type_weights={"commercial": 0.55, "residential_low": 0.30, "institutional": 0.15},
    ),
    # --- Shillong, Meghalaya ---------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["SHL"], code="PLB", name="Police Bazar", lat=25.5744, lon=91.8837,
        grid_rows=6, grid_cols=6, block_size_m=70.0, street_width_m=10.0,
        grid_rotation_deg=-11.0,
        type_weights={"commercial": 0.50, "residential_low": 0.30, "institutional": 0.20},
    ),
    # --- Aizawl, Mizoram ------------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["AIZ"], code="DWP", name="Dawrpui", lat=23.7333, lon=92.7167,
        grid_rows=6, grid_cols=6, block_size_m=68.0, street_width_m=9.0,
        grid_rotation_deg=14.0,
        type_weights={"residential_low": 0.50, "commercial": 0.35, "institutional": 0.15},
    ),
    # --- Kohima, Nagaland -------------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["KOH"], code="MDL", name="Midland", lat=25.6700, lon=94.1100,
        grid_rows=6, grid_cols=6, block_size_m=68.0, street_width_m=9.0,
        grid_rotation_deg=-13.0,
        type_weights={"residential_low": 0.45, "institutional": 0.30, "commercial": 0.25},
    ),
    # --- Ludhiana, Punjab ---------------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["LUD"], code="MDT", name="Model Town", lat=30.9086, lon=75.8420,
        grid_rows=7, grid_cols=7, block_size_m=84.0, street_width_m=12.0,
        grid_rotation_deg=6.0,
        type_weights={"residential_mid": 0.50, "residential_low": 0.30, "commercial": 0.20},
    ),
    # --- Gangtok, Sikkim -------------------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["GTK"], code="MGM", name="MG Marg", lat=27.3314, lon=88.6138,
        grid_rows=6, grid_cols=5, block_size_m=60.0, street_width_m=9.0,
        grid_rotation_deg=20.0,
        type_weights={"commercial": 0.60, "institutional": 0.20, "residential_low": 0.20},
    ),
    # --- Chennai, Tamil Nadu -----------------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["MAA"], code="TNG", name="T Nagar", lat=13.0418, lon=80.2341,
        grid_rows=8, grid_cols=8, block_size_m=88.0, street_width_m=13.0,
        grid_rotation_deg=-8.0,
        type_weights={"commercial": 0.65, "residential_mid": 0.25, "residential_low": 0.10},
    ),
    # --- Hyderabad, Telangana ------------------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["HYD"], code="BNJ", name="Banjara Hills", lat=17.4156, lon=78.4347,
        grid_rows=7, grid_cols=7, block_size_m=90.0, street_width_m=14.0,
        grid_rotation_deg=5.0,
        type_weights={"residential_mid": 0.40, "commercial": 0.40, "institutional": 0.20},
    ),
    # --- Agartala, Tripura ----------------------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["AGT"], code="BTL", name="Battala", lat=23.8365, lon=91.2758,
        grid_rows=6, grid_cols=6, block_size_m=72.0, street_width_m=10.0,
        grid_rotation_deg=-9.0,
        type_weights={"commercial": 0.45, "residential_low": 0.35, "residential_mid": 0.20},
    ),
    # --- Lucknow, Uttar Pradesh -----------------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["LKO"], code="HZG", name="Hazratganj", lat=26.8500, lon=80.9450,
        grid_rows=7, grid_cols=7, block_size_m=85.0, street_width_m=13.0,
        grid_rotation_deg=2.0,
        type_weights={"commercial": 0.60, "institutional": 0.20, "residential_mid": 0.20},
    ),
    # --- Dehradun, Uttarakhand ------------------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["DDN"], code="RPR", name="Rajpur Road", lat=30.3450, lon=78.0740,
        grid_rows=7, grid_cols=6, block_size_m=80.0, street_width_m=12.0,
        grid_rotation_deg=-15.0,
        type_weights={"residential_mid": 0.45, "commercial": 0.35, "residential_low": 0.20},
    ),
    # --- Kolkata, West Bengal -------------------------------------------------------------------
    NeighborhoodSpec(
        city=CITIES["KOL"], code="SLK", name="Salt Lake", lat=22.5800, lon=88.4180,
        grid_rows=8, grid_cols=7, block_size_m=90.0, street_width_m=14.0,
        grid_rotation_deg=1.0,
        type_weights={"residential_mid": 0.45, "commercial": 0.35, "institutional": 0.20},
    ),
]


def _rotate(x: float, y: float, deg: float) -> tuple[float, float]:
    rad = math.radians(deg)
    return (x * math.cos(rad) - y * math.sin(rad), x * math.sin(rad) + y * math.cos(rad))


def _pick_type(rng: random.Random, weights: dict[str, float]) -> str:
    names = list(weights.keys())
    cum = []
    total = 0.0
    for n in names:
        total += weights[n]
        cum.append(total)
    r = rng.random() * total
    for n, c in zip(names, cum):
        if r <= c:
            return n
    return names[-1]


def generate_neighborhood_buildings(
    spec: NeighborhoodSpec, rng: random.Random, start_index: int
) -> list[dict]:
    to_wgs84 = Transformer.from_crs(
        f"+proj=aeqd +lat_0={spec.lat} +lon_0={spec.lon} +datum=WGS84 +units=m +no_defs",
        "EPSG:4326",
        always_xy=True,
    )

    cell = spec.block_size_m + spec.street_width_m
    half_span_x = (spec.grid_cols * cell) / 2.0
    half_span_y = (spec.grid_rows * cell) / 2.0

    features = []
    idx = start_index

    for row in range(spec.grid_rows):
        for col in range(spec.grid_cols):
            block_cx = -half_span_x + cell * (col + 0.5)
            block_cy = -half_span_y + cell * (row + 0.5)

            # Occasionally skip a block to leave a "park"/open space, for
            # visual plausibility and to avoid a perfectly saturated grid.
            if rng.random() < 0.06:
                continue

            # Subdivide each block into 1-3 lots along its longer axis.
            n_lots = rng.choice([1, 1, 2, 2, 3])
            for lot in range(n_lots):
                lot_offset_x = (lot - (n_lots - 1) / 2.0) * (spec.block_size_m / n_lots)

                btype_name = _pick_type(rng, spec.type_weights)
                btype = BUILDING_TYPES[btype_name]

                max_side = min(spec.block_size_m / n_lots - 4.0, btype.footprint_range_m[1])
                min_side = min(btype.footprint_range_m[0], max_side - 1.0)
                w = rng.uniform(min_side, max(min_side + 1.0, max_side))
                d = rng.uniform(min_side, max(min_side + 1.0, max_side))

                jitter_x = rng.uniform(-3.0, 3.0)
                jitter_y = rng.uniform(-3.0, 3.0)
                cx = block_cx + lot_offset_x + jitter_x
                cy = block_cy + jitter_y

                storeys_h = rng.uniform(*btype.height_range_m)
                levels = max(1, round(storeys_h / STOREY_HEIGHT_M))
                height_m = round(levels * STOREY_HEIGHT_M, 1)

                corners_local = [
                    (cx - w / 2, cy - d / 2),
                    (cx + w / 2, cy - d / 2),
                    (cx + w / 2, cy + d / 2),
                    (cx - w / 2, cy + d / 2),
                ]
                corners_rot = [_rotate(x, y, spec.grid_rotation_deg) for x, y in corners_local]
                corners_lonlat = [to_wgs84.transform(x, y) for x, y in corners_rot]
                corners_lonlat.append(corners_lonlat[0])

                polygon = Polygon(corners_lonlat)
                if not polygon.is_valid or polygon.area == 0:
                    continue

                area_m2 = footprint_area_m2(polygon)
                building_id = f"{spec.code}-{idx:04d}"
                idx += 1

                features.append(
                    {
                        "type": "Feature",
                        "geometry": mapping(polygon),
                        "properties": {
                            "building_id": building_id,
                            "city": spec.city.name,
                            "state": spec.city.state,
                            "city_code": spec.city.code,
                            "country": spec.city.country,
                            "neighborhood": spec.name,
                            "neighborhood_code": spec.code,
                            "building_type": btype_name,
                            "height_m": height_m,
                            "levels": levels,
                            "footprint_area_m2": round(area_m2, 1),
                            "source": "synthetic_demo_v1",
                        },
                    }
                )

    return features


def generate_neighborhood_boundaries(
    buildings_by_neighborhood: dict[str, list[dict]], specs: list[NeighborhoodSpec]
) -> list[dict]:
    features = []
    for spec in specs:
        feats = buildings_by_neighborhood.get(spec.code, [])
        if not feats:
            continue
        polys = [Polygon(f["geometry"]["coordinates"][0]) for f in feats]
        hull = unary_union(polys).convex_hull.buffer(0.0007)  # small padding
        features.append(
            {
                "type": "Feature",
                "geometry": mapping(hull),
                "properties": {
                    "neighborhood_code": spec.code,
                    "neighborhood": spec.name,
                    "city": spec.city.name,
                    "city_code": spec.city.code,
                    "state": spec.city.state,
                    "building_count": len(feats),
                },
            }
        )
    return features


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "data" / "buildings.geojson")
    parser.add_argument(
        "--neighborhoods-out", type=Path, default=REPO_ROOT / "data" / "neighborhoods.geojson"
    )
    args = parser.parse_args()

    rng = random.Random(args.seed)
    all_features: list[dict] = []
    by_neighborhood: dict[str, list[dict]] = {}
    idx = 1

    for spec in NEIGHBORHOODS:
        feats = generate_neighborhood_buildings(spec, rng, idx)
        idx += len(feats) + 50  # keep id ranges tidy / non-overlapping
        by_neighborhood[spec.code] = feats
        all_features.extend(feats)

    cities_covered = sorted({(s.city.code, s.city.name, s.city.state) for s in NEIGHBORHOODS})

    building_collection = {
        "type": "FeatureCollection",
        "metadata": {
            "dataset": "SolarCity 3D synthetic demo buildings",
            "status": "SIMULATED DEMO DATA -- not a survey or real cadastral extract",
            "cities": [
                {"code": code, "name": name, "state": state} for code, name, state in cities_covered
            ],
            "generator": "scripts/generate_demo_data.py",
            "seed": args.seed,
            "building_count": len(all_features),
            "crs": "EPSG:4326",
        },
        "features": all_features,
    }

    neighborhood_collection = {
        "type": "FeatureCollection",
        "metadata": {
            "dataset": "SolarCity 3D synthetic demo neighborhood boundaries",
            "status": "SIMULATED DEMO DATA -- convex hulls of generated buildings",
        },
        "features": generate_neighborhood_boundaries(by_neighborhood, NEIGHBORHOODS),
    }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(building_collection, indent=None), encoding="utf-8")
    args.neighborhoods_out.write_text(
        json.dumps(neighborhood_collection, indent=None), encoding="utf-8"
    )

    print(f"Generated {len(all_features)} buildings across {len(cities_covered)} cities / {len(NEIGHBORHOODS)} neighborhoods")
    for code, name, state in cities_covered:
        city_total = sum(len(by_neighborhood[s.code]) for s in NEIGHBORHOODS if s.city.code == code)
        print(f"  {name}, {state:12s} ({code}): {city_total} buildings")
        for spec in NEIGHBORHOODS:
            if spec.city.code == code:
                print(f"      {spec.name:20s} ({spec.code}): {len(by_neighborhood[spec.code])} buildings")
    print(f"Buildings  -> {args.out}")
    print(f"Boundaries -> {args.neighborhoods_out}")


if __name__ == "__main__":
    main()
