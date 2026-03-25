'use client'

import { useState, useEffect } from 'react'
import { questions, Pregunta } from '@/lib/api'
import { Badge, Spinner, Modal, toast } from '@/components/ui'
import { Plus, Sparkles, Check, X, ChevronDown, ChevronRight, HelpCircle } from 'lucide-react'

interface Props { projectId: string }

const FUENTE_LABELS: Record<string, string> = { usuario:'Tuya', ia:'IA', biblioteca_industria:'Industria' }

export default function QuestionsPanel({ projectId }: Props) {
  const [list, setList] = useState<Pregunta[]>([])
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [showAdd, setShowAdd] = useState(false)
  const [showSuggestions, setShowSuggestions] = useState(false)
  const [suggestions, setSuggestions] = useState<{ sugeridas_ia: any[]; gaps_industria: any[] } | null>(null)
  const [newText, setNewText] = useState('')
  const [expanded, setExpanded] = useState<Record<string, boolean>>({})

  useEffect(() => { load() }, [projectId])

  async function load() {
    setLoading(true)
    try { setList(await questions.list(projectId)) }
    catch { toast('Error cargando preguntas', 'error') }
    finally { setLoading(false) }
  }

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault()
    if (!newText.trim()) return
    try {
      const q = await questions.create(projectId, { texto: newText.trim() })
      setList(prev => [...prev, q])
      setNewText(''); setShowAdd(false)
      toast('Pregunta agregada', 'success')
    } catch { toast('Error guardando pregunta', 'error') }
  }

  async function handleGenerate() {
    setGenerating(true)
    try { setSuggestions(await questions.generate(projectId)); setShowSuggestions(true) }
    catch (err: any) { toast(err.message || 'Error generando sugerencias', 'error') }
    finally { setGenerating(false) }
  }

  async function addSuggestion(q: any) {
    try {
      const created = await questions.create(projectId, { texto: q.texto, area: q.area, cuadrante: q.cuadrante, prioridad: q.prioridad })
      setList(prev => [...prev, created])
      toast('Pregunta agregada', 'success')
    } catch { toast('Error agregando pregunta', 'error') }
  }

  async function handleDelete(id: string) {
    try { await questions.delete(projectId, id); setList(prev => prev.filter(q => q.id !== id)) }
    catch { toast('Error eliminando pregunta', 'error') }
  }

  const toggle = (id: string) => setExpanded(prev => ({ ...prev, [id]: !prev[id] }))
  const pending  = list.filter(q => !q.respondida)
  const answered = list.filter(q => q.respondida)

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <button className="btn-secondary text-xs" onClick={() => setShowAdd(true)}><Plus size={14}/> Agregar</button>
        <button className="btn-secondary text-xs" onClick={handleGenerate} disabled={generating}>
          {generating ? <Spinner size={14}/> : <Sparkles size={14}/>} Sugerencias IA
        </button>
        <span className="ml-auto text-xs text-gray-400">{list.length} preguntas · {answered.length} respondidas</span>
      </div>

      {loading ? <div className="flex justify-center py-8"><Spinner size={24}/></div>
       : list.length === 0 ? (
        <div className="text-center py-12">
          <HelpCircle size={32} className="mx-auto mb-3 text-gray-200"/>
          <p className="text-sm font-medium text-gray-500 mb-1">Sin preguntas todavía</p>
          <p className="text-xs text-gray-400">Agregá tus propias o generá con IA</p>
        </div>
      ) : (
        <div className="space-y-4">
          {pending.length > 0 && (
            <div>
              <p className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-2">Sin responder ({pending.length})</p>
              <div className="space-y-2">
                {pending.map(q => (
                  <div key={q.id} className="border border-gray-100 rounded-xl bg-white overflow-hidden">
                    <div className="flex items-start gap-3 p-3 cursor-pointer" onClick={() => toggle(q.id)}>
                      <div className="w-5 h-5 rounded-full border-2 border-gray-200 flex-shrink-0 mt-0.5"/>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm text-gray-800 leading-snug">{q.texto}</p>
                        <div className="flex items-center gap-2 mt-1">
                          <Badge variant={q.fuente}>{FUENTE_LABELS[q.fuente]||q.fuente}</Badge>
                          {q.area && <span className="text-xs text-gray-400">{q.area}</span>}
                          <Badge variant={q.prioridad}>{q.prioridad}</Badge>
                        </div>
                      </div>
                      <div className="flex items-center gap-1">
                        <button className="text-gray-300 hover:text-red-400 p-1" onClick={e=>{e.stopPropagation();handleDelete(q.id)}}><X size={13}/></button>
                        {expanded[q.id] ? <ChevronDown size={14} className="text-gray-400"/> : <ChevronRight size={14} className="text-gray-400"/>}
                      </div>
                    </div>
                    {expanded[q.id] && q.respuesta_extraida && (
                      <div className="px-3 pb-3 border-t border-gray-50">
                        <p className="text-xs font-medium text-gray-500 mt-2 mb-1">Respuesta extraída</p>
                        <p className="text-sm text-gray-700">{q.respuesta_extraida}</p>
                        {q.cita_textual && <blockquote className="mt-2 border-l-2 border-blue-200 pl-3 text-xs text-gray-500 italic">"{q.cita_textual}"</blockquote>}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
          {answered.length > 0 && (
            <div>
              <p className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-2">Respondidas ({answered.length})</p>
              <div className="space-y-2">
                {answered.map(q => (
                  <div key={q.id} className="border border-green-100 rounded-xl bg-green-50 p-3 cursor-pointer" onClick={() => toggle(q.id)}>
                    <div className="flex items-start gap-3">
                      <Check size={16} className="text-green-600 flex-shrink-0 mt-0.5"/>
                      <p className="text-sm text-gray-700 leading-snug flex-1">{q.texto}</p>
                      {expanded[q.id] ? <ChevronDown size={14} className="text-gray-400"/> : <ChevronRight size={14} className="text-gray-400"/>}
                    </div>
                    {expanded[q.id] && q.respuesta_extraida && (
                      <div className="mt-2 pl-7">
                        <p className="text-sm text-gray-700">{q.respuesta_extraida}</p>
                        {q.cita_textual && <blockquote className="mt-1 border-l-2 border-green-300 pl-3 text-xs text-gray-500 italic">"{q.cita_textual}"</blockquote>}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      <Modal open={showAdd} onClose={() => setShowAdd(false)} title="Agregar pregunta">
        <form onSubmit={handleAdd} className="space-y-4">
          <textarea className="input min-h-[80px] resize-none" placeholder="¿Cómo se gestiona el proceso de...?" value={newText} onChange={e=>setNewText(e.target.value)} required autoFocus/>
          <div className="flex justify-end gap-3">
            <button type="button" className="btn-secondary" onClick={() => setShowAdd(false)}>Cancelar</button>
            <button type="submit" className="btn-primary">Agregar</button>
          </div>
        </form>
      </Modal>

      <Modal open={showSuggestions} onClose={() => setShowSuggestions(false)} title="Sugerencias de preguntas">
        <div className="space-y-4 max-h-96 overflow-y-auto">
          {suggestions?.sugeridas_ia?.length > 0 && (
            <div>
              <p className="text-xs font-medium text-blue-600 uppercase tracking-wide mb-2">IA ({suggestions.sugeridas_ia.length})</p>
              {suggestions.sugeridas_ia.map((q,i) => (
                <div key={i} className="flex items-start gap-3 p-3 border border-blue-100 rounded-xl bg-blue-50 mb-2">
                  <p className="text-sm text-gray-800 flex-1">{q.texto}</p>
                  <button className="btn-primary text-xs py-1 px-2 flex-shrink-0" onClick={() => addSuggestion(q)}><Plus size={12}/>Add</button>
                </div>
              ))}
            </div>
          )}
          {suggestions?.gaps_industria?.length > 0 && (
            <div>
              <p className="text-xs font-medium text-amber-600 uppercase tracking-wide mb-2">Gaps industria ({suggestions.gaps_industria.length})</p>
              {suggestions.gaps_industria.map((q,i) => (
                <div key={i} className="flex items-start gap-3 p-3 border border-amber-100 rounded-xl bg-amber-50 mb-2">
                  <p className="text-sm text-gray-800 flex-1">{q.texto}</p>
                  <button className="btn-secondary text-xs py-1 px-2 flex-shrink-0" onClick={() => addSuggestion(q)}><Plus size={12}/>Add</button>
                </div>
              ))}
            </div>
          )}
        </div>
        <div className="flex justify-end mt-4">
          <button className="btn-secondary" onClick={() => setShowSuggestions(false)}>Cerrar</button>
        </div>
      </Modal>
    </div>
  )
}
