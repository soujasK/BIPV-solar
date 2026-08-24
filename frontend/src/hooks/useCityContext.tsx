import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { api } from "@/services/api";
import type { CityListItem } from "@/types/api";

interface CityContextValue {
  cities: CityListItem[];
  /** City code (e.g. "JAI"), or undefined for "All India" (every city aggregated). */
  selectedCity: string | undefined;
  setSelectedCity: (code: string | undefined) => void;
  loading: boolean;
}

const CityContext = createContext<CityContextValue | null>(null);

/**
 * One global "which city/state am I looking at" selection, shared by every
 * page (Explorer, Dashboard, Rankings, Scenario Simulator, Optimization,
 * Solar Potential). Undefined means "All India" -- every page treats that
 * as an instruction to aggregate/operate across every city rather than
 * filtering to one, which is itself a meaningful view (e.g. a nationwide
 * budget-optimization run across every city's candidate buildings).
 */
export function CityProvider({ children }: { children: ReactNode }) {
  const [cities, setCities] = useState<CityListItem[]>([]);
  const [selectedCity, setSelectedCity] = useState<string | undefined>(undefined);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .cities()
      .then((res) => setCities(res.cities))
      .finally(() => setLoading(false));
  }, []);

  return (
    <CityContext.Provider value={{ cities, selectedCity, setSelectedCity, loading }}>
      {children}
    </CityContext.Provider>
  );
}

export function useCity(): CityContextValue {
  const ctx = useContext(CityContext);
  if (!ctx) throw new Error("useCity must be used within a CityProvider");
  return ctx;
}
