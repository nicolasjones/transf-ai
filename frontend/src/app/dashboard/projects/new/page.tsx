'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { projects, ApiError } from '@/lib/api'
import { useAppStore, useToast } from '@/store'
import { ArrowLeft, Plus, X } from 'lucide-react'

const INDUSTRIAS = [
  { value: 'distribucion_logistica',       label: 'Distribución y logística' },
  { value: 'manufactura_industria',        label: 'Manufactura / industria' },
  { value: 'retail_comercio',              label: 'Retail / comercio minorista' },
  { value: 'servicios_financieros_fintech',label: 'Servicios financieros / fintech' },
  { value: 'agro_agroindustria',           label: 'Agro / agroindustria' },
  { value: 'salud_clinicas_farma',         label: 'Salud / clínicas / farma' },
  { value: 'construccion_real_estate',     label: 'Construcción / real estate' },
  { value: 'servicios_profesionales',      label: 'Servicios profesionales' },
  { value: 'otro',                         label: 'Otro' },
]

const schema = z.object({
  nombre_cliente: z.string().min(2, 'Mínimo 2 caracteres').max(100),
  industria:      z.string().min(1, 'Seleccioná una industria'),
  objetivo:       z.string().min(10, 'Describí el objetivo del proyecto').max(500),
  tamano:         z.string().optional(),
})

type FormData = z.infer<typeof schema>

export default function NewProjectPage() {
  const router = useRouter()
  const addToast = useToast()
  const upsertProyecto = useAppStore(s => s.upsertProyecto)

  const [restricciones, setRestricciones] = useState<string[]>([])
  const [areas, setAreas] = useState<string[]>([])
  const [inputRestriccion, setInputRestriccion] = useState('')
  const [inputArea, setInputArea] = useState('')
  const [loading, setLoading] = useState(false)

  const { register, handleSubmit, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
  })

  const addTag = (list: string[], setList: (v: string[]) => void, val: string) => {
    const trimmed = val.trim()
    if (trimmed && !list.includes(trimmed)) setList([...list, trimmed])
  }

  const removeTag = (list: string[], setList: (v: string[]) => void, val: string) =>
    setList(list.filter(v => v !== val))

  const onSubmit = async (data: FormData) => {
    setLoading(true)
    try {
      const proyecto = await projects.create({
        ...data,
        restricciones,
        areas_pendientes: areas,
        prioridades: [],
      })
      upsertProyecto(proyecto)
      addToast({ type: 'success', message: `Proyecto "${proyecto.nombre_cliente}" creado` })
      router.push(`/dashboard/projects/${proyecto.id}/workspace`)
    } catch (e) {
      const msg = e instanceof ApiError ? e.message : 'Error al crear el proyecto'
      addToast({ type: 'error', message: msg })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-2xl mx-auto py-10 px-4">

        <button
          onClick={() => router.back()}
          className="flex items-center gap-2 text-sm text-gray-500 hover:text-gray-800 mb-6 transition-colors"
        >
          <ArrowLeft size={16} /> Volver
        </button>

        <h1 className="text-2xl font-semibold text-gray-900 mb-1">Nuevo proyecto</h1>
        <p className="text-gray-500 text-sm mb-8">
          Completá los datos del cliente. Podés agregar más información después.
        </p>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">

          {/* Nombre del cliente */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Nombre del cliente <span className="text-red-500">*</span>
            </label>
            <input
              {...register('nombre_cliente')}
              placeholder="Ej: Frigolar SA"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            {errors.nombre_cliente && (
              <p className="text-red-500 text-xs mt-1">{errors.nombre_cliente.message}</p>
            )}
          </div>

          {/* Industria */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Industria <span className="text-red-500">*</span>
            </label>
            <select
              {...register('industria')}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 bg-white"
            >
              <option value="">Seleccioná una industria</option>
              {INDUSTRIAS.map(i => (
                <option key={i.value} value={i.value}>{i.label}</option>
              ))}
            </select>
            {errors.industria && (
              <p className="text-red-500 text-xs mt-1">{errors.industria.message}</p>
            )}
          </div>

          {/* Objetivo */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Objetivo del proyecto <span className="text-red-500">*</span>
            </label>
            <textarea
              {...register('objetivo')}
              rows={3}
              placeholder="Ej: Identificar oportunidades de automatización y mejora de procesos para reducir trabajo manual"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
            />
            {errors.objetivo && (
              <p className="text-red-500 text-xs mt-1">{errors.objetivo.message}</p>
            )}
          </div>

          {/* Tamaño */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Tamaño de la empresa <span className="text-gray-400 font-normal">(opcional)</span>
            </label>
            <input
              {...register('tamano')}
              placeholder="Ej: Mediana empresa, ~80 empleados"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          {/* Áreas a entrevistar */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Áreas a entrevistar <span className="text-gray-400 font-normal">(opcional)</span>
            </label>
            <div className="flex gap-2 mb-2">
              <input
                value={inputArea}
                onChange={e => setInputArea(e.target.value)}
                onKeyDown={e => { if (e.key === 'Enter') { e.preventDefault(); addTag(areas, setAreas, inputArea); setInputArea('') } }}
                placeholder="Ej: Ventas, Logística, TI"
                className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <button
                type="button"
                onClick={() => { addTag(areas, setAreas, inputArea); setInputArea('') }}
                className="px-3 py-2 bg-gray-100 border border-gray-300 rounded-lg hover:bg-gray-200 transition-colors"
              >
                <Plus size={16} />
              </button>
            </div>
            <div className="flex flex-wrap gap-2">
              {areas.map(a => (
                <span key={a} className="flex items-center gap-1 bg-blue-50 text-blue-700 text-xs px-2 py-1 rounded-full border border-blue-200">
                  {a}
                  <button type="button" onClick={() => removeTag(areas, setAreas, a)}>
                    <X size={12} />
                  </button>
                </span>
              ))}
            </div>
          </div>

          {/* Restricciones */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Restricciones conocidas <span className="text-gray-400 font-normal">(opcional)</span>
            </label>
            <div className="flex gap-2 mb-2">
              <input
                value={inputRestriccion}
                onChange={e => setInputRestriccion(e.target.value)}
                onKeyDown={e => { if (e.key === 'Enter') { e.preventDefault(); addTag(restricciones, setRestricciones, inputRestriccion); setInputRestriccion('') } }}
                placeholder="Ej: No reemplazar el ERP en el corto plazo"
                className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <button
                type="button"
                onClick={() => { addTag(restricciones, setRestricciones, inputRestriccion); setInputRestriccion('') }}
                className="px-3 py-2 bg-gray-100 border border-gray-300 rounded-lg hover:bg-gray-200 transition-colors"
              >
                <Plus size={16} />
              </button>
            </div>
            <div className="flex flex-wrap gap-2">
              {restricciones.map(r => (
                <span key={r} className="flex items-center gap-1 bg-amber-50 text-amber-700 text-xs px-2 py-1 rounded-full border border-amber-200">
                  {r}
                  <button type="button" onClick={() => removeTag(restricciones, setRestricciones, r)}>
                    <X size={12} />
                  </button>
                </span>
              ))}
            </div>
          </div>

          {/* Submit */}
          <div className="flex gap-3 pt-2">
            <button
              type="button"
              onClick={() => router.back()}
              className="flex-1 py-2.5 border border-gray-300 text-gray-700 rounded-lg text-sm hover:bg-gray-50 transition-colors"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={loading}
              className="flex-1 py-2.5 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              {loading ? 'Creando...' : 'Crear proyecto'}
            </button>
          </div>

        </form>
      </div>
    </div>
  )
}
