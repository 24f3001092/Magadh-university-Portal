import { defineStore } from 'pinia'

async function api(path, options = {}) {
  const csrf = document.cookie
    .split('; ')
    .find((row) => row.startsWith('csrf_token='))
    ?.split('=')[1]
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) }
  if (csrf) headers['X-CSRF-Token'] = decodeURIComponent(csrf)
  const resp = await fetch(`/api/v1${path}`, { ...options, headers, credentials: 'same-origin' })
  const body = await resp.json().catch(() => ({}))
  if (!resp.ok) throw new Error(body.error || `Request failed (${resp.status})`)
  return body
}

export const useAuthStore = defineStore('auth', {
  state: () => ({ user: null, loading: false }),
  actions: {
    async me() {
      this.loading = true
      try {
        const body = await api('/auth/me')
        this.user = body.user
      } finally {
        this.loading = false
      }
    },
    async login(identifier, password) {
      const body = await api('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ identifier, password }),
      })
      if (body.two_fa_required) {
        throw new Error('two_fa_required')
      }
      this.user = body.user
      return this.user
    },
    async logout() {
      await api('/auth/logout', { method: 'POST' }).catch(() => {})
      this.user = null
    },
  },
})
