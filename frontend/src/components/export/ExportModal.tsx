'use client'

import { useState } from 'react'
import { Download, FileText, Presentation, File, X, Check } from 'lucide-react'
import { exportApi, ApiError } from '@/lib/api'
import { useToast } from '@/store'

const ARTEFACTOS = [
  { value: 'informe_ejecutivo',     label: 'Informe ejecutivo',           desc: 'Síntesis completa para el directorio' },
  { value: 'estrategia_diagnostico',label: 'Estrategia de diagnóstico',   desc: 'Plan de entrevistas y cobertura' },
  { value: 'matriz_stakeholders',   label: 'Matriz de stakeholders',      desc: 'Disposición e influencia de cada persona' },
  { value: 'matriz_impacto',        label: 'Roadmap de iniciativas',      desc: 'Priorización impacto vs esfuerzo' },
  { value: 'mapa_asis',             label: 'Mapa de sistemas As-Is',      desc: 'Sistemas actuales y conexiones' },
  { value: 'diagrama_madurez',      label: 'Diagrama de madurez digital', desc: 'Estado actual en 5 dimensiones' },
  { value: 'plan_change_management',label: 'Plan de change management',   desc: 'Gestión del cambio por stakeholder' },
  { value: 'cronograma',            label: 'Cronograma de implementación',desc: 'Timeline de iniciativas' },
  { value: 'propuesta_comercial',   label: 'Propuesta comercial',         desc: 'Scope y fees (requiere revisión manual)' },
]

const FORMATOS = [
  { value: 'pdf',  label: 'PDF',  icon: FileText,      color: 'text-red-500' },
  { value: 'pptx', label: 'PPTX', icon: Presentation,  color: 'text-orange-500' },
  { value: 'docx', label: 'DOCX', icon: File,           color: 'text-blue-500' },
]

const DESTINATARIOS = [
  { value: 'directorio', label: 'Directorio' },
  { value: 'gerencia',   label: 'Gerencia' },
  { value: 'ti',         label: 'TI / Sistemas' },
  { value: 'consultor',  label: 'Uso interno' },
]

interface Props {
  proyectoId: string
  onClose: () => void
}

export function ExportModal({ proyectoId, onClose }: Props) {
  const addToast = useToast()
  const [artefacto, setArtefacto] = useState('informe_ejecutivo')
  const [formato, setFormato] = useState('pdf')
  const [destinatario, setDestinatario] = useState('directorio')
  const [loading, setLoading] = useState(false)
  const [done, setDone] = useState(false)

  const handleExport = async () => {
    setLoading(true)
    try {
      const blob = await exportApi.generate(proyectoId, {
        artefacto,
        formato,
        destinatario,
      })

      // Descargar el archivo
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `${artefacto}_${new Date().toISOString().slice(0, 10)}.${formato}`
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      URL.revokeObjectURL(url)

      setDone(true)
      addToast({ type: 'success', message: 'Archivo descargado correctamente' })
      setTimeout(() => setDone(false), 3000)
    } catch (e) {
      const msg = e instanceof ApiError ? e.message : 'Error al generar el archivo'
      addToast({ type: 'error', message: msg })
    } finally {
      setLoading(false)
    }
  }

  const selectedArtefacto = ARTEFACTOS.find(a => a.value === artefacto)

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm p-4"
      onClick={e => e.target === e.currentTarget && onClose()}
    >
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-lg">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-100">
          <div className="flex items-center gap-2">
            <Download size={18} className="text-blue-600" />
            <h2 className="text-base font-semibold text-gray-900">Exportar artefacto</h2>
          </div>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 transition-colors">
            <X size={20} />
          </button>
        </div>

        <div className="px-6 py-5 space-y-5">

          {/* Artefacto */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Artefacto</label>
            <div className="grid gap-1.5 max-h-52 overflow-y-auto pr-1">
              {ARTEFACTOS.map(a => (
                <button
                  key={a.value}
                  onClick={() => setArtefacto(a.value)}
                  className={`flex items-start gap-3 text-left px-3 py-2.5 rounded-lg border transition-all text-sm ${
                    artefacto === a.value
                      ? 'border-blue-500 bg-blue-50'
                      : 'border-gray-200 hover:border-gray-300 bg-white'
                  }`}
                >
                  <div className={`w-4 h-4 rounded-full border-2 mt-0.5 shrink-0 flex items-center justify-center ${
                    artefacto === a.value ? 'border-blue-500 bg-blue-500' : 'border-gray-300'
                  }`}>
                    {artefacto === a.value && <div className="w-1.5 h-1.5 rounded-full bg-white" />}
                  </div>
                  <div>
                    <div className={`font-medium ${artefacto === a.value ? 'text-blue-700' : 'text-gray-800'}`}>
                      {a.label}
                    </div>
                    <div className="text-xs text-gray-400">{a.desc}</div>
                  </div>
                </button>
              ))}
            </div>
          </div>

          {/* Formato */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Formato</label>
            <div className="flex gap-2">
              {FORMATOS.map(f => {
                const Icon = f.icon
                return (
                  <button
                    key={f.value}
                    onClick={() => setFormato(f.value)}
                    className={`flex-1 flex items-center justify-center gap-2 py-2.5 rounded-lg border text-sm font-medium transition-all ${
                      formato === f.value
                        ? 'border-blue-500 bg-blue-50 text-blue-700'
                        : 'border-gray-200 text-gray-600 hover:border-gray-300'
                    }`}
                  >
                    <Icon size={16} className={formato === f.value ? 'text-blue-600' : f.color} />
                    {f.label}
                  </button>
                )
              })}
            </div>
          </div>

          {/* Destinatario */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Nivel de detalle
              <span className="text-gray-400 font-normal ml-1">— calibra el lenguaje y profundidad</span>
            </label>
            <div className="flex gap-2 flex-wrap">
              {DESTINATARIOS.map(d => (
                <button
                  key={d.value}
                  onClick={() => setDestinatario(d.value)}
                  className={`px-3 py-1.5 rounded-full text-sm border transition-all ${
                    destinatario === d.value
                      ? 'border-blue-500 bg-blue-50 text-blue-700 font-medium'
                      : 'border-gray-200 text-gray-600 hover:border-gray-300'
                  }`}
                >
                  {d.label}
                </button>
              ))}
            </div>
          </div>

          {/* Aviso propuesta comercial */}
          {artefacto === 'propuesta_comercial' && (
            <div className="bg-amber-50 border border-amber-200 rounded-lg px-3 py-2.5 text-xs text-amber-700">
              ⚠ La propuesta comercial requiere revisión manual antes de enviar al cliente. La IA genera el borrador estructurado — vos completás los honorarios y el scope final.
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-gray-100 flex items-center justify-between gap-3">
          <p className="text-xs text-gray-400">
            {selectedArtefacto?.label} · {formato.toUpperCase()}
          </p>
          <div className="flex gap-2">
            <button
              onClick={onClose}
              className="px-4 py-2 text-sm text-gray-600 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors"
            >
              Cancelar
            </button>
            <button
              onClick={handleExport}
              disabled={loading}
              className={`flex items-center gap-2 px-4 py-2 text-sm font-medium text-white rounded-lg transition-all ${
                done
                  ? 'bg-green-600 hover:bg-green-700'
                  : 'bg-blue-600 hover:bg-blue-700'
              } disabled:opacity-60 disabled:cursor-not-allowed`}
            >
              {done ? <Check size={16} /> : loading ? null : <Download size={16} />}
              {loading ? 'Generando...' : done ? 'Descargado' : 'Descargar'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
