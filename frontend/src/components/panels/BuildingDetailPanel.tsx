import { Building2, MapPin, X } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "@/services/api";
import { useApi } from "@/hooks/useApi";
import type { BuildingFeature } from "@/types/api";
import {
  formatArea,
  formatCo2,
  formatHeight,
  formatInr,
  formatKwh,
  formatKwp,
  formatYears,
  titleCase,
} from "@/lib/format";
import { paybackTier, suitabilityTier } from "@/lib/colorScales";
import { Badge } from "@/components/ui/Badge";
import { Loading } from "@/components/ui/Loading";
import SuitabilityMeter from "@/components/charts/SuitabilityMeter";
import MonthlyBarChart from "@/components/charts/MonthlyBarChart";

function MetricRow({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="flex items-baseline justify-between border-b border-white/5 py-2 last:border-0">
      <span className="text-[13px] text-text-secondary">{label}</span>
      <span className="text-right font-mono text-[13.5px] font-medium tabular-nums text-text-primary">
        {value}
        {hint && <span className="ml-1 text-[11.5px] font-normal text-text-muted">{hint}</span>}
      </span>
    </div>
  );
}

export default function BuildingDetailPanel({
  building,
  onClose,
  showOpenFullPage = true,
}: {
  building: BuildingFeature;
  onClose?: () => void;
  showOpenFullPage?: boolean;
}) {
  const p = building.properties;
  const tier = suitabilityTier(p.suitability_total);
  const payTier = paybackTier(p.simple_payback_years);

  const { data: solar, loading } = useApi(() => api.getBuildingSolar(p.building_id), [p.building_id]);

  return (
    <div className="flex h-full flex-col">
      <div className="flex items-start justify-between gap-3 border-b border-white/8 px-5 py-4">
        <div>
          <div className="flex items-center gap-2">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-brand/12 text-brand">
              <Building2 size={14} />
            </div>
            <h2 className="font-mono text-[16px] font-semibold text-text-primary">{p.building_id}</h2>
          </div>
          <div className="mt-1 flex items-center gap-1.5 text-[13px] text-text-secondary">
            <MapPin size={11} />
            {p.neighborhood} &middot; {titleCase(p.building_type)}
          </div>
        </div>
        <div className="flex items-center gap-2">
          {showOpenFullPage && (
            <Link
              to={`/buildings/${p.building_id}`}
              className="rounded-lg border border-white/10 px-2.5 py-1.5 text-[12px] font-medium text-text-secondary transition-colors hover:bg-white/6 hover:text-text-primary"
            >
              Full report
            </Link>
          )}
          {onClose && (
            <button
              onClick={onClose}
              className="rounded-lg p-1.5 text-text-muted transition-colors hover:bg-white/6 hover:text-text-primary"
            >
              <X size={16} />
            </button>
          )}
        </div>
      </div>

      <div className="flex-1 space-y-5 overflow-y-auto px-5 py-4">
        {/* Suitability hero */}
        <div className="rounded-xl border border-white/8 bg-gradient-to-br from-white/[0.03] to-transparent p-4">
          <div className="flex items-center justify-between">
            <span className="text-[12.5px] font-medium uppercase tracking-wide text-text-muted">
              Solar Suitability
            </span>
            <Badge color={tier.color}>{tier.label}</Badge>
          </div>
          <div className="mt-1.5 flex items-baseline gap-1.5">
            <span className="font-mono text-[33px] font-bold leading-none tracking-tight text-text-primary tabular-nums">
              {p.suitability_total.toFixed(0)}
            </span>
            <span className="text-[14px] text-text-muted">/ 100</span>
          </div>
          <div className="mt-4">
            <SuitabilityMeter breakdown={p.suitability_breakdown} />
          </div>
        </div>

        {/* Physical characteristics */}
        <section>
          <h4 className="mb-1 text-[12px] font-semibold uppercase tracking-wide text-text-muted">
            Building &amp; Roof
          </h4>
          <MetricRow label="Building height" value={formatHeight(p.height_m)} hint={`${p.levels} floors`} />
          <MetricRow label="Roof area (footprint)" value={formatArea(p.footprint_area_m2)} />
          <MetricRow label="Usable roof area" value={formatArea(p.usable_roof_area_m2)} />
          <MetricRow label="Solar irradiation (POA)" value={`${Math.round(p.annual_poa_kwh_m2)} kWh/m²/yr`} />
        </section>

        {/* Solar & energy */}
        <section>
          <h4 className="mb-1 text-[12px] font-semibold uppercase tracking-wide text-text-muted">
            Solar &amp; Energy
          </h4>
          <MetricRow label="PV capacity" value={formatKwp(p.capacity_kwp)} />
          <MetricRow label="Annual energy generation" value={formatKwh(p.annual_energy_kwh)} />
          <MetricRow label="Specific yield" value={`${Math.round(p.specific_yield_kwh_per_kwp)} kWh/kWp/yr`} />
          <MetricRow label="Shading (annual avg.)" value={`${Math.round(p.shading_annual_avg_factor * 100)}% of resource retained`} />
          <MetricRow label="CO₂ reduction" value={formatCo2(p.co2_avoided_kg_per_year)} />
        </section>

        {/* Financial */}
        <section>
          <div className="mb-1 flex items-center justify-between">
            <h4 className="text-[12px] font-semibold uppercase tracking-wide text-text-muted">Financial</h4>
            <Badge color={payTier.color}>{payTier.label} payback</Badge>
          </div>
          <MetricRow label="Estimated installation cost" value={formatInr(p.installation_cost_inr)} />
          <MetricRow label="Estimated annual savings" value={formatInr(p.annual_savings_inr)} />
          <MetricRow label="Estimated payback period" value={formatYears(p.simple_payback_years)} />
        </section>

        {/* Monthly generation */}
        <section>
          <h4 className="mb-2 text-[12px] font-semibold uppercase tracking-wide text-text-muted">
            Monthly Generation
          </h4>
          {loading || !solar ? (
            <div className="flex h-[200px] items-center justify-center">
              <Loading label="Loading solar profile..." />
            </div>
          ) : (
            <>
              <MonthlyBarChart
                data={solar.monthly}
                valueKey="energy_kwh"
                color="#8b5cf6"
                unit="kWh"
                formatValue={(v) => `${Math.round(v / 1000)} MWh`}
              />
              <p className="mt-2 text-[12px] leading-relaxed text-text-muted">{solar.shading_neighbor_note}</p>
            </>
          )}
        </section>
      </div>
    </div>
  );
}
