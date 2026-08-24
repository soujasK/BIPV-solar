import type { ReactNode } from "react";
import clsx from "clsx";
import type { LucideIcon } from "lucide-react";

export function StatTile({
  label,
  value,
  sub,
  icon: Icon,
  accent = "brand",
  className,
}: {
  label: string;
  value: ReactNode;
  sub?: ReactNode;
  icon?: LucideIcon;
  accent?: "brand" | "accent" | "neutral";
  className?: string;
}) {
  const accentClasses = {
    brand: "bg-brand/12 text-brand",
    accent: "bg-accent/12 text-accent",
    neutral: "bg-white/8 text-text-secondary",
  }[accent];

  return (
    <div
      className={clsx(
        "rounded-xl border border-white/8 bg-panel px-4.5 py-4 shadow-[0_1px_0_rgba(255,255,255,0.03)_inset]",
        "transition-all duration-150 hover:-translate-y-0.5 hover:border-white/14 hover:shadow-[0_1px_0_rgba(255,255,255,0.03)_inset,0_8px_20px_-8px_rgba(0,0,0,0.5)]",
        className
      )}
    >
      <div className="flex items-center justify-between">
        <span className="text-[12.5px] font-medium uppercase tracking-wide text-text-muted">
          {label}
        </span>
        {Icon && (
          <span className={clsx("flex h-7 w-7 items-center justify-center rounded-lg", accentClasses)}>
            <Icon size={14} strokeWidth={2.25} />
          </span>
        )}
      </div>
      <div className="mt-2 font-mono text-[23px] font-semibold leading-none tracking-tight text-text-primary tabular-nums">
        {value}
      </div>
      {sub && <div className="mt-1.5 text-[12.5px] text-text-secondary">{sub}</div>}
    </div>
  );
}
