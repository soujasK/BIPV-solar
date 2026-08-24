import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { GRID_COLOR, AXIS_TICK_STYLE, TooltipCard } from "./ChartTooltip";
import { formatNumber } from "@/lib/format";

const MONTH_LABELS: Record<string, string> = {
  JAN: "Jan", FEB: "Feb", MAR: "Mar", APR: "Apr", MAY: "May", JUN: "Jun",
  JUL: "Jul", AUG: "Aug", SEP: "Sep", OCT: "Oct", NOV: "Nov", DEC: "Dec",
};

export default function MonthlyBarChart<T extends { month: string }>({
  data,
  valueKey,
  color,
  unit,
  formatValue,
}: {
  data: T[];
  valueKey: string;
  color: string;
  unit: string;
  formatValue?: (v: number) => string;
}) {
  const fmt = formatValue ?? ((v: number) => formatNumber(v, 0));

  return (
    <ResponsiveContainer width="100%" height={200}>
      <BarChart data={data} margin={{ top: 4, right: 8, left: -12, bottom: 0 }} barCategoryGap="28%">
        <CartesianGrid stroke={GRID_COLOR} vertical={false} />
        <XAxis
          dataKey="month"
          tickFormatter={(m: string) => MONTH_LABELS[m] ?? m}
          tick={AXIS_TICK_STYLE}
          axisLine={{ stroke: GRID_COLOR }}
          tickLine={false}
        />
        <YAxis
          tick={AXIS_TICK_STYLE}
          axisLine={false}
          tickLine={false}
          width={44}
          tickFormatter={(v: number) => fmt(v)}
        />
        <Tooltip
          cursor={{ fill: "rgba(255,255,255,0.04)" }}
          content={({ active, payload, label }) => {
            if (!active || !payload?.length) return null;
            const value = payload[0].value as number;
            return (
              <TooltipCard
                title={MONTH_LABELS[label as string] ?? String(label)}
                rows={[{ label: unit, value: fmt(value), color }]}
              />
            );
          }}
        />
        <Bar dataKey={valueKey} fill={color} radius={[4, 4, 0, 0]} maxBarSize={24} />
      </BarChart>
    </ResponsiveContainer>
  );
}
