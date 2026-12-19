const RISK_STYLES = {
  high: "bg-red-500/15 text-red-400 border-red-500/30",
  medium: "bg-amber-500/15 text-amber-400 border-amber-500/30",
  low: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  unknown: "bg-slate-500/15 text-slate-300 border-slate-500/30",
};

const STATUS_STYLES = {
  detected: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  active: "bg-red-500/15 text-red-300 border-red-500/30",
  resolved: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  queued: "bg-slate-500/15 text-slate-300 border-slate-500/30",
  processing: "bg-sky-500/15 text-sky-300 border-sky-500/30",
  completed: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  failed: "bg-red-500/15 text-red-300 border-red-500/30",
  connected: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  unavailable: "bg-red-500/15 text-red-300 border-red-500/30",
};

export function RiskBadge({ level = "unknown" }) {
  const style = RISK_STYLES[level] || RISK_STYLES.unknown;
  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium capitalize ${style}`}
    >
      {level}
    </span>
  );
}

export function StatusBadge({ status = "unknown" }) {
  const style = STATUS_STYLES[status] || RISK_STYLES.unknown;
  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium capitalize ${style}`}
    >
      {status}
    </span>
  );
}
