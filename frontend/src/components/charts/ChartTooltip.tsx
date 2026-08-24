interface TooltipRow {
  label: string;
  value: string;
  color?: string;
}

export function TooltipCard({ title, rows }: { title?: string; rows: TooltipRow[] }) {
  return (
    <div className="rounded-lg border border-white/10 bg-panel-elevated px-3 py-2 shadow-xl">
      {title && <div className="mb-1 text-[12px] font-medium text-text-secondary">{title}</div>}
      <div className="space-y-1">
        {rows.map((row, i) => (
          <div key={i} className="flex items-center gap-2.5 text-[13px]">
            {row.color && (
              <span className="h-[2px] w-3 shrink-0 rounded-full" style={{ background: row.color }} />
            )}
            <span className="flex-1 text-text-secondary">{row.label}</span>
            <span className="font-mono font-semibold tabular-nums text-text-primary">{row.value}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export const GRID_COLOR = "rgba(255,255,255,0.06)";
export const AXIS_TICK_STYLE = { fill: "#66707f", fontSize: 10.5 };
