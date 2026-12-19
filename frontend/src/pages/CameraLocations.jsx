import { Layout } from "../components/Layout";
import { StatusBadge } from "../components/Badges";

const DEMO_CAMERAS = [
  { id: "CAM-01", name: "Main Junction North", status: "connected" },
  { id: "CAM-02", name: "Ring Road East", status: "connected" },
  { id: "CAM-03", name: "Highway Exit 4", status: "unavailable" },
];

export function CameraLocations() {
  return (
    <Layout
      title="Camera Locations"
      subtitle="Configured roadside camera feeds (Demo Data)"
    >
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {DEMO_CAMERAS.map((cam) => (
          <div
            key={cam.id}
            className="rounded-xl border border-slate-800/80 bg-[#0f172a] p-5"
          >
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs text-slate-400">{cam.id}</span>
              <StatusBadge status={cam.status} />
            </div>
            <div className="mt-2 text-sm font-medium text-white">{cam.name}</div>
          </div>
        ))}
      </div>
    </Layout>
  );
}
