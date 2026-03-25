'use client'

import { useState, useEffect, useRef } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { projects, transcriptions, pipeline, diagnosis, questions, createJobWebSocket, ApiError } from '@/lib/api'
import { Play, Upload, ChevronRight, CheckCircle, AlertCircle, Clock, Loader2, FileText, Users, Lightbulb, Map, BarChart2, MessageCircle, Download, HelpCircle } from 'lucide-react'
import dynamic from 'next/dynamic'
const QuestionsPanel = dynamic(() => import('@/components/workspace/QuestionsPanel'), { ssr: false })

export default function WorkspacePage() {
  const params = useParams()
  const router = useRouter()
  const projectId = params.id as string

  const [project, setProject] = useState<any>(null)
  const [transcriptionList, setTranscriptionList] = useState<any[]>([])
  const [diagnosisData, setDiagnosisData] = useState<any>(null)
  const [activeTab, setActiveTab] = useState<'dolores' | 'sistemas' | 'stakeholders' | 'iniciativas' | 'gaps' | 'madurez' | 'preguntas'>('dolores')
  const [jobStatus, setJobStatus] = useState<any>(null)
  const [showUpload, setShowUpload] = useState(false)
  const [loading, setLoading] = useState(true)
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    loadAll()
    return () => { wsRef.current?.close() }
  }, [projectId])

  async function loadAll() {
    try {
      const [proj, trans] = await Promise.all([
        projects.get(projectId),
        transcriptions.list(projectId),
      ])
      setProject(proj)
      setTranscriptionList(trans)

      if (proj.estado === 'completado') {
        const diag = await diagnosis.get(projectId).catch(() => null)
        setDiagnosisData(diag)
      }
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) router.push('/login')
    } finally {
      setLoading(false)
    }
  }

  async function handleRunPipeline() {
    try {
      const job = await pipeline.run(projectId)
      setJobStatus({ ...job, estado: 'encolado' })
      connectWebSocket(job.job_id)
    } catch (e) {
      alert(e instanceof ApiError ? e.message : 'Error al iniciar el pipeline')
    }
  }

  function connectWebSocket(jobId: string) {
    wsRef.current?.close()
    wsRef.current = createJobWebSocket(jobId, {
      onProgress: (fase, porcentaje, agente) => {
        setJobStatus((prev: any) => ({ ...prev, estado: 'corriendo', fase_actual: fase, progreso: porcentaje, agente }))
      },
      onCompleted: async (tokens) => {
        setJobStatus((prev: any) => ({ ...prev, estado: 'completado', progreso: 100 }))
        const diag = await diagnosis.get(projectId).catch(() => null)
        setDiagnosisData(diag)
        await loadAll()
      },
      onError: (msg) => {
        setJobStatus((prev: any) => ({ ...prev, estado: 'fallido', error_message: msg }))
      },
    })
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="w-6 h-6 text-gray-400 animate-spin" />
      </div>
    )
  }

  const canRun = transcriptionList.length > 0 && !['encolado', 'corriendo'].includes(jobStatus?.estado || '')

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Top bar */}
      <div className="bg-white border-b border-gray-100 px-6 py-3 flex items-center justify-between">
        <div className="flex items-center gap-2 text-sm">
          <button onClick={() => router.push('/dashboard')} className="text-gray-400 hover:text-gray-600">Proyectos</button>
          <ChevronRight className="w-3 h-3 text-gray-300" />
          <span className="font-medium text-gray-900">{project?.nombre_cliente}</span>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => router.push(`/projects/${projectId}/chat`)}
            className="flex items-center gap-1.5 text-sm text-gray-600 border border-gray-200 px-3 py-1.5 rounded-lg hover:bg-gray-50 transition-colors"
          >
            <MessageCircle className="w-3.5 h-3.5" />
            Chat
          </button>
          <button
            onClick={() => router.push(`/projects/${projectId}/export`)}
            className="flex items-center gap-1.5 text-sm text-gray-600 border border-gray-200 px-3 py-1.5 rounded-lg hover:bg-gray-50 transition-colors"
          >
            <Download className="w-3.5 h-3.5" />
            Exportar
          </button>
          <button
            onClick={() => setShowUpload(true)}
            className="flex items-center gap-1.5 text-sm text-gray-600 border border-gray-200 px-3 py-1.5 rounded-lg hover:bg-gray-50 transition-colors"
          >
            <Upload className="w-3.5 h-3.5" />
            Subir transcripción
          </button>
          <button
            onClick={handleRunPipeline}
            disabled={!canRun}
            className="flex items-center gap-1.5 bg-gray-900 text-white text-sm px-4 py-1.5 rounded-lg hover:bg-gray-800 disabled:opacity-40 transition-colors"
          >
            <Play className="w-3.5 h-3.5" />
            Analizar
          </button>
        </div>
      </div>

      <div className="flex flex-1 overflow-hidden">
        {/* Left panel — transcriptions */}
        <div className="w-64 bg-white border-r border-gray-100 flex flex-col flex-shrink-0">
          <div className="px-4 py-3 border-b border-gray-50">
            <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">
              Transcripciones ({transcriptionList.length})
            </p>
          </div>
          <div className="flex-1 overflow-y-auto">
            {transcriptionList.length === 0 ? (
              <div className="px-4 py-8 text-center">
                <p className="text-xs text-gray-400 mb-3">Sin transcripciones</p>
                <button
                  onClick={() => setShowUpload(true)}
                  className="text-xs text-blue-600 hover:underline"
                >
                  Subir primera
                </button>
              </div>
            ) : (
              transcriptionList.map((t) => (
                <div key={t.id} className="px-4 py-3 border-b border-gray-50 hover:bg-gray-50 cursor-pointer">
                  <p className="text-sm font-medium text-gray-800 truncate">{t.area || 'Reunión'}</p>
                  <p className="text-xs text-gray-400 mt-0.5">
                    {t.fecha_reunion || 'Sin fecha'} · {t.word_count} palabras
                  </p>
                  {t.embeddings_indexados && (
                    <span className="text-xs text-green-600">✓ Indexado</span>
                  )}
                </div>
              ))
            )}
          </div>
        </div>

        {/* Main area — diagnosis */}
        <div className="flex-1 overflow-y-auto">
          {/* Pipeline progress */}
          {jobStatus && ['encolado', 'corriendo'].includes(jobStatus.estado) && (
            <div className="mx-6 mt-6 bg-white rounded-xl border border-gray-100 p-5">
              <div className="flex items-center gap-3 mb-3">
                <Loader2 className="w-4 h-4 text-blue-600 animate-spin" />
                <span className="text-sm font-medium text-gray-800">
                  {jobStatus.fase_actual || 'Iniciando pipeline...'}
                </span>
                <span className="text-xs text-gray-400 ml-auto">{jobStatus.progreso}%</span>
              </div>
              <div className="w-full bg-gray-100 rounded-full h-1.5">
                <div
                  className="bg-blue-600 h-1.5 rounded-full transition-all duration-500"
                  style={{ width: `${jobStatus.progreso}%` }}
                />
              </div>
            </div>
          )}

          {jobStatus?.estado === 'fallido' && (
            <div className="mx-6 mt-6 bg-red-50 border border-red-100 rounded-xl p-4 flex items-start gap-3">
              <AlertCircle className="w-4 h-4 text-red-500 mt-0.5" />
              <div>
                <p className="text-sm font-medium text-red-800">Pipeline fallido</p>
                <p className="text-xs text-red-600 mt-1">{jobStatus.error_message}</p>
              </div>
            </div>
          )}

          {/* No diagnosis yet */}
          {!diagnosisData && !jobStatus && (
            <div className="flex items-center justify-center h-full min-h-64">
              <div className="text-center">
                <BarChart2 className="w-10 h-10 text-gray-200 mx-auto mb-3" />
                <p className="text-gray-400 text-sm mb-2">Sin diagnóstico todavía</p>
                <p className="text-gray-300 text-xs">
                  {transcriptionList.length === 0
                    ? 'Subí una transcripción para comenzar'
                    : 'Hacé clic en "Analizar" para iniciar el pipeline'}
                </p>
              </div>
            </div>
          )}

          {/* Diagnosis tabs */}
          {diagnosisData && (
            <div className="p-6">
              {/* Tab nav */}
              <div className="flex gap-1 mb-6 bg-white rounded-xl border border-gray-100 p-1 w-fit">
                {[
                  { id: 'dolores', label: 'Dolores', icon: AlertCircle, count: diagnosisData.dolores?.length },
                  { id: 'sistemas', label: 'Sistemas', icon: Map, count: diagnosisData.sistemas?.length },
                  { id: 'stakeholders', label: 'Stakeholders', icon: Users, count: diagnosisData.stakeholders?.length },
                  { id: 'iniciativas', label: 'Iniciativas', icon: Lightbulb, count: diagnosisData.iniciativas?.length },
                  { id: 'gaps', label: 'Gaps', icon: AlertCircle, count: diagnosisData.gaps_criticos?.length },
                  { id: 'madurez', label: 'Madurez', icon: BarChart2, count: null },
                  { id: 'preguntas', label: 'Cuestionario', icon: HelpCircle, count: null },
                ].map(({ id, label, icon: Icon, count }) => (
                  <button
                    key={id}
                    onClick={() => setActiveTab(id as any)}
                    className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm transition-colors ${
                      activeTab === id
                        ? 'bg-gray-900 text-white'
                        : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
                    }`}
                  >
                    <Icon className="w-3.5 h-3.5" />
                    {label}
                    {count != null && count > 0 && (
                      <span className={`text-xs px-1.5 py-0.5 rounded-full ${
                        activeTab === id ? 'bg-white/20' : 'bg-gray-100 text-gray-500'
                      }`}>
                        {count}
                      </span>
                    )}
                  </button>
                ))}
              </div>

              {/* Tab content */}
              {activeTab === 'dolores' && <DoloresTab data={diagnosisData.dolores || []} />}
              {activeTab === 'sistemas' && <SistemasTab data={diagnosisData.sistemas || []} />}
              {activeTab === 'stakeholders' && <StakeholdersTab data={diagnosisData.stakeholders || []} />}
              {activeTab === 'iniciativas' && <IniciativasTab data={diagnosisData.iniciativas || []} />}
              {activeTab === 'gaps' && <GapsTab data={diagnosisData.gaps_criticos || []} />}
              {activeTab === 'madurez' && <MadurezTab data={diagnosisData.madurez || []} />}
              {activeTab === 'preguntas' && <QuestionsPanel projectId={projectId} />}
            </div>
          )}
        </div>

        {/* Right panel — executive summary */}
        {diagnosisData?.resumen_ejecutivo && (
          <div className="w-72 bg-white border-l border-gray-100 p-5 flex flex-col flex-shrink-0 overflow-y-auto">
            <p className="text-xs font-medium text-gray-500 uppercase tracking-wide mb-4">Resumen ejecutivo</p>
            {[
              { label: 'Situación actual', text: diagnosisData.resumen_ejecutivo.situacion_actual },
              { label: 'Patrones', text: diagnosisData.resumen_ejecutivo.patrones_detectados },
              { label: 'Oportunidades', text: diagnosisData.resumen_ejecutivo.oportunidades_priorizadas },
              { label: 'Próximos pasos', text: diagnosisData.resumen_ejecutivo.proximos_pasos },
            ].map(({ label, text }) => text && (
              <div key={label} className="mb-5">
                <p className="text-xs font-medium text-gray-400 mb-1.5">{label}</p>
                <p className="text-xs text-gray-600 leading-relaxed">{text}</p>
              </div>
            ))}

            {diagnosisData.decisiones_pendientes?.length > 0 && (
              <div className="mt-2 pt-4 border-t border-gray-50">
                <p className="text-xs font-medium text-amber-600 mb-3">
                  ⚠ {diagnosisData.decisiones_pendientes.length} decisión{diagnosisData.decisiones_pendientes.length > 1 ? 'es' : ''} pendiente
                </p>
                {diagnosisData.decisiones_pendientes.map((d: any, i: number) => (
                  <div key={i} className="mb-3 p-3 bg-amber-50 rounded-lg">
                    <p className="text-xs font-medium text-amber-800 mb-1">{d.decision}</p>
                    <p className="text-xs text-amber-600">{d.contexto}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Upload modal */}
      {showUpload && (
        <UploadModal
          projectId={projectId}
          onClose={() => setShowUpload(false)}
          onUploaded={() => { loadAll(); setShowUpload(false) }}
        />
      )}
    </div>
  )
}

// ── Tab components ────────────────────────────────────────────────────────────

const SEVERIDAD_COLORS: Record<string, string> = {
  Alta: 'bg-red-50 text-red-700',
  Media: 'bg-amber-50 text-amber-700',
  Baja: 'bg-gray-50 text-gray-600',
}
const CONFIANZA_COLORS: Record<string, string> = {
  Confirmado: 'text-green-600',
  Probable: 'text-blue-600',
  Inferido: 'text-amber-600',
  Especulativo: 'text-gray-400',
  Contradictorio: 'text-red-500',
}

function DoloresTab({ data }: { data: any[] }) {
  if (!data.length) return <Empty text="No se detectaron dolores" />
  return (
    <div className="space-y-3">
      {data.map((d: any) => (
        <div key={d.id} className="bg-white rounded-xl border border-gray-100 p-4">
          <div className="flex items-start justify-between gap-3 mb-2">
            <p className="text-sm font-medium text-gray-900">{d.descripcion}</p>
            <span className={`text-xs px-2 py-0.5 rounded-full font-medium flex-shrink-0 ${SEVERIDAD_COLORS[d.severidad] || ''}`}>
              {d.severidad}
            </span>
          </div>
          <div className="flex items-center gap-3 text-xs text-gray-400 mb-2">
            <span>{d.cuadrante}</span>
            <span>·</span>
            <span>{d.area}</span>
            {d.frecuencia_en_transcripcion > 1 && <>
              <span>·</span>
              <span>{d.frecuencia_en_transcripcion}x mencionado</span>
            </>}
            <span className={`ml-auto font-medium ${CONFIANZA_COLORS[d.confianza] || ''}`}>{d.confianza}</span>
          </div>
          {d.cita_textual && (
            <blockquote className="border-l-2 border-gray-200 pl-3 text-xs text-gray-500 italic">
              "{d.cita_textual}"
            </blockquote>
          )}
          {d.workaround_actual && (
            <p className="text-xs text-gray-400 mt-2">
              <span className="font-medium">Workaround:</span> {d.workaround_actual}
            </p>
          )}
        </div>
      ))}
    </div>
  )
}

function SistemasTab({ data }: { data: any[] }) {
  if (!data.length) return <Empty text="No se detectaron sistemas" />
  return (
    <div className="space-y-3">
      {data.map((s: any) => (
        <div key={s.id} className="bg-white rounded-xl border border-gray-100 p-4">
          <div className="flex items-center justify-between mb-2">
            <p className="font-medium text-gray-900 text-sm">{s.nombre}</p>
            <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full">{s.tipo}</span>
          </div>
          <p className="text-xs text-gray-400 mb-2">{s.area_principal}</p>
          {s.dependencia_persona && (
            <div className="bg-red-50 rounded-lg px-3 py-2 mb-2">
              <p className="text-xs text-red-700 font-medium">⚠ Dependencia crítica: {s.dependencia_persona.nombre}</p>
              <p className="text-xs text-red-600">{s.dependencia_persona.riesgo}</p>
            </div>
          )}
          {s.limitaciones_mencionadas?.length > 0 && (
            <ul className="text-xs text-gray-500 space-y-0.5">
              {s.limitaciones_mencionadas.map((l: string, i: number) => (
                <li key={i} className="flex items-start gap-1.5">
                  <span className="text-gray-300 mt-0.5">·</span>
                  {l}
                </li>
              ))}
            </ul>
          )}
        </div>
      ))}
    </div>
  )
}

function StakeholdersTab({ data }: { data: any[] }) {
  if (!data.length) return <Empty text="No se perfilaron stakeholders" />
  const dispColors: Record<string, string> = {
    Alta: 'bg-green-50 text-green-700',
    Media: 'bg-amber-50 text-amber-700',
    Baja: 'bg-red-50 text-red-700',
  }
  return (
    <div className="space-y-3">
      {data.map((s: any, i: number) => (
        <div key={i} className="bg-white rounded-xl border border-gray-100 p-4">
          <div className="flex items-center justify-between mb-2">
            <div>
              <p className="font-medium text-gray-900 text-sm">{s.nombre}</p>
              <p className="text-xs text-gray-400">{s.rol_declarado}</p>
            </div>
            <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${dispColors[s.disposicion_al_cambio] || ''}`}>
              {s.disposicion_al_cambio}
            </span>
          </div>
          {s.cita_reveladora && (
            <blockquote className="border-l-2 border-gray-200 pl-3 text-xs text-gray-500 italic mb-2">
              "{s.cita_reveladora}"
            </blockquote>
          )}
          <div className="bg-blue-50 rounded-lg px-3 py-2">
            <p className="text-xs text-blue-700">{s.recomendacion_change_mgmt}</p>
          </div>
        </div>
      ))}
    </div>
  )
}

