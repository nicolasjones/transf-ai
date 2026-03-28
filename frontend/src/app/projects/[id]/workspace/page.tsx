'use client'

import { useState, useEffect, useRef } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { projects, transcriptions, pipeline, diagnosis, createJobWebSocket, ApiError } from '@/lib/api'
import { Play, Upload, ChevronRight, AlertCircle, Loader2, BarChart2, MessageCircle, Download } from 'lucide-react'
import dynamic from 'next/dynamic'
const QuestionsPanel = dynamic(() => import('@/components/workspace/QuestionsPanel'), { ssr: false })

// Brand colors
const PRIMARY = '#5024e0'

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
      <div className="min-h-screen flex items-center justify-center bg-[#f9f8fb]">
        <Loader2 className="w-6 h-6 animate-spin" style={{ color: PRIMARY }} />
      </div>
    )
  }

  const canRun = transcriptionList.length > 0 && !['encolado', 'corriendo'].includes(jobStatus?.estado || '')

  const tabs = [
    { id: 'dolores', label: 'Dolores', count: diagnosisData?.dolores?.dolores?.length },
    { id: 'sistemas', label: 'Sistemas', count: diagnosisData?.sistemas?.sistemas?.length },
    { id: 'stakeholders', label: 'Stakeholders', count: diagnosisData?.stakeholders?.stakeholders?.length },
    { id: 'iniciativas', label: 'Iniciativas', count: diagnosisData?.iniciativas?.iniciativas?.length },
    { id: 'gaps', label: 'Gaps', count: diagnosisData?.gaps?.gaps_criticos?.length },
    { id: 'madurez', label: 'Madurez', count: null },
    { id: 'preguntas', label: 'Cuestionario', count: null },
  ]

  return (
    <div className="min-h-screen bg-[#f9f8fb] flex flex-col" style={{ fontFamily: "'Be Vietnam Pro', sans-serif" }}>
      {/* Top bar */}
      <header className="bg-white border-b border-[#eae8f3] px-8 py-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          {/* Logo */}
          <div className="w-4 h-4 text-[#110e1b]">
            <svg fill="none" viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg">
              <path d="M42.4379 44C42.4379 44 36.0744 33.9038 41.1692 24C46.8624 12.9336 42.2078 4 42.2078 4L7.01134 4C7.01134 4 11.6577 12.932 5.96912 23.9969C0.876273 33.9029 7.27094 44 7.27094 44L42.4379 44Z" fill="currentColor" />
            </svg>
          </div>
          <span className="text-[#110e1b] text-lg font-bold tracking-tight">Transf-AI</span>
          <ChevronRight className="w-4 h-4 text-[#938ea2]" />
          <span className="text-[#605095] text-sm font-medium">{project?.nombre_cliente}</span>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => router.push(`/projects/${projectId}/chat`)}
            className="flex items-center gap-1.5 text-sm text-[#605095] border border-[#eae8f3] px-3 py-1.5 rounded-lg hover:bg-[#f9f8fb] transition-colors"
          >
            <MessageCircle className="w-3.5 h-3.5" />
            Chat
          </button>
          <button
            onClick={() => router.push(`/projects/${projectId}/export`)}
            className="flex items-center gap-1.5 text-sm text-[#605095] border border-[#eae8f3] px-3 py-1.5 rounded-lg hover:bg-[#f9f8fb] transition-colors"
          >
            <Download className="w-3.5 h-3.5" />
            Exportar
          </button>
          <button
            onClick={() => setShowUpload(true)}
            className="flex items-center gap-1.5 text-sm text-[#605095] border border-[#eae8f3] px-3 py-1.5 rounded-lg hover:bg-[#f9f8fb] transition-colors"
          >
            <Upload className="w-3.5 h-3.5" />
            Subir
          </button>
          <button
            onClick={handleRunPipeline}
            disabled={!canRun}
            className="flex items-center gap-1.5 text-white text-sm px-4 py-1.5 rounded-lg disabled:opacity-40 transition-colors"
            style={{ backgroundColor: PRIMARY }}
          >
            <Play className="w-3.5 h-3.5" />
            Analizar
          </button>
        </div>
      </header>

      <div className="flex flex-1 overflow-hidden">
        {/* Left panel — transcriptions */}
        <div className="w-56 bg-white border-r border-[#eae8f3] flex flex-col flex-shrink-0">
          <div className="px-4 py-3 border-b border-[#f3f0fa]">
            <p className="text-xs font-semibold text-[#605095] uppercase tracking-wider">
              Transcripciones ({transcriptionList.length})
            </p>
          </div>
          <div className="flex-1 overflow-y-auto">
            {transcriptionList.length === 0 ? (
              <div className="px-4 py-8 text-center">
                <p className="text-xs text-[#938ea2] mb-3">Sin transcripciones</p>
                <button onClick={() => setShowUpload(true)} className="text-xs font-medium" style={{ color: PRIMARY }}>
                  Subir primera
                </button>
              </div>
            ) : (
              transcriptionList.map((t) => (
                <div key={t.id} className="px-4 py-3 border-b border-[#f3f0fa] hover:bg-[#f9f8fb] cursor-pointer">
                  <p className="text-sm font-medium text-[#110e1b] truncate">{t.area || 'Reunión'}</p>
                  <p className="text-xs text-[#938ea2] mt-0.5">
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

        {/* Main area */}
        <div className="flex-1 overflow-y-auto">
          {/* Pipeline progress */}
          {jobStatus && ['encolado', 'corriendo'].includes(jobStatus.estado) && (
            <div className="mx-6 mt-6 bg-white rounded-xl border border-[#eae8f3] p-5">
              <div className="flex items-center gap-3 mb-3">
                <Loader2 className="w-4 h-4 animate-spin" style={{ color: PRIMARY }} />
                <span className="text-sm font-medium text-[#110e1b]">
                  {jobStatus.fase_actual || 'Iniciando pipeline...'}
                </span>
                <span className="text-xs text-[#938ea2] ml-auto">{jobStatus.progreso}%</span>
              </div>
              <div className="w-full bg-[#f3f0fa] rounded-full h-1.5">
                <div
                  className="h-1.5 rounded-full transition-all duration-500"
                  style={{ width: `${jobStatus.progreso}%`, backgroundColor: PRIMARY }}
                />
              </div>
            </div>
          )}

          {jobStatus?.estado === 'fallido' && (() => {
            const isRateLimit = jobStatus.error_message?.includes('[RATE_LIMIT_EXHAUSTED]')
            const provider = jobStatus.error_message?.includes('groq') ? 'Groq' : jobStatus.error_message?.includes('anthropic') ? 'Anthropic' : 'el proveedor LLM'
            return (
              <div className={`mx-6 mt-6 ${isRateLimit ? 'bg-amber-50 border-amber-200' : 'bg-red-50 border-red-100'} border rounded-xl p-4 flex items-start gap-3`}>
                <AlertCircle className={`w-4 h-4 mt-0.5 ${isRateLimit ? 'text-amber-500' : 'text-red-500'}`} />
                <div>
                  <p className={`text-sm font-medium ${isRateLimit ? 'text-amber-800' : 'text-red-800'}`}>
                    {isRateLimit ? `Límite diario de tokens de ${provider} agotado` : 'Pipeline fallido'}
                  </p>
                  {isRateLimit ? (
                    <p className="text-xs text-amber-700 mt-1">
                      Se consumieron todos los tokens disponibles hoy. Opciones:<br />
                      · Esperá hasta medianoche UTC para que se resetee el límite de {provider}<br />
                      · Configurá un proveedor alternativo (cambiá <code className="bg-amber-100 px-0.5 rounded">LLM_PROVIDER</code> en tu <code className="bg-amber-100 px-0.5 rounded">.env.local</code>)
                    </p>
                  ) : (
                    <p className="text-xs text-red-600 mt-1">{jobStatus.error_message}</p>
                  )}
                </div>
              </div>
            )
          })()}

          {/* No diagnosis yet */}
          {!diagnosisData && !jobStatus && (
            <div className="flex items-center justify-center h-full min-h-64">
              <div className="text-center">
                <BarChart2 className="w-10 h-10 text-[#c9bfff] mx-auto mb-3" />
                <p className="text-[#938ea2] text-sm mb-2">Sin diagnóstico todavía</p>
                <p className="text-[#c9bfff] text-xs">
                  {transcriptionList.length === 0 ? 'Subí una transcripción para comenzar' : 'Hacé clic en "Analizar" para iniciar el pipeline'}
                </p>
              </div>
            </div>
          )}

          {/* Diagnosis tabs */}
          {diagnosisData && (
            <div>
              {/* Tab nav */}
              <div className="bg-white border-b border-[#eae8f3] px-6">
                <div className="flex gap-1">
                  {tabs.map(({ id, label, count }) => (
                    <button
                      key={id}
                      onClick={() => setActiveTab(id as any)}
                      className="flex items-center gap-1.5 px-4 py-3 text-sm font-medium transition-colors relative"
                      style={{
                        color: activeTab === id ? PRIMARY : '#605095',
                        borderBottom: activeTab === id ? `2px solid ${PRIMARY}` : '2px solid transparent',
                        marginBottom: '-1px',
                      }}
                    >
                      {label}
                      {count != null && count > 0 && (
                        <span
                          className="text-xs px-1.5 py-0.5 rounded-full"
                          style={{
                            backgroundColor: activeTab === id ? '#ede9ff' : '#f3f0fa',
                            color: activeTab === id ? PRIMARY : '#938ea2',
                          }}
                        >
                          {count}
                        </span>
                      )}
                    </button>
                  ))}
                </div>
              </div>

              {/* Tab content */}
              <div className="p-6">
                {activeTab === 'dolores' && <DoloresTab data={diagnosisData.dolores?.dolores || []} />}
                {activeTab === 'sistemas' && <SistemasTab data={diagnosisData.sistemas?.sistemas || []} />}
                {activeTab === 'stakeholders' && <StakeholdersTab data={diagnosisData.stakeholders?.stakeholders || []} />}
                {activeTab === 'iniciativas' && <IniciativasTab data={diagnosisData.iniciativas?.iniciativas || []} />}
                {activeTab === 'gaps' && <GapsTab data={diagnosisData.gaps?.gaps_criticos || []} />}
                {activeTab === 'madurez' && <MadurezTab data={diagnosisData.madurez?.dimensiones || []} />}
                {activeTab === 'preguntas' && <QuestionsPanel projectId={projectId} />}
              </div>
            </div>
          )}
        </div>

        {/* Right panel — executive summary */}
        {diagnosisData?.orquestador?.diagnostico_ejecutivo && (
          <div className="w-72 bg-white border-l border-[#eae8f3] p-5 flex flex-col flex-shrink-0 overflow-y-auto">
            <p className="text-xs font-semibold text-[#605095] uppercase tracking-wider mb-4">Resumen ejecutivo</p>
            {[
              { label: 'Situación actual', text: diagnosisData.orquestador.diagnostico_ejecutivo.situacion_actual },
              { label: 'Patrones', text: diagnosisData.orquestador.diagnostico_ejecutivo.patrones_detectados },
              { label: 'Oportunidades', text: diagnosisData.orquestador.diagnostico_ejecutivo.oportunidades_priorizadas },
              { label: 'Próximos pasos', text: diagnosisData.orquestador.diagnostico_ejecutivo.proximos_pasos },
            ].map(({ label, text }) => text && (
              <div key={label} className="mb-5">
                <p className="text-xs font-semibold text-[#938ea2] mb-1.5">{label}</p>
                <p className="text-xs text-[#605095] leading-relaxed">{text}</p>
              </div>
            ))}

            {diagnosisData.orquestador.decisiones_pendientes_consultor?.length > 0 && (
              <div className="mt-2 pt-4 border-t border-[#f3f0fa]">
                <p className="text-xs font-semibold text-amber-600 mb-3">
                  ⚠ {diagnosisData.orquestador.decisiones_pendientes_consultor.length} decisión{diagnosisData.orquestador.decisiones_pendientes_consultor.length > 1 ? 'es' : ''} pendiente
                </p>
                {diagnosisData.orquestador.decisiones_pendientes_consultor.map((d: any, i: number) => (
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

// ── Helpers ───────────────────────────────────────────────────────────────────

function SeverityBadge({ value }: { value: string }) {
  const map: Record<string, string> = {
    Alta: 'bg-red-100 text-red-700',
    Media: 'bg-amber-100 text-amber-700',
    Baja: 'bg-green-100 text-green-700',
    Critical: 'bg-red-100 text-red-700',
    High: 'bg-red-100 text-red-700',
    Medium: 'bg-amber-100 text-amber-700',
    Low: 'bg-green-100 text-green-700',
  }
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${map[value] || 'bg-gray-100 text-gray-600'}`}>
      {value}
    </span>
  )
}

function Empty({ text }: { text: string }) {
  return (
    <div className="flex items-center justify-center py-16">
      <p className="text-sm text-[#938ea2]">{text}</p>
    </div>
  )
}

// ── DoloresTab ─────────────────────────────────────────────────────────────────

function DoloresTab({ data }: { data: any[] }) {
  const [selected, setSelected] = useState<any | null>(null)
  if (!data.length) return <Empty text="No se detectaron dolores" />

  return (
    <div className="flex gap-5 items-start">
      {/* Table */}
      <div className="flex-1 overflow-hidden rounded-xl border border-[#eae8f3] bg-white shadow-sm">
        <table className="w-full text-left border-collapse">
          <thead className="bg-[#f9f8fb] border-b border-[#eae8f3]">
            <tr>
              <th className="px-4 py-3 text-xs font-semibold text-[#110e1b] w-[35%]">Dolor</th>
              <th className="px-4 py-3 text-xs font-semibold text-[#110e1b] w-[90px]">Impacto</th>
              <th className="px-4 py-3 text-xs font-semibold text-[#110e1b] w-[130px]">Quién lo mencionó</th>
              <th className="px-4 py-3 text-xs font-semibold text-[#110e1b] w-[120px]">Cuadrante</th>
              <th className="px-4 py-3 text-xs font-semibold text-[#110e1b]">Cita textual</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#f3f0fa]">
            {data.map((d: any) => (
              <tr
                key={d.id}
                onClick={() => setSelected(selected?.id === d.id ? null : d)}
                className="hover:bg-[#f9f8fb] cursor-pointer transition-colors"
                style={{ backgroundColor: selected?.id === d.id ? '#f3f0fa' : undefined }}
              >
                <td className="px-4 py-3 text-sm font-medium text-[#110e1b]">{d.descripcion}</td>
                <td className="px-4 py-3"><SeverityBadge value={d.severidad} /></td>
                <td className="px-4 py-3 text-sm text-[#605095]">{d.quien_lo_menciono || d.area || '—'}</td>
                <td className="px-4 py-3">
                  {d.cuadrante && (
                    <span className="inline-flex items-center px-2 py-0.5 rounded text-xs bg-[#ede9ff] text-[#5024e0] font-medium">
                      {d.cuadrante}
                    </span>
                  )}
                </td>
                <td className="px-4 py-3 text-xs text-[#938ea2] italic truncate max-w-[200px]">
                  {d.cita_textual ? `"${d.cita_textual}"` : '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Detail sidebar */}
      {selected && (
        <div className="w-72 bg-white rounded-xl border border-[#eae8f3] p-5 flex-shrink-0 space-y-4">
          <div className="flex items-start justify-between gap-2">
            <p className="text-sm font-semibold text-[#110e1b] leading-snug">{selected.descripcion}</p>
            <button onClick={() => setSelected(null)} className="text-[#938ea2] hover:text-[#605095] text-lg leading-none flex-shrink-0">×</button>
          </div>
          <div className="flex gap-2 flex-wrap">
            <SeverityBadge value={selected.severidad} />
            {selected.confianza && (
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-[#ede9ff] text-[#5024e0]">
                {selected.confianza}
              </span>
            )}
          </div>
          {selected.cita_textual && (
            <blockquote className="border-l-2 pl-3 text-xs text-[#605095] italic" style={{ borderColor: PRIMARY }}>
              "{selected.cita_textual}"
            </blockquote>
          )}
          {selected.workaround_actual && (
            <div className="bg-[#f9f8fb] rounded-lg px-3 py-2">
              <p className="text-xs font-semibold text-[#938ea2] mb-1">Workaround actual</p>
              <p className="text-xs text-[#605095]">{selected.workaround_actual}</p>
            </div>
          )}
          {selected.frecuencia_en_transcripcion > 1 && (
            <p className="text-xs text-[#938ea2]">Mencionado {selected.frecuencia_en_transcripcion}× en las transcripciones</p>
          )}
        </div>
      )}
    </div>
  )
}

// ── SistemasTab ────────────────────────────────────────────────────────────────

function SistemasTab({ data }: { data: any[] }) {
  if (!data.length) return <Empty text="No se detectaron sistemas" />

  function techDebtLevel(s: any): { pct: number; label: string; color: string } {
    const count = s.limitaciones_mencionadas?.length || 0
    const hasDep = !!s.dependencia_persona
    if (count >= 4 || (count >= 2 && hasDep)) return { pct: 90, label: 'Crítico', color: '#ef4444' }
    if (count >= 3 || hasDep) return { pct: 70, label: 'Alto', color: '#f97316' }
    if (count >= 2) return { pct: 45, label: 'Medio', color: '#f59e0b' }
    if (count >= 1) return { pct: 20, label: 'Bajo', color: '#22c55e' }
    return { pct: 5, label: 'Bajo', color: '#22c55e' }
  }

  function statusBadge(tipo: string) {
    const map: Record<string, { bg: string; text: string; label: string }> = {
      'ERP': { bg: '#fee2e2', text: '#991b1b', label: 'Legacy' },
      'CRM': { bg: '#dcfce7', text: '#166534', label: 'Modern' },
      'Custom': { bg: '#ffedd5', text: '#9a3412', label: 'Silo' },
      'Legacy': { bg: '#fee2e2', text: '#991b1b', label: 'Legacy' },
      'SaaS': { bg: '#dcfce7', text: '#166534', label: 'Modern' },
    }
    const s = map[tipo] || { bg: '#f3f4f6', text: '#374151', label: tipo }
    return (
      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium" style={{ backgroundColor: s.bg, color: s.text }}>
        {s.label}
      </span>
    )
  }

  return (
    <div className="overflow-hidden rounded-xl border border-[#eae8f3] bg-white shadow-sm">
      <table className="w-full text-left border-collapse">
        <thead className="bg-[#f9f8fb] border-b border-[#eae8f3]">
          <tr>
            <th className="px-4 py-3 text-xs font-semibold text-[#110e1b] w-[220px]">Sistema</th>
            <th className="px-4 py-3 text-xs font-semibold text-[#110e1b] w-[140px]">Tipo / Área</th>
            <th className="px-4 py-3 text-xs font-semibold text-[#110e1b] w-[110px]">Estado</th>
            <th className="px-4 py-3 text-xs font-semibold text-[#110e1b] w-[160px]">Limitaciones</th>
            <th className="px-4 py-3 text-xs font-semibold text-[#110e1b] flex items-center gap-1">
              Tech Debt
              <span className="text-[10px] text-[#8B5CF6] ml-1" title="AI Assessed">✦</span>
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-[#f3f0fa]">
          {data.map((s: any) => {
            const debt = techDebtLevel(s)
            return (
              <tr key={s.id} className="hover:bg-[#f9f8fb] transition-colors group">
                <td className="px-4 py-3">
                  <p className="text-sm font-medium text-[#110e1b]">{s.nombre}</p>
                  {s.dependencia_persona && (
                    <p className="text-xs text-red-500 mt-0.5">⚠ Dep: {s.dependencia_persona.nombre}</p>
                  )}
                </td>
                <td className="px-4 py-3 text-sm text-[#605095]">
                  <span>{s.tipo}</span>
                  {s.area_principal && <p className="text-xs text-[#938ea2] mt-0.5">{s.area_principal}</p>}
                </td>
                <td className="px-4 py-3">{statusBadge(s.tipo)}</td>
                <td className="px-4 py-3 text-sm text-[#605095]">
                  {(s.limitaciones_mencionadas?.length || 0) > 0
                    ? `${s.limitaciones_mencionadas.length} limitación${s.limitaciones_mencionadas.length > 1 ? 'es' : ''}`
                    : '—'}
                </td>
                <td className="px-4 py-3">
                  <div className="flex items-center gap-2">
                    <div className="w-24 bg-gray-100 rounded-full h-2">
                      <div className="h-2 rounded-full transition-all" style={{ width: `${debt.pct}%`, backgroundColor: debt.color }} />
                    </div>
                    <span className="text-xs font-medium text-[#605095]">{debt.label}</span>
                  </div>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

// ── StakeholdersTab ────────────────────────────────────────────────────────────

function StakeholdersTab({ data }: { data: any[] }) {
  const [selected, setSelected] = useState<any | null>(data[0] || null)
  if (!data.length) return <Empty text="No se perfilaron stakeholders" />

  function toXY(s: any): { x: number; y: number } {
    const dispMap: Record<string, number> = { Alta: 80, Media: 50, Baja: 20 }
    const fruMap: Record<string, number> = { Alta: 20, Media: 50, Baja: 80 }
    return {
      x: dispMap[s.disposicion_al_cambio] ?? 50,
      y: fruMap[s.nivel_frustracion_actual] ?? 50,
    }
  }

  const bubbleColors = ['#5024e0', '#10B981', '#F59E0B', '#EC4899', '#3B82F6', '#8B5CF6']

  return (
    <div className="flex gap-5 items-start">
      {/* Matrix */}
      <div className="bg-white rounded-xl border border-[#eae8f3] p-5 flex-1">
        <div className="flex items-center justify-between mb-3">
          <p className="text-sm font-semibold text-[#110e1b]">Mapa de influencia</p>
          <div className="flex gap-4 text-xs text-[#938ea2]">
            <span>X: Disposición al cambio →</span>
            <span>↑ Y: Nivel de frustración</span>
          </div>
        </div>
        <div className="relative bg-[#f9f8fb] rounded-xl overflow-hidden" style={{ height: 320 }}>
          {/* Quadrant lines */}
          <div className="absolute inset-0 pointer-events-none">
            <div className="absolute top-0 bottom-0 left-1/2 border-l border-dashed border-[#e5e0ef]" />
            <div className="absolute left-0 right-0 top-1/2 border-t border-dashed border-[#e5e0ef]" />
          </div>
          {/* Quadrant labels */}
          <span className="absolute top-2 left-2 text-[10px] text-[#c9bfff] font-medium">Resistentes</span>
          <span className="absolute top-2 right-2 text-[10px] text-[#c9bfff] font-medium">Champions</span>
          <span className="absolute bottom-2 left-2 text-[10px] text-[#c9bfff] font-medium">Escépticos</span>
          <span className="absolute bottom-2 right-2 text-[10px] text-[#c9bfff] font-medium">Aliados</span>
          {/* Bubbles */}
          {data.map((s: any, i: number) => {
            const { x, y } = toXY(s)
            const isSelected = selected?.nombre === s.nombre
            const color = bubbleColors[i % bubbleColors.length]
            return (
              <button
                key={i}
                onClick={() => setSelected(s)}
                className="absolute flex items-center justify-center rounded-full transition-transform hover:scale-110"
                style={{
                  left: `${x}%`,
                  top: `${y}%`,
                  transform: 'translate(-50%, -50%)',
                  width: isSelected ? 48 : 40,
                  height: isSelected ? 48 : 40,
                  backgroundColor: color,
                  boxShadow: isSelected ? `0 0 0 3px white, 0 0 0 5px ${color}` : undefined,
                  zIndex: isSelected ? 10 : 1,
                }}
                title={s.nombre}
              >
                <span className="text-white text-xs font-bold">
                  {s.nombre?.split(' ').map((w: string) => w[0]).join('').slice(0, 2)}
                </span>
              </button>
            )
          })}
        </div>
        {/* Legend */}
        <div className="flex flex-wrap gap-3 mt-3">
          {data.map((s: any, i: number) => (
            <button key={i} onClick={() => setSelected(s)} className="flex items-center gap-1.5 text-xs text-[#605095] hover:text-[#110e1b]">
              <span className="w-3 h-3 rounded-full flex-shrink-0" style={{ backgroundColor: bubbleColors[i % bubbleColors.length] }} />
              {s.nombre}
            </button>
          ))}
        </div>
      </div>

      {/* Detail sidebar */}
      {selected && (
        <div className="w-72 bg-white rounded-xl border border-[#eae8f3] p-5 flex-shrink-0 space-y-4">
          <div>
            <p className="text-sm font-semibold text-[#110e1b]">{selected.nombre}</p>
            <p className="text-xs text-[#938ea2] mt-0.5">{selected.rol_declarado}</p>
          </div>
          <div className="flex gap-2 flex-wrap">
            {selected.disposicion_al_cambio && (
              <span className={`text-xs px-2.5 py-0.5 rounded-full font-medium ${
                selected.disposicion_al_cambio === 'Alta' ? 'bg-green-100 text-green-700' :
                selected.disposicion_al_cambio === 'Media' ? 'bg-amber-100 text-amber-700' :
                'bg-red-100 text-red-700'
              }`}>
                Disposición: {selected.disposicion_al_cambio}
              </span>
            )}
            {selected.nivel_frustracion_actual && (
              <span className="text-xs px-2.5 py-0.5 rounded-full font-medium bg-[#ede9ff] text-[#5024e0]">
                Frustración: {selected.nivel_frustracion_actual}
              </span>
            )}
          </div>
          {selected.cita_reveladora && (
            <blockquote className="border-l-2 pl-3 text-xs text-[#605095] italic" style={{ borderColor: PRIMARY }}>
              "{selected.cita_reveladora}"
            </blockquote>
          )}
          {selected.recomendacion_change_mgmt && (
            <div className="bg-[#ede9ff] rounded-lg px-3 py-2">
              <p className="text-xs font-semibold text-[#5024e0] mb-1">Recomendación</p>
              <p className="text-xs text-[#605095]">{selected.recomendacion_change_mgmt}</p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

// ── IniciativasTab — Kanban ────────────────────────────────────────────────────

function IniciativasTab({ data }: { data: any[] }) {
  if (!data.length) return <Empty text="No se generaron iniciativas" />

  const columns: { id: string; label: string; color: string; filter: (i: any) => boolean }[] = [
    { id: 'qw', label: 'Quick Wins', color: '#22c55e', filter: (i) => !!i.es_quick_win },
    { id: 'est', label: 'Estratégicas', color: PRIMARY, filter: (i) => !i.es_quick_win && i.complejidad !== 'Alta' },
    { id: 'lp', label: 'Largo Plazo', color: '#f59e0b', filter: (i) => !i.es_quick_win && i.complejidad === 'Alta' },
  ]

  return (
    <div className="flex gap-4">
      {columns.map((col) => {
        const items = data.filter(col.filter)
        return (
          <div key={col.id} className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-3">
              <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: col.color }} />
              <span className="text-sm font-semibold text-[#110e1b]">{col.label}</span>
              <span className="text-xs text-[#938ea2] ml-auto bg-[#f3f0fa] px-2 py-0.5 rounded-full">{items.length}</span>
            </div>
            <div className="space-y-3">
              {items.length === 0 && (
                <div className="bg-[#f9f8fb] rounded-xl border border-dashed border-[#eae8f3] p-4 text-center">
                  <p className="text-xs text-[#c9bfff]">Sin iniciativas</p>
                </div>
              )}
              {items.map((ini: any) => (
                <div key={ini.id} className="bg-white rounded-xl border border-[#eae8f3] p-4 shadow-sm hover:shadow-md transition-shadow">
                  <p className="text-sm font-semibold text-[#110e1b] mb-1.5 leading-snug">{ini.nombre}</p>
                  <p className="text-xs text-[#605095] mb-3 leading-relaxed">{ini.descripcion_ejecutiva}</p>
                  <div className="flex flex-wrap gap-1.5">
                    {ini.tipo_solucion && (
                      <span className="text-xs bg-[#f3f0fa] text-[#605095] px-2 py-0.5 rounded-full">
                        {ini.tipo_solucion}
                      </span>
                    )}
                    {ini.esfuerzo_estimado && (
                      <span className="text-xs bg-[#f3f0fa] text-[#605095] px-2 py-0.5 rounded-full">
                        {ini.esfuerzo_estimado}
                      </span>
                    )}
                    {ini.complejidad && (
                      <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                        ini.complejidad === 'Alta' ? 'bg-red-100 text-red-700' :
                        ini.complejidad === 'Media' ? 'bg-amber-100 text-amber-700' :
                        'bg-green-100 text-green-700'
                      }`}>
                        {ini.complejidad}
                      </span>
                    )}
                  </div>
                  {ini.prerequisitos?.length > 0 && (
                    <div className="mt-2 pt-2 border-t border-[#f3f0fa]">
                      <p className="text-xs text-[#938ea2]">
                        {ini.prerequisitos.length} prerequisito{ini.prerequisitos.length > 1 ? 's' : ''}
                      </p>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )
      })}
    </div>
  )
}

// ── GapsTab — Accordion ────────────────────────────────────────────────────────

function GapsTab({ data }: { data: any[] }) {
  const [open, setOpen] = useState<number | null>(0)
  if (!data.length) return <Empty text="No se detectaron gaps críticos" />

  const borderColors: Record<string, string> = { Alta: '#ef4444', Media: '#f59e0b', Baja: '#22c55e' }

  return (
    <div className="space-y-2">
      {data.map((g: any, i: number) => {
        const borderColor = borderColors[g.urgencia] || '#c9bfff'
        const isOpen = open === i
        return (
          <div
            key={i}
            className="bg-white rounded-xl border border-[#eae8f3] overflow-hidden"
            style={{ borderLeft: `4px solid ${borderColor}` }}
          >
            <button
              onClick={() => setOpen(isOpen ? null : i)}
              className="w-full flex items-center justify-between px-5 py-4 text-left hover:bg-[#f9f8fb] transition-colors"
            >
              <div className="flex items-center gap-3 min-w-0">
                <SeverityBadge value={g.urgencia} />
                <span className="text-sm font-semibold text-[#110e1b] truncate">{g.descripcion}</span>
              </div>
              <span className="text-[#938ea2] text-lg ml-3 flex-shrink-0">{isOpen ? '−' : '+'}</span>
            </button>
            {isOpen && (
              <div className="px-5 pb-5 space-y-3">
                {g.por_que_importa && (
                  <div>
                    <p className="text-xs font-semibold text-[#938ea2] mb-1">Por qué importa</p>
                    <p className="text-sm text-[#605095] leading-relaxed">{g.por_que_importa}</p>
                  </div>
                )}
                {g.estado_actual && (
                  <div className="flex gap-4">
                    <div className="flex-1 bg-red-50 rounded-lg p-3">
                      <p className="text-xs font-semibold text-red-600 mb-1">Estado actual</p>
                      <p className="text-xs text-red-700">{g.estado_actual}</p>
                    </div>
                    {g.estado_futuro && (
                      <div className="flex-1 bg-green-50 rounded-lg p-3">
                        <p className="text-xs font-semibold text-green-600 mb-1">Estado futuro</p>
                        <p className="text-xs text-green-700">{g.estado_futuro}</p>
                      </div>
                    )}
                  </div>
                )}
                {g.pregunta_de_seguimiento && (
                  <div className="bg-[#ede9ff] rounded-lg px-4 py-3">
                    <p className="text-xs font-semibold text-[#5024e0] mb-1">Pregunta sugerida</p>
                    <p className="text-xs text-[#605095]">{g.pregunta_de_seguimiento}</p>
                  </div>
                )}
              </div>
            )}
          </div>
        )
      })}
    </div>
  )
}

// ── MadurezTab — Radar + Sliders ───────────────────────────────────────────────

function MadurezTab({ data }: { data: any[] }) {
  if (!data.length) return <Empty text="Sin datos de madurez digital" />
  const maxLevel = 5
  const cx = 150, cy = 150, r = 110
  const n = data.length

  function getPoint(idx: number, value: number) {
    const angle = (idx * 2 * Math.PI / n) - Math.PI / 2
    const dist = (value / maxLevel) * r
    return { x: cx + dist * Math.cos(angle), y: cy + dist * Math.sin(angle) }
  }

  function toPolygon(pts: { x: number; y: number }[]) {
    return pts.map(p => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ')
  }

  const actualPoints = data.map((d, i) => getPoint(i, d.nivel_actual))
  const targetPoints = data.map((d, i) => getPoint(i, d.nivel_objetivo || maxLevel))
  const labelPoints = data.map((_, i) => getPoint(i, maxLevel + 0.9))
  const gridLevels = [1, 2, 3, 4, 5]

  const dimColors = ['#5024e0', '#10B981', '#F59E0B', '#EC4899', '#3B82F6', '#8B5CF6']

  return (
    <div className="flex gap-5 items-start">
      {/* Radar */}
      <div className="bg-white rounded-xl border border-[#eae8f3] p-5 flex-shrink-0">
        <p className="text-sm font-semibold text-[#110e1b] mb-3">Radar de madurez</p>
        <svg width="300" height="300" viewBox="0 0 300 300">
          {/* Grid */}
          {gridLevels.map(l => (
            <polygon key={l} points={toPolygon(data.map((_, i) => getPoint(i, l)))}
              fill="none" stroke="#eae8f3" strokeWidth="1" />
          ))}
          {/* Axes */}
          {data.map((_, i) => {
            const p = getPoint(i, maxLevel)
            return <line key={i} x1={cx} y1={cy} x2={p.x.toFixed(1)} y2={p.y.toFixed(1)} stroke="#eae8f3" strokeWidth="1" />
          })}
          {/* Target area */}
          <polygon points={toPolygon(targetPoints)}
            fill="#c9bfff" fillOpacity="0.15" stroke="#8B5CF6" strokeWidth="1.5" strokeDasharray="5,3" />
          {/* Actual area */}
          <polygon points={toPolygon(actualPoints)}
            fill={PRIMARY} fillOpacity="0.25" stroke={PRIMARY} strokeWidth="2" />
          {/* Actual dots */}
          {actualPoints.map((p, i) => (
            <circle key={i} cx={p.x.toFixed(1)} cy={p.y.toFixed(1)} r="4" fill={PRIMARY} />
          ))}
          {/* Labels */}
          {data.map((d, i) => {
            const lp = labelPoints[i]
            const words = d.nombre.split(' ')
            const short = words[0]
            return (
              <text key={i} x={lp.x.toFixed(1)} y={lp.y.toFixed(1)} textAnchor="middle"
                fontSize="9" fill="#605095" fontWeight="500" dominantBaseline="middle">
                {short}
              </text>
            )
          })}
        </svg>
        {/* Legend */}
        <div className="flex gap-4 text-xs text-[#938ea2] mt-1">
          <span className="flex items-center gap-1.5">
            <span className="w-4 h-1.5 rounded" style={{ backgroundColor: PRIMARY, opacity: 0.25 }} />
            Actual
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-4 h-1.5 rounded bg-[#c9bfff]" />
            Objetivo
          </span>
        </div>
      </div>

      {/* Sliders */}
      <div className="bg-white rounded-xl border border-[#eae8f3] p-5 flex-1">
        <p className="text-sm font-semibold text-[#110e1b] mb-4">Dimensiones</p>
        <div className="space-y-5">
          {data.map((d: any, i: number) => {
            const color = dimColors[i % dimColors.length]
            const pct = ((d.nivel_actual - 1) / (maxLevel - 1)) * 100
            return (
              <div key={d.nombre}>
                <div className="flex items-center justify-between mb-1.5">
                  <span className="text-sm font-medium text-[#110e1b]">{d.nombre}</span>
                  <span className="text-sm font-bold" style={{ color }}>{d.nivel_actual}/5</span>
                </div>
                <div className="relative h-2 bg-[#f3f0fa] rounded-full">
                  {d.nivel_objetivo && (
                    <div className="absolute top-0 h-full rounded-full opacity-30" style={{
                      width: `${((d.nivel_objetivo - 1) / (maxLevel - 1)) * 100}%`,
                      backgroundColor: color,
                    }} />
                  )}
                  <div className="absolute top-0 h-full rounded-full" style={{ width: `${pct}%`, backgroundColor: color }} />
                  <div className="absolute top-1/2 -translate-y-1/2 w-4 h-4 rounded-full bg-white border-2 shadow-sm" style={{
                    left: `calc(${pct}% - 8px)`,
                    borderColor: color,
                  }} />
                </div>
                {d.justificacion && (
                  <p className="text-xs text-[#938ea2] mt-1.5 leading-relaxed">{d.justificacion}</p>
                )}
              </div>
            )
          })}
        </div>
      </div>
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
      <div className="bg-white rounded-2xl w-full max-w-2xl shadow-xl border border-[#eae8f3]">
        <div className="px-6 py-4 border-b border-[#eae8f3] flex items-center justify-between">
          <h2 className="font-semibold text-[#110e1b]">Subir transcripción</h2>
          <button onClick={onClose} className="text-[#938ea2] hover:text-[#605095] text-xl">×</button>
        </div>
        <form onSubmit={handleSubmit} className="px-6 py-5 space-y-4">
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-sm font-medium text-[#605095] mb-1">Área</label>
              <input
                value={form.area}
                onChange={e => setForm(f => ({ ...f, area: e.target.value }))}
                className="w-full border border-[#eae8f3] rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#5024e0] focus:border-transparent"
                placeholder="Ventas"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-[#605095] mb-1">Fecha</label>
              <input
                type="date"
                value={form.fecha_reunion}
                onChange={e => setForm(f => ({ ...f, fecha_reunion: e.target.value }))}
                className="w-full border border-[#eae8f3] rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#5024e0] focus:border-transparent"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-[#605095] mb-1">Participantes</label>
              <input
                value={form.participantes}
                onChange={e => setForm(f => ({ ...f, participantes: e.target.value }))}
                className="w-full border border-[#eae8f3] rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#5024e0] focus:border-transparent"
                placeholder="Adrián, Laura"
              />
            </div>
          </div>
          <div>
            <label className="block text-sm font-medium text-[#605095] mb-1">
              Transcripción *
              <span className="font-normal text-[#938ea2] ml-2">Pegá el texto directamente</span>
            </label>
            <textarea
              value={form.contenido}
              onChange={e => setForm(f => ({ ...f, contenido: e.target.value }))}
              className="w-full border border-[#eae8f3] rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#5024e0] focus:border-transparent resize-none font-mono"
              rows={12}
              placeholder={`[Diego]: Contame cómo es el día a día del equipo...\n[Adrián]: El principal problema es...`}
              required
            />
          </div>
          {error && <p className="text-sm text-red-600 bg-red-50 px-3 py-2 rounded-lg">{error}</p>}
          <div className="flex justify-end gap-3">
            <button type="button" onClick={onClose} className="px-4 py-2 text-sm text-[#605095] hover:text-[#110e1b]">
              Cancelar
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-4 py-2 text-white rounded-lg text-sm font-medium disabled:opacity-50"
              style={{ backgroundColor: PRIMARY }}
            >
              {loading ? 'Subiendo...' : 'Subir y indexar'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
