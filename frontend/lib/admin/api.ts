const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'https://rasacare-api.onrender.com';
const API_V1 = `${API_BASE_URL}/api/v1`;

let authToken: string | null = null;

export function setAuthToken(token: string) {
  authToken = token;
}

export function clearAuthToken() {
  authToken = null;
}

interface FetchOptions extends RequestInit {
  headers?: Record<string, string>;
}

async function apiFetch(endpoint: string, options: FetchOptions = {}) {
  const url = endpoint.startsWith('http') ? endpoint : `${API_V1}${endpoint}`;

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...options.headers,
  };

  if (authToken) {
    headers['Authorization'] = `Bearer ${authToken}`;
  } else {
    console.warn(`[API] No auth token for ${endpoint}`);
  }

  console.log(`[API] ${options.method || 'GET'} ${endpoint}`, {
    hasToken: !!authToken,
    tokenPreview: authToken ? `${authToken.substring(0, 20)}...` : 'none',
  });

  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (!response.ok) {
    const error = await response.text();
    console.error(`[API] ${response.status} - ${endpoint}`, error);
    throw new Error(`API error: ${response.status} - ${error}`);
  }

  if (response.status === 204) return null;
  return response.json();
}

// Auth API
export async function exchangeSupabaseToken(accessToken: string, role?: string): Promise<string> {
  const response = await fetch(`${API_V1}/auth/login/supabase`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ access_token: accessToken, role: role ?? null }),
  });

  if (!response.ok) {
    let message = 'Unable to obtain backend token';
    try {
      const body = await response.json();
      message = body?.detail || body?.message || message;
    } catch {
      // ignore
    }
    throw new Error(message);
  }

  const data = await response.json();
  return data.access_token;
}

// Users API
export async function getUsers(skip = 0, limit = 100) {
  return apiFetch(`/users?skip=${skip}&limit=${limit}`);
}

export async function getUserById(id: string) {
  return apiFetch(`/users/${id}`);
}

// Patients API
export async function getPatients(skip = 0, limit = 100) {
  return apiFetch(`/patients?skip=${skip}&limit=${limit}`);
}

export async function getPatientById(id: string) {
  return apiFetch(`/patients/${id}`);
}

export async function searchPatients(query: string) {
  return apiFetch(`/patients/search?q=${encodeURIComponent(query)}`);
}

// Audit API
export async function getAuditLogs(action?: string, limit = 50, offset = 0) {
  const params = new URLSearchParams();
  if (action) params.append('action', action);
  params.append('limit', limit.toString());
  params.append('offset', offset.toString());
  return apiFetch(`/audit/logs?${params}`);
}

// Stats API
export async function getLiveStats() {
  return apiFetch('/stats/counts');
}

// Health check
export async function checkHealth() {
  try {
    return await apiFetch('/health');
  } catch (error) {
    throw error;
  }
}

// System status
export async function getSystemStatus() {
  const response = await fetch(`${API_BASE_URL}/health`);
  if (!response.ok) {
    throw new Error('System health check failed');
  }
  return response.json();
}

// Prescription stats
export async function getPrescriptionStats() {
  return apiFetch('/diet/stats');
}

// Active users count
export async function getActiveUsersCount() {
  return apiFetch('/stats/active-users');
}