function IniciativasTab({ data }: { data: any[] }) {
  if (!data.length) return <Empty text="No se generaron iniciativas" />
  return (
    <div className="space-y-3">
      {data.map((ini: any) => (
        <div key={ini.id} className="bg-white rounded-xl border border-gray-100 p-4">
          <div className="flex items-start justify-between gap-3 mb-2">
            <p className="font-medium text-gray-900 text-sm">{ini.nombre}</p>
            <div className="flex gap-1.5 flex-shrink-0">
              {ini.es_quick_win && (
                <span className="text-xs bg-green-50 text-green-700 px-2 py-0.5 rounded-full font-medium">Quick win</span>
              )}
              <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${SEVERIDAD_COLORS[ini.complejidad] || ''}`}>
                {ini.complejidad}
              </span>
            </div>
          </div>
          <p className="text-xs text-gray-500 mb-2">{ini.descripcion_ejecutiva}</p>
          <div className="flex items-center gap-3 text-xs text-gray-400">
            <span className="bg-gray-100 px-2 py-0.5 rounded">{ini.tipo_solucion}</span>
            <span>{ini.esfuerzo_estimado}</span>
          </div>
          {ini.prerequisitos?.length > 0 && (
            <div className="mt-2 bg-amber-50 rounded-lg px-3 py-2">
              <p className="text-xs text-amber-700 font-medium mb-1">Prerequisitos</p>
              {ini.prerequisitos.map((p: string, i: number) => (
                <p key={i} className="text-xs text-amber-600">· {p}</p>
              ))}
            </div>
          )}
        </div>
      ))}
    </div>
  )
}

function GapsTab({ data }: { data: any[] }) {
  if (!data.length) return <Empty text="No se detectaron gaps críticos" />
  return (
    <div className="space-y-3">
      {data.map((g: any, i: number) => (
        <div key={i} className="bg-white rounded-xl border border-gray-100 p-4">
          <div className="flex items-start justify-between gap-3 mb-2">
            <p className="font-medium text-gray-900 text-sm">{g.descripcion}</p>
            <span className={`text-xs px-2 py-0.5 rounded-full font-medium flex-shrink-0 ${SEVERIDAD_COLORS[g.urgencia] || ''}`}>
              {g.urgencia}
            </span>
          </div>
          <p className="text-xs text-gray-500 mb-2">{g.por_que_importa}</p>
          <div className="bg-blue-50 rounded-lg px-3 py-2">
            <p className="text-xs font-medium text-blue-700 mb-1">Pregunta sugerida</p>
            <p className="text-xs text-blue-600">{g.pregunta_sugerida}</p>
          </div>
        </div>
      ))}
    </div>
  )
}

function MadurezTab({ data }: { data: any[] }) {
  if (!data.length) return <Empty text="Sin datos de madurez digital" />
  const maxLevel = 5
  const dimensionColors = ['#3B82F6', '#10B981', '#F59E0B', '#8B5CF6', '#EC4899']
  return (
    <div className="bg-white rounded-xl border border-gray-100 p-6">
      <h3 className="text-sm font-medium text-gray-900 mb-6">Madurez digital</h3>
      <div className="space-y-5">
        {data.map((d: any, i: number) => {
          const pctActual = (d.nivel_actual / maxLevel) * 100
          const pctObjetivo = (d.nivel_objetivo / maxLevel) * 100
          const color = dimensionColors[i % dimensionColors.length]
          return (
            <div key={d.nombre}>
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-sm text-gray-700">{d.nombre}</span>
                <span className="text-sm font-medium text-gray-900">{d.nivel_actual}/5</span>
              </div>
              <div className="relative h-2 bg-gray-100 rounded-full">
                <div
                  className="absolute top-0 left-0 h-full rounded-full opacity-20"
                  style={{ width: `${pctObjetivo}%`, backgroundColor: color }}
                />
                <div
                  className="absolute top-0 left-0 h-full rounded-full"
                  style={{ width: `${pctActual}%`, backgroundColor: color }}
                />
              </div>
              <p className="text-xs text-gray-400 mt-1">{d.justificacion}</p>
            </div>
          )
        })}
      </div>
      <div className="flex gap-4 mt-6 text-xs text-gray-400">
        <span className="flex items-center gap-1.5">
          <span className="w-3 h-2 rounded bg-blue-200 inline-block" />Objetivo
        </span>
        <span className="flex items-center gap-1.5">
          <span className="w-3 h-2 rounded bg-blue-500 inline-block" />Estado actual
        </span>
      </div>
    </div>
  )
}

function Empty({ text }: { text: string }) {
  return (
    <div className="flex items-center justify-center py-16">
      <p className="text-sm text-gray-400">{text}</p>
    </div>
  )
}

// ── Upload modal ──────────────────────────────────────────────────────────────

function UploadModal({ projectId, onClose, onUploaded }: any) {
  const [form, setForm] = useState({ contenido: '', area: '', fecha_reunion: '', participantes: '' })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      await transcriptions.create(projectId, {
        contenido: form.contenido,
        area: form.area || undefined,
        fecha_reunion: form.fecha_reunion || undefined,
        participantes: form.participantes ? form.participantes.split(',').map(s => s.trim()).filter(Boolean) : [],
      })
      onUploaded()
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Error al subir la transcripción')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl w-full max-w-2xl shadow-xl">
        <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
          <h2 className="font-semibold text-gray-900">Subir transcripción</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-xl">×</button>
        </div>
        <form onSubmit={handleSubmit} className="px-6 py-5 space-y-4">
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Área</label>
              <input
                value={form.area}
                onChange={e => setForm(f => ({ ...f, area: e.target.value }))}
                className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="Ventas"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Fecha</label>
              <input
                type="date"
                value={form.fecha_reunion}
                onChange={e => setForm(f => ({ ...f, fecha_reunion: e.target.value }))}
                className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Participantes</label>
              <input
                value={form.participantes}
                onChange={e => setForm(f => ({ ...f, participantes: e.target.value }))}
                className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="Adrián, Laura"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Transcripción *
              <span className="font-normal text-gray-400 ml-2">Pegá el texto directamente</span>
            </label>
            <textarea
              value={form.contenido}
              onChange={e => setForm(f => ({ ...f, contenido: e.target.value }))}
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none font-mono"
              rows={12}
              placeholder="[Diego]: Contame cómo es el día a día del equipo...&#10;[Adrián]: El principal problema es..."
              required
            />
          </div>

          {error && <p className="text-sm text-red-600 bg-red-50 px-3 py-2 rounded-lg">{error}</p>}

          <div className="flex justify-end gap-3">
            <button type="button" onClick={onClose} className="px-4 py-2 text-sm text-gray-600 hover:text-gray-900">
              Cancelar
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-4 py-2 bg-gray-900 text-white rounded-lg text-sm font-medium hover:bg-gray-800 disabled:opacity-50"
            >
              {loading ? 'Subiendo...' : 'Subir y indexar'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
