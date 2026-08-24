import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Wallet, Zap, Leaf, TrendingUp, Globe2, Loader2 } from "lucide-react";
import clsx from "clsx";
import { api } from "@/services/api";
import { useCity } from "@/hooks/useCityContext";
import type { OptimizationObjective, OptimizationResponse } from "@/types/api";
import { StatTile } from "@/components/ui/StatTile";
import { formatCo2, formatInr, formatKwh, formatKwp, formatPct } from "@/lib/format";

const OBJECTIVES: { key: OptimizationObjective; label: string; description: string; icon: typeof Zap }[] = [
  { key: "energy", label: "Maximum Energy", description: "Maximize total annual kWh generated", icon: Zap },
  { key: "co2", label: "Maximum CO₂ Reduction", description: "Maximize annual emissions avoided", icon: Leaf },
  { key: "economic", label: "Maximum Economic Return", description: "Maximize annual rupee savings per rupee invested", icon: TrendingUp },
];

export default function Optimization() {
  const navigate = useNavigate();
  const { selectedCity, cities } = useCity();
  const [budgetCr, setBudgetCr] = useState(5);
  const [objective, setObjective] = useState<OptimizationObjective>("energy");
  const [result, setResult] = useState<OptimizationResponse | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Clear a stale result from a previous scope when the city selector
  // changes -- otherwise the totals on screen would silently stop
  // matching the "Scope: ..." label above.
  useEffect(() => {
    setResult(null);
  }, [selectedCity]);

  async function runOptimization() {
    setRunning(true);
    setError(null);
    try {
      const res = await api.runOptimization(budgetCr * 1e7, objective, selectedCity);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Optimization failed");
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-[1000px] px-8 py-7">
        <div className="mb-1 flex items-center gap-2.5">
          <Wallet size={18} className="text-brand" />
          <h1 className="text-[19px] font-semibold tracking-tight text-text-primary">Budget Optimization</h1>
        </div>
        <p className="mb-6 max-w-2xl text-[14px] text-text-secondary">
          Given a fixed budget, select the set of buildings that maximizes your chosen objective. Uses
          a greedy, value-density algorithm over the candidate buildings;{" "}
          <a href="/methodology" className="text-brand hover:underline">
            see Methodology
          </a>{" "}
          for the algorithm and its tradeoffs. Scope:{" "}
          <span className="text-text-primary">
            {selectedCity ? cities.find((c) => c.code === selectedCity)?.name ?? selectedCity : `All India (${cities.length} states)`}
          </span>{" "}
          (change this from the selector in the sidebar).
        </p>

        <div className="rounded-xl border border-white/8 bg-panel p-5">
          <label className="block">
            <span className="mb-1.5 block text-[13px] font-medium text-text-muted">Available Budget</span>
            <div className="flex items-center gap-2">
              <span className="text-[21px] font-semibold text-text-primary">₹</span>
              <input
                type="number"
                min={0.1}
                step={0.5}
                value={budgetCr}
                onChange={(e) => setBudgetCr(Math.max(0, Number(e.target.value)))}
                className="w-32 rounded-lg border border-white/10 bg-white/5 px-3 py-2 font-mono text-[19px] font-semibold text-text-primary focus:border-brand/50 focus:outline-none"
              />
              <span className="text-[15px] text-text-secondary">Crore</span>
            </div>
          </label>

          <div className="mt-5">
            <span className="mb-2 block text-[13px] font-medium text-text-muted">Optimization Objective</span>
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
              {OBJECTIVES.map(({ key, label, description, icon: Icon }) => (
                <button
                  key={key}
                  onClick={() => setObjective(key)}
                  className={clsx(
                    "rounded-xl border p-3.5 text-left transition-colors",
                    objective === key
                      ? "border-brand/40 bg-brand/10"
                      : "border-white/10 bg-white/[0.03] hover:bg-white/[0.06]"
                  )}
                >
                  <Icon size={16} className={objective === key ? "text-brand" : "text-text-secondary"} />
                  <div className={clsx("mt-2 text-[13.5px] font-semibold", objective === key ? "text-brand" : "text-text-primary")}>
                    {label}
                  </div>
                  <div className="mt-0.5 text-[12px] leading-relaxed text-text-muted">{description}</div>
                </button>
              ))}
            </div>
          </div>

          <button
            onClick={runOptimization}
            disabled={running}
            className="mt-5 flex items-center gap-2 rounded-xl bg-brand px-5 py-2.5 text-[14px] font-semibold text-[#1a1204] transition-colors hover:bg-brand-hover disabled:opacity-60"
          >
            {running ? <Loader2 size={15} className="animate-spin" /> : <Wallet size={15} />}
            Run Optimization
          </button>
        </div>

        {error && <p className="mt-4 text-[13.5px] text-status-critical">{error}</p>}

        {result && (
          <div className="mt-7 animate-fade-in">
            <div className="mb-3 flex items-baseline justify-between">
              <h2 className="text-[14px] font-semibold text-text-primary">
                Selected {result.buildings_selected} of {result.buildings_considered} buildings
              </h2>
              <span className="text-[13px] text-text-secondary">
                Budget utilization: <span className="font-mono text-brand">{formatPct(result.budget_utilization_pct, 1)}</span>
              </span>
            </div>

            <div className="grid grid-cols-2 gap-3.5 sm:grid-cols-3">
              <StatTile label="Selected Buildings" value={result.buildings_selected} icon={Wallet} accent="neutral" />
              <StatTile label="Total Investment" value={formatInr(result.total_investment_inr)} icon={Wallet} accent="neutral" />
              <StatTile label="Total PV Capacity" value={formatKwp(result.total_capacity_kwp)} icon={Zap} accent="brand" />
              <StatTile label="Annual Generation" value={formatKwh(result.total_annual_energy_kwh)} icon={TrendingUp} accent="brand" />
              <StatTile label="CO₂ Reduction" value={formatCo2(result.total_co2_avoided_kg_per_year)} icon={Leaf} accent="accent" />
              <StatTile label="Annual Savings" value={formatInr(result.total_annual_savings_inr)} icon={Wallet} accent="accent" />
            </div>

            <button
              onClick={() =>
                navigate("/", {
                  state: {
                    highlightBuildingIds: result.selected_building_ids,
                    focusLabel: `₹${budgetCr} Cr budget · ${OBJECTIVES.find((o) => o.key === objective)?.label}`,
                  },
                })
              }
              className="mt-6 flex items-center gap-2 rounded-xl bg-brand px-4 py-2.5 text-[14px] font-semibold text-[#1a1204] transition-colors hover:bg-brand-hover"
            >
              <Globe2 size={15} />
              View selected buildings in 3D City
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
