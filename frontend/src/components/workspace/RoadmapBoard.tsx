'use client'

import { useState } from 'react'
import { Zap, Target, Minus, Trash2, ChevronDown } from 'lucide-react'

interface Iniciativa {
  id: string
  nombre: string
  descripcion_ejecutiva: string
  tipo_solucion: string
  es_quick_win: boolean
  complejidad: 'Alta' | 'Media' | 'Baja'
  impacto_estimado: { nivel: string; descripcion: string; area: string }
  esfuerzo_estimado?: string
  dolor_que_resuelve: string
  prerequisitos: string[]
  riesgos: string[]
}

interface Roadmap {
  quick_wins: string[]
  proyectos_estrategicos: string[]
  pendientes_validacion: string[]
  descartados: string[]
}

interface Props {
  iniciativas: Iniciativa[]
  roadmap: Roadmap
}

const CUADRANTES = [
  {
    id: 'quick_wins' as keyof Roadmap,
    label: 'Quick Wins',
    sublabel: 'Alto impacto · Bajo esfuerzo',
    icon: Zap,
    color: 'border-t-green-500',
    badgeColor: 'bg-green-100 text-green-800',
    bg: 'bg-green-50/30',
  },
  {
    id: 'proyectos_estrategicos' as keyof Roadmap,
    label: 'Proyectos estratégicos',
    sublabel: 'Alto impacto · Mayor esfuerzo',
    icon: Target,
    color: 'border-t-blue-500',
    badgeColor: 'bg-blue-100 text-blue-800',
    bg: 'bg-blue-50/30',
  },
  {
    id: 'pendientes_validacion' as keyof Roadmap,
    label: 'Pendientes de validación',
    sublabel: 'Requieren más información',
    icon: Minus,
    color: 'border-t-amber-500',
    badgeColor: 'bg-amber-100 text-amber-800',
    bg: 'bg-amber-50/30',
  },
  {
    id: 'descartados' as keyof Roadmap,
    label: 'Descartados',
    sublabel: 'Bajo impacto o muy costosos',
    icon: Trash2,
    color: 'border-t-gray-400',
    badgeColor: 'bg-gray-100 text-gray-600',
    bg: 'bg-gray-50/50',
  },
]

const TIPO_COLORS: Record<string, string> = {
  'RPA':               'bg-purple-100 text-purple-700',
  'Integración/API':   'bg-blue-100 text-blue-700',
  'Desarrollo a medida': 'bg-indigo-100 text-indigo-700',
  'Plataforma SaaS':   'bg-cyan-100 text-cyan-700',
  'Power BI / Reporting': 'bg-yellow-100 text-yellow-700',
  'Change Management': 'bg-pink-100 text-pink-700',
}

function IniciativaCard({ iniciativa }: { iniciativa: Iniciativa }) {
  const [expanded, setExpanded] = useState(false)

  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-sm hover:shadow-md transition-shadow">
      <button
        className="w-full text-left p-3"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-start justify-between gap-2">
          <div className="flex-1 min-w-0">
            <p className="text-sm font-semibold text-gray-800 leading-snug">{iniciativa.nombre}</p>
            <p className="text-xs text-gray-500 mt-0.5">{iniciativa.impacto_estimado.area}</p>
          </div>
          <ChevronDown
            size={14}
            className={`text-gray-400 shrink-0 mt-0.5 transition-transform ${expanded ? 'rotate-180' : ''}`}
          />
        </div>
        <div className="flex flex-wrap gap-1 mt-2">
          <span className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${TIPO_COLORS[iniciativa.tipo_solucion] ?? 'bg-gray-100 text-gray-600'}`}>
            {iniciativa.tipo_solucion}
          </span>
          {iniciativa.esfuerzo_estimado && (
            <span className="text-[10px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-500">
              {iniciativa.esfuerzo_estimado}
            </span>
          )}
        </div>
      </button>

      {expanded && (
        <div className="border-t border-gray-100 px-3 pb-3 space-y-2">
          <p className="text-xs text-gray-600 leading-relaxed pt-2">{iniciativa.descripcion_ejecutiva}</p>

          {iniciativa.prerequisitos.length > 0 && (
            <div>
              <p className="text-[10px] font-semibold text-gray-400 uppercase mb-1">Prerequisitos</p>
              {iniciativa.prerequisitos.map((p, i) => (
                <p key={i} className="text-xs text-amber-700 flex items-start gap-1">
                  <span className="mt-0.5">⚠</span> {p}
                </p>
              ))}
            </div>
          )}

          {iniciativa.riesgos.length > 0 && (
            <div>
              <p className="text-[10px] font-semibold text-gray-400 uppercase mb-1">Riesgos</p>
              {iniciativa.riesgos.map((r, i) => (
                <p key={i} className="text-xs text-gray-500">· {r}</p>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export function RoadmapBoard({ iniciativas, roadmap }: Props) {
  const byId = Object.fromEntries(iniciativas.map(i => [i.id, i]))

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
      {CUADRANTES.map(cuadrante => {
        const ids = roadmap[cuadrante.id] as string[]
        const items = ids.map(id => byId[id]).filter(Boolean)
        const Icon = cuadrante.icon

        return (
          <div
            key={cuadrante.id}
            className={`border-t-4 ${cuadrante.color} ${cuadrante.bg} border border-gray-200 rounded-xl p-4`}
          >
            <div className="flex items-center gap-2 mb-3">
              <Icon size={16} className="text-gray-600" />
              <div>
                <h3 className="text-sm font-semibold text-gray-800">{cuadrante.label}</h3>
                <p className="text-xs text-gray-400">{cuadrante.sublabel}</p>
              </div>
              <span className={`ml-auto text-xs px-2 py-0.5 rounded-full font-medium ${cuadrante.badgeColor}`}>
                {items.length}
              </span>
            </div>

            <div className="space-y-2">
              {items.length === 0 ? (
                <p className="text-xs text-gray-400 text-center py-4">Sin iniciativas</p>
              ) : (
                items.map(iniciativa => (
                  <IniciativaCard key={iniciativa.id} iniciativa={iniciativa} />
                ))
              )}
            </div>
          </div>
        )
      })}
    </div>
  )
}
