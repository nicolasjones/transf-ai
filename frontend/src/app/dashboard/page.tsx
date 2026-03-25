'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { projects, Proyecto } from '@/lib/api'
import Sidebar from '@/components/layout/Sidebar'
import { Spinner, Badge, Modal, EmptyState, ToastProvider, toast } from '@/components/ui'
import { INDUSTRIAS, formatRelative } from '@/lib/utils'
import { Plus, FolderOpen, Clock, CheckCircle, Loader2, AlertCircle, ChevronRight, Trash2 } from 'lucide-react'

const ESTADO_CONFIG = {
  borrador:           { label:'Borrador',       color:'bg-gray-100 text-gray-600',   icon: Clock },
  en_diagnostico:     { label:'En diagnóstico', color:'bg-blue-100 text-blue-700',   icon: Loader2 },
  pipeline_corriendo: { label:'Procesando...',  color:'bg-amber-100 text-amber-700', icon: Loader2 },
  completado:         { label:'Completado',     color:'bg-green-100 text-green-700', icon: CheckCircle },
  archivado:          { label:'Archivado',      color:'bg-gray-100 text-gray-400',   icon: AlertCircle },
}

const INDUSTRIA_OPTIONS = Object.entries(INDUSTRIAS)

export default function DashboardPage() {
  const router = useRouter()
  const [list, setList] = useState<Proyecto[]>([])
  const [loading, setLoading] = useState(true)
  const [showNew, setShowNew] = useState(false)
  const [form, setForm] = useState({ nombre_cliente:'', industria:'distribucion_logistica', objetivo:'', areas_pendientes:'' })
  const [saving, setSaving] = useState(false)

  useEffect(() => { load() }, [])

  async function load() {
    setLoading(true)
    try {
      const data = await projects.list()
      setList(data.items)
    } catch { toast('Error cargando proyectos', 'error') }
    finally { setLoading(false) }
  }

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault()
    setSaving(true)
    try {
      const areas = form.areas_pendientes.split(',').map(s => s.trim()).filter(Boolean)
      const p = await projects.create({
        nombre_cliente: form.nombre_cliente,
        industria: form.industria,
        objetivo: form.objetivo,
        areas_pendientes: areas,
      })
      toast('Proyecto creado', 'success')
      setShowNew(false)
      router.push(`/projects/${p.id}/workspace`)
    } catch (err: any) { toast(err.message, 'error') }
    finally { setSaving(false) }
  }

  return (
    <div className="flex min-h-screen bg-gray-50">
      <Sidebar />
      <ToastProvider />

      <main className="flex-1 p-8">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Proyectos</h1>
            <p className="text-sm text-gray-500 mt-0.5">{list.length} proyecto{list.length !== 1 ? 's' : ''}</p>
          </div>
          <button className="btn-primary" onClick={() => setShowNew(true)}>
            <Plus size={16} /> Nuevo proyecto
          </button>
        </div>

        {/* List */}
        {loading ? (
          <div className="flex justify-center py-20"><Spinner size={32} /></div>
        ) : list.length === 0 ? (
          <EmptyState
            icon={<FolderOpen size={48} />}
            title="No hay proyectos todavía"
            description="Creá tu primer proyecto para empezar el diagnóstico"
            action={<button className="btn-primary" onClick={() => setShowNew(true)}><Plus size={16} />Nuevo proyecto</button>}
          />
        ) : (
          <div className="grid gap-4">
            {list.map(p => {
              const config = ESTADO_CONFIG[p.estado] || ESTADO_CONFIG.borrador
              const Icon = config.icon
              return (
                <Link key={p.id} href={`/projects/${p.id}/workspace`}
                  className="card hover:shadow-md transition-shadow cursor-pointer flex items-center gap-4 group">
                  <div className="w-10 h-10 rounded-xl bg-blue-50 flex items-center justify-center flex-shrink-0">
                    <FolderOpen size={20} className="text-blue-600" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-0.5">
                      <h3 className="font-semibold text-gray-900 truncate">{p.nombre_cliente}</h3>
                      <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${config.color}`}>
                        <Icon size={10} className={p.estado === 'pipeline_corriendo' ? 'animate-spin' : ''} />
                        {config.label}
                      </span>
                    </div>
                    <div className="flex items-center gap-3 text-xs text-gray-400">
                      <span>{INDUSTRIAS[p.industria] || p.industria}</span>
                      <span>·</span>
                      <span>{p.transcripciones_count} transcripción{p.transcripciones_count !== 1 ? 'es' : ''}</span>
                      <span>·</span>
                      <span>{formatRelative(p.updated_at)}</span>
                    </div>
                  </div>
                  <ChevronRight size={16} className="text-gray-300 group-hover:text-gray-500 transition-colors" />
                </Link>
              )
            })}
          </div>
        )}
      </main>

      {/* New Project Modal */}
      <Modal open={showNew} onClose={() => setShowNew(false)} title="Nuevo proyecto">
        <form onSubmit={handleCreate} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Nombre del cliente *</label>
            <input className="input" placeholder="Frigolar SA" value={form.nombre_cliente}
              onChange={e => setForm({...form, nombre_cliente: e.target.value})} required />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Industria *</label>
            <select className="input" value={form.industria} onChange={e => setForm({...form, industria: e.target.value})}>
              {INDUSTRIA_OPTIONS.map(([k,v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Objetivo del proyecto *</label>
            <textarea className="input min-h-[80px] resize-none" placeholder="Identificar oportunidades de automatización..."
              value={form.objetivo} onChange={e => setForm({...form, objetivo: e.target.value})} required />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Áreas a entrevistar (separadas por coma)</label>
            <input className="input" placeholder="Ventas, Logística, Administración" value={form.areas_pendientes}
              onChange={e => setForm({...form, areas_pendientes: e.target.value})} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button type="button" className="btn-secondary" onClick={() => setShowNew(false)}>Cancelar</button>
            <button type="submit" className="btn-primary" disabled={saving}>
              {saving ? <Spinner size={14} /> : null} Crear proyecto
            </button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
