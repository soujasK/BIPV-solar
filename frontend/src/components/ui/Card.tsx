import type { HTMLAttributes, ReactNode } from "react";
import clsx from "clsx";

export function Card({
  className,
  children,
  ...rest
}: HTMLAttributes<HTMLDivElement> & { children: ReactNode }) {
  return (
    <div
      className={clsx(
        "rounded-xl border border-white/8 bg-panel shadow-[0_1px_0_rgba(255,255,255,0.03)_inset]",
        className
      )}
      {...rest}
    >
      {children}
    </div>
  );
}

export function CardHeader({
  title,
  subtitle,
  action,
  className,
}: {
  title: ReactNode;
  subtitle?: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <div className={clsx("flex items-start justify-between gap-3 px-5 pt-4.5 pb-1", className)}>
      <div>
        <h3 className="text-[14px] font-semibold text-text-primary">{title}</h3>
        {subtitle && <p className="mt-0.5 text-[12.5px] text-text-muted">{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}
