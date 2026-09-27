// ── URL resolution ─────────────────────────────────────────────────────────────
//
// The backend routes live at the root of NEXT_PUBLIC_API_BASE_URL.
// e.g.  https://rasacare.onrender.com/users
//       https://rasacare.onrender.com/patients
//
// When the env var is not set we fall back to the Render hostname + /api/v1
// (the backend mounts its router at /api/v1 by default).
//
const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL
  ? process.env.NEXT_PUBLIC_API_BASE_URL.replace(/\/$/, '')
  : 'https://rasacare.onrender.com/api/v1';

// ── Backend JWT store ──────────────────────────────────────────────────────────
//
// AuthContext calls setAuthToken() with the backend JWT it receives after
// exchanging the Supabase token via POST /auth/login/supabase.
// All subsequent admin API calls attach this token as Bearer.
//
let authToken: string | null = null;

export function setAuthToken(token: string) {
  authToken = token;
}

export function clearAuthToken() {
  authToken = null;
}

export function getAuthToken(): string | null {
  return authToken;
}

// ── Token exchange ─────────────────────────────────────────────────────────────

/**
 * Exchange a Supabase access_token for a RasaCare backend JWT.
 *
 * The backend endpoint (POST /auth/login/supabase):
 *   1. Verifies the Supabase JWT via the project's JWKS endpoint
 *   2. Upserts a user row with the requested role
 *   3. Returns a backend-signed JWT that deps.require_admin can validate
 *
 * Returns the raw backend access_token string.
 */
export async function exchangeSupabaseToken(supabaseToken: string, role: string = 'ADMIN'): Promise<string> {
  const url = `${API_BASE_URL}/auth/login/supabase`;
  const response = await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
    },
    body: JSON.stringify({ access_token: supabaseToken, role }),
  });

  if (!response.ok) {
    let detail = `Token exchange failed: ${response.status}`;
    try {
      const body = await response.json();
      detail = body?.detail || body?.message || detail;
    } catch {
      // ignore non-json body
    }
    throw new Error(detail);
  }

  const data = await response.json();
  if (!data?.access_token) {
    throw new Error('Backend did not return an access_token');
  }
  return data.access_token;
}

// ── Core fetch helper ─────────────────────────────────────────────────────────

interface FetchOptions extends RequestInit {
  headers?: Record<string, string>;
}

async function apiFetch(endpoint: string, options: FetchOptions = {}) {
  const url = endpoint.startsWith('http') ? endpoint : `${API_BASE_URL}${endpoint}`;

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...options.headers,
  };

  if (authToken) {
    headers['Authorization'] = `Bearer ${authToken}`;
  } else {
    // Fallback: try sessionStorage (survives HMR / soft refreshes)
    if (typeof window !== 'undefined') {
      const saved = sessionStorage.getItem('rcAdminBackendToken');
      if (saved) {
        setAuthToken(saved);
        headers['Authorization'] = `Bearer ${saved}`;
      }
    }
  }

  const response = await fetch(url, { ...options, headers });

  if (!response.ok) {
    const error = await response.text();
    throw new Error(`API error: ${response.status} - ${error}`);
  }

  if (response.status === 204) return null;
  return response.json();
}

// ── Users API ──────────────────────────────────────────────────────────────────

export async function getUsers(skip = 0, limit = 100) {
  return apiFetch(`/users?skip=${skip}&limit=${limit}`);
}

export async function getUserById(id: string) {
  return apiFetch(`/users/${id}`);
}

// ── Patients API ───────────────────────────────────────────────────────────────

export async function getPatients(skip = 0, limit = 100) {
  return apiFetch(`/patients?skip=${skip}&limit=${limit}`);
}

export async function getPatientById(id: string) {
  return apiFetch(`/patients/${id}`);
}

export async function searchPatients(query: string) {
  return apiFetch(`/patients/search?q=${encodeURIComponent(query)}`);
}

// ── Audit API ──────────────────────────────────────────────────────────────────

export async function getAuditLogs(action?: string, limit = 50, offset = 0) {
  const params = new URLSearchParams();
  if (action) params.append('action', action);
  params.append('limit', limit.toString());
  params.append('offset', offset.toString());
  return apiFetch(`/audit/logs?${params}`);
}

// ── Stats API ──────────────────────────────────────────────────────────────────

export async function getLiveStats() {
  return apiFetch('/stats/counts');
}

// ── Health check ───────────────────────────────────────────────────────────────

export async function checkHealth() {
  return apiFetch('/health');
}

// ── System status (unauthenticated health probe) ───────────────────────────────

export async function getSystemStatus() {
  const response = await fetch(`${API_BASE_URL}/health`);
  if (!response.ok) {
    throw new Error('System health check failed');
  }
  return response.json();
}

// ── Prescription stats ─────────────────────────────────────────────────────────

export async function getPrescriptionStats() {
  return apiFetch('/diet/stats');
}

// ── Active users count ─────────────────────────────────────────────────────────

export async function getActiveUsersCount() {
  return apiFetch('/stats/active-users');
}
