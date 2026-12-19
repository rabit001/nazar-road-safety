import { useCallback, useEffect, useState } from "react";
import { X } from "lucide-react";
import { Layout } from "../components/Layout";
import { RiskBadge, StatusBadge } from "../components/Badges";
import { StateMessage } from "../components/StateMessage";
import {
  fetchEventById,
  fetchEvents,
  fetchEventSummary,
  updateEventStatus,
} from "../api/client";

const PAGE_SIZE = 10;
const RISK_OPTIONS = ["", "high", "medium", "low", "unknown"];
const STATUS_OPTIONS = ["", "detected", "active", "resolved"];

function formatTimestamp(ts) {
  if (ts === null || ts === undefined) return "N/A";
  return `${Number(ts).toFixed(2)}s`;
}

export function RiskEvents() {
  const [events, setEvents] = useState([]);
  const [total, setTotal] = useState(0);
  const [summary, setSummary] = useState(null);

  const [riskFilter, setRiskFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [selectedEvent, setSelectedEvent] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState(null);
  const [updatingStatus, setUpdatingStatus] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    const params = { page, page_size: PAGE_SIZE };
    if (riskFilter) params.risk_level = riskFilter;
    if (statusFilter) params.status = statusFilter;

    try {
      const [evtData, sumData] = await Promise.all([
        fetchEvents(params),
        fetchEventSummary(),
      ]);
      setEvents(evtData.items || []);
      setTotal(evtData.total ?? 0);
      setSummary(sumData);
    } catch {
      setError("Unable to load risk events from NAZAR API.");
    } finally {
      setLoading(false);
    }
  }, [page, riskFilter, statusFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleOpenDetails = async (eventId) => {
    setDetailLoading(true);
    setDetailError(null);
    try {
      const detail = await fetchEventById(eventId);
      setSelectedEvent(detail);
    } catch {
      setDetailError("Unable to load event details.");
    } finally {
      setDetailLoading(false);
    }
  };

  const handleStatusChange = async (eventId, nextStatus) => {
    setUpdatingStatus(true);
    setDetailError(null);
    try {
      await updateEventStatus(eventId, nextStatus);
      const refreshed = await fetchEventById(eventId);
      setSelectedEvent(refreshed);
      await loadData();
    } catch (err) {
      const detail = err?.response?.data?.detail;
      setDetailError(detail || "Failed to update event status.");
    } finally {
      setUpdatingStatus(false);
    }
  };

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <Layout
      title="Risk Events"
      subtitle="Prototype image-space near-miss event management"
    >
      <div className="space-y-6">
        {summary && (
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <div className="rounded-lg border border-slate-200 bg-white shadow-xs p-4">
              <div className="text-xs text-slate-500">Total Events</div>
              <div className="mt-1 text-xl font-semibold text-slate-900">
                {summary.total_events}
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white shadow-xs p-4">
              <div className="text-xs text-slate-500">High Risk</div>
              <div className="mt-1 text-xl font-semibold text-red-400">
                {summary.by_risk_level?.high ?? 0}
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white shadow-xs p-4">
              <div className="text-xs text-slate-500">Active</div>
              <div className="mt-1 text-xl font-semibold text-amber-400">
                {summary.by_status?.active ?? 0}
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white shadow-xs p-4">
              <div className="text-xs text-slate-500">Resolved</div>
              <div className="mt-1 text-xl font-semibold text-emerald-400">
                {summary.by_status?.resolved ?? 0}
              </div>
            </div>
          </div>
        )}

        <div className="flex flex-wrap items-center gap-3 rounded-lg border border-slate-200 bg-white shadow-xs p-4">
          <select
            aria-label="Filter by risk level"
            value={riskFilter}
            onChange={(e) => {
              setRiskFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-800"
          >
            {RISK_OPTIONS.map((opt) => (
              <option key={opt || "all-risk"} value={opt}>
                {opt ? `Risk: ${opt}` : "All Risk Levels"}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-800"
          >
            {STATUS_OPTIONS.map((opt) => (
              <option key={opt || "all-status"} value={opt}>
                {opt ? `Status: ${opt}` : "All Statuses"}
              </option>
            ))}
          </select>

          {(riskFilter || statusFilter) && (
            <button
              type="button"
              onClick={() => {
                setRiskFilter("");
                setStatusFilter("");
                setPage(1);
              }}
              className="rounded-lg border border-slate-300 bg-slate-100 px-3 py-1.5 text-xs text-slate-800 hover:bg-slate-700"
            >
              Clear Filters
            </button>
          )}
        </div>

        {loading && <StateMessage type="loading" message="Loading risk events..." />}
        {!loading && error && <StateMessage type="error" message={error} />}
        {!loading && !error && events.length === 0 && (
          <StateMessage type="empty" message="No matching risk events found." />
        )}

        {!loading && !error && events.length > 0 && (
          <div className="rounded-lg border border-slate-200 bg-white shadow-xs p-5">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-200 text-xs text-slate-500">
                  <tr>
                    <th className="py-2 pr-4">Event ID</th>
                    <th className="py-2 pr-4">Objects</th>
                    <th className="py-2 pr-4">Risk</th>
                    <th className="py-2 pr-4">Status</th>
                    <th className="py-2 pr-4">Start</th>
                    <th className="py-2 pr-4">Last Seen</th>
                    <th className="py-2 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {events.map((ev) => (
                    <tr key={ev.event_id}>
                      <td className="py-2.5 pr-4 font-mono text-xs text-slate-700">
                        {ev.event_id}
                      </td>
                      <td className="py-2.5 pr-4 text-slate-800">
                        {ev.class_a || "object"} #{ev.track_id_a} &amp;{" "}
                        {ev.class_b || "object"} #{ev.track_id_b}
                      </td>
                      <td className="py-2.5 pr-4">
                        <RiskBadge level={ev.risk_level} />
                      </td>
                      <td className="py-2.5 pr-4">
                        <StatusBadge status={ev.state} />
                      </td>
                      <td className="py-2.5 pr-4 text-xs text-slate-500">
                        {formatTimestamp(ev.start_timestamp)}
                      </td>
                      <td className="py-2.5 pr-4 text-xs text-slate-500">
                        {formatTimestamp(ev.last_seen_timestamp)}
                      </td>
                      <td className="py-2.5 text-right">
                        <button
                          type="button"
                          onClick={() => handleOpenDetails(ev.event_id)}
                          className="rounded border border-slate-300 bg-slate-100 px-2.5 py-1 text-xs text-slate-800 hover:bg-slate-700"
                        >
                          Details
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="mt-4 flex items-center justify-between border-t border-slate-200 pt-3 text-xs text-slate-500">
              <span>
                Page {page} of {totalPages} ({total} total)
              </span>
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="rounded border border-slate-300 bg-slate-100 px-3 py-1 text-slate-800 disabled:opacity-40"
                >
                  Previous
                </button>
                <button
                  type="button"
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => p + 1)}
                  className="rounded border border-slate-300 bg-slate-100 px-3 py-1 text-slate-800 disabled:opacity-40"
                >
                  Next
                </button>
              </div>
            </div>
          </div>
        )}

        {(selectedEvent || detailLoading || detailError) && (
          <div className="rounded-lg border border-slate-300 bg-white shadow-xs p-5">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <h3 className="text-sm font-semibold text-slate-900">
                Event Details {selectedEvent ? `— ${selectedEvent.event_id}` : ""}
              </h3>
              <button
                type="button"
                onClick={() => {
                  setSelectedEvent(null);
                  setDetailError(null);
                }}
                className="text-slate-500 hover:text-slate-900"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {detailLoading && <p className="mt-3 text-xs text-slate-500">Loading details...</p>}
            {detailError && <p className="mt-3 text-xs text-red-300">{detailError}</p>}

            {selectedEvent && !detailLoading && (
              <div className="mt-4 space-y-4 text-xs">
                <div className="flex flex-wrap items-center gap-3">
                  <RiskBadge level={selectedEvent.risk_level} />
                  <StatusBadge status={selectedEvent.state} />
                  <span className="text-slate-500">
                    Frames: {selectedEvent.first_frame}–{selectedEvent.last_frame} (
                    {selectedEvent.observation_count} observations)
                  </span>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-slate-500">Update Status:</span>
                  {["detected", "active", "resolved"].map((st) => (
                    <button
                      key={st}
                      type="button"
                      disabled={updatingStatus || selectedEvent.state === st}
                      onClick={() => handleStatusChange(selectedEvent.event_id, st)}
                      className="rounded border border-slate-300 bg-slate-100 px-2.5 py-1 capitalize text-slate-800 hover:bg-slate-700 disabled:opacity-40"
                    >
                      {st}
                    </button>
                  ))}
                </div>

                <div className="rounded-lg border border-slate-200 bg-white p-3 text-slate-500">
                  {selectedEvent.prototype_disclaimer}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </Layout>
  );
}
