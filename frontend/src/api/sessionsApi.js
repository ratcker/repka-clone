import { apiRequest } from "./client.js";

function withQuery(path, filters = {}) {
  const params = new URLSearchParams(
    Object.entries(filters).filter(([, value]) => value && value !== "all"),
  );
  return params.size ? `${path}?${params}` : path;
}

export async function getSessions(filters) {
  const data = await apiRequest(withQuery("/sessions", filters));
  return Array.isArray(data) ? data : data?.items || [];
}

export function createSession(payload) {
  return apiRequest("/sessions", { method: "POST", body: JSON.stringify(payload) });
}

export function updateSessionStatus(sessionId, action, payload) {
  return apiRequest(`/sessions/${sessionId}/${action}`, {
    method: "POST",
    body: payload ? JSON.stringify(payload) : undefined,
  });
}

export function getSessionReview(sessionId) {
  return apiRequest(`/sessions/${sessionId}/review`);
}
