import { Info } from "lucide-react";
import { useState } from "react";
import { LAYER_RAMPS } from "@/lib/colorScales";
import type { LayerKey } from "@/types/api";
import { formatNumber } from "@/lib/format";

export default function LayerLegend({
  layer,
  label,
  unit,
  description,
  min,
  max,
}: {
  layer: LayerKey;
  label: string;
  unit: string;
  description: string;
  min: number;
  max: number;
}) {
  const [showInfo, setShowInfo] = useState(false);
  const ramp = LAYER_RAMPS[layer] ?? LAYER_RAMPS.suitability;
  const gradient = `linear-gradient(90deg, ${ramp.join(",")})`;

  return (
    <div className="w-[240px] rounded-xl border border-white/8 bg-panel/95 p-3.5 backdrop-blur-md">
      <div className="flex items-center justify-between gap-2">
        <span className="text-[13px] font-semibold text-text-primary">{label}</span>
        <button
          onClick={() => setShowInfo((v) => !v)}
          className="text-text-muted transition-colors hover:text-text-primary"
          aria-label="Layer info"
        >
          <Info size={13} />
        </button>
      </div>

      {showInfo && (
        <p className="mt-1.5 text-[12px] leading-relaxed text-text-secondary animate-fade-in">
          {description}
        </p>
      )}

      <div className="mt-3">
        <div
          className="h-2 w-full rounded-full ring-1 ring-white/10"
          style={{ background: gradient }}
        />
        <div className="mt-1.5 flex items-center justify-between text-[11.5px] tabular-nums text-text-muted">
          <span>
            {formatNumber(min, 1)} {unit}
          </span>
          <span>
            {formatNumber(max, 1)} {unit}
          </span>
        </div>
      </div>
    </div>
  );
}
