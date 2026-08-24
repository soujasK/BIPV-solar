import { Filter, RotateCcw } from "lucide-react";
import type { BuildingFilters } from "@/types/api";
import { titleCase } from "@/lib/format";

const BUILDING_TYPES = ["residential_low", "residential_mid", "commercial", "institutional"];

export default function FilterPanel({
  filters,
  onChange,
  neighborhoods,
  compact = false,
}: {
  filters: BuildingFilters;
  onChange: (filters: BuildingFilters) => void;
  neighborhoods: string[];
  compact?: boolean;
}) {
  const set = <K extends keyof BuildingFilters>(key: K, value: BuildingFilters[K]) =>
    onChange({ ...filters, [key]: value || undefined });

  const activeCount = Object.values(filters).filter((v) => v !== undefined && v !== "").length;

  return (
    <div className={compact ? "space-y-3" : "space-y-4"}>
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1.5 text-[13px] font-semibold text-text-primary">
          <Filter size={13} />
          Filters
          {activeCount > 0 && (
            <span className="rounded-full bg-brand/15 px-1.5 py-0.5 text-[11px] text-brand">
              {activeCount}
            </span>
          )}
        </div>
        {activeCount > 0 && (
          <button
            onClick={() => onChange({})}
            className="flex items-center gap-1 text-[12px] text-text-muted hover:text-text-primary"
          >
            <RotateCcw size={11} /> Reset
          </button>
        )}
      </div>

      <FieldSelect
        label="Neighborhood"
        value={filters.neighborhood ?? ""}
        onChange={(v) => set("neighborhood", v)}
        options={[{ value: "", label: "All neighborhoods" }, ...neighborhoods.map((n) => ({ value: n, label: n }))]}
      />

      <FieldSelect
        label="Building type"
        value={filters.building_type ?? ""}
        onChange={(v) => set("building_type", v)}
        options={[
          { value: "", label: "All types" },
          ...BUILDING_TYPES.map((t) => ({ value: t, label: titleCase(t) })),
        ]}
      />

      <FieldNumber
        label="Min. suitability score"
        value={filters.min_suitability}
        onChange={(v) => set("min_suitability", v)}
        placeholder="0-100"
        max={100}
      />

      <FieldNumber
        label="Min. PV capacity (kWp)"
        value={filters.min_capacity_kwp}
        onChange={(v) => set("min_capacity_kwp", v)}
        placeholder="e.g. 20"
      />

      <FieldNumber
        label="Max. payback (years)"
        value={filters.max_payback_years}
        onChange={(v) => set("max_payback_years", v)}
        placeholder="e.g. 6"
      />
    </div>
  );
}

function FieldSelect({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  options: { value: string; label: string }[];
}) {
  return (
    <label className="block">
      <span className="mb-1 block text-[12px] font-medium text-text-muted">{label}</span>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="w-full rounded-lg border border-white/10 bg-white/5 px-2.5 py-1.5 text-[13px] text-text-primary focus:border-brand/50 focus:outline-none"
      >
        {options.map((o) => (
          <option key={o.value} value={o.value} className="bg-panel-elevated">
            {o.label}
          </option>
        ))}
      </select>
    </label>
  );
}

function FieldNumber({
  label,
  value,
  onChange,
  placeholder,
  max,
}: {
  label: string;
  value?: number;
  onChange: (v: number | undefined) => void;
  placeholder?: string;
  max?: number;
}) {
  return (
    <label className="block">
      <span className="mb-1 block text-[12px] font-medium text-text-muted">{label}</span>
      <input
        type="number"
        value={value ?? ""}
        max={max}
        placeholder={placeholder}
        onChange={(e) => onChange(e.target.value === "" ? undefined : Number(e.target.value))}
        className="w-full rounded-lg border border-white/10 bg-white/5 px-2.5 py-1.5 text-[13px] text-text-primary placeholder:text-text-muted focus:border-brand/50 focus:outline-none"
      />
    </label>
  );
}

