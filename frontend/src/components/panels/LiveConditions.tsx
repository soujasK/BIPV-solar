import { useEffect, useState } from "react";
import {
  Sun,
  Moon,
  Cloud,
  CloudRain,
  CloudSnow,
  CloudFog,
  CloudLightning,
  Wind,
  Thermometer,
  RadioTower,
} from "lucide-react";
import { api } from "@/services/api";
import type { LiveConditions as LiveConditionsData } from "@/types/api";
import { Card } from "@/components/ui/Card";

const POLL_INTERVAL_MS = 60_000;

function weatherIcon(code: number, isDay: boolean) {
  if (code === 0 || code === 1) return isDay ? Sun : Moon;
  if (code === 2 || code === 3) return Cloud;
  if (code === 45 || code === 48) return CloudFog;
  if (code >= 51 && code <= 67) return CloudRain;
  if (code >= 71 && code <= 86) return CloudSnow;
  if (code >= 80 && code <= 82) return CloudRain;
  if (code >= 95) return CloudLightning;
  return Cloud;
}

function relativeTime(iso: string): string {
  // Open-Meteo returns local ISO time with no offset; treat it as the
  // city's own local wall-clock time and compare against ours the same way.
  const then = new Date(iso.replace(" ", "T"));
  const diffMs = Date.now() - then.getTime();
  const mins = Math.round(diffMs / 60_000);
  if (Number.isNaN(mins)) return "";
  if (mins <= 0) return "just now";
  if (mins === 1) return "1 min ago";
  if (mins < 60) return `${mins} min ago`;
  const hrs = Math.round(mins / 60);
  return `${hrs}h ago`;
}

/**
 * Live (not climatology-derived) current weather/solar reading for one
 * city, polled from GET /api/city/live every POLL_INTERVAL_MS. This is the
 * one panel in the whole app whose number changes on its own -- everything
 * else is computed from the static 20-year NASA POWER average by design
 * (see docs/data-sources.md). Fails quietly: if the live feed is
 * unavailable this renders nothing rather than blocking the dashboard.
 */
export default function LiveConditions({ cityCode }: { cityCode: string }) {
  const [data, setData] = useState<LiveConditionsData | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setData(null);
    setFailed(false);

    const poll = () => {
      api
        .liveConditions(cityCode)
        .then((res) => {
          if (!cancelled) setData(res);
        })
        .catch(() => {
          if (!cancelled) setFailed(true);
        });
    };

    poll();
    const id = setInterval(poll, POLL_INTERVAL_MS);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [cityCode]);

  if (failed || !data) return null;

  const Icon = weatherIcon(data.weather_code, data.is_day);

  return (
    <Card className="flex items-center gap-4 px-4.5 py-3.5">
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-brand/12 text-brand">
        <Icon size={18} strokeWidth={2} />
      </span>

      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-1.5">
          <span className="relative flex h-1.5 w-1.5">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-status-good opacity-75" />
            <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-status-good" />
          </span>
          <span className="text-[11.5px] font-semibold uppercase tracking-wide text-status-good">
            Live
          </span>
          <span className="text-[12.5px] text-text-muted">
            {data.weather_description} &middot; {relativeTime(data.observed_at)}
          </span>
        </div>
        <div className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-0.5 text-[14px] text-text-primary">
          <span className="flex items-center gap-1.5 font-mono tabular-nums">
            <RadioTower size={12.5} className="text-text-muted" />
            {data.ghi_w_m2.toFixed(0)} W/m² GHI right now
          </span>
          <span className="flex items-center gap-1.5 font-mono tabular-nums">
            <Thermometer size={12.5} className="text-text-muted" />
            {data.temperature_c.toFixed(1)}°C
          </span>
          <span className="flex items-center gap-1.5 font-mono tabular-nums">
            <Wind size={12.5} className="text-text-muted" />
            {data.wind_speed_kmh.toFixed(0)} km/h
          </span>
        </div>
      </div>
    </Card>
  );
}
