import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Globe2 } from "lucide-react";
import { useApi } from "@/hooks/useApi";
import { api } from "@/services/api";
import { Loading, ErrorState } from "@/components/ui/Loading";
import BuildingDetailPanel from "@/components/panels/BuildingDetailPanel";

export default function BuildingDetailPage() {
  const { buildingId } = useParams<{ buildingId: string }>();
  const navigate = useNavigate();

  const { data: building, loading, error } = useApi(
    () => api.getBuilding(buildingId!),
    [buildingId]
  );

  if (loading) return <Loading label="Loading building report..." />;
  if (error || !building) return <ErrorState message={error ?? "Building not found"} />;

  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between border-b border-white/8 px-6 py-3">
        <button
          onClick={() => navigate(-1)}
          className="flex items-center gap-1.5 text-[13.5px] text-text-secondary hover:text-text-primary"
        >
          <ArrowLeft size={14} /> Back
        </button>
        <button
          onClick={() => navigate("/", { state: { highlightBuildingIds: [building.properties.building_id] } })}
          className="flex items-center gap-1.5 rounded-lg border border-white/10 px-3 py-1.5 text-[13px] font-medium text-text-secondary transition-colors hover:bg-white/6 hover:text-text-primary"
        >
          <Globe2 size={13} /> View in 3D City
        </button>
      </div>
      <div className="mx-auto w-full max-w-[720px] flex-1 overflow-hidden">
        <BuildingDetailPanel building={building} showOpenFullPage={false} />
      </div>
    </div>
  );
}
