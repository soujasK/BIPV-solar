import { Search, X } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import type { BuildingFeature } from "@/types/api";

export default function SearchBox({
  buildings,
  onSelect,
}: {
  buildings: BuildingFeature[];
  onSelect: (buildingId: string) => void;
}) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);

  const results = useMemo(() => {
    if (query.trim().length < 1) return [];
    const q = query.toLowerCase();
    return buildings
      .filter(
        (b) =>
          b.properties.building_id.toLowerCase().includes(q) ||
          b.properties.neighborhood.toLowerCase().includes(q)
      )
      .slice(0, 8);
  }, [query, buildings]);

  useEffect(() => {
    setOpen(results.length > 0 && query.length > 0);
  }, [results, query]);

  return (
    <div className="relative w-[280px]">
      <div className="flex items-center gap-2 rounded-xl border border-white/8 bg-panel/95 px-3 py-2 backdrop-blur-md">
        <Search size={15} className="text-text-muted" />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search building ID or neighborhood..."
          className="w-full bg-transparent text-[13.5px] text-text-primary placeholder:text-text-muted focus:outline-none"
        />
        {query && (
          <button onClick={() => setQuery("")} className="text-text-muted hover:text-text-primary">
            <X size={13} />
          </button>
        )}
      </div>

      {open && (
        <div className="absolute left-0 right-0 top-[calc(100%+6px)] max-h-72 overflow-y-auto rounded-xl border border-white/8 bg-panel-elevated shadow-2xl animate-fade-in">
          {results.map((b) => (
            <button
              key={b.properties.building_id}
              onClick={() => {
                onSelect(b.properties.building_id);
                setQuery("");
                setOpen(false);
              }}
              className="flex w-full items-center justify-between gap-3 px-3.5 py-2.5 text-left transition-colors hover:bg-white/6"
            >
              <div>
                <div className="text-[13.5px] font-medium text-text-primary">
                  {b.properties.building_id}
                </div>
                <div className="text-[12px] text-text-muted">{b.properties.neighborhood}</div>
              </div>
              <div className="text-[12px] text-text-secondary">
                {Math.round(b.properties.suitability_total)}/100
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
