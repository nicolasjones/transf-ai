'use client'

import { RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer, Legend } from 'recharts'

interface Dimension { nombre: string; nivel_actual: number; nivel_objetivo: number; justificacion: string }
interface Props { dimensiones: Dimension[] }

const NIVEL_LABELS: Record<number, string> = { 1:'Inicial', 2:'Reactivo', 3:'Definido', 4:'Gestionado', 5:'Optimizado' }
const COLORS = ['#3b82f6','#10b981','#f59e0b','#ef4444','#8b5cf6']

export default function MadurezDiagram({ dimensiones }: Props) {
  if (!dimensiones?.length) return (
    <div className="text-center py-12 text-gray-400 text-sm">El diagrama de madurez se generará al completar el diagnóstico</div>
  )
  const chartData = dimensiones.map(d => ({ nombre: d.nombre, Actual: d.nivel_actual, Objetivo: d.nivel_objetivo }))
  return (
    <div className="space-y-6">
      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%">
          <RadarChart data={chartData}>
            <PolarGrid stroke="#e5e7eb" />
            <PolarAngleAxis dataKey="nombre" tick={{ fontSize: 12, fill: '#6b7280' }} />
            <Radar name="Estado actual" dataKey="Actual" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.25} dot />
            <Radar name="Objetivo" dataKey="Objetivo" stroke="#10b981" fill="#10b981" fillOpacity={0.1} strokeDasharray="4 4" />
            <Legend />
          </RadarChart>
        </ResponsiveContainer>
      </div>
      <div className="space-y-3">
        {dimensiones.map((dim, i) => {
          const color = COLORS[i % COLORS.length]
          return (
            <div key={dim.nombre} className="space-y-1.5">
              <div className="flex items-center justify-between text-sm">
                <span className="font-medium text-gray-800">{dim.nombre}</span>
                <div className="flex items-center gap-2">
                  <span className="text-xs text-gray-500">{NIVEL_LABELS[dim.nivel_actual]}</span>
                  <span className="font-bold text-gray-900">{dim.nivel_actual}/5</span>
                </div>
              </div>
              <div className="relative h-2 bg-gray-100 rounded-full overflow-hidden">
                <div className="absolute top-0 left-0 h-full rounded-full opacity-20" style={{ width:`${(dim.nivel_objetivo/5)*100}%`, backgroundColor:color }} />
                <div className="absolute top-0 left-0 h-full rounded-full transition-all duration-700" style={{ width:`${(dim.nivel_actual/5)*100}%`, backgroundColor:color }} />
              </div>
              <p className="text-xs text-gray-500 leading-relaxed">{dim.justificacion}</p>
            </div>
          )
        })}
      </div>
      <div className="flex flex-wrap gap-3 pt-2 border-t border-gray-100">
        {Object.entries(NIVEL_LABELS).map(([n,label]) => (
          <div key={n} className="text-xs text-gray-500"><span className="font-bold text-gray-700">{n}</span> {label}</div>
        ))}
      </div>
    </div>
  )
}
