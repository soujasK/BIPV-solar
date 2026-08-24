import type { SuitabilityBreakdown } from "@/types/api";

const ROWS: { key: keyof SuitabilityBreakdown; label: string; max: number; color: string }[] = [
  { key: "irradiation", label: "Solar Irradiation", max: 40, color: "#f59e0b" },
  { key: "roof_availability", label: "Roof Availability", max: 20, color: "#14b8a6" },
  { key: "shading", label: "Shading", max: 20, color: "#8b5cf6" },
  { key: "generation", label: "Generation", max: 10, color: "#0ea5e9" },
  { key: "economic", label: "Economic Feasibility", max: 10, color: "#10b981" },
];

export default function SuitabilityMeter({ breakdown }: { breakdown: SuitabilityBreakdown }) {
  return (
    <div className="space-y-3">
      {ROWS.map(({ key, label, max, color }) => {
        const value = breakdown[key];
        const pct = Math.max(0, Math.min(100, (value / max) * 100));
        return (
          <div key={key}>
            <div className="mb-1 flex items-center justify-between text-[13px]">
              <span className="text-text-secondary">{label}</span>
              <span className="font-mono tabular-nums text-text-primary">
                {value.toFixed(1)}/{max}
              </span>
            </div>
            <div className="h-1.5 w-full overflow-hidden rounded-full bg-white/6">
              <div
                className="h-full rounded-full transition-[width] duration-500"
                style={{ width: `${pct}%`, background: color }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}
