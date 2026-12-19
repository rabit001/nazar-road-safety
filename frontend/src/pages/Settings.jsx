import { Layout } from "../components/Layout";

export function Settings() {
  const apiBase = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
  return (
    <Layout title="Settings" subtitle="Frontend configuration">
      <div className="max-w-xl rounded-xl border border-slate-800/80 bg-[#0f172a] p-5">
        <div className="text-xs font-medium text-slate-400">API Base URL</div>
        <div className="mt-1 font-mono text-sm text-slate-200">{apiBase}</div>
      </div>
    </Layout>
  );
}
