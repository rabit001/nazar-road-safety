import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Layout } from "../components/Layout";
import { RiskBadge, StatusBadge } from "../components/Badges";
import { StateMessage } from "../components/StateMessage";
import { fetchEvents, fetchEventSummary } from "../api/client";

export function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [recentEvents, setRecentEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    Promise.all([fetchEventSummary(), fetchEvents({ page: 1, page_size: 5 })])
      .then(([sumData, evtData]) => {
        if (!active) return;
        setSummary(sumData);
        setRecentEvents(evtData.items || []);
        setError(null);
      })
      .catch(() => {
        if (active) setError("Unable to reach NAZAR API. Start the backend or check VITE_API_BASE_URL.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const cards = [
    { label: "Total Risk Events", value: summary?.total_events ?? 0 },
    { label: "High Risk", value: summary?.by_risk_level?.high ?? 0 },
    { label: "Medium Risk", value: summary?.by_risk_level?.medium ?? 0 },
    { label: "Low Risk", value: summary?.by_risk_level?.low ?? 0 },
  ];

  return (
    <Layout
      title="Dashboard"
      subtitle="Road safety monitoring overview"
    >
      {loading && <StateMessage type="loading" message="Loading dashboard metrics..." />}
      {!loading && error && <StateMessage type="error" message={error} />}

      {!loading && !error && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {cards.map((card) => (
              <div
                key={card.label}
                className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs"
              >
                <div className="text-xs font-medium text-slate-500">{card.label}</div>
                <div className="mt-2 text-2xl font-semibold text-slate-900">{card.value}</div>
              </div>
            ))}
          </div>

          <div className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-900">Recent Risk Events</h2>
              <Link
                to="/events"
                className="text-xs font-medium text-blue-600 hover:text-blue-700"
              >
                View all events
              </Link>
            </div>
            {recentEvents.length === 0 ? (
              <StateMessage type="empty" message="No risk events recorded yet." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-200 text-xs text-slate-500">
                    <tr>
                      <th className="py-2 pr-4">Event ID</th>
                      <th className="py-2 pr-4">Objects</th>
                      <th className="py-2 pr-4">Risk</th>
                      <th className="py-2 pr-4">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {recentEvents.map((ev) => (
                      <tr key={ev.event_id} className="hover:bg-slate-50">
                        <td className="py-2.5 pr-4 font-mono text-xs text-slate-700">
                          {ev.event_id}
                        </td>
                        <td className="py-2.5 pr-4 text-slate-700">
                          {ev.class_a || "object"} #{ev.track_id_a} &amp;{" "}
                          {ev.class_b || "object"} #{ev.track_id_b}
                        </td>
                        <td className="py-2.5 pr-4">
                          <RiskBadge level={ev.risk_level} />
                        </td>
                        <td className="py-2.5 pr-4">
                          <StatusBadge status={ev.state} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </Layout>
  );
}
