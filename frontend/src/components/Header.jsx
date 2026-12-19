import { StatusBadge } from "./Badges";

export function Header({ title, subtitle, health }) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800/80 bg-[#0b1220] px-6 py-4">
      <div>
        <h1 className="text-lg font-semibold text-white">{title}</h1>
        {subtitle && <p className="text-xs text-slate-400">{subtitle}</p>}
      </div>
      <div className="flex items-center gap-3 text-xs text-slate-400">
        <span>API:</span>
        <StatusBadge status={health?.status === "healthy" ? "connected" : "unavailable"} />
        <span>DB:</span>
        <StatusBadge status={health?.database || "unavailable"} />
      </div>
    </header>
  );
}
