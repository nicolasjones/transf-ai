/**
 * src/hooks/useWebSocket.ts
 * Hook para seguir el progreso del pipeline en tiempo real.
 */

import { useEffect, useRef, useCallback } from 'react'
import { useActiveJob } from '@/store'

interface WSMessage {
  type: 'progress' | 'agent_done' | 'completed' | 'error' | 'heartbeat'
  fase?: string
  porcentaje?: number
  agente?: string
  duracion_ms?: number
  job_id?: string
  tokens_consumidos?: number
  message?: string
}

interface UseWebSocketOptions {
  jobId: string | null
  onCompleted?: (tokensUsados: number) => void
  onError?: (message: string) => void
}

export function useJobWebSocket({ jobId, onCompleted, onError }: UseWebSocketOptions) {
  const wsRef = useRef<WebSocket | null>(null)
  const { updateJobProgress, setActiveJob } = useActiveJob()

  const connect = useCallback(() => {
    if (!jobId) return
    if (wsRef.current?.readyState === WebSocket.OPEN) return

    const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'
    const wsUrl = apiUrl.replace(/^http/, 'ws').replace('/api/v1', '') + `/ws/jobs/${jobId}`

    const ws = new WebSocket(wsUrl)
    wsRef.current = ws

    ws.onopen = () => console.log('[WS] Connected to job:', jobId)

    ws.onmessage = (event) => {
      try {
        const msg: WSMessage = JSON.parse(event.data)

        switch (msg.type) {
          case 'progress':
            updateJobProgress({
              fase_actual: msg.fase,
              progreso: msg.porcentaje ?? 0,
              estado: 'corriendo',
            })
            break

          case 'agent_done':
            updateJobProgress({
              agentes_completados: [],  // Se actualiza desde el store
            })
            break

          case 'completed':
            updateJobProgress({
              estado: 'completado',
              progreso: 100,
              fase_actual: 'Diagnóstico completado',
              tokens_consumidos: msg.tokens_consumidos,
            })
            onCompleted?.(msg.tokens_consumidos ?? 0)
            ws.close()
            break

          case 'error':
            updateJobProgress({
              estado: 'fallido',
              error_message: msg.message,
            })
            onError?.(msg.message ?? 'Error desconocido')
            ws.close()
            break

          case 'heartbeat':
            // Solo mantiene la conexión viva
            break
        }
      } catch (e) {
        console.error('[WS] Parse error:', e)
      }
    }

    ws.onerror = (e) => {
      console.error('[WS] Error:', e)
    }

    ws.onclose = (e) => {
      console.log('[WS] Closed. Code:', e.code)
      wsRef.current = null
    }
  }, [jobId, updateJobProgress, onCompleted, onError])

  useEffect(() => {
    connect()
    return () => {
      wsRef.current?.close()
      wsRef.current = null
    }
  }, [connect])

  return {
    isConnected: wsRef.current?.readyState === WebSocket.OPEN,
    disconnect: () => wsRef.current?.close(),
  }
}

// ─── Polling fallback (si WS no está disponible) ─────────────────────────────

export function useJobPolling({ jobId, onCompleted, onError }: UseWebSocketOptions) {
  const intervalRef = useRef<NodeJS.Timeout | null>(null)
  const { updateJobProgress } = useActiveJob()

  useEffect(() => {
    if (!jobId) return

    const poll = async () => {
      try {
        const res = await fetch(
          `${process.env.NEXT_PUBLIC_API_URL}/jobs/${jobId}`,
          { headers: { Authorization: `Bearer ${localStorage.getItem('token') ?? ''}` } }
        )
        if (!res.ok) return
        const job = await res.json()

        updateJobProgress(job)

        if (job.estado === 'completado') {
          onCompleted?.(job.tokens_consumidos ?? 0)
          clearInterval(intervalRef.current!)
        } else if (job.estado === 'fallido') {
          onError?.(job.error_message ?? 'Error')
          clearInterval(intervalRef.current!)
        }
      } catch (e) {
        console.error('Polling error:', e)
      }
    }

    intervalRef.current = setInterval(poll, 3000)
    poll() // Inmediato

    return () => clearInterval(intervalRef.current!)
  }, [jobId, updateJobProgress, onCompleted, onError])
}
