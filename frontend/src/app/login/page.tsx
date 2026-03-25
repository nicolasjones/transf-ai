'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { useAuthStore } from '@/store/auth'
import { Spinner } from '@/components/ui'
import { Zap } from 'lucide-react'

export default function LoginPage() {
  const router = useRouter()
  const { login, register, loading } = useAuthStore()
  const [mode, setMode] = useState<'login'|'register'>('login')
  const [form, setForm] = useState({ email:'', password:'', name:'' })
  const [error, setError] = useState('')

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError('')
    try {
      if (mode === 'login') await login(form.email, form.password)
      else await register(form.email, form.password, form.name)
      router.push('/dashboard')
    } catch (err: any) { setError(err.message || 'Error al iniciar sesión') }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 to-blue-950 px-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-14 h-14 bg-blue-600 rounded-2xl mb-4">
            <Zap size={28} className="text-white" />
          </div>
          <h1 className="text-2xl font-bold text-white">Transf-AI</h1>
          <p className="text-blue-200 text-sm mt-1">Diagnóstico empresarial impulsado por IA</p>
        </div>
        <div className="bg-white rounded-2xl shadow-2xl p-8">
          <h2 className="text-lg font-semibold text-gray-900 mb-6">{mode === 'login' ? 'Iniciá sesión' : 'Creá tu cuenta'}</h2>
          {error && <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">{error}</div>}
          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'register' && (
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Nombre</label>
                <input className="input" placeholder="Tu nombre" value={form.name} onChange={e => setForm({...form,name:e.target.value})} required />
              </div>
            )}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
              <input type="email" className="input" placeholder="vos@consultora.com" value={form.email} onChange={e => setForm({...form,email:e.target.value})} required />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Contraseña</label>
              <input type="password" className="input" placeholder="••••••••" value={form.password} onChange={e => setForm({...form,password:e.target.value})} required minLength={8} />
            </div>
            <button type="submit" className="btn-primary w-full justify-center py-2.5" disabled={loading}>
              {loading ? <Spinner size={16} /> : mode === 'login' ? 'Iniciar sesión' : 'Crear cuenta'}
            </button>
          </form>
          <div className="mt-6 text-center text-sm text-gray-500">
            {mode === 'login' ? '¿No tenés cuenta?' : '¿Ya tenés cuenta?'}{' '}
            <button className="text-blue-600 font-medium hover:underline" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError('') }}>
              {mode === 'login' ? 'Registrate' : 'Iniciá sesión'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
