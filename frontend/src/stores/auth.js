import { defineStore } from 'pinia'
import { api } from '../api'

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
