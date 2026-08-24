// Mirrors backend/app/api/serializers.py and the schemas in backend/app/schemas/*.
// Kept as one file since the surface is small and stable.

export type LayerKey =
  | "suitability"
  | "solar"
  | "capacity"
  | "generation"
  | "co2"
  | "roof_area"
  | "height";

export interface SuitabilityBreakdown {
  irradiation: number;
  roof_availability: number;
  shading: number;
  generation: number;
  economic: number;
}

export interface BuildingProperties {
  building_id: string;
  city: string;
  city_code: string;
  state: string;
  neighborhood: string;
  neighborhood_code: string;
  building_type: string;
  height_m: number;
  levels: number;
  footprint_area_m2: number;
  usable_roof_area_m2: number;
  annual_poa_kwh_m2: number;
  capacity_kwp: number;
  annual_energy_kwh: number;
  annual_energy_mwh: number;
  specific_yield_kwh_per_kwp: number;
  shading_annual_avg_factor: number;
  co2_avoided_kg_per_year: number;
  co2_avoided_tonnes_per_year: number;
  installation_cost_inr: number;
  annual_savings_inr: number;
  simple_payback_years: number | null;
  suitability_total: number;
  suitability_breakdown: SuitabilityBreakdown;
  centroid: [number, number];
  rank?: number;
}

export interface GeoPolygon {
  type: "Polygon";
  coordinates: number[][][];
}

export interface BuildingFeature {
  type: "Feature";
  geometry: GeoPolygon;
  properties: BuildingProperties;
}

export interface BuildingListResponse {
  type: "FeatureCollection";
  count: number;
  total: number;
  features: BuildingFeature[];
}

export interface CityInfo {
  name: string;
  state: string;
  country: string;
  center_lat: number;
  center_lon: number;
  timezone: string;
}

export interface CityListItem {
  code: string;
  name: string;
  state: string;
  country: string;
  center_lat: number;
  center_lon: number;
  timezone: string;
  building_count: number;
}

// Live (near-real-time) weather/solar conditions for one city, via
// Open-Meteo -- distinct from every other number in this file, which is
// derived from the static 20-year NASA POWER climatology. See
// backend/app/services/live_weather.py.
export interface LiveConditions {
  city_code: string;
  city_name: string;
  state: string;
  timezone: string;
  observed_at: string;
  ghi_w_m2: number;
  temperature_c: number;
  wind_speed_kmh: number;
  is_day: boolean;
  weather_code: number;
  weather_description: string;
  source: string;
}

export interface CityComparisonRow {
  city: string;
  city_code: string;
  state: string;
  building_count: number;
  total_pv_capacity_kwp: number;
  total_annual_generation_kwh: number;
  total_co2_avoided_kg_per_year: number;
  avg_suitability_score: number;
  avg_payback_years: number | null;
}

export interface CitySummary {
  city: CityInfo;
  total_buildings: number;
  analyzed_buildings: number;
  total_roof_area_m2: number;
  total_usable_roof_area_m2: number;
  total_pv_capacity_kwp: number;
  total_annual_generation_kwh: number;
  total_annual_generation_mwh: number;
  total_co2_avoided_kg_per_year: number;
  total_co2_avoided_tonnes_per_year: number;
  total_investment_inr: number;
  total_investment_cr: number;
  total_annual_savings_inr: number;
  total_annual_savings_cr: number;
  avg_suitability_score: number;
  avg_payback_years: number | null;
}

export interface NeighborhoodRow {
  neighborhood: string;
  city: string;
  city_code: string;
  state: string;
  building_count: number;
  total_pv_capacity_kwp: number;
  total_annual_generation_kwh: number;
  total_co2_avoided_kg_per_year: number;
  avg_suitability_score: number;
}

export interface RankingsResponse {
  count: number;
  total: number;
  sort_by: string;
  results: BuildingProperties[];
}

export interface MonthlySolarPoint {
  month: string;
  energy_kwh: number;
  shading_factor: number;
}

export interface BuildingSolarDetail {
  building_id: string;
  annual_poa_kwh_m2: number;
  monthly: MonthlySolarPoint[];
  shading_annual_avg_factor: number;
  shading_neighbor_note: string;
}

export interface ScenarioSummary {
  adoption_pct: number;
  buildings_adopted: number;
  buildings_total: number;
  total_pv_capacity_kwp: number;
  total_annual_generation_kwh: number;
  total_annual_generation_mwh: number;
  total_co2_avoided_kg_per_year: number;
  total_co2_avoided_tonnes_per_year: number;
  total_investment_inr: number;
  total_investment_cr: number;
  total_annual_savings_inr: number;
  total_annual_savings_cr: number;
}

export interface ScenarioResponse {
  baseline: ScenarioSummary;
  selected: ScenarioSummary;
  delta_pv_capacity_kwp: number;
  delta_annual_generation_kwh: number;
  delta_co2_avoided_kg_per_year: number;
  delta_investment_inr: number;
  delta_annual_savings_inr: number;
}

export type OptimizationObjective = "energy" | "co2" | "economic";

export interface OptimizationResponse {
  objective: OptimizationObjective;
  budget_inr: number;
  buildings_considered: number;
  buildings_selected: number;
  selected_building_ids: string[];
  selected_buildings: BuildingFeature[];
  total_investment_inr: number;
  total_investment_cr: number;
  total_capacity_kwp: number;
  total_annual_energy_kwh: number;
  total_annual_energy_mwh: number;
  total_co2_avoided_kg_per_year: number;
  total_co2_avoided_tonnes_per_year: number;
  total_annual_savings_inr: number;
  total_annual_savings_cr: number;
  budget_utilization_pct: number;
}

export interface LayerFeature {
  type: "Feature";
  geometry: GeoPolygon;
  properties: {
    building_id: string;
    value: number;
    height_m: number;
  };
}

export interface LayerResponse {
  layer: string;
  label: string;
  unit: string;
  description: string;
  min: number;
  max: number;
  type: "FeatureCollection";
  features: LayerFeature[];
}

export interface AssumptionItem {
  key: string;
  value: number;
  description: string;
}

export interface AssumptionsResponse {
  city: string;
  data_source_note: string;
  assumptions: AssumptionItem[];
}

export interface CityMonthlyGeneration {
  months: { month: string; total_energy_kwh: number }[];
}

export interface SimpleFeatureCollection {
  type: "FeatureCollection";
  metadata?: Record<string, unknown>;
  features: Array<{
    type: "Feature";
    geometry: GeoPolygon;
    properties: Record<string, unknown>;
  }>;
}

export interface BuildingFilters {
  city?: string;
  neighborhood?: string;
  building_type?: string;
  min_suitability?: number;
  min_capacity_kwp?: number;
  max_payback_years?: number;
  search?: string;
}
