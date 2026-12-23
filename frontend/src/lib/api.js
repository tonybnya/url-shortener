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

// Present only when signed in: guest create/preview must send no header at
// all (an invalid one is a 401 on the backend, not a silent guest downgrade).
function authHeaders() {
  const token = getAccessToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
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

export async function deleteAccount() {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}/api/v1/auth/me`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${getAccessToken()}` },
    });
  } catch {
    throw new Error("Could not reach the server. Try again later.");
  }

  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw toError(data, `Could not delete your account (${response.status})`);
  }
}

export async function changePassword({ current_password, new_password }) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}/api/v1/auth/change-password`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${getAccessToken()}`,
      },
      body: JSON.stringify({ current_password, new_password }),
    });
  } catch {
    throw new Error("Could not reach the server. Try again later.");
  }

  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw toError(data, `Could not change your password (${response.status})`);
  }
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
    throw toError(data, `Could not load your urls (${response.status})`);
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
        ...authHeaders(),
      },
      body: JSON.stringify({ long_url, title, custom_alias, expires_at }),
    });
  } catch {
    throw new Error("Could not reach the server. Try again later.");
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw toError(data, `Could not create the url (${response.status})`);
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
    throw toError(data, `Could not delete the url (${response.status})`);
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

export async function previewUrl(longUrl) {
  try {
    const response = await fetch(`${API_BASE_URL}/api/v1/urls/preview`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...authHeaders(),
      },
      body: JSON.stringify({ url: longUrl }),
    });
    if (!response.ok) {
      return null;
    }
    return await response.json();
  } catch {
    return null;
  }
}

export function getShortUrl(shortCode) {
  return `${API_BASE_URL}/${shortCode}`;
}

async function fetchExport(path) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      headers: { Authorization: `Bearer ${getAccessToken()}` },
    });
  } catch {
    throw new Error("Could not reach the server. Try again later.");
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw toError(data, `Export failed (${response.status})`);
  }
  return response;
}

export async function downloadExport(path, filename) {
  const response = await fetchExport(path);
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

export async function fetchExportJson(path) {
  const response = await fetchExport(path);
  return response.json();
}

export function datedFilename(base, extension) {
  const stamp = new Date()
    .toISOString()
    .slice(0, 19)
    .replace("T", "_")
    .replaceAll(":", "-");
  return `${base}-${stamp}.${extension}`;
}
