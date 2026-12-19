import { Menu } from "lucide-react";
import { StatusBadge } from "./Badges";

export function Header({ title, subtitle, health, onMenuClick }) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 bg-white px-6 py-4">
      <div className="flex items-center gap-3">
        {onMenuClick && (
          <button
            type="button"
            onClick={onMenuClick}
            aria-label="Open navigation"
            className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-100 md:hidden"
          >
            <Menu className="h-4 w-4" />
          </button>
        )}
        <div>
          <h1 className="text-lg font-semibold text-slate-900">{title}</h1>
          {subtitle && <p className="text-xs text-slate-500">{subtitle}</p>}
        </div>
      </div>
      <div className="flex items-center gap-3 text-xs text-slate-500">
        <span>API:</span>
        <StatusBadge status={health?.status === "healthy" ? "connected" : "unavailable"} />
        <span>MongoDB:</span>
        <StatusBadge status={health?.database || "unavailable"} />
      </div>
    </header>
  );
}
