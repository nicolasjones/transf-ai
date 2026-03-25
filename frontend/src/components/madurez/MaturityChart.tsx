'use client'

import { RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer, Legend, Tooltip } from 'recharts'

interface MadurezDimension {
  nombre: string
  nivel_actual: number
  nivel_objetivo: number
  justificacion: string
}

interface Props {
  dimensiones: MadurezDimension[]
}

const NIVEL_LABELS: Record<number, string> = {
  1: 'Inicial',
  2: 'Reactivo',
  3: 'Definido',
  4: 'Gestionado',
  5: 'Optimizado',
}

export function MaturityChart({ dimensiones }: Props) {
  const data = dimensiones.map(d => ({
    subject: d.nombre,
    Actual:  d.nivel_actual,
    Objetivo: d.nivel_objetivo,
    fullMark: 5,
  }))

  return (
    <div className="space-y-6">
      {/* Radar */}
      <ResponsiveContainer width="100%" height={340}>
        <RadarChart data={data}>
          <PolarGrid stroke="#e5e7eb" />
          <PolarAngleAxis
            dataKey="subject"
            tick={{ fontSize: 12, fill: '#374151' }}
          />
          <Radar
            name="Objetivo"
            dataKey="Objetivo"
            stroke="#d1d5db"
            fill="#d1d5db"
            fillOpacity={0.2}
            strokeDasharray="4 4"
          />
          <Radar
            name="Estado actual"
            dataKey="Actual"
            stroke="#3b82f6"
            fill="#3b82f6"
            fillOpacity={0.35}
          />
          <Legend
            formatter={(value) => (
              <span className="text-xs text-gray-600">{value}</span>
            )}
          />
          <Tooltip
            formatter={(value: number, name: string) => [
              `${value}/5 — ${NIVEL_LABELS[value] ?? ''}`,
              name
            ]}
          />
        </RadarChart>
      </ResponsiveContainer>

      {/* Barras de detalle */}
      <div className="space-y-3">
        {dimensiones.map(dim => {
          const pctActual  = (dim.nivel_actual  / 5) * 100
          const pctObjetivo = (dim.nivel_objetivo / 5) * 100
          const nivelColor = dim.nivel_actual <= 1.5 ? 'bg-red-500'
            : dim.nivel_actual <= 2.5 ? 'bg-amber-500'
            : dim.nivel_actual <= 3.5 ? 'bg-yellow-400'
            : 'bg-green-500'

          return (
            <div key={dim.nombre}>
              <div className="flex items-center justify-between mb-1">
                <span className="text-sm font-medium text-gray-700">{dim.nombre}</span>
                <span className="text-sm text-gray-500">
                  {dim.nivel_actual}/5 → objetivo {dim.nivel_objetivo}/5
                </span>
              </div>
              <div className="h-2 bg-gray-100 rounded-full relative">
                {/* Objetivo */}
                <div
                  className="absolute top-0 left-0 h-full bg-gray-200 rounded-full"
                  style={{ width: `${pctObjetivo}%` }}
                />
                {/* Actual */}
                <div
                  className={`absolute top-0 left-0 h-full ${nivelColor} rounded-full transition-all duration-500`}
                  style={{ width: `${pctActual}%` }}
                />
              </div>
              {dim.justificacion && (
                <p className="text-xs text-gray-500 mt-1 leading-relaxed">{dim.justificacion}</p>
              )}
            </div>
          )
        })}
      </div>

      {/* Escala */}
      <div className="flex gap-3 flex-wrap">
        {Object.entries(NIVEL_LABELS).map(([num, label]) => (
          <div key={num} className="flex items-center gap-1.5 text-xs text-gray-500">
            <span className="font-medium text-gray-700">{num}</span>
            <span>{label}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
