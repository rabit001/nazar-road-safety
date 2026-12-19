export function StateMessage({ type = "empty", message }) {
  const styles =
    type === "error"
      ? "border-red-500/30 bg-red-500/10 text-red-300"
      : type === "loading"
      ? "border-slate-700 bg-slate-800/40 text-slate-300"
      : "border-slate-800 bg-[#0f172a] text-slate-400";

  return (
    <div className={`rounded-xl border p-6 text-center text-sm ${styles}`}>
      {message}
    </div>
  );
}
