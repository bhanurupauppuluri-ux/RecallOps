const API_BASE = '/api'

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  })

  const text = await res.text()
  let data = null
  try {
    data = text ? JSON.parse(text) : null
  } catch {
    data = { detail: text }
  }

  if (!res.ok) {
    const message = data?.detail || data?.message || `HTTP ${res.status}`
    throw new Error(message)
  }
  return data
}

export const api = {
  getHealth: (probe = false) => request(`/health?probe=${probe ? 'true' : 'false'}`),
  listIncidents: () => request('/incidents'),
  getIncident: (id) => request(`/incidents/${encodeURIComponent(id)}`),
  createIncident: (payload) =>
    request('/incidents', { method: 'POST', body: JSON.stringify(payload) }),
  investigateIncident: (id) =>
    request(`/incidents/${encodeURIComponent(id)}/investigate`, { method: 'POST' }),
  addAttempt: (id, payload) =>
    request(`/incidents/${encodeURIComponent(id)}/attempts`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  resolveIncident: (id, payload) =>
    request(`/incidents/${encodeURIComponent(id)}/resolve`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  recallMemory: (payload) =>
    request('/memory/recall', { method: 'POST', body: JSON.stringify(payload) }),
  reflectMemory: (payload) =>
    request('/memory/reflect', { method: 'POST', body: JSON.stringify(payload) }),
}
