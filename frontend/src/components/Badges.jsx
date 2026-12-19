const RISK_STYLES = {
  high: "bg-red-50 text-red-700 border-red-200",
  medium: "bg-amber-50 text-amber-700 border-amber-200",
  low: "bg-emerald-50 text-emerald-700 border-emerald-200",
  unknown: "bg-slate-100 text-slate-600 border-slate-200",
};

const STATUS_STYLES = {
  detected: "bg-amber-50 text-amber-700 border-amber-200",
  active: "bg-red-50 text-red-700 border-red-200",
  resolved: "bg-emerald-50 text-emerald-700 border-emerald-200",
  queued: "bg-slate-100 text-slate-600 border-slate-200",
  processing: "bg-blue-50 text-blue-700 border-blue-200",
  completed: "bg-emerald-50 text-emerald-700 border-emerald-200",
  failed: "bg-red-50 text-red-700 border-red-200",
  connected: "bg-emerald-50 text-emerald-700 border-emerald-200",
  unavailable: "bg-red-50 text-red-700 border-red-200",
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
