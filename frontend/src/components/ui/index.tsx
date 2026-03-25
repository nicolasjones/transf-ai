'use client'

import { cn } from '@/lib/utils'
import { Loader2, X } from 'lucide-react'
import { ReactNode, useState } from 'react'

// ─── Spinner ──────────────────────────────────────────────────────────────────

export function Spinner({ size = 16, className }: { size?: number; className?: string }) {
  return <Loader2 size={size} className={cn('animate-spin text-blue-600', className)} />
}

// ─── Badge ────────────────────────────────────────────────────────────────────

const BADGE_VARIANTS: Record<string, string> = {
  alta:        'bg-red-100 text-red-700',
  media:       'bg-yellow-100 text-yellow-700',
  baja:        'bg-green-100 text-green-700',
  confirmado:  'bg-green-100 text-green-700',
  probable:    'bg-blue-100 text-blue-700',
  inferido:    'bg-gray-100 text-gray-600',
  especulativo:'bg-orange-100 text-orange-700',
  contradictorio:'bg-red-100 text-red-700',
  usuario:     'bg-purple-100 text-purple-700',
  ia:          'bg-blue-100 text-blue-700',
  biblioteca_industria: 'bg-amber-100 text-amber-700',
  quick_win:   'bg-emerald-100 text-emerald-700',
  proceso:     'bg-orange-100 text-orange-700',
  tecnologia:  'bg-blue-100 text-blue-700',
  datos:       'bg-violet-100 text-violet-700',
  persona:     'bg-pink-100 text-pink-700',
}

export function Badge({ variant, children, className }: { variant?: string; children: ReactNode; className?: string }) {
  const v = (variant || '').toLowerCase().replace(/\s+/g, '_').replace('í', 'i').replace('ó', 'o')
  return (
    <span className={cn('inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium', BADGE_VARIANTS[v] || 'bg-gray-100 text-gray-600', className)}>
      {children}
    </span>
  )
}

// ─── Toast ────────────────────────────────────────────────────────────────────

let _setToast: ((t: { msg: string; type: 'success'|'error'|'info' } | null) => void) | null = null

export function toast(msg: string, type: 'success'|'error'|'info' = 'info') {
  _setToast?.({ msg, type })
  setTimeout(() => _setToast?.(null), 4000)
}

export function ToastProvider() {
  const [t, setT] = useState<{ msg: string; type: string } | null>(null)
  _setToast = setT as any
  if (!t) return null
  const colors = { success: 'bg-green-600', error: 'bg-red-600', info: 'bg-blue-600' }
  return (
    <div className={cn('fixed top-4 right-4 z-50 px-4 py-3 rounded-lg text-white text-sm shadow-lg flex items-center gap-3 max-w-sm', colors[t.type as keyof typeof colors] || 'bg-gray-700')}>
      <span className="flex-1">{t.msg}</span>
      <button onClick={() => setT(null)}><X size={14} /></button>
    </div>
  )
}

// ─── Modal ────────────────────────────────────────────────────────────────────

export function Modal({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: ReactNode }) {
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      <div className="absolute inset-0 bg-black/40" onClick={onClose} />
      <div className="relative bg-white rounded-2xl shadow-xl w-full max-w-lg mx-4 max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-100">
          <h2 className="font-semibold text-gray-900">{title}</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600"><X size={18} /></button>
        </div>
        <div className="px-6 py-4">{children}</div>
      </div>
    </div>
  )
}

// ─── Empty State ──────────────────────────────────────────────────────────────

export function EmptyState({ icon, title, description, action }: { icon?: ReactNode; title: string; description?: string; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      {icon && <div className="text-gray-300 mb-4">{icon}</div>}
      <h3 className="font-medium text-gray-900 mb-1">{title}</h3>
      {description && <p className="text-sm text-gray-500 mb-4 max-w-xs">{description}</p>}
      {action}
    </div>
  )
}

// ─── Progress Bar ─────────────────────────────────────────────────────────────

export function ProgressBar({ value, label, className }: { value: number; label?: string; className?: string }) {
  return (
    <div className={className}>
      {label && <div className="flex justify-between text-xs text-gray-500 mb-1"><span>{label}</span><span>{value}%</span></div>}
      <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
        <div className="h-full bg-blue-600 rounded-full transition-all duration-500" style={{ width: `${Math.min(100, value)}%` }} />
      </div>
    </div>
  )
}

// ─── Confirm Dialog ───────────────────────────────────────────────────────────

export function ConfirmDialog({ open, onClose, onConfirm, title, description, danger }: {
  open: boolean; onClose: () => void; onConfirm: () => void
  title: string; description?: string; danger?: boolean
}) {
  return (
    <Modal open={open} onClose={onClose} title={title}>
      {description && <p className="text-sm text-gray-600 mb-6">{description}</p>}
      <div className="flex justify-end gap-3">
        <button className="btn-secondary" onClick={onClose}>Cancelar</button>
        <button className={danger ? 'btn-danger' : 'btn-primary'} onClick={() => { onConfirm(); onClose() }}>
          Confirmar
        </button>
      </div>
    </Modal>
  )
}
