"""
API integration tests. These exercise the real FastAPI app wired to the
in-memory repository (data/buildings.geojson run through the actual solar
engine) -- no mocking of business logic, only the process boundary is a
TestClient instead of a live server. The in-memory repository is a
module-level lru_cache singleton, so the (one-time, ~seconds-long) full
city assessment runs once for the whole test session.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def client() -> TestClient:
    return TestClient(app)


def test_health_reports_buildings_loaded(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["buildings_loaded"] > 0


# --- Multi-city coverage ------------------------------------------------

def test_cities_endpoint_lists_multiple_states(client: TestClient):
    r = client.get("/api/cities")
    assert r.status_code == 200
    cities = r.json()["cities"]
    assert len(cities) >= 5
    states = {c["state"] for c in cities}
    # Five genuinely different states, not five copies of one city.
    assert {"Odisha", "Rajasthan", "Gujarat", "Karnataka", "Maharashtra"} <= states
    assert all(c["building_count"] > 0 for c in cities)


def test_city_summary_defaults_to_nationwide_aggregate(client: TestClient):
    r = client.get("/api/city/summary")
    body = r.json()
    all_cities = client.get("/api/cities").json()["cities"]
    assert body["total_buildings"] == sum(c["building_count"] for c in all_cities)


def test_city_summary_can_be_scoped_to_one_city(client: TestClient):
    cities = client.get("/api/cities").json()["cities"]
    jaipur = next(c for c in cities if c["code"] == "JAI")
    r = client.get("/api/city/summary", params={"city": "JAI"})
    body = r.json()
    assert body["total_buildings"] == jaipur["building_count"]
    assert body["city"]["name"] == "Jaipur"
    assert body["city"]["state"] == "Rajasthan"


def test_buildings_can_be_filtered_by_city(client: TestClient):
    r = client.get("/api/buildings", params={"city": "BLR", "limit": 500})
    body = r.json()
    assert body["count"] > 0
    assert all(f["properties"]["city_code"] == "BLR" for f in body["features"])
    assert all(f["properties"]["city"] == "Bengaluru" for f in body["features"])


def test_rankings_can_be_filtered_by_city(client: TestClient):
    r = client.get("/api/rankings", params={"city": "PUN", "limit": 500})
    results = r.json()["results"]
    assert len(results) > 0
    assert all(row["city_code"] == "PUN" for row in results)


def test_city_comparison_covers_every_city_and_sums_to_national_total(client: TestClient):
    national = client.get("/api/city/summary").json()
    rows = client.get("/api/city/comparison").json()["cities"]
    assert len(rows) >= 5
    assert sum(r["building_count"] for r in rows) == national["total_buildings"]
    assert abs(sum(r["total_pv_capacity_kwp"] for r in rows) - national["total_pv_capacity_kwp"]) < 1.0


def test_different_states_have_genuinely_different_solar_resource(client: TestClient):
    """
    Sanity check that the multi-city refactor is real, not five copies of
    the same climatology: Rajasthan/Gujarat (semi-arid, high solar
    resource) should show meaningfully higher average annual POA
    irradiance than the other cities in this demo set, matching India's
    real solar resource map.
    """
    jaipur_buildings = client.get("/api/buildings", params={"city": "JAI", "limit": 500}).json()["features"]
    bhubaneswar_buildings = client.get("/api/buildings", params={"city": "BBS", "limit": 500}).json()["features"]

    jaipur_avg = sum(f["properties"]["annual_poa_kwh_m2"] for f in jaipur_buildings) / len(jaipur_buildings)
    bbs_avg = sum(f["properties"]["annual_poa_kwh_m2"] for f in bhubaneswar_buildings) / len(bhubaneswar_buildings)

    assert jaipur_avg > bbs_avg


def test_scenario_can_be_scoped_to_one_city(client: TestClient):
    city_summary = client.get("/api/city/summary", params={"city": "AMD"}).json()
    r = client.post("/api/scenarios", json={"adoption_pct": 100, "compare_to_pct": 0, "city": "AMD"})
    selected = r.json()["selected"]
    assert selected["buildings_total"] == city_summary["total_buildings"]


def test_optimization_can_be_scoped_to_one_city(client: TestClient):
    city_summary = client.get("/api/city/summary", params={"city": "BLR"}).json()
    r = client.post("/api/optimization", json={"budget_inr": 1, "objective": "energy", "city": "BLR"})
    body = r.json()
    assert body["buildings_considered"] == city_summary["total_buildings"]


def test_city_summary_totals_are_positive(client: TestClient):
    r = client.get("/api/city/summary")
    assert r.status_code == 200
    body = r.json()
    assert body["total_buildings"] > 0
    assert body["total_pv_capacity_kwp"] > 0
    assert body["total_annual_generation_kwh"] > 0
    assert body["city"]["name"]


def test_city_neighborhoods_cover_all_buildings(client: TestClient):
    summary = client.get("/api/city/summary").json()
    neighborhoods = client.get("/api/city/neighborhoods").json()["neighborhoods"]
    assert sum(n["building_count"] for n in neighborhoods) == summary["total_buildings"]


def test_monthly_generation_has_twelve_months_and_matches_annual_total(client: TestClient):
    r = client.get("/api/city/monthly-generation")
    assert r.status_code == 200
    months = r.json()["months"]
    assert len(months) == 12
    assert {m["month"] for m in months} == {
        "JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC",
    }
    total_from_months = sum(m["total_energy_kwh"] for m in months)
    summary = client.get("/api/city/summary").json()
    # Summing 12 independently-rounded monthly totals vs rounding one
    # annual total can drift by a little -- assert it's negligible
    # (well under 0.01% of the city total), not exactly equal.
    assert abs(total_from_months - summary["total_annual_generation_kwh"]) < 0.0001 * summary["total_annual_generation_kwh"]


def test_list_buildings_returns_geojson_feature_collection(client: TestClient):
    r = client.get("/api/buildings", params={"limit": 5})
    assert r.status_code == 200
    body = r.json()
    assert body["type"] == "FeatureCollection"
    assert len(body["features"]) == 5
    assert body["total"] > 5
    feature = body["features"][0]
    assert feature["geometry"]["type"] == "Polygon"
    assert "building_id" in feature["properties"]


def test_list_buildings_filters_by_neighborhood(client: TestClient):
    r = client.get("/api/buildings", params={"neighborhood": "Patia", "limit": 500})
    body = r.json()
    assert body["count"] > 0
    assert all(f["properties"]["neighborhood"] == "Patia" for f in body["features"])


def test_list_buildings_rejects_malformed_bbox(client: TestClient):
    r = client.get("/api/buildings", params={"bbox": "not,a,valid,bbox"})
    assert r.status_code == 400


def test_get_building_detail_roundtrips_from_list(client: TestClient):
    listed = client.get("/api/buildings", params={"limit": 1}).json()
    building_id = listed["features"][0]["properties"]["building_id"]

    r = client.get(f"/api/buildings/{building_id}")
    assert r.status_code == 200
    assert r.json()["properties"]["building_id"] == building_id


def test_get_unknown_building_is_404(client: TestClient):
    r = client.get("/api/buildings/DOES-NOT-EXIST")
    assert r.status_code == 404


def test_building_solar_detail_has_twelve_months(client: TestClient):
    listed = client.get("/api/buildings", params={"limit": 1}).json()
    building_id = listed["features"][0]["properties"]["building_id"]

    r = client.get(f"/api/buildings/{building_id}/solar")
    assert r.status_code == 200
    body = r.json()
    assert len(body["monthly"]) == 12
    assert body["annual_poa_kwh_m2"] > 0


def test_rankings_are_sorted_descending_by_default(client: TestClient):
    r = client.get("/api/rankings", params={"sort_by": "suitability", "limit": 20})
    scores = [row["suitability_total"] for row in r.json()["results"]]
    assert scores == sorted(scores, reverse=True)


def test_rankings_ranks_are_sequential_from_offset(client: TestClient):
    r = client.get("/api/rankings", params={"limit": 10, "offset": 5})
    ranks = [row["rank"] for row in r.json()["results"]]
    assert ranks == list(range(6, 16))


def test_rankings_respects_min_suitability_filter(client: TestClient):
    r = client.get("/api/rankings", params={"min_suitability": 85, "limit": 500})
    assert all(row["suitability_total"] >= 85 for row in r.json()["results"])


def test_scenario_zero_adoption_has_zero_totals(client: TestClient):
    r = client.post("/api/scenarios", json={"adoption_pct": 0, "compare_to_pct": 0})
    assert r.status_code == 200
    body = r.json()
    assert body["baseline"]["total_pv_capacity_kwp"] == 0
    assert body["selected"]["total_pv_capacity_kwp"] == 0


def test_scenario_100_pct_matches_city_summary(client: TestClient):
    summary = client.get("/api/city/summary").json()
    r = client.post("/api/scenarios", json={"adoption_pct": 100, "compare_to_pct": 0})
    selected = r.json()["selected"]
    assert selected["buildings_adopted"] == summary["total_buildings"]
    assert abs(selected["total_pv_capacity_kwp"] - summary["total_pv_capacity_kwp"]) < 1.0


def test_scenario_delta_is_selected_minus_baseline(client: TestClient):
    r = client.post("/api/scenarios", json={"adoption_pct": 50, "compare_to_pct": 25})
    body = r.json()
    expected_delta = round(body["selected"]["total_pv_capacity_kwp"] - body["baseline"]["total_pv_capacity_kwp"], 1)
    assert body["delta_pv_capacity_kwp"] == expected_delta


def test_scenario_rejects_out_of_range_adoption(client: TestClient):
    r = client.post("/api/scenarios", json={"adoption_pct": 150})
    assert r.status_code == 422


def test_optimization_never_exceeds_budget(client: TestClient):
    r = client.post("/api/optimization", json={"budget_inr": 20_000_000, "objective": "energy"})
    assert r.status_code == 200
    body = r.json()
    assert body["total_investment_inr"] <= 20_000_000
    assert body["buildings_selected"] == len(body["selected_building_ids"])
    assert len(body["selected_buildings"]) == body["buildings_selected"]


def test_optimization_zero_budget_selects_nothing(client: TestClient):
    r = client.post("/api/optimization", json={"budget_inr": 1, "objective": "co2"})
    body = r.json()
    assert body["buildings_selected"] == 0


def test_optimization_rejects_non_positive_budget(client: TestClient):
    r = client.post("/api/optimization", json={"budget_inr": 0, "objective": "energy"})
    assert r.status_code == 422


@pytest.mark.parametrize("objective", ["energy", "co2", "economic"])
def test_optimization_accepts_all_objectives(client: TestClient, objective: str):
    r = client.post("/api/optimization", json={"budget_inr": 10_000_000, "objective": objective})
    assert r.status_code == 200
    assert r.json()["objective"] == objective


def test_optimization_rejects_unknown_objective(client: TestClient):
    r = client.post("/api/optimization", json={"budget_inr": 10_000_000, "objective": "unobtainium"})
    assert r.status_code == 422


@pytest.mark.parametrize(
    "layer_key", ["suitability", "solar", "capacity", "generation", "co2", "roof_area", "height"]
)
def test_all_layers_return_full_feature_set(client: TestClient, layer_key: str):
    summary = client.get("/api/city/summary").json()
    r = client.get(f"/api/layers/{layer_key}")
    assert r.status_code == 200
    body = r.json()
    assert len(body["features"]) == summary["total_buildings"]
    assert body["min"] <= body["max"]
    assert body["unit"]
    assert body["label"]


def test_unknown_layer_is_404(client: TestClient):
    r = client.get("/api/layers/not-a-real-layer")
    assert r.status_code == 404


def test_assumptions_lists_every_configurable_field(client: TestClient):
    r = client.get("/api/assumptions")
    assert r.status_code == 200
    body = r.json()
    keys = {a["key"] for a in body["assumptions"]}
    assert "module_efficiency" in keys
    assert "performance_ratio" in keys
    assert "grid_emission_factor_kg_per_kwh" in keys
    assert all(a["description"] for a in body["assumptions"])
