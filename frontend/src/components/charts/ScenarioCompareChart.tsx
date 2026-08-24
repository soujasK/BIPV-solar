import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { TooltipCard } from "./ChartTooltip";
import { CATEGORICAL_COLORS } from "@/lib/colorScales";

const BASELINE_COLOR = CATEGORICAL_COLORS[0]; // blue
const SELECTED_COLOR = CATEGORICAL_COLORS[1]; // orange

export function ScenarioLegend() {
  return (
    <div className="flex items-center gap-4 text-[12.5px] text-text-secondary">
      <span className="flex items-center gap-1.5">
        <span className="h-2 w-2 rounded-full" style={{ background: BASELINE_COLOR }} />
        Baseline
      </span>
      <span className="flex items-center gap-1.5">
        <span className="h-2 w-2 rounded-full" style={{ background: SELECTED_COLOR }} />
        Selected scenario
      </span>
    </div>
  );
}

export default function ScenarioCompareChart({
  label,
  unit,
  baseline,
  selected,
  formatValue,
}: {
  label: string;
  unit: string;
  baseline: number;
  selected: number;
  formatValue: (v: number) => string;
}) {
  const data = [
    { name: "Baseline", value: baseline },
    { name: "Selected", value: selected },
  ];

  return (
    <div className="rounded-xl border border-white/8 bg-panel p-4">
      <div className="mb-2 flex items-baseline justify-between">
        <span className="text-[12.5px] font-medium text-text-muted">{label}</span>
        <span className="font-mono text-[12px] text-text-secondary">{unit}</span>
      </div>
      <ResponsiveContainer width="100%" height={90}>
        <BarChart data={data} layout="vertical" margin={{ top: 0, right: 16, left: 0, bottom: 0 }}>
          <XAxis type="number" hide />
          <YAxis type="category" dataKey="name" hide />
          <Tooltip
            cursor={{ fill: "rgba(255,255,255,0.04)" }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const row = payload[0].payload as { name: string; value: number };
              const color = row.name === "Baseline" ? BASELINE_COLOR : SELECTED_COLOR;
              return <TooltipCard title={row.name} rows={[{ label, value: formatValue(row.value), color }]} />;
            }}
          />
          <Bar
            dataKey="value"
            radius={[0, 4, 4, 0]}
            maxBarSize={22}
            label={{
              position: "right",
              fill: "#97a1b3",
              fontSize: 11,
              formatter: (value: unknown) => formatValue(Number(value)),
            }}
          >
            <Cell fill={BASELINE_COLOR} />
            <Cell fill={SELECTED_COLOR} />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
