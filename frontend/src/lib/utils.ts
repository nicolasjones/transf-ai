import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString('es-AR', { day: '2-digit', month: 'short', year: 'numeric' })
}

export function formatRelative(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime()
  const mins  = Math.floor(diff / 60000)
  const hours = Math.floor(diff / 3600000)
  const days  = Math.floor(diff / 86400000)
  if (mins < 1)   return 'ahora mismo'
  if (mins < 60)  return `hace ${mins}m`
  if (hours < 24) return `hace ${hours}h`
  if (days < 7)   return `hace ${days}d`
  return formatDate(iso)
}

export function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = filename; a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export const INDUSTRIAS: Record<string, string> = {
  distribucion_logistica:       'Distribución y logística',
  manufactura_industria:        'Manufactura / Industria',
  retail_comercio:              'Retail / Comercio',
  servicios_financieros_fintech:'Servicios financieros / Fintech',
  agro_agroindustria:           'Agro / Agroindustria',
  salud_clinicas_farma:         'Salud / Clínicas / Farma',
  construccion_real_estate:     'Construcción / Real Estate',
  servicios_profesionales:      'Servicios profesionales',
  otro:                         'Otro',
}

export const ARTEFACTOS: Record<string, string> = {
  informe_ejecutivo:       'Informe ejecutivo',
  matriz_stakeholders:     'Matriz de stakeholders',
  matriz_impacto:          'Matriz de impacto',
  mapa_asis:               'Mapa de sistemas As-Is',
  diagrama_madurez:        'Diagrama de madurez digital',
  estrategia_diagnostico:  'Estrategia de diagnóstico',
  plan_change_management:  'Plan de change management',
  cronograma:              'Cronograma de implementación',
  propuesta_comercial:     'Propuesta comercial',
  encuesta_madurez:        'Encuesta de madurez digital',
}
