import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  Video,
  AlertTriangle,
  BarChart3,
  MapPin,
  Settings,
  ShieldCheck,
} from "lucide-react";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/monitoring", label: "Video Monitoring", icon: Video },
  { to: "/events", label: "Risk Events", icon: AlertTriangle },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/cameras", label: "Camera Locations", icon: MapPin },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function Sidebar() {
  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-slate-800/80 bg-[#0b1220]">
      <div className="flex items-center gap-3 border-b border-slate-800/80 px-5 py-4">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-emerald-500/30 bg-emerald-500/10 text-emerald-400">
          <ShieldCheck className="h-5 w-5" />
        </div>
        <div>
          <div className="text-sm font-semibold tracking-wide text-white">
            NAZAR
          </div>
          <div className="text-xs text-slate-400">Road Safety Monitor</div>
        </div>
      </div>

      <nav className="flex-1 space-y-1 p-3">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                isActive
                  ? "border border-slate-700/80 bg-slate-800/80 text-white"
                  : "text-slate-400 hover:bg-slate-800/40 hover:text-slate-200"
              }`
            }
          >
            <Icon className="h-4 w-4" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-slate-800/80 p-4 text-xs text-slate-500">
        Prototype image-space risk estimator. Not a validated accident-prediction system.
      </div>
    </aside>
  );
}
