import { useCallback, useEffect, useRef, useState } from "react";
import { RefreshCw, RotateCcw, UploadCloud } from "lucide-react";
import { Layout } from "../components/Layout";
import { RiskBadge, StatusBadge } from "../components/Badges";
import { StateMessage } from "../components/StateMessage";
import {
  fetchVideoJobResults,
  fetchVideoJobs,
  fetchVideoJobStatus,
  retryVideoJob,
  uploadVideo,
} from "../api/client";

const ALLOWED_EXTENSIONS = [".mp4", ".avi", ".mov", ".mkv"];
const MAX_FILE_SIZE_BYTES = 100 * 1024 * 1024;
const POLL_INTERVAL_MS = 1500;

function isTerminalStatus(status) {
  return status === "completed" || status === "failed";
}

export function VideoMonitoring() {
  const [jobs, setJobs] = useState([]);
  const [jobsLoading, setJobsLoading] = useState(true);
  const [jobsError, setJobsError] = useState(null);

  const [dragActive, setDragActive] = useState(false);
  const [detectorType, setDetectorType] = useState("coco");
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadError, setUploadError] = useState(null);

  const [activeJob, setActiveJob] = useState(null);
  const [results, setResults] = useState(null);
  const [resultsError, setResultsError] = useState(null);

  const fileInputRef = useRef(null);
  const pollInFlightRef = useRef(false);

  const loadJobs = useCallback(async () => {
    setJobsLoading(true);
    setJobsError(null);
    try {
      const data = await fetchVideoJobs({ page: 1, page_size: 20 });
      setJobs(data.items || []);
    } catch {
      setJobsError("Unable to load video processing jobs.");
    } finally {
      setJobsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadJobs();
  }, [loadJobs]);

  useEffect(() => {
    if (!activeJob?.job_id || isTerminalStatus(activeJob.status)) {
      return undefined;
    }

    const intervalId = setInterval(async () => {
      if (pollInFlightRef.current) return;
      pollInFlightRef.current = true;
      try {
        const updated = await fetchVideoJobStatus(activeJob.job_id);
        setActiveJob(updated);
        if (isTerminalStatus(updated.status)) {
          loadJobs();
          if (updated.status === "completed") {
            try {
              const resData = await fetchVideoJobResults(updated.job_id);
              setResults(resData);
              setResultsError(null);
            } catch {
              setResults(null);
              setResultsError("Job completed, but results are currently unavailable.");
            }
          }
        }
      } catch {
        // Keep polling until terminal state or unmount
      } finally {
        pollInFlightRef.current = false;
      }
    }, POLL_INTERVAL_MS);

    return () => {
      clearInterval(intervalId);
      pollInFlightRef.current = false;
    };
  }, [activeJob?.job_id, activeJob?.status, loadJobs]);

  const validateFile = (file) => {
    if (!file) return "Please select a video file.";
    const lower = file.name.toLowerCase();
    const hasAllowedExt = ALLOWED_EXTENSIONS.some((ext) => lower.endsWith(ext));
    if (!hasAllowedExt) {
      return `Unsupported format. Allowed: ${ALLOWED_EXTENSIONS.join(", ")}`;
    }
    if (file.size === 0) {
      return "Selected video file is empty.";
    }
    if (file.size > MAX_FILE_SIZE_BYTES) {
      return "Video exceeds the 100 MB maximum upload limit.";
    }
    return null;
  };

  const handleFileUpload = async (file) => {
    const validationError = validateFile(file);
    if (validationError) {
      setUploadError(validationError);
      return;
    }

    setUploadError(null);
    setResults(null);
    setResultsError(null);
    setUploading(true);
    setUploadProgress(0);

    try {
      const response = await uploadVideo(
        file,
        (evt) => {
          if (evt.total) {
            setUploadProgress(Math.round((evt.loaded / evt.total) * 100));
          }
        },
        detectorType
      );
      setActiveJob({
        job_id: response.job_id,
        filename: response.filename,
        status: response.status,
        detector_type: detectorType,
        frames_processed: 0,
        total_frames: 0,
        progress_percent: 0,
        error: null,
      });
      loadJobs();
    } catch (err) {
      const detail = err?.response?.data?.detail;
      setUploadError(detail || "Video upload failed. Check file format and backend status.");
    } finally {
      setUploading(false);
    }
  };

  const handleSelectJob = async (job) => {
    setActiveJob(job);
    setResults(null);
    setResultsError(null);
    if (job.status === "completed") {
      try {
        const resData = await fetchVideoJobResults(job.job_id);
        setResults(resData);
      } catch {
        setResultsError("Results are unavailable for this job.");
      }
    }
  };

  const handleRetry = async (jobId) => {
    try {
      const retried = await retryVideoJob(jobId);
      setActiveJob(retried);
      setResults(null);
      setResultsError(null);
      loadJobs();
    } catch (err) {
      const detail = err?.response?.data?.detail;
      setUploadError(detail || "Unable to retry this job.");
    }
  };

  return (
    <Layout
      title="Video Monitoring"
      subtitle="Upload videos, track frame processing, and inspect risk events"
    >
      <div className="space-y-6">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragActive(false);
            const dropped = e.dataTransfer.files?.[0];
            if (dropped) handleFileUpload(dropped);
          }}
          className={`rounded-lg border-2 border-dashed p-6 text-center transition-colors ${
            dragActive
              ? "border-sky-400 bg-sky-500/10"
              : "border-slate-300 bg-white shadow-xs"
          }`}
        >
          <UploadCloud className="mx-auto h-8 w-8 text-slate-500" />
          <p className="mt-2 text-sm font-medium text-slate-900">
            Drag and drop a video file, or browse
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Supported: {ALLOWED_EXTENSIONS.join(", ")} (max 100 MB)
          </p>

          <div className="mx-auto mt-4 flex max-w-md flex-col items-center gap-2">
            <label
              htmlFor="detector-select"
              className="text-xs font-medium text-slate-700"
            >
              Detector Model
            </label>
            <select
              id="detector-select"
              value={detectorType}
              disabled={uploading}
              onChange={(e) => setDetectorType(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-800 disabled:opacity-50"
            >
              <option value="coco">COCO Detector (Default)</option>
              <option value="vehicle">
                NAZAR Vehicle Detector (Vehicle-Only, no pedestrian detection)
              </option>
              <option value="combined">
                NAZAR Combined Detector (Vehicles + Pedestrians)
              </option>
            </select>
            {detectorType === "vehicle" && (
              <p className="text-[11px] text-amber-300">
                Vehicle-only 7-class model. Does not provide separate pedestrian detection.
              </p>
            )}
            {detectorType === "combined" && (
              <p className="text-[11px] text-sky-300">
                Detects both NAZAR vehicle classes (0–6) and pedestrians (class 7).
              </p>
            )}
          </div>

          <input
            ref={fileInputRef}
            type="file"
            accept={ALLOWED_EXTENSIONS.join(",")}
            className="hidden"
            onChange={(e) => {
              const selected = e.target.files?.[0];
              if (selected) handleFileUpload(selected);
              e.target.value = "";
            }}
          />
          <button
            type="button"
            disabled={uploading}
            onClick={() => fileInputRef.current?.click()}
            className="mt-4 rounded-lg border border-slate-300 bg-slate-100 px-4 py-2 text-xs font-medium text-slate-900 hover:bg-slate-700 disabled:opacity-50"
          >
            {uploading ? `Uploading (${uploadProgress}%)...` : "Select Video"}
          </button>

          {uploading && (
            <div className="mx-auto mt-3 h-1.5 max-w-xs overflow-hidden rounded-full bg-slate-100">
              <div
                className="h-full bg-sky-400 transition-all"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
          )}

          {uploadError && (
            <div className="mt-4 rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs text-red-300">
              {uploadError}
            </div>
          )}
        </div>

        {activeJob && (
          <div className="rounded-lg border border-slate-200 bg-white shadow-xs p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="text-sm font-semibold text-slate-900">
                  {activeJob.filename}
                </div>
                <div className="font-mono text-xs text-slate-500">
                  Job ID: {activeJob.job_id}
                  {activeJob.detector_type ? ` • Detector: ${activeJob.detector_type}` : ""}
                </div>
              </div>
              <div className="flex items-center gap-3">
                <StatusBadge status={activeJob.status} />
                {activeJob.status === "failed" && (
                  <button
                    type="button"
                    onClick={() => handleRetry(activeJob.job_id)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-1.5 text-xs font-medium text-amber-300 hover:bg-amber-500/20"
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                    Retry
                  </button>
                )}
              </div>
            </div>

            <div className="mt-4">
              <div className="flex justify-between text-xs text-slate-500">
                <span>
                  Frames: {activeJob.frames_processed} / {activeJob.total_frames}
                </span>
                <span>{activeJob.progress_percent}%</span>
              </div>
              <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full bg-emerald-400 transition-all"
                  style={{ width: `${activeJob.progress_percent}%` }}
                />
              </div>
            </div>

            {activeJob.error && (
              <div className="mt-3 text-xs text-red-300">{activeJob.error}</div>
            )}

            {resultsError && (
              <div className="mt-4">
                <StateMessage type="error" message={resultsError} />
              </div>
            )}

            {results && (
              <div className="mt-5 border-t border-slate-200 pt-4">
                <div className="mb-3 flex items-center justify-between text-xs text-slate-500">
                  <span>
                    Events detected: <strong className="text-slate-900">{results.events_detected}</strong>
                  </span>
                  <span>{results.prototype_disclaimer}</span>
                </div>
                {results.events.length === 0 ? (
                  <StateMessage type="empty" message="No risk events detected in this video." />
                ) : (
                  <div className="space-y-2">
                    {results.events.map((ev) => (
                      <div
                        key={ev.event_id}
                        className="flex items-center justify-between rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs"
                      >
                        <span className="font-mono text-slate-700">{ev.event_id}</span>
                        <span className="text-slate-700">
                          {ev.class_a || "object"} #{ev.track_id_a} &amp;{" "}
                          {ev.class_b || "object"} #{ev.track_id_b}
                        </span>
                        <div className="flex items-center gap-2">
                          <RiskBadge level={ev.risk_level} />
                          <StatusBadge status={ev.state} />
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        <div className="rounded-lg border border-slate-200 bg-white shadow-xs p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Job History</h2>
            <button
              type="button"
              onClick={loadJobs}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-800 hover:bg-slate-700"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Refresh
            </button>
          </div>

          {jobsLoading && <StateMessage type="loading" message="Loading video jobs..." />}
          {!jobsLoading && jobsError && <StateMessage type="error" message={jobsError} />}
          {!jobsLoading && !jobsError && jobs.length === 0 && (
            <StateMessage type="empty" message="No video processing jobs found." />
          )}
          {!jobsLoading && !jobsError && jobs.length > 0 && (
            <div className="space-y-2">
              {jobs.map((job) => (
                <button
                  key={job.job_id}
                  type="button"
                  onClick={() => handleSelectJob(job)}
                  className="flex w-full items-center justify-between rounded-lg border border-slate-200 bg-white px-4 py-3 text-left text-sm hover:border-slate-300"
                >
                  <div>
                    <div className="font-medium text-slate-900">{job.filename}</div>
                    <div className="font-mono text-xs text-slate-500">{job.job_id}</div>
                  </div>
                  <div className="flex items-center gap-4">
                    <span className="text-xs text-slate-500">{job.progress_percent}%</span>
                    <StatusBadge status={job.status} />
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
    </Layout>
  );
}
