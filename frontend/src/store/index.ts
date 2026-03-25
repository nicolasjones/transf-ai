/**
 * src/store/index.ts — Estado global con Zustand.
 * Divide en slices: auth, projects, pipeline, ui.
 */

import { create } from 'zustand'
import { persist } from 'zustand/middleware'

// ─── Types ────────────────────────────────────────────────────────────────────

interface User {
  id: string
  email: string
  name: string
  avatar_url?: string | null
}

interface Proyecto {
  id: string
  nombre_cliente: string
  industria: string
  objetivo: string
  estado: string
  transcripciones_count: number
  ultimo_pipeline_at?: string | null
  created_at: string
  updated_at: string
}

interface JobProgress {
  job_id: string
  estado: string
  fase_actual?: string
  progreso: number
  agentes_completados: string[]
  error_message?: string | null
  tokens_consumidos?: number | null
}

interface Toast {
  id: string
  type: 'success' | 'error' | 'info' | 'warning'
  message: string
}

// ─── Store ────────────────────────────────────────────────────────────────────

interface AppStore {
  // Auth
  user: User | null
  token: string | null
  setAuth: (user: User, token: string) => void
  clearAuth: () => void

  // Projects
  proyectos: Proyecto[]
  selectedProyecto: Proyecto | null
  setProyectos: (proyectos: Proyecto[]) => void
  setSelectedProyecto: (proyecto: Proyecto | null) => void
  upsertProyecto: (proyecto: Proyecto) => void

  // Pipeline / Jobs
  activeJob: JobProgress | null
  setActiveJob: (job: JobProgress | null) => void
  updateJobProgress: (update: Partial<JobProgress>) => void

  // Diagnosis cache (evitar re-fetch)
  diagnosisCache: Record<string, any>
  setDiagnosis: (proyectoId: string, data: any) => void
  getDiagnosis: (proyectoId: string) => any | null

  // UI
  sidebarOpen: boolean
  toasts: Toast[]
  setSidebarOpen: (open: boolean) => void
  addToast: (toast: Omit<Toast, 'id'>) => void
  removeToast: (id: string) => void
}

let toastId = 0

export const useAppStore = create<AppStore>()(
  persist(
    (set, get) => ({
      // Auth
      user: null,
      token: null,
      setAuth: (user, token) => set({ user, token }),
      clearAuth: () => set({ user: null, token: null, proyectos: [], diagnosisCache: {} }),

      // Projects
      proyectos: [],
      selectedProyecto: null,
      setProyectos: (proyectos) => set({ proyectos }),
      setSelectedProyecto: (proyecto) => set({ selectedProyecto: proyecto }),
      upsertProyecto: (proyecto) => set((state) => {
        const idx = state.proyectos.findIndex(p => p.id === proyecto.id)
        if (idx >= 0) {
          const updated = [...state.proyectos]
          updated[idx] = proyecto
          return { proyectos: updated }
        }
        return { proyectos: [proyecto, ...state.proyectos] }
      }),

      // Pipeline
      activeJob: null,
      setActiveJob: (job) => set({ activeJob: job }),
      updateJobProgress: (update) => set((state) => ({
        activeJob: state.activeJob ? { ...state.activeJob, ...update } : null
      })),

      // Diagnosis cache
      diagnosisCache: {},
      setDiagnosis: (proyectoId, data) => set((state) => ({
        diagnosisCache: { ...state.diagnosisCache, [proyectoId]: data }
      })),
      getDiagnosis: (proyectoId) => get().diagnosisCache[proyectoId] ?? null,

      // UI
      sidebarOpen: true,
      toasts: [],
      setSidebarOpen: (open) => set({ sidebarOpen: open }),
      addToast: (toast) => {
        const id = String(++toastId)
        set((state) => ({ toasts: [...state.toasts, { ...toast, id }] }))
        setTimeout(() => get().removeToast(id), 4000)
      },
      removeToast: (id) => set((state) => ({
        toasts: state.toasts.filter(t => t.id !== id)
      })),
    }),
    {
      name: 'transf-ai-store',
      partialize: (state) => ({ user: state.user, token: state.token }),
    }
  )
)

// ─── Helpers ──────────────────────────────────────────────────────────────────

export const useAuth = () => useAppStore(s => ({ user: s.user, token: s.token, setAuth: s.setAuth, clearAuth: s.clearAuth }))
export const useToast = () => useAppStore(s => s.addToast)
export const useActiveJob = () => useAppStore(s => ({ activeJob: s.activeJob, setActiveJob: s.setActiveJob, updateJobProgress: s.updateJobProgress }))
