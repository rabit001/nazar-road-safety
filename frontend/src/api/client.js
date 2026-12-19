import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
});

export async function fetchHealth() {
  const { data } = await apiClient.get("/api/health");
  return data;
}

export async function fetchEvents(params = {}) {
  const { data } = await apiClient.get("/api/events", { params });
  return data;
}

export async function fetchEventById(eventId) {
  const { data } = await apiClient.get(`/api/events/${eventId}`);
  return data;
}

export async function fetchEventSummary() {
  const { data } = await apiClient.get("/api/events/summary");
  return data;
}

export async function updateEventStatus(eventId, status) {
  const { data } = await apiClient.patch(`/api/events/${eventId}/status`, {
    status,
  });
  return data;
}

export async function fetchVideoJobs(params = {}) {
  const { data } = await apiClient.get("/api/videos/jobs", { params });
  return data;
}

export async function uploadVideo(file, onUploadProgress, detectorType = "coco") {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await apiClient.post("/api/videos/upload", formData, {
    params: { detector_type: detectorType },
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress,
  });
  return data;
}

export async function fetchVideoJobStatus(jobId) {
  const { data } = await apiClient.get(`/api/videos/jobs/${jobId}`);
  return data;
}

export async function fetchVideoJobResults(jobId) {
  const { data } = await apiClient.get(`/api/videos/jobs/${jobId}/results`);
  return data;
}

export async function retryVideoJob(jobId) {
  const { data } = await apiClient.post(`/api/videos/jobs/${jobId}/retry`);
  return data;
}
