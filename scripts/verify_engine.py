"""Manual (non-pytest) batch run over the full demo dataset -- sanity + perf check."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.core.config import get_settings
from app.geospatial.geometry import geojson_feature_to_geometry
from app.solar.assessment import CityAssessmentContext, assess_building
from app.solar.climatology import load_climatology

settings = get_settings()
clim = load_climatology(settings.nasa_power_climatology_path)
ctx = CityAssessmentContext(clim, settings.solar)

data = json.loads(settings.buildings_geojson_path.read_text(encoding="utf-8"))
buildings = [geojson_feature_to_geometry(f) for f in data["features"]]
print(f"Loaded {len(buildings)} buildings")

t0 = time.time()
results = [assess_building(b, buildings, ctx) for b in buildings]
elapsed = time.time() - t0
print(f"Assessed {len(results)} buildings in {elapsed:.2f}s ({elapsed/len(results)*1000:.1f} ms/building)")

total_capacity = sum(r.pv.capacity_kwp for r in results)
total_energy = sum(r.pv.annual_energy_kwh for r in results)
total_co2 = sum(r.co2_avoided_kg_per_year for r in results)
total_cost = sum(r.financial.installation_cost_inr for r in results)
total_savings = sum(r.financial.annual_savings_inr for r in results)
scores = [r.suitability.total for r in results]
paybacks = [r.financial.simple_payback_years for r in results if r.financial.simple_payback_years]
shading_factors = [r.shading.annual_avg_factor for r in results]

print(f"\nTotal PV capacity: {total_capacity/1000:.2f} MWp")
print(f"Total annual energy: {total_energy/1000:.0f} MWh/yr")
print(f"Total CO2 avoided: {total_co2/1000:.0f} tonnes/yr")
print(f"Total investment: INR {total_cost/1e7:.2f} Cr")
print(f"Total annual savings: INR {total_savings/1e7:.2f} Cr")
print(f"Suitability score range: {min(scores):.1f} - {max(scores):.1f}, avg {sum(scores)/len(scores):.1f}")
print(f"Payback range: {min(paybacks):.1f} - {max(paybacks):.1f} yrs, avg {sum(paybacks)/len(paybacks):.1f}")
print(f"Shading factor range: {min(shading_factors):.3f} - {max(shading_factors):.3f}, avg {sum(shading_factors)/len(shading_factors):.3f}")

shaded = [r for r in results if r.shading.annual_avg_factor < 0.98]
print(f"\nBuildings with meaningful shading (<0.98 avg factor): {len(shaded)} / {len(results)}")

top5 = sorted(results, key=lambda r: r.suitability.total, reverse=True)[:5]
print("\nTop 5 by suitability:")
for r in top5:
    print(f"  {r.building_id}: score={r.suitability.total:.1f} cap={r.pv.capacity_kwp:.1f}kWp energy={r.pv.annual_energy_kwh/1000:.1f}MWh payback={r.financial.simple_payback_years:.1f}y")
