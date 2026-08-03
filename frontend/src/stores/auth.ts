import { defineStore } from 'pinia'
import type { User } from '@/types'

interface AuthState {
  token: string | null
  user: User | null
  pendingPrompt: string | null
}

const TOKEN_KEY = 'atoms_token'
const USER_KEY = 'atoms_user'

export const useAuthStore = defineStore('auth', {
  state: (): AuthState => ({
    token: localStorage.getItem(TOKEN_KEY),
    user: JSON.parse(localStorage.getItem(USER_KEY) || 'null'),
    pendingPrompt: null,
  }),
  getters: {
    isAuthenticated: (state) => !!state.token,
  },
  actions: {
    setSession(token: string, user: User) {
      this.token = token
      this.user = user
      localStorage.setItem(TOKEN_KEY, token)
      localStorage.setItem(USER_KEY, JSON.stringify(user))
    },
    logout() {
      this.token = null
      this.user = null
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem(USER_KEY)
    },
    setPendingPrompt(prompt: string | null) {
      this.pendingPrompt = prompt
    },
    consumePendingPrompt(): string | null {
      const p = this.pendingPrompt
      this.pendingPrompt = null
      return p
    },
  },
})
