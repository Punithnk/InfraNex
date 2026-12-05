const API_URL = (import.meta.env.VITE_API_URL?.trim() || (import.meta.env.DEV ? 'http://127.0.0.1:8000' : '')).replace(/\/+$/, '')

function authHeaders(headers = {}) {
  const token = localStorage.getItem('infranex_token')
  return token ? { ...headers, Authorization: `Bearer ${token}` } : headers
}

async function fetchApi(path, options) {
  if (!API_URL) {
    throw new Error('The API is not configured. Set VITE_API_URL in your Netlify environment variables to your deployed backend URL, then redeploy.')
  }
  try {
    return await fetch(`${API_URL}${path}`, options)
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error('Could not connect to the API. Check that VITE_API_URL points to your deployed backend and that its CORS_ORIGINS includes this site.')
    }
    throw error
  }
}

async function request(path, options = {}) {
  const headers = authHeaders({ ...(options.headers || {}) })
  if (!(options.body instanceof FormData) && options.body) headers['Content-Type'] = 'application/json'
  const response = await fetchApi(path, { ...options, headers })
  if (!response.ok) {
    const detail = await response.json().catch(() => ({ detail: 'Request failed' }))
    throw new Error(detail.detail || 'Request failed')
  }
  if (response.status === 204) return null
  return response.json()
}

async function download(path) {
  const response = await fetchApi(path, { headers: authHeaders() })
  if (!response.ok) {
    const detail = await response.json().catch(() => ({ detail: 'Download failed' }))
    throw new Error(detail.detail || 'Download failed')
  }
  return response.blob()
}

export const api = {
  login: (email, password) => request('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  register: (payload) => request('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  projects: {
    list: () => request('/projects'),
    create: (payload) => request('/projects', { method: 'POST', body: JSON.stringify(payload) }),
  },
  boq: {
    list: (projectId) => request(`/projects/${projectId}/boq`),
    create: (projectId, payload) => request(`/projects/${projectId}/boq`, { method: 'POST', body: JSON.stringify(payload) }),
  },
  records: {
    list: (projectId) => request(`/projects/${projectId}/site-records`),
    create: (projectId, payload) => request(`/projects/${projectId}/site-records`, { method: 'POST', body: JSON.stringify(payload) }),
  },
  measurements: {
    list: (projectId) => request(`/projects/${projectId}/measurements`),
    register: (projectId) => request(`/projects/${projectId}/measurement-register`),
    create: (projectId, payload) => request(`/projects/${projectId}/measurements`, { method: 'POST', body: JSON.stringify(payload) }),
    submit: (measurementId) => request(`/measurements/${measurementId}/submit`, { method: 'POST' }),
    approve: (measurementId) => request(`/measurements/${measurementId}/approve`, { method: 'POST' }),
  },
  attachments: {
    list: (projectId) => request(`/projects/${projectId}/attachments`),
    upload: (projectId, file, measurementId) => {
      const body = new FormData()
      body.append('file', file)
      const query = measurementId ? `?measurement_id=${encodeURIComponent(measurementId)}` : ''
      return request(`/projects/${projectId}/attachments${query}`, { method: 'POST', body })
    },
    download: (attachmentId) => download(`/attachments/${attachmentId}/download`),
  },
  bills: {
    list: (projectId) => request(`/projects/${projectId}/bills`),
    create: (projectId, payload) => request(`/projects/${projectId}/bills`, { method: 'POST', body: JSON.stringify(payload) }),
    export: (billId, format) => download(`/bills/${billId}/export.${format}`),
  },
}
