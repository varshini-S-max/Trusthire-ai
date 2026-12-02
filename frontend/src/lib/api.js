const BASE = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '')
const TOKEN_KEY = 'trusthire-token'

export const tokenStore = {
  get: () => { try { return localStorage.getItem(TOKEN_KEY) } catch { return null } },
  set: (t) => { try { localStorage.setItem(TOKEN_KEY, t) } catch { /* storage unavailable */ } },
  clear: () => { try { localStorage.removeItem(TOKEN_KEY) } catch { /* storage unavailable */ } },
}

function messageFrom(data, status) {
  const d = data && data.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d) && d.length) {
    const f = d[0]
    const field = Array.isArray(f.loc) ? f.loc[f.loc.length - 1] : ''
    if (field === 'email') return 'Please enter a valid email address.'
    if (field === 'password') return 'Password must be at least 8 characters.'
    if (field === 'name') return 'Name must be between 2 and 80 characters.'
    return `${field ? field + ': ' : ''}${f.msg || 'Invalid input'}`
  }
  if (status === 413) return 'That file is too large.'
  return `Request failed (${status}).`
}

async function request(path, { method = 'GET', json, form } = {}) {
  const headers = {}
  const token = tokenStore.get()
  if (token) headers.Authorization = `Bearer ${token}`
  let body
  if (json !== undefined) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(json) }
  if (form) body = form
  let res
  try {
    res = await fetch(`${BASE}${path}`, { method, headers, body })
  } catch {
    throw new Error('Cannot reach the TrustHire server. Make sure the backend is running (see README).')
  }
  let data = null
  try { data = await res.json() } catch { /* empty body */ }
  if (!res.ok) {
    if (res.status === 401 && token) {
      tokenStore.clear()
      window.dispatchEvent(new Event('trusthire:logout'))
    }
    throw new Error(messageFrom(data, res.status))
  }
  return data
}

export const api = {
  health: () => request('/health'),
  register: (b) => request('/auth/register', { method: 'POST', json: b }),
  login: (b) => request('/auth/login', { method: 'POST', json: b }),
  me: () => request('/auth/me'),
  updateProfile: (name) => request('/auth/profile', { method: 'PUT', json: { name } }),
  changePassword: (b) => request('/auth/password', { method: 'PUT', json: b }),
  deleteAccount: () => request('/auth/account', { method: 'DELETE' }),
  companies: () => request('/companies'),
  verifyCompany: (b) => request('/company/verify', { method: 'POST', json: b }),
  analyze: ({ file, text, company }) => {
    const form = new FormData()
    if (file) form.append('file', file)
    if (text) form.append('text', text)
    if (company) form.append('company', company)
    return request('/analyze', { method: 'POST', form })
  },
  scans: () => request('/scans'),
  scan: (id) => request(`/scans/${id}`),
  deleteScan: (id) => request(`/scans/${id}`, { method: 'DELETE' }),
  clearScans: () => request('/scans', { method: 'DELETE' }),
  stats: () => request('/stats'),
}
