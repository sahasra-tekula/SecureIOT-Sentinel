import axios from 'axios'

export const api = axios.create({ baseURL: import.meta.env?.VITE_API_URL || '/api', timeout: 20000 })

export function setCredentials(username, password) {
  const bytes = new TextEncoder().encode(`${username}:${password}`)
  api.defaults.headers.common.Authorization = `Basic ${btoa(String.fromCharCode(...bytes))}`
}

export function clearCredentials() {
  delete api.defaults.headers.common.Authorization
}

export function errorMessage(error) {
  if (error?.response?.status === 401 && error.config?.url === '/auth/me') {
    return 'Sign-in failed. Use the ADMIN_USERNAME and ADMIN_PASSWORD values from backend/.env. Copy only the value after =. Restart the backend if you edited that file.'
  }
  const detail = error?.response?.data?.detail
  if (Array.isArray(detail)) return detail.map(item => `${item.loc.slice(1).join('.')}: ${item.msg}`).join(' · ')
  return typeof detail === 'string' ? detail : 'Cannot reach the monitoring service. Check that the backend is running, then retry.'
}

