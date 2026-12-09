// Defaults to the local FastAPI backend. Set VITE_API_URL in production.
const API_BASE_URL = (
  import.meta.env?.VITE_API_URL ?? "http://localhost:8000"
).replace(/\/$/, "");

const ACCESS_TOKEN_KEY =
  import.meta.env?.VITE_ACCESS_TOKEN_KEY || "shortli_access_token";

export function saveAccessToken(token) {
  localStorage.setItem(ACCESS_TOKEN_KEY, token);
}

export function getAccessToken() {
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function clearAccessToken() {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
}

export async function getCurrentUser() {
  const token = getAccessToken();
  if (!token) {
    return null;
  }
  try {
    const response = await fetch(`${API_BASE_URL}/api/v1/auth/me`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!response.ok) {
      clearAccessToken();
      return null;
    }
    return await response.json();
  } catch {
    return null;
  }
}

function toError(data, fallback) {
  const detail = typeof data?.detail === "string" ? data.detail : null;
  return new Error(detail ?? fallback);
}

export async function login({ username, password }) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}/api/v1/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: username.trim(), password }),
    });
  } catch {
    throw new Error("Could not reach the server. Try again later.");
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw toError(data, `Login failed (${response.status})`);
  }
  return data;
}

export async function register({ username, password }) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}/api/v1/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: username.trim(), password }),
    });
  } catch {
    throw new Error("Could not reach the server. Try again later.");
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw toError(data, `Signup failed (${response.status})`);
  }
  return data;
}

export async function listUrls({ limit = 50, offset = 0, q = "", kind = "all", expiry = "all" } = {}) {
  const params = new URLSearchParams({ limit, offset });
  if (q.trim()) {
    params.set("q", q.trim());
  }
  if (kind !== "all") {
    params.set("kind", kind);
  }
  if (expiry !== "all") {
    params.set("expiry", expiry);
  }
  let response;
  try {
    response = await fetch(`${API_BASE_URL}/api/v1/urls?${params}`, {
      headers: { Authorization: `Bearer ${getAccessToken()}` },
    });
  } catch {
    throw new Error("Could not reach the server. Try again later.");
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw toError(data, `Could not load your links (${response.status})`);
  }
  // Older backends returned a bare array with no total.
  return Array.isArray(data) ? { items: data, total: data.length } : data;
}

export async function createUrl({ long_url, title, custom_alias, expires_at }) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}/api/v1/urls`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${getAccessToken()}`,
      },
      body: JSON.stringify({ long_url, title, custom_alias, expires_at }),
    });
  } catch {
    throw new Error("Could not reach the server. Try again later.");
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw toError(data, `Could not create the link (${response.status})`);
  }
  // 201 means a new code was minted; 200 means the long url already had one.
  return { url: data, reused: response.status === 200 };
}

export async function deleteUrl(shortCode) {
  let response;
  try {
    response = await fetch(
      `${API_BASE_URL}/api/v1/urls/${encodeURIComponent(shortCode)}`,
      {
        method: "DELETE",
        headers: { Authorization: `Bearer ${getAccessToken()}` },
      },
    );
  } catch {
    throw new Error("Could not reach the server. Try again later.");
  }

  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw toError(data, `Could not delete the link (${response.status})`);
  }
}

export async function getAdminStats() {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}/api/v1/admin/stats`, {
      headers: { Authorization: `Bearer ${getAccessToken()}` },
    });
  } catch {
    throw new Error("Could not reach the server. Try again later.");
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw toError(data, `Could not load analytics (${response.status})`);
  }
  return data;
}

export function getShortUrl(shortCode) {
  return `${API_BASE_URL}/api/v1/urls/${shortCode}`;
}
