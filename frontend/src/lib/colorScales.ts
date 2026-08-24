/**
 * Sequential colour ramps for the six 3D-city visualization layers.
 *
 * Each ramp is a single hue, monotonically increasing in lightness --
 * the correct construction for magnitude encoding (see dataviz skill:
 * "Sequential = one hue, light -> dark"; validated for lightness
 * monotonicity and chroma against the app's dark surface). Running the
 * *categorical* CVD/adjacency validator against a sequential ramp is
 * expected to fail by design (steps deliberately sit close in hue) --
 * that check does not apply here.
 *
 * Layers are viewed one at a time in the 3D city (never side-by-side),
 * so ramps are free to use hues that also appear in the fixed
 * categorical palette elsewhere in the app without creating identity
 * confusion.
 */
import type { LayerKey } from "@/types/api";

export const LAYER_RAMPS: Record<LayerKey, string[]> = {
  suitability: ["#78350f", "#b45309", "#d97706", "#f59e0b", "#fbbf24", "#fcd34d"],
  solar: ["#78350f", "#b45309", "#d97706", "#f59e0b", "#fbbf24", "#fcd34d"],
  capacity: ["#0c4a6e", "#0369a1", "#0284c7", "#0ea5e9", "#38bdf8", "#7dd3fc"],
  generation: ["#4c1d95", "#6d28d9", "#7c3aed", "#8b5cf6", "#a78bfa", "#c4b5fd"],
  co2: ["#064e3b", "#047857", "#059669", "#10b981", "#34d399", "#6ee7b7"],
  roof_area: ["#134e4a", "#0f766e", "#0d9488", "#14b8a6", "#2dd4bf", "#5eead4"],
  height: ["#1e293b", "#334155", "#475569", "#64748b", "#94a3b8", "#cbd5e1"],
};

function hexToRgb(hex: string): [number, number, number] {
  const n = parseInt(hex.replace("#", ""), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function rgbToHex(r: number, g: number, b: number): string {
  const c = (v: number) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, "0");
  return `#${c(r)}${c(g)}${c(b)}`;
}

/** Linear-interpolate a colour along a ramp for t in [0, 1]. */
export function rampColor(ramp: string[], t: number): string {
  const clamped = Math.max(0, Math.min(1, Number.isFinite(t) ? t : 0));
  const scaled = clamped * (ramp.length - 1);
  const i0 = Math.floor(scaled);
  const i1 = Math.min(ramp.length - 1, i0 + 1);
  const frac = scaled - i0;

  const [r0, g0, b0] = hexToRgb(ramp[i0]);
  const [r1, g1, b1] = hexToRgb(ramp[i1]);
  return rgbToHex(
    r0 + (r1 - r0) * frac,
    g0 + (g1 - g0) * frac,
    b0 + (b1 - b0) * frac
  );
}

/** Normalize a value into [0, 1] given a min/max domain, safe against min===max. */
export function normalize(value: number, min: number, max: number): number {
  if (max <= min) return 0.5;
  return (value - min) / (max - min);
}

export function colorForValue(layer: LayerKey, value: number, min: number, max: number): string {
  const ramp = LAYER_RAMPS[layer] ?? LAYER_RAMPS.suitability;
  return rampColor(ramp, normalize(value, min, max));
}

// Fixed-order categorical palette -- mirrors src/index.css --color-cat-*.
// Assign to series in this exact order; never cycle or reorder per-chart.
export const CATEGORICAL_COLORS = [
  "#3987e5", // 1 blue
  "#d95926", // 2 orange
  "#199e70", // 3 aqua
  "#c98500", // 4 yellow/gold
  "#d55181", // 5 magenta
  "#52a63a", // 6 green
  "#9085e9", // 7 violet
  "#e66767", // 8 red
];

export const STATUS_COLORS = {
  good: "#0ca30c",
  warning: "#fab219",
  serious: "#ec835a",
  critical: "#d03b3b",
};

export const DIVERGING = {
  positive: "#3987e5",
  negative: "#e66767",
  midpoint: "#5b5b58",
};

export function categoricalColor(index: number): string {
  return CATEGORICAL_COLORS[index % CATEGORICAL_COLORS.length];
}

/** Suitability score -> qualitative tier, using the fixed status scale. */
export function suitabilityTier(score: number): { label: string; color: string } {
  if (score >= 80) return { label: "Excellent", color: STATUS_COLORS.good };
  if (score >= 65) return { label: "Good", color: "#84cc16" };
  if (score >= 45) return { label: "Fair", color: STATUS_COLORS.warning };
  return { label: "Limited", color: STATUS_COLORS.critical };
}

export function paybackTier(years: number | null): { label: string; color: string } {
  if (years == null) return { label: "N/A", color: STATUS_COLORS.critical };
  if (years <= 5) return { label: "Fast", color: STATUS_COLORS.good };
  if (years <= 8) return { label: "Moderate", color: STATUS_COLORS.warning };
  return { label: "Slow", color: STATUS_COLORS.serious };
}
