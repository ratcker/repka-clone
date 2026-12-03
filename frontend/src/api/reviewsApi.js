import { apiRequest } from "./client.js";

export function createSessionReview(sessionId, payload) {
  return apiRequest(`/sessions/${sessionId}/review`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getSessionReview(sessionId) {
  return apiRequest(`/sessions/${sessionId}/review`);
}

export async function getUserReviews(userId) {
  const data = await apiRequest(`/users/${userId}/reviews`, { skipAuth: true });
  return Array.isArray(data) ? data : data?.items || [];
}
