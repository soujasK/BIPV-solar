import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { GRID_COLOR, AXIS_TICK_STYLE, TooltipCard } from "./ChartTooltip";
import { formatNumber } from "@/lib/format";
import type { BuildingProperties } from "@/types/api";

export default function TopBuildingsChart({
  buildings,
  valueKey,
  unit,
  color,
  formatValue,
  onSelect,
}: {
  buildings: BuildingProperties[];
  valueKey: keyof BuildingProperties;
  unit: string;
  color: string;
  formatValue?: (v: number) => string;
  onSelect?: (buildingId: string) => void;
}) {
  const fmt = formatValue ?? ((v: number) => formatNumber(v, 0));

  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart
        data={buildings}
        layout="vertical"
        margin={{ top: 4, right: 28, left: 4, bottom: 0 }}
      >
        <CartesianGrid stroke={GRID_COLOR} horizontal={false} />
        <XAxis type="number" tick={AXIS_TICK_STYLE} axisLine={false} tickLine={false} tickFormatter={fmt} />
        <YAxis
          type="category"
          dataKey="building_id"
          tick={AXIS_TICK_STYLE}
          axisLine={false}
          tickLine={false}
          width={80}
        />
        <Tooltip
          cursor={{ fill: "rgba(255,255,255,0.04)" }}
          content={({ active, payload }) => {
            if (!active || !payload?.length) return null;
            const row = payload[0].payload as BuildingProperties;
            return (
              <TooltipCard
                title={`${row.building_id} · ${row.neighborhood}`}
                rows={[{ label: unit, value: fmt(row[valueKey] as number), color }]}
              />
            );
          }}
        />
        <Bar
          dataKey={valueKey}
          fill={color}
          radius={[0, 4, 4, 0]}
          maxBarSize={18}
          onClick={(data) => onSelect?.((data as unknown as BuildingProperties).building_id)}
          cursor={onSelect ? "pointer" : undefined}
        />
      </BarChart>
    </ResponsiveContainer>
  );
}
