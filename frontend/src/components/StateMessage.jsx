export function StateMessage({ type = "empty", message }) {
  const styles =
    type === "error"
      ? "border-red-200 bg-red-50 text-red-700"
      : type === "loading"
      ? "border-slate-200 bg-white text-slate-600"
      : "border-slate-200 bg-white text-slate-500";

  return (
    <div className={`rounded-lg border p-6 text-center text-sm shadow-xs ${styles}`}>
      {message}
    </div>
  );
}
