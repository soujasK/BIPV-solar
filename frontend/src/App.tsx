import { Route, Routes } from "react-router-dom";
import AppLayout from "@/components/layout/AppLayout";
import Dashboard from "@/pages/Dashboard";
import CityExplorer from "@/pages/CityExplorer";
import BuildingDetailPage from "@/pages/BuildingDetailPage";
import SolarPotential from "@/pages/SolarPotential";
import Rankings from "@/pages/Rankings";
import ScenarioSimulator from "@/pages/ScenarioSimulator";
import Optimization from "@/pages/Optimization";
import Methodology from "@/pages/Methodology";

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="/" element={<CityExplorer />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/buildings/:buildingId" element={<BuildingDetailPage />} />
        <Route path="/solar-potential" element={<SolarPotential />} />
        <Route path="/rankings" element={<Rankings />} />
        <Route path="/scenarios" element={<ScenarioSimulator />} />
        <Route path="/optimization" element={<Optimization />} />
        <Route path="/methodology" element={<Methodology />} />
      </Route>
    </Routes>
  );
}
