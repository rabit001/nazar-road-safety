import { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { Layout } from "../components/Layout";
import { StateMessage } from "../components/StateMessage";
import { fetchEvents, fetchEventSummary } from "../api/client";

export function Analytics() {
  const [summary, setSummary] = useState(null);
  const [events, setEvents] = useState([]);
  const [eventsTotal, setEventsTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sumData, evtData] = await Promise.all([
        fetchEventSummary(),
        fetchEvents({ page: 1, page_size: 200 }),
      ]);
      setSummary(sumData);
      setEvents(evtData.items || []);
      setEventsTotal(evtData.total ?? 0);
    } catch {
      setError("Unable to load analytics from NAZAR API.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const totalEvents = summary?.total_events ?? 0;
  const riskData = [
    { name: "High", count: summary?.by_risk_level?.high ?? 0 },
    { name: "Medium", count: summary?.by_risk_level?.medium ?? 0 },
    { name: "Low", count: summary?.by_risk_level?.low ?? 0 },
    { name: "Unknown", count: summary?.by_risk_level?.unknown ?? 0 },
  ];

  const statusData = [
    { name: "Detected", count: summary?.by_status?.detected ?? 0 },
    { name: "Active", count: summary?.by_status?.active ?? 0 },
    { name: "Resolved", count: summary?.by_status?.resolved ?? 0 },
  ];

  const validTimestamps = events
    .map((ev) => ev.start_timestamp)
    .filter((ts) => typeof ts === "number" && Number.isFinite(ts));

  const trendBuckets = {};
  for (const ts of validTimestamps) {
    const bucket = `${Math.floor(ts)}s`;
    trendBuckets[bucket] = (trendBuckets[bucket] || 0) + 1;
  }
  const trendData = Object.entries(trendBuckets).map(([bucket, count]) => ({
    bucket,
    count,
  }));
  const hasSufficientTrendData = validTimestamps.length >= 2 && trendData.length >= 1;

  return (
    <Layout
      title="Analytics"
      subtitle="Real-time risk distributions computed from NAZAR API"
    >
      <div className="mb-6 flex items-center justify-between">
        <span className="text-xs text-slate-500">
          {summary?.prototype_disclaimer ||
            "Prototype image-space risk estimator; not a validated accident-prediction system."}
        </span>
        <button
          type="button"
          onClick={loadAnalytics}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-800 hover:bg-slate-700"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>

      {loading && <StateMessage type="loading" message="Loading analytics..." />}
      {!loading && error && <StateMessage type="error" message={error} />}
      {!loading && !error && totalEvents === 0 && (
        <StateMessage
          type="empty"
          message="No risk events recorded yet. Analytics will appear once events are detected."
        />
      )}

      {!loading && !error && totalEvents > 0 && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <div className="rounded-lg border border-slate-200 bg-white shadow-xs p-4">
              <div className="text-xs text-slate-500">Total Events (API)</div>
              <div className="mt-1 text-xl font-semibold text-slate-900">{totalEvents}</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white shadow-xs p-4">
              <div className="text-xs text-slate-500">Active</div>
              <div className="mt-1 text-xl font-semibold text-amber-400">
                {summary?.by_status?.active ?? 0}
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white shadow-xs p-4">
              <div className="text-xs text-slate-500">Resolved</div>
              <div className="mt-1 text-xl font-semibold text-emerald-400">
                {summary?.by_status?.resolved ?? 0}
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white shadow-xs p-4">
              <div className="text-xs text-slate-500">High Risk</div>
              <div className="mt-1 text-xl font-semibold text-red-400">
                {summary?.by_risk_level?.high ?? 0}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-lg border border-slate-200 bg-white shadow-xs p-5">
              <h2 className="mb-4 text-sm font-semibold text-slate-900">
                Risk-Level Distribution (Backend Summary)
              </h2>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={riskData}>
                    <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} />
                    <YAxis stroke="#94a3b8" fontSize={12} allowDecimals={false} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0b1220",
                        borderColor: "#1e293b",
                        color: "#f8fafc",
                      }}
                    />
                    <Bar
                      dataKey="count"
                      fill="#38bdf8"
                      radius={[4, 4, 0, 0]}
                      isAnimationActive={false}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="rounded-lg border border-slate-200 bg-white shadow-xs p-5">
              <h2 className="mb-4 text-sm font-semibold text-slate-900">
                Event Status Distribution (Backend Summary)
              </h2>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={statusData}>
                    <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} />
                    <YAxis stroke="#94a3b8" fontSize={12} allowDecimals={false} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0b1220",
                        borderColor: "#1e293b",
                        color: "#f8fafc",
                      }}
                    />
                    <Bar
                      dataKey="count"
                      fill="#34d399"
                      radius={[4, 4, 0, 0]}
                      isAnimationActive={false}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="rounded-lg border border-slate-200 bg-white shadow-xs p-5">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-slate-900">
                Event Trends Over Time (Calculated from Event Timestamps)
              </h2>
              {eventsTotal > 200 && (
                <span className="text-xs text-amber-400">
                  Showing first 200 of {eventsTotal} events
                </span>
              )}
            </div>
            {!hasSufficientTrendData ? (
              <StateMessage
                type="empty"
                message="Time-series trend unavailable: insufficient valid timestamps in recorded events."
              />
            ) : (
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={trendData}>
                    <XAxis dataKey="bucket" stroke="#94a3b8" fontSize={12} />
                    <YAxis stroke="#94a3b8" fontSize={12} allowDecimals={false} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0b1220",
                        borderColor: "#1e293b",
                        color: "#f8fafc",
                      }}
                    />
                    <Bar
                      dataKey="count"
                      fill="#fbbf24"
                      radius={[4, 4, 0, 0]}
                      isAnimationActive={false}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        </div>
      )}
    </Layout>
  );
}
