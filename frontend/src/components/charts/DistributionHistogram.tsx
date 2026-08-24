import { useMemo } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { GRID_COLOR, AXIS_TICK_STYLE, TooltipCard } from "./ChartTooltip";
import { formatNumber } from "@/lib/format";

/** Buckets raw values into a fixed number of equal-width bins. */
function buildHistogram(values: number[], binCount = 10) {
  if (values.length === 0) return [];
  const min = Math.min(...values);
  const max = Math.max(...values);
  const width = (max - min) / binCount || 1;

  const bins = Array.from({ length: binCount }, (_, i) => ({
    from: min + i * width,
    to: min + (i + 1) * width,
    count: 0,
  }));

  for (const v of values) {
    const idx = Math.min(binCount - 1, Math.floor((v - min) / width));
    bins[Math.max(0, idx)].count += 1;
  }
  return bins;
}

export default function DistributionHistogram({
  values,
  color,
  unit,
  binCount = 10,
}: {
  values: number[];
  color: string;
  unit: string;
  binCount?: number;
}) {
  const bins = useMemo(() => buildHistogram(values, binCount), [values, binCount]);

  return (
    <ResponsiveContainer width="100%" height={200}>
      <BarChart data={bins} margin={{ top: 4, right: 8, left: -12, bottom: 0 }} barCategoryGap="10%">
        <CartesianGrid stroke={GRID_COLOR} vertical={false} />
        <XAxis
          dataKey="from"
          tickFormatter={(v: number) => formatNumber(v, 0)}
          tick={AXIS_TICK_STYLE}
          axisLine={{ stroke: GRID_COLOR }}
          tickLine={false}
        />
        <YAxis tick={AXIS_TICK_STYLE} axisLine={false} tickLine={false} width={30} allowDecimals={false} />
        <Tooltip
          cursor={{ fill: "rgba(255,255,255,0.04)" }}
          content={({ active, payload }) => {
            if (!active || !payload?.length) return null;
            const bin = payload[0].payload as { from: number; to: number; count: number };
            return (
              <TooltipCard
                title={`${formatNumber(bin.from, 0)}–${formatNumber(bin.to, 0)} ${unit}`}
                rows={[{ label: "Buildings", value: String(bin.count), color }]}
              />
            );
          }}
        />
        <Bar dataKey="count" fill={color} radius={[3, 3, 0, 0]} maxBarSize={22} />
      </BarChart>
    </ResponsiveContainer>
  );
}
