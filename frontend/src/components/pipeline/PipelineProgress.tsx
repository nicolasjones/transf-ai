'use client'

import { useEffect, useRef, useState } from 'react'
import { pipeline, createJobWebSocket, Job } from '@/lib/api'
import { ProgressBar, Badge } from '@/components/ui'
import { CheckCircle, AlertCircle, Clock, Loader2, Zap } from 'lucide-react'

const AGENT_LABELS: Record<string, string> = {
  dolores:      'Analizando dolores y fricciones',
  sistemas:     'Mapeando sistemas As-Is',
  stakeholders: 'Perfilando stakeholders',
  cuestionario: 'Respondiendo cuestionario',
  iniciativas:  'Generando iniciativas',
  gaps:         'Detectando gaps del diagnóstico',
  validador:    'Validando niveles de confianza',
  orquestador:  'Sintetizando el diagnóstico',
  artefactos:   'Generando artefactos',
  madurez:      'Calculando madurez digital',
}

interface Props {
  jobId: string
  onComplete: () => void
  onError: (msg: string) => void
}

export default function PipelineProgress({ jobId, onComplete, onError }: Props) {
  const [job, setJob] = useState<Job | null>(null)
  const [agentTimes, setAgentTimes] = useState<Record<string, number>>({})
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    // Load initial state
    pipeline.getJob(jobId).then(setJob).catch(() => {})

    // Connect WebSocket
    const ws = createJobWebSocket(jobId, (data) => {
      if (data.type === 'progress') {
        setJob(prev => prev ? {
          ...prev,
          fase_actual: data.fase || prev.fase_actual,
          progreso: data.porcentaje ?? prev.progreso,
          estado: 'corriendo',
        } : prev)
      } else if (data.type === 'agent_done' && data.agente) {
        setAgentTimes(prev => ({ ...prev, [data.agente!]: data.duracion_ms || 0 }))
        setJob(prev => prev ? {
          ...prev,
          agentes_completados: [...(prev.agentes_completados || []), data.agente!],
        } : prev)
      } else if (data.type === 'completed') {
        setJob(prev => prev ? { ...prev, estado: 'completado', progreso: 100, tokens_consumidos: data.tokens_consumidos } : prev)
        setTimeout(onComplete, 1500)
      } else if (data.type === 'error') {
        onError(data.message || 'Error en el pipeline')
      }
    })
    wsRef.current = ws

    // Fallback polling if WebSocket fails
    const poll = setInterval(async () => {
      if (wsRef.current?.readyState !== WebSocket.OPEN) {
        try {
          const j = await pipeline.getJob(jobId)
          setJob(j)
          if (j.estado === 'completado') { clearInterval(poll); setTimeout(onComplete, 1000) }
          else if (j.estado === 'fallido') { clearInterval(poll); onError(j.error_message || 'Pipeline falló') }
        } catch {}
      }
    }, 5000)

    return () => { ws.close(); clearInterval(poll) }
  }, [jobId])

  if (!job) return (
    <div className="flex items-center gap-3 py-8 justify-center text-gray-500">
      <Loader2 size={20} className="animate-spin" />
      <span className="text-sm">Conectando...</span>
    </div>
  )

  const allAgents = Object.keys(AGENT_LABELS)
  const completed = new Set(job.agentes_completados || [])

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center">
          <Zap size={18} className="text-white" />
        </div>
        <div className="flex-1">
          <p className="font-medium text-gray-900 text-sm">
            {job.estado === 'completado' ? 'Diagnóstico completado' : job.fase_actual || 'Iniciando...'}
          </p>
          {job.tokens_consumidos && (
            <p className="text-xs text-gray-400">{job.tokens_consumidos.toLocaleString()} tokens consumidos</p>
          )}
        </div>
        {job.estado === 'completado' && <CheckCircle size={20} className="text-green-600" />}
        {job.estado === 'fallido'    && <AlertCircle size={20} className="text-red-600" />}
        {job.estado === 'corriendo'  && <Loader2 size={20} className="text-blue-600 animate-spin" />}
      </div>

      {/* Progress bar */}
      <ProgressBar value={job.progreso} label={`${job.progreso}% completado`} />

      {/* Agents */}
      <div className="space-y-2">
        {allAgents.map(agent => {
          const isDone    = completed.has(agent)
          const isCurrent = job.fase_actual?.toLowerCase().includes(agent) && !isDone
          const ms        = agentTimes[agent]
          return (
            <div key={agent} className={`flex items-center gap-3 p-2.5 rounded-lg text-sm transition-colors ${isDone ? 'bg-green-50' : isCurrent ? 'bg-blue-50' : 'bg-gray-50'}`}>
              {isDone    ? <CheckCircle size={14} className="text-green-600 flex-shrink-0" />
               : isCurrent ? <Loader2 size={14} className="text-blue-600 animate-spin flex-shrink-0" />
               : <Clock size={14} className="text-gray-300 flex-shrink-0" />}
              <span className={isDone ? 'text-gray-700' : isCurrent ? 'text-blue-700 font-medium' : 'text-gray-400'}>
                {AGENT_LABELS[agent] || agent}
              </span>
              {ms && <span className="ml-auto text-xs text-gray-400">{(ms / 1000).toFixed(1)}s</span>}
            </div>
          )
        })}
      </div>

      {job.error_message && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">
          {job.error_message}
        </div>
      )}
    </div>
  )
}
