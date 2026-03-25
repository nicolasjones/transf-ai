import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { auth } from '@/lib/api'

interface AuthState {
  user: { id: string; email: string; name: string; avatar_url?: string } | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (email: string, password: string, name: string) => Promise<void>
  logout: () => void
  fetchMe: () => Promise<void>
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      loading: false,

      login: async (email, password) => {
        set({ loading: true })
        try {
          const data = await auth.login(email, password)
          set({ user: data.user })
        } finally {
          set({ loading: false })
        }
      },

      register: async (email, password, name) => {
        set({ loading: true })
        try {
          const data = await auth.register(email, password, name)
          set({ user: data.user })
        } finally {
          set({ loading: false })
        }
      },

      logout: () => {
        auth.logout()
        set({ user: null })
        if (typeof window !== 'undefined') window.location.href = '/login'
      },

      fetchMe: async () => {
        try {
          const user = await auth.me()
          set({ user })
        } catch {
          set({ user: null })
        }
      },
    }),
    { name: 'auth-store', partialize: (s) => ({ user: s.user }) }
  )
)
