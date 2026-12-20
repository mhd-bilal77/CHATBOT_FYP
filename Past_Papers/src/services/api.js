// src/services/api.js
/**
 * Central API service.
 * All base URL / credentials config lives here — no hardcoded values elsewhere.
 */

const BASE_URL = process.env.REACT_APP_API_URL || 'http://127.0.0.1:8000/api';

// The token LoginForm saves; the backend needs it to upload, edit or delete (admins only)
export const AUTH_KEYS = ['authToken', 'userRole', 'userId', 'userName', 'userEmail', 'userClass'];

async function request(path, options = {}) {
  const url = `${BASE_URL}${path}`;
  const token = localStorage.getItem('authToken');
  const res = await fetch(url, {
    ...options,
    headers: {
      ...(token ? { Authorization: `Token ${token}` } : {}),
      ...(options.headers || {}),
    },
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: res.statusText }));
    const message = err.error || err.detail || 'API error';
    throw Object.assign(new Error(message), { data: err, status: res.status });
  }

  if (res.status === 204) return null;
  return res.json();
}

function jsonRequest(path, method, body) {
  return request(path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

function formRequest(path, method, formData) {
  return request(path, { method, body: formData });
}

// ── Auth ───────────────────────────────────────────────────────────────────────
export const auth = {
  signup: (data) => jsonRequest('/signup/', 'POST', data),
  login: (data) => jsonRequest('/login/', 'POST', data),
  // Ends the token on the server (if it is still valid) and forgets the login here
  logout: async () => {
    try {
      if (localStorage.getItem('authToken')) await request('/logout/', { method: 'POST' });
    } catch (e) {
      // already logged out on the server: nothing to do
    }
    AUTH_KEYS.forEach((k) => localStorage.removeItem(k));
  },
  isAdmin: () => !!localStorage.getItem('authToken') && localStorage.getItem('userRole') === 'Admin',
};

// ── Notes ──────────────────────────────────────────────────────────────────────
export const notes = {
  list: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/notes/${qs ? '?' + qs : ''}`);
  },
  upload: (formData) => formRequest('/notes/upload/', 'POST', formData),
  update: (id, formData) => formRequest(`/notes/${id}/`, 'PUT', formData),
  delete: (id) => request(`/notes/${id}/`, { method: 'DELETE' }),
};

// ── Past Papers ────────────────────────────────────────────────────────────────
export const pastPapers = {
  list: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/past-papers/${qs ? '?' + qs : ''}`);
  },
  upload: (formData) => formRequest('/past-papers/upload/', 'POST', formData),
  update: (id, formData) => formRequest(`/past-papers/${id}/`, 'PUT', formData),
  delete: (id) => request(`/past-papers/${id}/`, { method: 'DELETE' }),
};

// ── Chatbot ────────────────────────────────────────────────────────────────────
export const chatbot = {
  send: (data) => jsonRequest('/chatbot/', 'POST', data),
};

// ── Paper Generation ───────────────────────────────────────────────────────────
export const paperGen = {
  generate: (data) => jsonRequest('/generate-paper/', 'POST', data),
};