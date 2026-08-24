/**
 * Display formatting. The backend already rounds every figure sensibly
 * (see backend/app/api/serializers.py); these helpers add locale/unit
 * formatting on top without ever showing more precision than the
 * underlying estimate deserves.
 */

const numberFormatCache = new Map<string, Intl.NumberFormat>();

function nf(opts: Intl.NumberFormatOptions): Intl.NumberFormat {
  const key = JSON.stringify(opts);
  let f = numberFormatCache.get(key);
  if (!f) {
    f = new Intl.NumberFormat("en-IN", opts);
    numberFormatCache.set(key, f);
  }
  return f;
}

export function formatNumber(value: number, maxDecimals = 0): string {
  return nf({ maximumFractionDigits: maxDecimals }).format(value);
}

export function formatKwp(value: number): string {
  if (value >= 1000) return `${formatNumber(value / 1000, 1)} MWp`;
  return `${formatNumber(value, 1)} kWp`;
}

export function formatKwh(value: number): string {
  if (value >= 1_000_000) return `${formatNumber(value / 1_000_000, 2)} GWh/yr`;
  if (value >= 1000) return `${formatNumber(value / 1000, 1)} MWh/yr`;
  return `${formatNumber(value, 0)} kWh/yr`;
}

export function formatArea(value: number): string {
  return `${formatNumber(value, 0)} m²`;
}

export function formatCo2(kg: number): string {
  if (kg >= 1_000_000) return `${formatNumber(kg / 1_000_000, 2)} kt CO₂/yr`;
  return `${formatNumber(kg / 1000, 1)} t CO₂/yr`;
}

export function formatInr(value: number): string {
  if (value >= 1e7) return `₹${formatNumber(value / 1e7, 2)} Cr`;
  if (value >= 1e5) return `₹${formatNumber(value / 1e5, 2)} L`;
  return `₹${formatNumber(value, 0)}`;
}

export function formatYears(value: number | null): string {
  if (value == null) return "N/A";
  return `${formatNumber(value, 1)} yrs`;
}

export function formatPct(value: number, decimals = 0): string {
  return `${formatNumber(value, decimals)}%`;
}

export function formatHeight(value: number): string {
  return `${formatNumber(value, 1)} m`;
}

export function titleCase(s: string): string {
  return s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}
