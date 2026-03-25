'use client'

import { useState } from 'react'

interface Stakeholder {
  nombre: string
  rol_declarado: string
  disposicion_al_cambio: 'Alta' | 'Media' | 'Baja'
  nivel_frustracion_actual: 'Alta' | 'Media' | 'Baja'
  recomendacion_change_mgmt: string
  cita_reveladora?: string | null
  influencia_sobre: string[]
}

interface Props {
  stakeholders: Stakeholder[]
}

// Posición en el cuadrante: [influencia (0-1), disposicion (0-1)]
function getPosition(sh: Stakeholder): { x: number; y: number } {
  const influencia = sh.influencia_sobre.length > 2 ? 0.75 : 0.25
  const disposicion =
    sh.disposicion_al_cambio === 'Alta' ? 0.75
    : sh.disposicion_al_cambio === 'Media' ? 0.5
    : 0.25
  // Añadir algo de jitter para no superponer
  return {
    x: influencia + (Math.random() * 0.2 - 0.1),
    y: disposicion + (Math.random() * 0.2 - 0.1),
  }
}

const DISPOSICION_COLORS: Record<string, string> = {
  Alta:  'bg-green-100 text-green-800 border-green-300',
  Media: 'bg-amber-100 text-amber-800 border-amber-300',
  Baja:  'bg-red-100 text-red-800 border-red-300',
}

export function StakeholderMatrix({ stakeholders }: Props) {
  const [selected, setSelected] = useState<Stakeholder | null>(null)

  const positioned = stakeholders.map(sh => ({
    sh,
    pos: getPosition(sh),
  }))

  return (
    <div className="space-y-4">
      {/* Cuadrante 2×2 */}
      <div className="relative bg-gray-50 border border-gray-200 rounded-xl overflow-hidden" style={{ height: 320 }}>
        {/* Labels de ejes */}
        <div className="absolute inset-0 pointer-events-none">
          <div className="absolute top-2 left-1/2 -translate-x-1/2 text-xs text-gray-400 font-medium">Alta disposición</div>
          <div className="absolute bottom-2 left-1/2 -translate-x-1/2 text-xs text-gray-400 font-medium">Baja disposición</div>
          <div className="absolute left-2 top-1/2 -translate-y-1/2 text-xs text-gray-400 font-medium" style={{ writingMode: 'vertical-rl', transform: 'rotate(180deg) translateY(50%)' }}>Baja influencia</div>
          <div className="absolute right-2 top-1/2 -translate-y-1/2 text-xs text-gray-400 font-medium" style={{ writingMode: 'vertical-rl', transform: 'translateY(50%)' }}>Alta influencia</div>
          {/* Líneas divisoras */}
          <div className="absolute top-1/2 left-8 right-8 h-px bg-gray-300" />
          <div className="absolute left-1/2 top-8 bottom-8 w-px bg-gray-300" />
          {/* Labels cuadrantes */}
          <div className="absolute top-10 left-10 text-xs text-blue-400">Involucrar</div>
          <div className="absolute top-10 right-10 text-xs text-green-500 text-right">Gestionar de cerca</div>
          <div className="absolute bottom-10 left-10 text-xs text-gray-400">Informar</div>
          <div className="absolute bottom-10 right-10 text-xs text-amber-500 text-right">Monitorear</div>
        </div>

        {/* Dots */}
        {positioned.map(({ sh, pos }) => {
          const left = `${(pos.x * 80 + 10)}%`
          const top  = `${((1 - pos.y) * 80 + 10)}%`
          const isSelected = selected?.nombre === sh.nombre

          return (
            <button
              key={sh.nombre}
              onClick={() => setSelected(isSelected ? null : sh)}
              className={`absolute transform -translate-x-1/2 -translate-y-1/2 w-8 h-8 rounded-full border-2 flex items-center justify-center text-xs font-bold transition-all cursor-pointer z-10
                ${isSelected
                  ? 'ring-2 ring-blue-400 ring-offset-1 scale-125'
                  : 'hover:scale-110'
                }
                ${sh.disposicion_al_cambio === 'Alta' ? 'bg-green-200 border-green-500 text-green-800'
                  : sh.disposicion_al_cambio === 'Media' ? 'bg-amber-200 border-amber-500 text-amber-800'
                  : 'bg-red-200 border-red-500 text-red-800'
                }`}
              style={{ left, top }}
              title={sh.nombre}
            >
              {sh.nombre.charAt(0)}
            </button>
          )
        })}
      </div>

      {/* Detalle del seleccionado */}
      {selected && (
        <div className="bg-white border border-gray-200 rounded-xl p-4 space-y-3">
          <div className="flex items-start justify-between">
            <div>
              <h3 className="font-semibold text-gray-900">{selected.nombre}</h3>
              <p className="text-sm text-gray-500">{selected.rol_declarado}</p>
            </div>
            <span className={`text-xs px-2 py-1 rounded-full border font-medium ${DISPOSICION_COLORS[selected.disposicion_al_cambio]}`}>
              Disposición {selected.disposicion_al_cambio}
            </span>
          </div>
          {selected.cita_reveladora && (
            <blockquote className="border-l-4 border-blue-300 pl-3 text-sm text-gray-600 italic">
              "{selected.cita_reveladora}"
            </blockquote>
          )}
          <div>
            <p className="text-xs font-medium text-gray-400 mb-1">RECOMENDACIÓN</p>
            <p className="text-sm text-gray-700">{selected.recomendacion_change_mgmt}</p>
          </div>
          {selected.influencia_sobre.length > 0 && (
            <div>
              <p className="text-xs font-medium text-gray-400 mb-1">INFLUYE SOBRE</p>
              <div className="flex flex-wrap gap-1">
                {selected.influencia_sobre.map(inf => (
                  <span key={inf} className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full">{inf}</span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Lista compacta */}
      <div className="grid gap-2">
        {stakeholders.map(sh => (
          <button
            key={sh.nombre}
            onClick={() => setSelected(selected?.nombre === sh.nombre ? null : sh)}
            className={`w-full text-left flex items-center gap-3 px-3 py-2 rounded-lg border transition-colors text-sm
              ${selected?.nombre === sh.nombre
                ? 'bg-blue-50 border-blue-300'
                : 'bg-white border-gray-200 hover:border-gray-300'
              }`}
          >
            <div className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold shrink-0
              ${sh.disposicion_al_cambio === 'Alta' ? 'bg-green-100 text-green-700'
                : sh.disposicion_al_cambio === 'Media' ? 'bg-amber-100 text-amber-700'
                : 'bg-red-100 text-red-700'
              }`}>
              {sh.nombre.charAt(0)}
            </div>
            <div className="flex-1 min-w-0">
              <span className="font-medium text-gray-800">{sh.nombre}</span>
              <span className="text-gray-400 mx-1">·</span>
              <span className="text-gray-500">{sh.rol_declarado}</span>
            </div>
            <span className={`text-xs px-2 py-0.5 rounded-full ${DISPOSICION_COLORS[sh.disposicion_al_cambio]}`}>
              {sh.disposicion_al_cambio}
            </span>
          </button>
        ))}
      </div>
    </div>
  )
}
