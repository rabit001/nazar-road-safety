import { Layout } from "../components/Layout";

export function Settings() {
  const apiBase = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
  return (
    <Layout title="Settings" subtitle="Frontend configuration">
      <div className="max-w-xl rounded-lg border border-slate-200 bg-white shadow-xs p-5">
        <div className="text-xs font-medium text-slate-500">API Base URL</div>
        <div className="mt-1 font-mono text-sm text-slate-800">{apiBase}</div>
      </div>
    </Layout>
  );
}
