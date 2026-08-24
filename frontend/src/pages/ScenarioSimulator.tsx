import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Globe2, SlidersHorizontal } from "lucide-react";
import clsx from "clsx";
import { useApi } from "@/hooks/useApi";
import { useCity } from "@/hooks/useCityContext";
import { api } from "@/services/api";
import { Loading, ErrorState } from "@/components/ui/Loading";
import ScenarioCompareChart, { ScenarioLegend } from "@/components/charts/ScenarioCompareChart";
import { formatCo2, formatInr, formatKwh, formatKwp, formatNumber } from "@/lib/format";

const PRESETS = [25, 50, 75, 100];

export default function ScenarioSimulator() {
  const navigate = useNavigate();
  const { selectedCity } = useCity();
  const [adoption, setAdoption] = useState(50);

  const { data: scenario, loading, error } = useApi(
    () => api.runScenario(adoption, 0, selectedCity),
    [adoption, selectedCity]
  );
  const { data: buildingsResp } = useApi(
    () => api.listBuildings({ limit: 5000, city: selectedCity }),
    [selectedCity]
  );

  // Mirrors backend/app/services/scenario.py's selection rule (top-N% by
  // suitability score) so "View in 3D" can highlight the exact same
  // buildings the scenario totals were computed from.
  const adoptedIds = useMemo(() => {
    const features = buildingsResp?.features ?? [];
    if (features.length === 0) return [];
    const ranked = [...features].sort((a, b) => b.properties.suitability_total - a.properties.suitability_total);
    const n = Math.round((ranked.length * adoption) / 100);
    return ranked.slice(0, n).map((f) => f.properties.building_id);
  }, [buildingsResp, adoption]);

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-[1100px] px-8 py-7">
        <div className="mb-1 flex items-center gap-2.5">
          <SlidersHorizontal size={18} className="text-brand" />
          <h1 className="text-[19px] font-semibold tracking-tight text-text-primary">
            PV Adoption Scenario Simulator
          </h1>
        </div>
        <p className="mb-6 max-w-2xl text-[14px] text-text-secondary">
          Model what happens if a share of the city&rsquo;s roofs go solar. Adoption is modelled as the
          top-ranked buildings by solar suitability score being built first; see{" "}
          <a href="/methodology" className="text-brand hover:underline">
            Methodology
          </a>
          .
        </p>

        {/* Adoption control */}
        <div className="rounded-xl border border-white/8 bg-panel p-5">
          <div className="flex items-center justify-between">
            <span className="text-[13px] font-medium text-text-muted">PV Adoption</span>
            <span className="font-mono text-[25px] font-bold text-brand tabular-nums">{adoption}%</span>
          </div>
          <input
            type="range"
            min={0}
            max={100}
            step={5}
            value={adoption}
            onChange={(e) => setAdoption(Number(e.target.value))}
            className="mt-3 w-full accent-[#f5a524]"
          />
          <div className="mt-3 flex gap-2">
            {PRESETS.map((p) => (
              <button
                key={p}
                onClick={() => setAdoption(p)}
                className={clsx(
                  "flex-1 rounded-lg border px-3 py-2 text-[13.5px] font-medium transition-colors",
                  adoption === p
                    ? "border-brand/40 bg-brand/15 text-brand"
                    : "border-white/10 bg-white/5 text-text-secondary hover:bg-white/10"
                )}
              >
                {p}%
              </button>
            ))}
          </div>
        </div>

        {loading && <div className="mt-6"><Loading label="Simulating scenario..." /></div>}
        {error && <div className="mt-6"><ErrorState message={error} /></div>}

        {scenario && !loading && (
          <>
            <div className="mt-7 flex items-center justify-between">
              <div>
                <h2 className="text-[14px] font-semibold text-text-primary">
                  Current Scenario (0% adoption) vs Selected Scenario ({adoption}%)
                </h2>
                <p className="mt-0.5 text-[13px] text-text-secondary">
                  {scenario.selected.buildings_adopted} of {scenario.selected.buildings_total} buildings
                  adopt rooftop solar under this scenario.
                </p>
              </div>
              <ScenarioLegend />
            </div>

            <div className="mt-4 grid grid-cols-1 gap-3.5 sm:grid-cols-2">
              <ScenarioCompareChart
                label="Total PV Capacity"
                unit="kWp"
                baseline={scenario.baseline.total_pv_capacity_kwp}
                selected={scenario.selected.total_pv_capacity_kwp}
                formatValue={(v) => formatKwp(v)}
              />
              <ScenarioCompareChart
                label="Annual Generation"
                unit="kWh/yr"
                baseline={scenario.baseline.total_annual_generation_kwh}
                selected={scenario.selected.total_annual_generation_kwh}
                formatValue={(v) => formatKwh(v)}
              />
              <ScenarioCompareChart
                label="CO₂ Reduction"
                unit="kg/yr"
                baseline={scenario.baseline.total_co2_avoided_kg_per_year}
                selected={scenario.selected.total_co2_avoided_kg_per_year}
                formatValue={(v) => formatCo2(v)}
              />
              <ScenarioCompareChart
                label="Estimated Investment"
                unit="INR"
                baseline={scenario.baseline.total_investment_inr}
                selected={scenario.selected.total_investment_inr}
                formatValue={(v) => formatInr(v)}
              />
              <ScenarioCompareChart
                label="Estimated Annual Savings"
                unit="INR/yr"
                baseline={scenario.baseline.total_annual_savings_inr}
                selected={scenario.selected.total_annual_savings_inr}
                formatValue={(v) => formatInr(v)}
              />
              <div className="flex flex-col justify-center rounded-xl border border-dashed border-white/12 p-4 text-center">
                <span className="text-[12.5px] text-text-muted">Buildings adopting solar</span>
                <span className="mt-1 font-mono text-[23px] font-bold text-text-primary tabular-nums">
                  {formatNumber(scenario.selected.buildings_adopted)}
                </span>
              </div>
            </div>

            <button
              onClick={() => navigate("/", { state: { highlightBuildingIds: adoptedIds, focusLabel: `${adoption}% adoption scenario` } })}
              className="mt-6 flex items-center gap-2 rounded-xl bg-brand px-4 py-2.5 text-[14px] font-semibold text-[#1a1204] transition-colors hover:bg-brand-hover"
            >
              <Globe2 size={15} />
              View adopted buildings in 3D City
            </button>
          </>
        )}
      </div>
    </div>
  );
}
