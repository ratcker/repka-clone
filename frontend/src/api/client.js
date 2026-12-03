const RAW_API_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000/api/v1").replace(
  /\/$/,
  "",
);

const ACCESS_TOKEN_KEY = "accessToken";
const REFRESH_TOKEN_KEY = "refreshToken";

export function getAccessToken() {
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

export function setAuthTokens({ accessToken, refreshToken }) {
  if (accessToken) {
    localStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
  }
  if (refreshToken) {
    localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
  }
}

export function clearAuthTokens() {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
}

function buildUrl(path) {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  if (RAW_API_URL.endsWith("/api/v1") && normalizedPath.startsWith("/api/v1/")) {
    return `${RAW_API_URL}${normalizedPath.slice("/api/v1".length)}`;
  }
  return `${RAW_API_URL}${normalizedPath}`;
}

export class ApiError extends Error {
  constructor(message, { status = 500, code = "UNKNOWN_ERROR", details = [] } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

let refreshPromise = null;

async function performRefreshTokens() {
  const refreshToken = getRefreshToken();
  if (!refreshToken) {
    return false;
  }

  try {
    const response = await fetch(buildUrl("/auth/refresh"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refreshToken }),
    });

    if (!response.ok) {
      clearAuthTokens();
      return false;
    }

    const data = await response.json();
    setAuthTokens(data);
    return true;
  } catch {
    return false;
  }
}

async function tryRefreshTokens() {
  if (!refreshPromise) {
    refreshPromise = performRefreshTokens().finally(() => {
      refreshPromise = null;
    });
  }
  return refreshPromise;
}

export async function apiRequest(path, options = {}) {
  const { skipAuth = false, _retried = false, headers: customHeaders, ...restOptions } = options;
  const token = skipAuth ? null : getAccessToken();

  const response = await fetch(buildUrl(path), {
    ...restOptions,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...customHeaders,
    },
  });

  if (response.status === 401 && !skipAuth && !_retried) {
    const refreshed = await tryRefreshTokens();
    if (refreshed) {
      return apiRequest(path, { ...options, _retried: true });
    }
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const errorObj = data?.error;
    const detailMessage =
      typeof data?.detail === "string"
        ? data.detail
        : Array.isArray(data?.detail)
          ? data.detail.map((item) => item?.msg || JSON.stringify(item)).join("; ")
          : null;

    const message =
      errorObj?.message || data?.message || detailMessage || `Ошибка сервера: ${response.status}`;

    throw new ApiError(message, {
      status: response.status,
      code: errorObj?.code || "HTTP_ERROR",
      details: errorObj?.details || (Array.isArray(data?.detail) ? data.detail : []),
    });
  }

  return data;
}

export function registerUser({ email, password, displayName, acceptedTerms }) {
  return apiRequest("/auth/register", {
    method: "POST",
    skipAuth: true,
    body: JSON.stringify({ email, password, displayName, acceptedTerms }),
  });
}

export async function loginUser({ email, password }) {
  const data = await apiRequest("/auth/login", {
    method: "POST",
    skipAuth: true,
    body: JSON.stringify({ email, password }),
  });
  setAuthTokens(data);
  return data;
}

export async function logoutUser() {
  const refreshToken = getRefreshToken();
  try {
    return await apiRequest("/auth/logout", {
      method: "POST",
      body: JSON.stringify({ refreshToken }),
    });
  } finally {
    clearAuthTokens();
  }
}

export function getCurrentUser() {
  return apiRequest("/auth/me");
}

export function getMyProfile() {
  return apiRequest("/users/me/profile");
}

export function updateMyProfile(updates) {
  return apiRequest("/users/me/profile", {
    method: "PATCH",
    body: JSON.stringify(updates),
  });
}

export function getPublicProfile(userId) {
  return apiRequest(`/users/${userId}`, { skipAuth: true });
}

