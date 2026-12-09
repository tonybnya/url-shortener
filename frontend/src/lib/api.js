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
    const detail = typeof data?.detail === "string" ? data.detail : null;
    throw new Error(detail ?? `Login failed (${response.status})`);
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
    const detail = typeof data?.detail === "string" ? data.detail : null;
    throw new Error(detail ?? `Signup failed (${response.status})`);
  }
  return data;
}
