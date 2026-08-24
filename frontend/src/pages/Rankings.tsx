import { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowDown, ArrowUp, ListOrdered } from "lucide-react";
import clsx from "clsx";
import { useApi } from "@/hooks/useApi";
import { useCity } from "@/hooks/useCityContext";
import { api } from "@/services/api";
import { ErrorState } from "@/components/ui/Loading";
import { TableSkeleton } from "@/components/ui/Skeleton";
import FilterPanel from "@/components/panels/FilterPanel";
import { Badge } from "@/components/ui/Badge";
import { formatInr, formatKwh, formatKwp, formatYears, titleCase } from "@/lib/format";
import { suitabilityTier } from "@/lib/colorScales";
import type { BuildingFilters } from "@/types/api";

type SortKey = "suitability" | "capacity" | "generation" | "co2" | "payback" | "savings";

const COLUMNS: { key: SortKey | "rank" | "building" | "neighborhood" | "cost"; label: string; sortable: boolean; defaultDesc?: boolean }[] = [
  { key: "rank", label: "Rank", sortable: false },
  { key: "building", label: "Building", sortable: false },
  { key: "neighborhood", label: "Neighborhood", sortable: false },
  { key: "capacity", label: "PV Capacity", sortable: true, defaultDesc: true },
  { key: "generation", label: "Annual Generation", sortable: true, defaultDesc: true },
  { key: "co2", label: "CO₂ Reduction", sortable: true, defaultDesc: true },
  { key: "cost", label: "Est. Cost", sortable: false },
  { key: "savings", label: "Annual Savings", sortable: true, defaultDesc: true },
  { key: "payback", label: "Payback", sortable: true, defaultDesc: false },
  { key: "suitability", label: "Suitability", sortable: true, defaultDesc: true },
];

export default function Rankings() {
  const navigate = useNavigate();
  const { selectedCity } = useCity();
  const [filters, setFilters] = useState<BuildingFilters>({});
  const [sortBy, setSortBy] = useState<SortKey>("suitability");
  const [sortDesc, setSortDesc] = useState(true);

  const { data, loading, error } = useApi(
    () =>
      api.rankings({
        ...filters,
        city: selectedCity,
        sort_by: sortBy,
        sort_desc: sortDesc,
        limit: 200,
      }),
    [filters, selectedCity, sortBy, sortDesc]
  );

  const { data: neighborhoodsResp } = useApi(() => api.neighborhoods(selectedCity), [selectedCity]);
  const neighborhoods = useMemo(
    () => neighborhoodsResp?.neighborhoods.map((n) => n.neighborhood) ?? [],
    [neighborhoodsResp]
  );

  function toggleSort(key: SortKey, defaultDesc: boolean) {
    if (sortBy === key) {
      setSortDesc((d) => !d);
    } else {
      setSortBy(key);
      setSortDesc(defaultDesc);
    }
  }

  return (
    <div className="flex h-full">
      <aside className="w-[260px] shrink-0 overflow-y-auto border-r border-white/8 px-5 py-6">
        <FilterPanel filters={filters} onChange={setFilters} neighborhoods={neighborhoods} />
      </aside>

      <div className="flex-1 overflow-y-auto">
        <div className="mx-auto max-w-[1200px] px-7 py-6">
          <div className="mb-4 flex items-center gap-2.5">
            <ListOrdered size={18} className="text-brand" />
            <h1 className="text-[19px] font-semibold tracking-tight text-text-primary">Building Ranking</h1>
            {data && <span className="text-[14px] text-text-muted">({data.total} matching)</span>}
          </div>

          {loading && <TableSkeleton />}
          {error && <ErrorState message={error} />}

          {data && !loading && (
            <div className="overflow-x-auto rounded-xl border border-white/8">
              <table className="w-full min-w-[980px] border-collapse text-[13.5px]">
                <thead>
                  <tr className="border-b border-white/8 bg-white/[0.03] text-left">
                    {COLUMNS.map((col) => (
                      <th
                        key={col.key}
                        className={clsx(
                          "px-4 py-2.5 text-[12px] font-semibold uppercase tracking-wide text-text-muted",
                          col.sortable && "cursor-pointer select-none hover:text-text-primary"
                        )}
                        onClick={
                          col.sortable ? () => toggleSort(col.key as SortKey, col.defaultDesc ?? true) : undefined
                        }
                      >
                        <span className="flex items-center gap-1">
                          {col.label}
                          {col.sortable && sortBy === col.key && (
                            sortDesc ? <ArrowDown size={11} /> : <ArrowUp size={11} />
                          )}
                        </span>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.results.map((row) => {
                    const tier = suitabilityTier(row.suitability_total);
                    return (
                      <tr
                        key={row.building_id}
                        onClick={() => navigate(`/buildings/${row.building_id}`)}
                        className="cursor-pointer border-b border-white/5 transition-colors last:border-0 hover:bg-white/[0.03]"
                      >
                        <td className="px-4 py-2.5 font-mono text-text-muted">#{row.rank}</td>
                        <td className="px-4 py-2.5 font-mono font-medium text-text-primary">{row.building_id}</td>
                        <td className="px-4 py-2.5 text-text-secondary">
                          {selectedCity ? row.neighborhood : `${row.city} · ${row.neighborhood}`}
                          <span className="ml-1.5 text-[11.5px] text-text-muted">
                            {titleCase(row.building_type)}
                          </span>
                        </td>
                        <td className="px-4 py-2.5 font-mono tabular-nums text-text-primary">
                          {formatKwp(row.capacity_kwp)}
                        </td>
                        <td className="px-4 py-2.5 font-mono tabular-nums text-text-primary">
                          {formatKwh(row.annual_energy_kwh)}
                        </td>
                        <td className="px-4 py-2.5 font-mono tabular-nums text-text-primary">
                          {(row.co2_avoided_tonnes_per_year).toFixed(1)} t/yr
                        </td>
                        <td className="px-4 py-2.5 font-mono tabular-nums text-text-secondary">
                          {formatInr(row.installation_cost_inr)}
                        </td>
                        <td className="px-4 py-2.5 font-mono tabular-nums text-text-secondary">
                          {formatInr(row.annual_savings_inr)}
                        </td>
                        <td className="px-4 py-2.5 font-mono tabular-nums text-text-primary">
                          {formatYears(row.simple_payback_years)}
                        </td>
                        <td className="px-4 py-2.5">
                          <Badge color={tier.color}>{row.suitability_total.toFixed(0)}/100</Badge>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              {data.results.length === 0 && (
                <div className="px-4 py-10 text-center text-[14px] text-text-muted">
                  No buildings match the current filters.
                </div>
              )}
            </div>
          )}
          <p className="mt-3 text-[12px] text-text-muted">
            Click any row to open its full building report. Figures are model estimates; see{" "}
            <Link to="/methodology" className="text-brand hover:underline">
              Methodology
            </Link>{" "}
            for assumptions.
          </p>
        </div>
      </div>
    </div>
  );
}
