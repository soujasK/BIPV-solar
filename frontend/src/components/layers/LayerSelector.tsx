import { Zap, Gauge, Battery, Leaf, Ruler, Building } from "lucide-react";
import clsx from "clsx";
import type { LayerKey } from "@/types/api";

const LAYERS: { key: LayerKey; label: string; icon: typeof Gauge }[] = [
  { key: "suitability", label: "Solar Suitability", icon: Gauge },
  { key: "capacity", label: "PV Capacity", icon: Battery },
  { key: "generation", label: "Annual Generation", icon: Zap },
  { key: "co2", label: "CO₂ Reduction", icon: Leaf },
  { key: "roof_area", label: "Roof Area", icon: Ruler },
  { key: "height", label: "Building Height", icon: Building },
];

export default function LayerSelector({
  active,
  onChange,
}: {
  active: LayerKey;
  onChange: (layer: LayerKey) => void;
}) {
  return (
    <div className="flex flex-col gap-1 rounded-xl border border-white/8 bg-panel/95 p-1.5 backdrop-blur-md">
      {LAYERS.map(({ key, label, icon: Icon }) => (
        <button
          key={key}
          onClick={() => onChange(key)}
          className={clsx(
            "flex items-center gap-2.5 rounded-lg px-3 py-2 text-left text-[13.5px] font-medium transition-colors",
            active === key
              ? "bg-brand/15 text-brand"
              : "text-text-secondary hover:bg-white/6 hover:text-text-primary"
          )}
        >
          <Icon size={15} strokeWidth={2} />
          {label}
        </button>
      ))}
    </div>
  );
}
