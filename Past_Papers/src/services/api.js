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

/**
 * POST with stream: true. The backend sends one JSON object per line while the AI writes:
 * {"delta": text} pieces, then the finished result with "done": true, or {"error": message}.
 * onText(textSoFar) is called as pieces arrive; resolves with the finished result.
 */
async function streamRequest(path, body, onText) {
  const token = localStorage.getItem('authToken');
  const res = await fetch(`${BASE_URL}${path}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Token ${token}` } : {}),
    },
    body: JSON.stringify({ ...body, stream: true }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: res.statusText }));
    throw Object.assign(new Error(err.error || err.detail || 'API error'), { data: err, status: res.status });
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  let soFar = '';
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop();
    for (const line of lines) {
      if (!line.trim()) continue;
      const event = JSON.parse(line);
      if (event.error) throw new Error(event.error);
      if (event.done) return event;
      soFar += event.delta;
      onText(soFar);
    }
  }
  throw new Error('The connection closed before the answer was finished. Please try again.');
}

/** Raw text while the AI is still writing: hide the calculator's << >> markers. */
export function readableDraft(text) {
  return text.replace(/<<|>>/g, '');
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
  // Shows the answer while it is written: onText(textSoFar); resolves with {response, mode}
  stream: (data, onText) => streamRequest('/chatbot/', data, onText),
};

// ── Paper Generation ───────────────────────────────────────────────────────────
export const paperGen = {
  generate: (data) => jsonRequest('/generate-paper/', 'POST', data),
  // Shows the paper while it is written: onText(textSoFar); resolves with {generated_paper, paper_info}
  stream: (data, onText) => streamRequest('/generate-paper/', data, onText),
};