import { SunMedium } from "lucide-react";
import { useApi } from "@/hooks/useApi";
import { useCity } from "@/hooks/useCityContext";
import { api } from "@/services/api";
import { Loading, ErrorState } from "@/components/ui/Loading";
import { Card, CardHeader } from "@/components/ui/Card";
import DistributionHistogram from "@/components/charts/DistributionHistogram";
import MonthlyBarChart from "@/components/charts/MonthlyBarChart";
import { LAYER_RAMPS } from "@/lib/colorScales";
import { formatNumber } from "@/lib/format";
import type { BuildingProperties, LayerKey } from "@/types/api";

const LAYER_CARDS: { key: LayerKey; field: keyof BuildingProperties; unit: string; midColor: string }[] = [
  { key: "suitability", field: "suitability_total", unit: "score", midColor: "#f59e0b" },
  { key: "capacity", field: "capacity_kwp", unit: "kWp", midColor: "#0ea5e9" },
  { key: "generation", field: "annual_energy_mwh", unit: "MWh/yr", midColor: "#8b5cf6" },
  { key: "co2", field: "co2_avoided_tonnes_per_year", unit: "t CO₂/yr", midColor: "#10b981" },
  { key: "roof_area", field: "usable_roof_area_m2", unit: "m²", midColor: "#14b8a6" },
  { key: "height", field: "height_m", unit: "m", midColor: "#94a3b8" },
];

export default function SolarPotential() {
  const { selectedCity } = useCity();
  const { data: buildingsResp, loading: l1, error } = useApi(
    () => api.listBuildings({ limit: 5000, city: selectedCity }),
    [selectedCity]
  );
  const { data: monthly, loading: l2 } = useApi(() => api.monthlyGeneration(selectedCity), [selectedCity]);
  const { data: summary, loading: l3 } = useApi(() => api.citySummary(selectedCity), [selectedCity]);

  const loading = l1 || l2 || l3;

  if (loading) return <Loading label="Loading solar potential analytics..." />;
  if (error || !buildingsResp) return <ErrorState message={error ?? "Failed to load"} />;

  const features = buildingsResp.features;

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-[1300px] px-8 py-7">
        <div className="mb-1 flex items-center gap-2.5">
          <SunMedium size={18} className="text-brand" />
          <h1 className="text-[19px] font-semibold tracking-tight text-text-primary">
            City-Wide Solar Potential
          </h1>
        </div>
        <p className="mb-6 max-w-2xl text-[14px] text-text-secondary">
          Distribution of every visualization layer across {features.length} buildings, plus seasonal
          generation. For per-building detail, use the 3D City Explorer or Rankings table.
        </p>

        <Card className="mb-5">
          <CardHeader
            title="Seasonal Generation Pattern"
            subtitle={`Total estimated generation by month, city-wide · annual insolation ~${
              summary ? Math.round(summary.total_annual_generation_kwh / summary.total_pv_capacity_kwp) : "–"
            } kWh/kWp/yr`}
          />
          <div className="px-3 pb-4">
            {monthly && (
              <MonthlyBarChart
                data={monthly.months}
                valueKey="total_energy_kwh"
                color="#f59e0b"
                unit="Generation"
                formatValue={(v) => `${formatNumber(v / 1000, 0)} MWh`}
              />
            )}
          </div>
        </Card>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {LAYER_CARDS.map(({ key, field, unit, midColor }) => {
            const values = features.map((f) => f.properties[field] as number);
            const min = Math.min(...values);
            const max = Math.max(...values);
            const avg = values.reduce((a, b) => a + b, 0) / values.length;
            return (
              <Card key={key}>
                <CardHeader
                  title={LAYER_LABELS[key]}
                  subtitle={LAYER_DESCRIPTIONS[key]}
                />
                <div className="flex gap-3 px-5 pt-2 text-[12px]">
                  <StatChip label="Min" value={`${formatNumber(min, 1)} ${unit}`} />
                  <StatChip label="Avg" value={`${formatNumber(avg, 1)} ${unit}`} color={midColor} />
                  <StatChip label="Max" value={`${formatNumber(max, 1)} ${unit}`} />
                </div>
                <div className="px-3 pb-4 pt-1">
                  <DistributionHistogram values={values} color={midColor} unit={unit} binCount={8} />
                </div>
                <div className="flex h-1.5 overflow-hidden rounded-b-xl">
                  {LAYER_RAMPS[key].map((c, i) => (
                    <div key={i} className="flex-1" style={{ background: c }} />
                  ))}
                </div>
              </Card>
            );
          })}
        </div>
      </div>
    </div>
  );
}

function StatChip({ label, value, color }: { label: string; value: string; color?: string }) {
  return (
    <div className="flex-1 rounded-lg bg-white/[0.03] px-2.5 py-1.5">
      <div className="text-[11px] uppercase tracking-wide text-text-muted">{label}</div>
      <div className="mt-0.5 font-mono font-semibold tabular-nums" style={color ? { color } : { color: "#f2f4f7" }}>
        {value}
      </div>
    </div>
  );
}

const LAYER_LABELS: Record<LayerKey, string> = {
  suitability: "Solar Suitability",
  solar: "Solar Suitability",
  capacity: "PV Capacity",
  generation: "Annual Generation",
  co2: "CO₂ Reduction",
  roof_area: "Usable Roof Area",
  height: "Building Height",
};

const LAYER_DESCRIPTIONS: Record<LayerKey, string> = {
  suitability: "0-100 composite score: irradiation, roof availability, shading, generation, economics",
  solar: "0-100 composite score: irradiation, roof availability, shading, generation, economics",
  capacity: "Installable PV capacity from usable roof area × module efficiency × packing factor",
  generation: "Estimated annual energy yield accounting for shading and system losses",
  co2: "Annual CO₂ emissions avoided by displacing grid electricity",
  roof_area: "Usable rooftop area after the configured unusable-area assumption",
  height: "LOD-1 extrusion height used in the 3D city model",
};
