/**
 * lib/api.ts — Cliente HTTP tipado para todos los endpoints.
 */

import axios, { AxiosInstance, AxiosError } from 'axios'

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001/api/v1'

const http: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
})

http.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('access_token')
    if (token) config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

http.interceptors.response.use(
  (res) => res,
  (error: AxiosError<{ code: string; message: string }>) => {
    if (error.response?.status === 401 && typeof window !== 'undefined') {
      localStorage.removeItem('access_token')
      window.location.href = '/login'
    }
    const msg = error.response?.data?.message || error.message
    const code = error.response?.data?.code || 'UNKNOWN_ERROR'
    const status = error.response?.status || 0
    throw new ApiError(msg, code, status)
  }
)

export class ApiError extends Error {
  constructor(message: string, public code: string, public status: number) {
    super(message)
  }
}

export const auth = {
  login: async (email: string, password: string) => {
    const res = await http.post('/auth/login', { email, password })
    localStorage.setItem('access_token', res.data.access_token)
    return res.data
  },
  register: async (email: string, password: string, name: string) => {
    const res = await http.post('/auth/register', { email, password, name })
    localStorage.setItem('access_token', res.data.access_token)
    return res.data
  },
  me: async () => (await http.get('/auth/me')).data,
  logout: () => {
    localStorage.removeItem('access_token')
    http.post('/auth/logout').catch(() => {})
  },
}

export interface Proyecto {
  id: string; nombre_cliente: string; industria: string; tamano?: string
  objetivo: string; restricciones: string[]; prioridades: string[]
  areas_entrevistadas: string[]; areas_pendientes: string[]
  estado: 'borrador'|'en_diagnostico'|'pipeline_corriendo'|'completado'|'archivado'
  transcripciones_count: number; ultimo_pipeline_at?: string
  created_at: string; updated_at: string
}

export const projects = {
  list: async (params?: { page?: number; estado?: string; industria?: string }) =>
    (await http.get('/projects', { params })).data as { items: Proyecto[]; total: number; page: number; page_size: number },
  get: async (id: string) => (await http.get(`/projects/${id}`)).data as Proyecto,
  create: async (data: Partial<Proyecto>) => (await http.post('/projects', data)).data as Proyecto,
  update: async (id: string, data: Partial<Proyecto>) => (await http.patch(`/projects/${id}`, data)).data as Proyecto,
  archive: async (id: string) => http.delete(`/projects/${id}`),
}

export interface Transcripcion {
  id: string; proyecto_id: string; area?: string; fecha_reunion?: string
  participantes: string[]; word_count: number; embeddings_indexados: boolean; created_at: string
}

export const transcriptions = {
  list: async (projectId: string) => (await http.get(`/projects/${projectId}/transcriptions`)).data as Transcripcion[],
  create: async (projectId: string, data: { contenido: string; area?: string; fecha_reunion?: string; participantes?: string[] }) =>
    (await http.post(`/projects/${projectId}/transcriptions`, data)).data as Transcripcion,
}

export interface Job {
  job_id: string; proyecto_id: string
  estado: 'encolado'|'corriendo'|'completado'|'fallido'|'cancelado'
  fase_actual?: string; progreso: number; agentes_completados: string[]
  error_message?: string; created_at: string; completed_at?: string; tokens_consumidos?: number
}

export const pipeline = {
  run: async (projectId: string, data?: { transcripcion_ids?: string[]; agentes?: string[] }) =>
    (await http.post(`/projects/${projectId}/run`, data || {})).data as Job,
  getJob: async (jobId: string) => (await http.get(`/projects/jobs/${jobId}`)).data as Job,
}

export const diagnosis = {
  get: async (projectId: string) => (await http.get(`/projects/${projectId}/diagnosis`)).data,
}

export interface Pregunta {
  id: string; texto: string; area?: string; cuadrante?: string
  fuente: 'usuario'|'ia'|'biblioteca_industria'; prioridad: string
  respondida: boolean; respuesta_extraida?: string; cita_textual?: string; confianza_respuesta?: string
}

export const questions = {
  list: async (projectId: string, params?: { fuente?: string; respondida?: boolean }) =>
    (await http.get(`/projects/${projectId}/questions`, { params })).data as Pregunta[],
  create: async (projectId: string, data: { texto: string; area?: string; cuadrante?: string; prioridad?: string }) =>
    (await http.post(`/projects/${projectId}/questions`, data)).data as Pregunta,
  generate: async (projectId: string) =>
    (await http.post(`/projects/${projectId}/questions/generate`)).data as { sugeridas_ia: Partial<Pregunta>[]; gaps_industria: Partial<Pregunta>[] },
  delete: async (projectId: string, questionId: string) => http.delete(`/projects/${projectId}/questions/${questionId}`),
}

export const chat = {
  send: async (projectId: string, mensaje: string, transcripcionIds?: string[]) =>
    (await http.post(`/projects/${projectId}/chat`, { mensaje, transcripcion_ids: transcripcionIds || [] }, { timeout: 120000 })).data as
      { respuesta: string; fuentes: Array<{ fragmento: string; relevancia: number }>; tokens_usados: number },
}

export type ExportFormato = 'pdf'|'pptx'|'docx'
export type ExportArtefacto = 'estrategia_diagnostico'|'matriz_stakeholders'|'matriz_impacto'|'mapa_asis'|'plan_change_management'|'cronograma'|'propuesta_comercial'|'encuesta_madurez'|'informe_ejecutivo'|'diagrama_madurez'

export const exportApi = {
  download: async (projectId: string, artefacto: ExportArtefacto, formato: ExportFormato, destinatario: string = 'directorio') =>
    (await http.post(`/projects/${projectId}/export`, { artefacto, formato, destinatario }, { responseType: 'blob' })).data as Blob,
}

export interface WebSocketHandlers {
  onProgress?: (fase: string, porcentaje: number, agente?: string) => void
  onCompleted?: (tokens: number) => void
  onError?: (msg: string) => void
}

export function createJobWebSocket(jobId: string, handlers: WebSocketHandlers): WebSocket {
  const wsBase = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001/api/v1')
    .replace('http://', 'ws://').replace('https://', 'wss://').replace('/api/v1', '')
  const ws = new WebSocket(`${wsBase}/ws/jobs/${jobId}`)
  
  ws.onmessage = (e) => {
    try {
      const data = JSON.parse(e.data)
      if (data.type === 'progress') handlers.onProgress?.(data.fase, data.porcentaje, data.agente)
      if (data.type === 'completed') handlers.onCompleted?.(data.tokens_consumidos)
      if (data.type === 'error') handlers.onError?.(data.message)
    } catch (err) {
      console.error('WS Error:', err)
    }
  }
  
  return ws
}
