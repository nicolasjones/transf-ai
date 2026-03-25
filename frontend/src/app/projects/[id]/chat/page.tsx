'use client'

import { useState, useRef, useEffect } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { chat, projects, ApiError } from '@/lib/api'
import { Send, ArrowLeft, MessageCircle, FileText } from 'lucide-react'

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  fuentes?: Array<{ transcripcion_id: string; fragmento: string; relevancia: number }>
  tokens?: number
}

export default function ChatPage() {
  const params = useParams()
  const router = useRouter()
  const projectId = params.id as string

  const [project, setProject] = useState<any>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    projects.get(projectId)
      .then(setProject)
      .catch(() => router.push('/dashboard'))
  }, [projectId])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  async function handleSend() {
    if (!input.trim() || loading) return

    const userMsg: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: input.trim(),
    }
    setMessages(prev => [...prev, userMsg])
    setInput('')
    setLoading(true)

    try {
      const res = await chat.send(projectId, userMsg.content)
      const assistantMsg: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: res.respuesta,
        fuentes: res.fuentes,
        tokens: res.tokens_usados,
      }
      setMessages(prev => [...prev, assistantMsg])
    } catch (e) {
      const errMsg: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: e instanceof ApiError ? e.message : 'Error al procesar la consulta.',
      }
      setMessages(prev => [...prev, errMsg])
    } finally {
      setLoading(false)
      inputRef.current?.focus()
    }
  }

  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const SUGGESTED = [
    '¿Cuáles son los dolores más críticos mencionados?',
    '¿Qué dijo el área de ventas sobre el stock?',
    '¿Quién está más receptivo al cambio?',
    '¿Qué sistemas tienen dependencia de una sola persona?',
  ]

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Header */}
      <div className="bg-white border-b border-gray-100 px-6 py-3 flex items-center gap-3">
        <button
          onClick={() => router.push(`/projects/${projectId}/workspace`)}
          className="text-gray-400 hover:text-gray-600 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
        </button>
        <div className="flex items-center gap-2">
          <MessageCircle className="w-4 h-4 text-gray-400" />
          <span className="font-medium text-gray-900 text-sm">
            Chat — {project?.nombre_cliente || '...'}
          </span>
        </div>
        <span className="text-xs text-gray-400 ml-auto">
          Búsqueda semántica sobre las transcripciones del proyecto
        </span>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-6 py-6 max-w-3xl mx-auto w-full">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full min-h-64 text-center">
            <MessageCircle className="w-10 h-10 text-gray-200 mb-4" />
            <p className="text-gray-400 text-sm mb-6">
              Hacé preguntas sobre las transcripciones del proyecto
            </p>
            <div className="grid grid-cols-2 gap-2 w-full max-w-lg">
              {SUGGESTED.map((s) => (
                <button
                  key={s}
                  onClick={() => setInput(s)}
                  className="text-left text-xs text-gray-500 border border-gray-200 rounded-lg px-3 py-2 hover:bg-gray-50 hover:border-gray-300 transition-colors"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="space-y-5">
            {messages.map((msg) => (
              <div key={msg.id} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`max-w-xl ${msg.role === 'user' ? 'order-1' : 'order-2'}`}>
                  {/* Bubble */}
                  <div className={`rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                    msg.role === 'user'
                      ? 'bg-gray-900 text-white rounded-br-sm'
                      : 'bg-white border border-gray-100 text-gray-800 rounded-bl-sm'
                  }`}>
                    {msg.content}
                  </div>

                  {/* Sources */}
                  {msg.fuentes && msg.fuentes.length > 0 && (
                    <div className="mt-2 space-y-1.5">
                      {msg.fuentes.slice(0, 3).map((f, i) => (
                        <div key={i} className="bg-blue-50 rounded-lg px-3 py-2">
                          <div className="flex items-center gap-1.5 mb-1">
                            <FileText className="w-3 h-3 text-blue-400" />
                            <span className="text-xs text-blue-500 font-medium">
                              Fuente {i + 1} · relevancia {Math.round(f.relevancia * 100)}%
                            </span>
                          </div>
                          <p className="text-xs text-blue-700 italic leading-relaxed">
                            "{f.fragmento.length > 200 ? f.fragmento.slice(0, 200) + '...' : f.fragmento}"
                          </p>
                        </div>
                      ))}
                    </div>
                  )}

                  {msg.tokens && (
                    <p className="text-xs text-gray-300 mt-1 text-right">{msg.tokens} tokens</p>
                  )}
                </div>
              </div>
            ))}

            {loading && (
              <div className="flex justify-start">
                <div className="bg-white border border-gray-100 rounded-2xl rounded-bl-sm px-4 py-3">
                  <div className="flex gap-1">
                    {[0, 1, 2].map(i => (
                      <div
                        key={i}
                        className="w-1.5 h-1.5 rounded-full bg-gray-300 animate-bounce"
                        style={{ animationDelay: `${i * 150}ms` }}
                      />
                    ))}
                  </div>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Input */}
      <div className="bg-white border-t border-gray-100 px-6 py-4">
        <div className="max-w-3xl mx-auto flex items-end gap-3">
          <textarea
            ref={inputRef}
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Preguntá sobre las transcripciones... (Enter para enviar)"
            className="flex-1 border border-gray-200 rounded-xl px-4 py-3 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-blue-500 min-h-[44px] max-h-32"
            rows={1}
            disabled={loading}
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || loading}
            className="bg-gray-900 text-white rounded-xl p-3 hover:bg-gray-800 disabled:opacity-40 transition-colors flex-shrink-0"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
        <p className="text-center text-xs text-gray-300 mt-2">
          Shift+Enter para nueva línea · Enter para enviar
        </p>
      </div>
    </div>
  )
}
