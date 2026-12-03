import { apiRequest } from "./client.js";

export function getUserMetrics(userId) {
  return apiRequest(`/users/${userId}/metrics`, { skipAuth: true });
}
