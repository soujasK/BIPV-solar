import { useState, useRef, useEffect } from "react";
import { ChevronDown, MapPin } from "lucide-react";
import clsx from "clsx";
import { useCity } from "@/hooks/useCityContext";

export default function CitySelector() {
  const { cities, selectedCity, setSelectedCity, loading } = useCity();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function onClickOutside(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    }
    document.addEventListener("mousedown", onClickOutside);
    return () => document.removeEventListener("mousedown", onClickOutside);
  }, []);

  const current = cities.find((c) => c.code === selectedCity);
  const label = loading ? "Loading..." : current ? current.name : "All India";
  const sublabel = current
    ? current.state
    : loading
      ? "Fetching city list"
      : `${cities.length} states covered`;

  return (
    <div ref={ref} className="relative px-3">
      <button
        onClick={() => setOpen((v) => !v)}
        disabled={loading}
        className="flex w-full items-center gap-2.5 rounded-lg border border-white/10 bg-white/[0.04] px-3 py-2.5 text-left transition-colors hover:bg-white/[0.07] disabled:opacity-50"
      >
        <MapPin size={14} className="shrink-0 text-brand" />
        <div className="min-w-0 flex-1">
          <div className="truncate text-[13.5px] font-semibold text-text-primary">{label}</div>
          <div className="truncate text-[11.5px] text-text-muted">{sublabel}</div>
        </div>
        <ChevronDown size={13} className={clsx("shrink-0 text-text-muted transition-transform", open && "rotate-180")} />
      </button>

      {open && (
        <div className="absolute left-3 right-3 top-[calc(100%+4px)] z-20 max-h-80 overflow-y-auto rounded-xl border border-white/10 bg-panel-elevated shadow-2xl animate-fade-in">
          <button
            onClick={() => {
              setSelectedCity(undefined);
              setOpen(false);
            }}
            className={clsx(
              "flex w-full items-center justify-between px-3.5 py-2.5 text-left text-[13.5px] transition-colors hover:bg-white/6",
              !selectedCity ? "text-brand" : "text-text-primary"
            )}
          >
            <span className="font-medium">All India</span>
            <span className="text-[11.5px] text-text-muted">{cities.length} states</span>
          </button>
          <div className="mx-3 border-t border-white/8" />
          {cities.map((c) => (
            <button
              key={c.code}
              onClick={() => {
                setSelectedCity(c.code);
                setOpen(false);
              }}
              className={clsx(
                "flex w-full items-center justify-between px-3.5 py-2.5 text-left text-[13.5px] transition-colors hover:bg-white/6",
                selectedCity === c.code ? "text-brand" : "text-text-primary"
              )}
            >
              <div>
                <div className="font-medium">{c.name}</div>
                <div className="text-[11.5px] text-text-muted">{c.state}</div>
              </div>
              <span className="text-[11.5px] text-text-muted">{c.building_count}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
