import { useEffect, useMemo, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import { RotateCcw, SlidersHorizontal, X } from "lucide-react";
import CesiumCityView, { type CesiumCityViewHandle } from "@/components/cesium/CesiumCityView";
import LayerSelector from "@/components/layers/LayerSelector";
import LayerLegend from "@/components/layers/LayerLegend";
import SearchBox from "@/components/panels/SearchBox";
import FilterPanel from "@/components/panels/FilterPanel";
import BuildingDetailPanel from "@/components/panels/BuildingDetailPanel";
import { Loading, ErrorState } from "@/components/ui/Loading";
import { useApi } from "@/hooks/useApi";
import { useCity } from "@/hooks/useCityContext";
import { api } from "@/services/api";
import type { BuildingFilters, LayerKey } from "@/types/api";

interface ExplorerNavState {
  highlightBuildingIds?: string[];
  focusLabel?: string;
}

export default function CityExplorer() {
  const location = useLocation();
  const navState = (location.state as ExplorerNavState | null) ?? null;
  const { selectedCity } = useCity();

  const { data: citySummary } = useApi(() => api.citySummary(selectedCity), [selectedCity]);
  const { data: buildingsResp, loading, error } = useApi(
    () => api.listBuildings({ limit: 5000, city: selectedCity }),
    [selectedCity]
  );

  const [layer, setLayer] = useState<LayerKey>("suitability");

  const [layerData, setLayerData] = useState<{
    label: string;
    unit: string;
    description: string;
    min: number;
    max: number;
  } | null>(null);

  useEffect(() => {
    api.getLayer(layer, selectedCity).then((res) =>
      setLayerData({ label: res.label, unit: res.unit, description: res.description, min: res.min, max: res.max })
    );
  }, [layer, selectedCity]);

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [filters, setFilters] = useState<BuildingFilters>({});
  const [showFilters, setShowFilters] = useState(false);

  const highlightedIds = useMemo(
    () => (navState?.highlightBuildingIds ? new Set(navState.highlightBuildingIds) : undefined),
    [navState]
  );

  const cesiumRef = useRef<CesiumCityViewHandle>(null);

  // Wait for buildings to actually finish loading (not a flat timeout --
  // the fetch + the 3D entity build both take variable time) before flying
  // to the highlighted set, plus one extra tick so CesiumCityView's own
  // entity-population effect has run and entityMapRef is populated.
  useEffect(() => {
    if (!navState?.highlightBuildingIds?.length || loading) return;
    const t = setTimeout(() => cesiumRef.current?.flyToBuildings(navState.highlightBuildingIds!), 1200);
    return () => clearTimeout(t);
  }, [navState, loading]);

  // The 3D view only auto-frames its camera once, on first mount (see
  // CesiumCityView's initial-fit guard). Switching the city/state selector
  // after that needs an explicit re-frame to the newly loaded city's
  // buildings -- skip this on the very first load, where the initial-fit
  // logic already handles it.
  //
  // Tracks the *previous selectedCity value* rather than a one-shot
  // "have I run yet" boolean: React StrictMode double-invokes this effect
  // on mount (dev only), and a boolean flag gets permanently consumed by
  // the first (throwaway) invocation, leaving the second (real, surviving)
  // invocation thinking it's a genuine city switch -- which fired
  // resetView() against the full nationwide bounding box every time the
  // app loaded, flying the camera out to its 30,000m clamp and making
  // scroll-to-zoom feel dead (each tick is a tiny fraction of that
  // altitude). Comparing values is idempotent across the duplicate
  // invocation instead: both StrictMode passes see the same
  // prev === selectedCity and correctly skip.
  const prevCityRef = useRef(selectedCity);
  useEffect(() => {
    const isSameCity = prevCityRef.current === selectedCity;
    prevCityRef.current = selectedCity;
    if (isSameCity) return;
    if (loading) return;
    const t = setTimeout(() => cesiumRef.current?.resetView(), 350);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedCity, loading]);

  const allBuildings = buildingsResp?.features ?? [];

  const filteredBuildings = useMemo(() => {
    return allBuildings.filter((b) => {
      const p = b.properties;
      if (filters.neighborhood && p.neighborhood !== filters.neighborhood) return false;
      if (filters.building_type && p.building_type !== filters.building_type) return false;
      if (filters.min_suitability != null && p.suitability_total < filters.min_suitability) return false;
      if (filters.min_capacity_kwp != null && p.capacity_kwp < filters.min_capacity_kwp) return false;
      if (
        filters.max_payback_years != null &&
        (p.simple_payback_years == null || p.simple_payback_years > filters.max_payback_years)
      )
        return false;
      return true;
    });
  }, [allBuildings, filters]);

  const neighborhoods = useMemo(
    () => Array.from(new Set(allBuildings.map((b) => b.properties.neighborhood))).sort(),
    [allBuildings]
  );

  const selectedBuilding = allBuildings.find((b) => b.properties.building_id === selectedId) ?? null;

  const cityCenter = citySummary
    ? { lat: citySummary.city.center_lat, lon: citySummary.city.center_lon }
    : { lat: 20.2961, lon: 85.8245 };

  if (loading) return <Loading label="Loading LOD-1 city model..." />;
  if (error || !buildingsResp) return <ErrorState message={error ?? "Failed to load buildings"} />;

  return (
    <div className="relative h-full w-full">
      <CesiumCityView
        ref={cesiumRef}
        buildings={filteredBuildings}
        layer={layer}
        layerMinMax={layerData}
        highlightedIds={highlightedIds}
        selectedId={selectedId}
        onSelectBuilding={setSelectedId}
        cityCenter={cityCenter}
      />

      {/* Top bar */}
      <div className="pointer-events-none absolute inset-x-0 top-0 flex items-start justify-between gap-3 p-4">
        <div className="pointer-events-auto flex items-center gap-2.5">
          <SearchBox buildings={allBuildings} onSelect={(id) => { setSelectedId(id); cesiumRef.current?.flyToBuilding(id); }} />
          <button
            onClick={() => setShowFilters((v) => !v)}
            className="flex items-center gap-1.5 rounded-xl border border-white/8 bg-panel/95 px-3 py-2.5 text-[13px] font-medium text-text-secondary backdrop-blur-md transition-colors hover:text-text-primary"
          >
            <SlidersHorizontal size={14} />
            Filters
            {Object.keys(filters).length > 0 && (
              <span className="rounded-full bg-brand/20 px-1.5 text-[11px] text-brand">
                {Object.keys(filters).length}
              </span>
            )}
          </button>
          <button
            onClick={() => cesiumRef.current?.resetView()}
            className="flex items-center gap-1.5 rounded-xl border border-white/8 bg-panel/95 px-3 py-2.5 text-[13px] font-medium text-text-secondary backdrop-blur-md transition-colors hover:text-text-primary"
            title="Reset camera"
          >
            <RotateCcw size={14} />
          </button>
        </div>

        {citySummary && (
          <div className="pointer-events-auto flex items-center gap-4 rounded-xl border border-white/8 bg-panel/95 px-4 py-2.5 text-[13px] backdrop-blur-md">
            <span className="text-text-secondary">
              {citySummary.city.name}
              {citySummary.city.state && citySummary.city.state !== "Unknown" ? `, ${citySummary.city.state}` : ""}
            </span>
            <span className="h-3 w-px bg-white/10" />
            <span className="text-text-secondary">
              <span className="font-mono font-semibold text-text-primary">{filteredBuildings.length}</span>
              {" / "}
              {citySummary.total_buildings} buildings
            </span>
            <span className="h-3 w-px bg-white/10" />
            <span className="text-text-secondary">
              <span className="font-mono font-semibold text-brand">
                {(citySummary.total_pv_capacity_kwp / 1000).toFixed(1)}
              </span>{" "}
              MWp potential
            </span>
          </div>
        )}
      </div>

      {navState?.highlightBuildingIds?.length ? (
        <div className="pointer-events-none absolute left-1/2 top-20 -translate-x-1/2">
          <div className="pointer-events-auto rounded-full border border-brand/30 bg-panel/95 px-4 py-1.5 text-[13px] font-medium text-brand backdrop-blur-md">
            Highlighting {navState.highlightBuildingIds.length} buildings
            {navState.focusLabel ? ` · ${navState.focusLabel}` : ""}
          </div>
        </div>
      ) : null}

      {/* Left: layer selector + filters */}
      <div className="pointer-events-none absolute left-4 top-24 flex flex-col gap-3">
        <div className="pointer-events-auto">
          <LayerSelector active={layer} onChange={setLayer} />
        </div>
        {showFilters && (
          <div className="pointer-events-auto w-[260px] rounded-xl border border-white/8 bg-panel/95 p-4 backdrop-blur-md animate-fade-in">
            <div className="mb-1 flex items-center justify-between">
              <span className="text-[13px] font-semibold text-text-primary">Filter buildings</span>
              <button onClick={() => setShowFilters(false)} className="text-text-muted hover:text-text-primary">
                <X size={14} />
              </button>
            </div>
            <FilterPanel filters={filters} onChange={setFilters} neighborhoods={neighborhoods} compact />
          </div>
        )}
      </div>

      {/* Bottom-left: legend */}
      {layerData && (
        <div className="pointer-events-auto absolute bottom-5 left-4">
          <LayerLegend layer={layer} label={layerData.label} unit={layerData.unit} description={layerData.description} min={layerData.min} max={layerData.max} />
        </div>
      )}

      {/* Right: building detail drawer */}
      {selectedBuilding && (
        <div className="absolute right-0 top-0 h-full w-[380px] border-l border-white/8 bg-panel shadow-2xl animate-fade-in">
          <BuildingDetailPanel building={selectedBuilding} onClose={() => setSelectedId(null)} />
        </div>
      )}
    </div>
  );
}
