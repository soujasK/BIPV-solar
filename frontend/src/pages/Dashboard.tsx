import { Link } from "react-router-dom";
import {
  Building2,
  Zap,
  Leaf,
  Wallet,
  TrendingUp,
  SquareStack,
  Globe2,
  ArrowRight,
} from "lucide-react";
import { useApi } from "@/hooks/useApi";
import { useCity } from "@/hooks/useCityContext";
import { api } from "@/services/api";
import { ErrorState } from "@/components/ui/Loading";
import { DashboardSkeleton } from "@/components/ui/Skeleton";
import { Card, CardHeader } from "@/components/ui/Card";
import { StatTile } from "@/components/ui/StatTile";
import LiveConditions from "@/components/panels/LiveConditions";
import DistributionHistogram from "@/components/charts/DistributionHistogram";
import NeighborhoodBarChart from "@/components/charts/NeighborhoodBarChart";
import TopBuildingsChart from "@/components/charts/TopBuildingsChart";
import MonthlyBarChart from "@/components/charts/MonthlyBarChart";
import { formatArea, formatCo2, formatInr, formatKwh, formatKwp, formatNumber } from "@/lib/format";

export default function Dashboard() {
  const { selectedCity, cities } = useCity();

  const { data: summary, loading: l1, error: e1 } = useApi(() => api.citySummary(selectedCity), [selectedCity]);
  const { data: neighborhoods, loading: l2 } = useApi(() => api.neighborhoods(selectedCity), [selectedCity]);
  const { data: buildings, loading: l3 } = useApi(
    () => api.listBuildings({ limit: 5000, city: selectedCity }),
    [selectedCity]
  );
  const { data: monthly, loading: l4 } = useApi(() => api.monthlyGeneration(selectedCity), [selectedCity]);
  const { data: topGen, loading: l5 } = useApi(
    () => api.rankings({ sort_by: "generation", limit: 8, city: selectedCity }),
    [selectedCity]
  );
  // Always nationwide, regardless of the selector -- this is the
  // cross-state comparison chart, shown when viewing "All India".
  const { data: cityComparison, loading: l6 } = useApi(() => api.cityComparison(), []);

  const loading = l1 || l2 || l3 || l4 || l5 || (!selectedCity && l6);

  if (loading) return <DashboardSkeleton />;
  if (e1 || !summary) return <ErrorState message={e1 ?? "Failed to load city summary"} />;

  const features = buildings?.features ?? [];
  const isNationwide = !selectedCity;

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-[1400px] px-8 py-7">
        <div className="mb-6 flex items-start justify-between gap-4">
          <div>
            <h1 className="text-[21px] font-semibold tracking-tight text-text-primary">
              {summary.city.name} &middot; Rooftop Solar Intelligence
            </h1>
            <p className="mt-1 text-[14px] text-text-secondary">
              {isNationwide
                ? `Aggregated across ${cities.length} states/cities, ${summary.total_buildings} LOD-1 buildings.`
                : `City-wide BIPV potential across ${summary.total_buildings} LOD-1 buildings.`}{" "}
              All figures are model estimates from documented assumptions;{" "}
              <Link to="/methodology" className="text-brand hover:underline">
                see Methodology
              </Link>
              .
            </p>
          </div>
          <Link
            to="/"
            className="flex shrink-0 items-center gap-2 rounded-xl bg-brand px-4 py-2.5 text-[14px] font-semibold text-[#1a1204] transition-colors hover:bg-brand-hover"
          >
            <Globe2 size={15} />
            Open 3D City Explorer
            <ArrowRight size={14} />
          </Link>
        </div>

        {selectedCity && (
          <div className="mb-3.5">
            <LiveConditions cityCode={selectedCity} />
          </div>
        )}

        {/* KPI grid */}
        <div className="grid grid-cols-2 gap-3.5 md:grid-cols-3 lg:grid-cols-5">
          <StatTile
            label="Total Buildings"
            value={formatNumber(summary.total_buildings)}
            sub={`${summary.analyzed_buildings} analyzed`}
            icon={Building2}
            accent="neutral"
          />
          <StatTile
            label="Usable Roof Area"
            value={formatArea(summary.total_usable_roof_area_m2)}
            sub={`of ${formatArea(summary.total_roof_area_m2)} total`}
            icon={SquareStack}
            accent="neutral"
          />
          <StatTile
            label="Total PV Capacity"
            value={formatKwp(summary.total_pv_capacity_kwp)}
            icon={Zap}
            accent="brand"
          />
          <StatTile
            label="Annual Generation"
            value={formatKwh(summary.total_annual_generation_kwh)}
            icon={TrendingUp}
            accent="brand"
          />
          <StatTile
            label="CO₂ Reduction"
            value={formatCo2(summary.total_co2_avoided_kg_per_year)}
            sub="per year"
            icon={Leaf}
            accent="accent"
          />
          <StatTile
            label="Estimated Investment"
            value={formatInr(summary.total_investment_inr)}
            icon={Wallet}
            accent="neutral"
          />
          <StatTile
            label="Estimated Annual Savings"
            value={formatInr(summary.total_annual_savings_inr)}
            icon={Wallet}
            accent="accent"
          />
          <StatTile
            label="Avg. Suitability Score"
            value={`${summary.avg_suitability_score.toFixed(0)}/100`}
            accent="brand"
          />
          <StatTile
            label="Avg. Payback"
            value={summary.avg_payback_years ? `${summary.avg_payback_years.toFixed(1)} yrs` : "N/A"}
            accent="neutral"
          />
          <StatTile
            label="Total Roof Area"
            value={formatArea(summary.total_roof_area_m2)}
            accent="neutral"
          />
        </div>

        {/* Charts */}
        <div className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
          <Card>
            <CardHeader title="Solar Suitability Distribution" subtitle="Number of buildings by score band" />
            <div className="px-3 pb-4">
              <DistributionHistogram
                values={features.map((f) => f.properties.suitability_total)}
                color="#f59e0b"
                unit="score"
              />
            </div>
          </Card>

          <Card>
            <CardHeader title="PV Capacity Distribution" subtitle="Number of buildings by installable capacity" />
            <div className="px-3 pb-4">
              <DistributionHistogram
                values={features.map((f) => f.properties.capacity_kwp)}
                color="#0ea5e9"
                unit="kWp"
              />
            </div>
          </Card>

          <Card>
            <CardHeader
              title={isNationwide ? "Nationwide Monthly Generation" : "City-Wide Monthly Generation"}
              subtitle="Seasonal variation across all buildings"
            />
            <div className="px-3 pb-4">
              {monthly && (
                <MonthlyBarChart
                  data={monthly.months}
                  valueKey="total_energy_kwh"
                  color="#8b5cf6"
                  unit="Generation"
                  formatValue={(v) => `${formatNumber(v / 1000, 0)} MWh`}
                />
              )}
            </div>
          </Card>

          {isNationwide ? (
            <Card>
              <CardHeader
                title="State/City Comparison"
                subtitle="Total PV capacity by city, each assessed against its own real solar climatology"
              />
              <div className="px-3 pb-4">
                {cityComparison && (
                  <NeighborhoodBarChart
                    data={cityComparison.cities}
                    nameKey="city"
                    valueKey="total_pv_capacity_kwp"
                    unit="kWp"
                    formatValue={(v) => formatKwp(v)}
                  />
                )}
              </div>
            </Card>
          ) : (
            <Card>
              <CardHeader title="Neighborhood Comparison" subtitle="Total PV capacity by neighborhood" />
              <div className="px-3 pb-4">
                {neighborhoods && (
                  <NeighborhoodBarChart
                    data={neighborhoods.neighborhoods}
                    nameKey="neighborhood"
                    valueKey="total_pv_capacity_kwp"
                    unit="kWp"
                    formatValue={(v) => formatKwp(v)}
                  />
                )}
              </div>
            </Card>
          )}

          <Card>
            <CardHeader
              title={isNationwide ? "CO₂ Reduction by State/City" : "CO₂ Reduction by Neighborhood"}
              subtitle="Estimated annual avoided emissions"
            />
            <div className="px-3 pb-4">
              {isNationwide
                ? cityComparison && (
                    <NeighborhoodBarChart
                      data={cityComparison.cities}
                      nameKey="city"
                      valueKey="total_co2_avoided_kg_per_year"
                      unit="kg CO₂"
                      formatValue={(v) => formatCo2(v)}
                    />
                  )
                : neighborhoods && (
                    <NeighborhoodBarChart
                      data={neighborhoods.neighborhoods}
                      nameKey="neighborhood"
                      valueKey="total_co2_avoided_kg_per_year"
                      unit="kg CO₂"
                      formatValue={(v) => formatCo2(v)}
                    />
                  )}
            </div>
          </Card>

          <Card>
            <CardHeader title="Top Buildings by Annual Generation" subtitle="Highest estimated energy yield" />
            <div className="px-3 pb-4">
              {topGen && (
                <TopBuildingsChart
                  buildings={topGen.results}
                  valueKey="annual_energy_mwh"
                  unit="MWh/yr"
                  color="#8b5cf6"
                  formatValue={(v) => `${formatNumber(v, 0)} MWh`}
                />
              )}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
