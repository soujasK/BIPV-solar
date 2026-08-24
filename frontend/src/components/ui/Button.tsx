import type { ButtonHTMLAttributes } from "react";
import clsx from "clsx";

type Variant = "primary" | "secondary" | "ghost";
type Size = "sm" | "md";

export function Button({
  variant = "secondary",
  size = "md",
  className,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: Size }) {
  return (
    <button
      className={clsx(
        "inline-flex items-center justify-center gap-1.5 rounded-lg font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-40",
        size === "sm" ? "px-2.5 py-1.5 text-[13px]" : "px-3.5 py-2 text-[14px]",
        variant === "primary" && "bg-brand text-[#1a1204] hover:bg-brand-hover active:bg-brand-active",
        variant === "secondary" &&
          "border border-white/10 bg-white/5 text-text-primary hover:bg-white/10",
        variant === "ghost" && "text-text-secondary hover:bg-white/5 hover:text-text-primary",
        className
      )}
      {...rest}
    />
  );
}
