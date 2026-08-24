import type {
  AssumptionsResponse,
  BuildingFeature,
  BuildingFilters,
  BuildingListResponse,
  BuildingSolarDetail,
  CityComparisonRow,
  CityListItem,
  CityMonthlyGeneration,
  CitySummary,
  LayerKey,
  LayerResponse,
  LiveConditions,
  NeighborhoodRow,
  OptimizationObjective,
  OptimizationResponse,
  RankingsResponse,
  ScenarioResponse,
  SimpleFeatureCollection,
} from "@/types/api";

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

class ApiError extends Error {
  constructor(
    public status: number,
    message: string
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new ApiError(res.status, body || res.statusText);
  }
  return res.json() as Promise<T>;
}

function queryString(params: object): string {
  const usp = new URLSearchParams();
  for (const [key, value] of Object.entries(params as Record<string, unknown>)) {
    if (value !== undefined && value !== null && value !== "") {
      usp.set(key, String(value));
    }
  }
  const s = usp.toString();
  return s ? `?${s}` : "";
}

export const api = {
  health: () => request<{ status: string; data_backend: string; city: string; buildings_loaded: number }>(
    "/api/health"
  ),

  cities: () => request<{ cities: CityListItem[] }>("/api/cities"),

  citySummary: (city?: string) => request<CitySummary>(`/api/city/summary${queryString({ city })}`),

  neighborhoods: (city?: string) =>
    request<{ neighborhoods: NeighborhoodRow[] }>(`/api/city/neighborhoods${queryString({ city })}`),

  neighborhoodBoundaries: () =>
    request<SimpleFeatureCollection>("/api/city/neighborhoods/boundaries"),

  cityComparison: () => request<{ cities: CityComparisonRow[] }>("/api/city/comparison"),

  // Real-time (Open-Meteo, ~15 min upstream cadence) -- separate from the
  // static NASA POWER climatology behind every other endpoint here.
  liveConditions: (city: string) => request<LiveConditions>(`/api/city/live${queryString({ city })}`),

  monthlyGeneration: (city?: string) =>
    request<CityMonthlyGeneration>(`/api/city/monthly-generation${queryString({ city })}`),

  listBuildings: (filters: BuildingFilters & { bbox?: string; limit?: number; offset?: number } = {}) =>
    request<BuildingListResponse>(`/api/buildings${queryString(filters)}`),

  getBuilding: (buildingId: string) => request<BuildingFeature>(`/api/buildings/${buildingId}`),

  getBuildingSolar: (buildingId: string) =>
    request<BuildingSolarDetail>(`/api/buildings/${buildingId}/solar`),

  rankings: (
    params: BuildingFilters & {
      sort_by?: string;
      sort_desc?: boolean;
      limit?: number;
      offset?: number;
    } = {}
  ) => request<RankingsResponse>(`/api/rankings${queryString(params)}`),

  runScenario: (adoption_pct: number, compare_to_pct = 0, city?: string) =>
    request<ScenarioResponse>("/api/scenarios", {
      method: "POST",
      body: JSON.stringify({ adoption_pct, compare_to_pct, city }),
    }),

  runOptimization: (budget_inr: number, objective: OptimizationObjective, city?: string) =>
    request<OptimizationResponse>("/api/optimization", {
      method: "POST",
      body: JSON.stringify({ budget_inr, objective, city }),
    }),

  getLayer: (layer: LayerKey, city?: string) =>
    request<LayerResponse>(`/api/layers/${layer}${queryString({ city })}`),

  getAssumptions: () => request<AssumptionsResponse>("/api/assumptions"),
};

export { ApiError };
