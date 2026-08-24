import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { GRID_COLOR, AXIS_TICK_STYLE, TooltipCard } from "./ChartTooltip";
import { categoricalColor } from "@/lib/colorScales";
import { formatNumber } from "@/lib/format";

/** Works for both NeighborhoodRow (nameKey="neighborhood") and
 * CityComparisonRow (nameKey="city") -- both share the same
 * "one named region -> a handful of totals" shape. `nameKey`/`valueKey`
 * are plain strings (not `keyof T`) since Recharts' own generic `dataKey`
 * typing is stricter than useful here for a genuinely reusable component. */
export default function NeighborhoodBarChart<T extends object>({
  data,
  nameKey,
  valueKey,
  unit,
  formatValue,
}: {
  data: T[];
  nameKey: string;
  valueKey: string;
  unit: string;
  formatValue?: (v: number) => string;
}) {
  const fmt = formatValue ?? ((v: number) => formatNumber(v, 0));
  const rows = data as unknown as Record<string, unknown>[];

  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={rows} layout="vertical" margin={{ top: 4, right: 20, left: 4, bottom: 0 }}>
        <CartesianGrid stroke={GRID_COLOR} horizontal={false} />
        <XAxis type="number" tick={AXIS_TICK_STYLE} axisLine={false} tickLine={false} tickFormatter={fmt} />
        <YAxis
          type="category"
          dataKey={nameKey}
          tick={AXIS_TICK_STYLE}
          axisLine={false}
          tickLine={false}
          width={110}
        />
        <Tooltip
          cursor={{ fill: "rgba(255,255,255,0.04)" }}
          content={({ active, payload }) => {
            if (!active || !payload?.length) return null;
            const row = payload[0].payload as Record<string, unknown>;
            const idx = rows.findIndex((d) => d[nameKey] === row[nameKey]);
            return (
              <TooltipCard
                title={String(row[nameKey])}
                rows={[{ label: unit, value: fmt(row[valueKey] as number), color: categoricalColor(idx) }]}
              />
            );
          }}
        />
        <Bar dataKey={valueKey} radius={[0, 4, 4, 0]} maxBarSize={20}>
          {rows.map((entry, i) => (
            <Cell key={String(entry[nameKey])} fill={categoricalColor(i)} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
