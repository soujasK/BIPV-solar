import clsx from "clsx";
import type { CSSProperties } from "react";

/** A single pulsing placeholder block. Base unit for every skeleton layout. */
export function Skeleton({ className, style }: { className?: string; style?: CSSProperties }) {
  return <div className={clsx("animate-pulse rounded-md bg-white/6", className)} style={style} />;
}

/** Shimmering placeholder rows matching the Rankings table's column count. */
export function TableSkeleton({ rows = 10, columns = 10 }: { rows?: number; columns?: number }) {
  return (
    <div className="overflow-hidden rounded-xl border border-white/8">
      <table className="w-full border-collapse text-[13.5px]">
        <tbody>
          {Array.from({ length: rows }).map((_, r) => (
            <tr key={r} className="border-b border-white/5 last:border-0">
              {Array.from({ length: columns }).map((_, c) => (
                <td key={c} className="px-4 py-3">
                  <Skeleton className="h-[13px]" style={{ width: `${45 + ((r * 7 + c * 13) % 40)}%` }} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/**
 * Mirrors the Dashboard's real layout exactly (KPI grid, then a 2-column
 * chart grid) so there's zero layout shift when the real content swaps
 * in -- a loading state that previews the shape of what's coming reads
 * as far more "ready" than a centred spinner, and is the standard pattern
 * for any polished data product.
 */
export function DashboardSkeleton() {
  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-[1400px] px-8 py-7">
        <div className="mb-6 flex items-start justify-between gap-4">
          <div className="space-y-2">
            <Skeleton className="h-[21px] w-72" />
            <Skeleton className="h-[14px] w-96" />
          </div>
          <Skeleton className="h-10 w-52 rounded-xl" />
        </div>

        <Skeleton className="mb-3.5 h-[62px] w-full rounded-xl" />

        <div className="grid grid-cols-2 gap-3.5 md:grid-cols-3 lg:grid-cols-5">
          {Array.from({ length: 10 }).map((_, i) => (
            <div key={i} className="rounded-xl border border-white/8 bg-panel px-4.5 py-4">
              <div className="flex items-center justify-between">
                <Skeleton className="h-[9px] w-16" />
                <Skeleton className="h-7 w-7 rounded-lg" />
              </div>
              <Skeleton className="mt-3 h-[22px] w-20" />
              <Skeleton className="mt-2 h-[10px] w-14" />
            </div>
          ))}
        </div>

        <div className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="rounded-xl border border-white/8 bg-panel p-4">
              <Skeleton className="h-[13px] w-48" />
              <Skeleton className="mt-1.5 h-[11px] w-64" />
              <Skeleton className="mt-4 h-[180px] w-full rounded-lg" />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
