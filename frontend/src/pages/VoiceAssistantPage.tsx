import { Keyboard, PanelLeft, SendHorizontal, Volume2, VolumeX } from 'lucide-react'
import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router'

import { ConversationList } from '../components/assistant/ConversationList'
import { MessageLog } from '../components/assistant/MessageLog'
import { MicButton } from '../components/assistant/MicButton'
import { ErrorNote } from '../components/Common'
import { useApi } from '../hooks/useApi'
import { useConversationSocket } from '../hooks/useConversationSocket'
import { useRecorder, type RecorderError } from '../hooks/useRecorder'
import { useSpeech } from '../hooks/useSpeech'
import { conversationService, voiceService } from '../services/resources'
import type { AgentAction, Message } from '../types'
import { getErrorMessage } from '../utils/errors'

const SUGGESTIONS = [
  'The water pump on the third floor is making a loud noise',
  "What's the maintenance history for HVAC-12?",
  'The standby generator failed its weekly test. What should I check?',
  "What's the status of ticket FF-00004?",
]

const TOOL_LABELS: Record<string, string> = {
  create_maintenance_ticket: 'Creating the ticket…',
  update_ticket_status: 'Updating the ticket…',
  get_equipment_details: 'Checking the equipment record…',
  search_maintenance_history: 'Looking through past maintenance…',
  search_knowledge_base: 'Searching the troubleshooting guides…',
  get_ticket_details: 'Pulling up the ticket…',
}

const MIC_ERRORS: Record<RecorderError, string> = {
  unsupported: "This browser can't record audio. You can still type below.",
  denied: 'Microphone access is blocked. Allow it in your browser settings, or type instead.',
  'no-device': 'No microphone found. Plug one in, or type instead.',
  failed: "Couldn't start the microphone. Please try again.",
}

export default function VoiceAssistantPage() {
  const [params, setParams] = useSearchParams()
  const activeId = params.get('c') ? Number(params.get('c')) : null
  const setActiveId = useCallback((id: number | null) => setParams(id ? { c: String(id) } : {}), [setParams])

  const conversations = useApi(conversationService.list)
  const [messages, setMessages] = useState<Message[]>([])
  const [busy, setBusy] = useState(false)
  const [pendingText, setPendingText] = useState<string | null>(null)
  const [error, setError] = useState('')
  const [lastActions, setLastActions] = useState<AgentAction[]>([])
  const [typing, setTyping] = useState(false)
  const [text, setText] = useState('')
  const [showSessions, setShowSessions] = useState(false)

  const recorder = useRecorder()
  const speech = useSpeech()
  const socket = useConversationSocket(activeId)
  const bottomRef = useRef<HTMLDivElement>(null)

  const loadMessages = useCallback(async (id: number) => {
    setMessages(await conversationService.messages(id))
  }, [])

  useEffect(() => {
    setLastActions([])
    if (activeId) loadMessages(activeId).catch((err) => setError(getErrorMessage(err)))
    else setMessages([])
  }, [activeId, loadMessages])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages, pendingText, socket.stage])

  const ensureConversation = async () => {
    if (activeId) return activeId
    const created = await conversationService.create()
    setActiveId(created.id)
    return created.id
  }

  const finish = async (conversationId: number, actions: AgentAction[]) => {
    setLastActions(actions.filter((a) => a.ok && a.ticket_number))
    await loadMessages(conversationId)
    conversations.reload()
  }

  const sendAudio = async (blob: Blob) => {
    setBusy(true)
    setPendingText('')
    setError('')
    try {
      const conversationId = await ensureConversation()
      const turn = await voiceService.turn(blob, conversationId)
      await finish(turn.conversation_id, turn.actions)
      speech.play(turn.reply, turn.audio_base64, turn.audio_mime ?? undefined)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setBusy(false)
      setPendingText(null)
      socket.reset()
    }
  }

  const sendText = async (value: string) => {
    const message = value.trim()
    if (!message || busy) return
    setBusy(true)
    setPendingText(message)
    setText('')
    setError('')
    speech.stop()
    try {
      const conversationId = await ensureConversation()
      const reply = await voiceService.respond(message, conversationId)
      await finish(reply.conversation_id, reply.actions)
      speech.play(reply.reply)
    } catch (err) {
      setError(getErrorMessage(err))
      setText(message)
    } finally {
      setBusy(false)
      setPendingText(null)
      socket.reset()
    }
  }

  const toggleRecording = async () => {
    if (busy) return
    if (recorder.recording) {
      const blob = await recorder.stop()
      if (blob) await sendAudio(blob)
      else setError("That recording was empty. Hold on a second longer and try again.")
    } else {
      speech.stop()
      setError('')
      await recorder.start()
    }
  }

  // Space bar = push to talk (when not typing in a field)
  const toggleRef = useRef(toggleRecording)
  toggleRef.current = toggleRecording
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement
      if (event.code !== 'Space' || event.repeat || /INPUT|TEXTAREA|SELECT|BUTTON/.test(target.tagName)) return
      event.preventDefault()
      toggleRef.current()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  const deleteConversation = async (id: number) => {
    if (!window.confirm('Delete this session and its messages? Tickets created from it are kept.')) return
    await conversationService.remove(id)
    if (id === activeId) setActiveId(null)
    conversations.reload()
  }

  const startNew = () => {
    speech.stop()
    setActiveId(null)
    setShowSessions(false)
  }

  const title = conversations.data?.items.find((c) => c.id === activeId)?.title ?? 'New session'
  const visibleText = pendingText === null ? null : pendingText || socket.liveTranscript || ''
  const thinkingLabel = !busy
    ? null
    : socket.stage === 'tool' && socket.tool
      ? TOOL_LABELS[socket.tool] ?? 'Working…'
      : socket.stage === 'synthesizing'
        ? 'Getting the reply ready to speak…'
        : socket.stage === 'transcribing'
          ? 'Listening back…'
          : 'Thinking…'

  return (
    <div className="card -mx-1 grid h-[calc(100dvh-7.5rem)] min-h-[560px] animate-rise overflow-hidden sm:mx-0 lg:h-[calc(100dvh-4.5rem)] md:grid-cols-[260px_1fr]">
      {/* Sessions column */}
      <aside className={`border-r border-line bg-paper/60 ${showSessions ? 'block' : 'hidden'} md:block`}>
        <ConversationList
          conversations={conversations.data?.items ?? []}
          activeId={activeId}
          onSelect={(id) => {
            setActiveId(id)
            setShowSessions(false)
          }}
          onNew={startNew}
          onDelete={deleteConversation}
        />
      </aside>

      <section className={`flex min-h-0 flex-col ${showSessions ? 'hidden md:flex' : 'flex'}`}>
        <header className="flex items-center gap-3 border-b border-line px-4 py-3 sm:px-6">
          <button onClick={() => setShowSessions(true)} className="rounded-md p-1.5 hover:bg-paper-dark md:hidden" aria-label="Show sessions">
            <PanelLeft className="size-4" />
          </button>
          <div className="min-w-0 flex-1">
            <h1 className="truncate font-semibold">{title}</h1>
            <p className="flex items-center gap-1.5 text-xs text-muted">
              <span className={`size-1.5 rounded-full ${socket.connected ? 'bg-emerald-500' : 'bg-stone-300'}`} />
              {socket.connected ? 'Live connection' : activeId ? 'Connecting…' : 'Starts when you speak'}
            </p>
          </div>
          {speech.speaking && (
            <button onClick={speech.stop} className="rounded-md px-2 py-1 text-xs text-ink-soft hover:bg-paper-dark">
              Stop speaking
            </button>
          )}
          <button
            onClick={speech.toggleMute}
            className="rounded-md p-2 text-ink-soft hover:bg-paper-dark hover:text-ink"
            title={speech.muted ? 'Voice replies off' : 'Voice replies on'}
          >
            {speech.muted ? <VolumeX className="size-4" /> : <Volume2 className="size-4" />}
          </button>
        </header>

        <div className="min-h-0 flex-1 overflow-y-auto px-4 py-6 sm:px-8">
          {messages.length === 0 && pendingText === null ? (
            <div className="mx-auto flex min-h-full max-w-lg flex-col justify-center">
              <p className="label-caps mb-2">Voice assistant</p>
              <h2 className="text-[22px] leading-snug font-semibold tracking-tight">
                Tell me what you're seeing. I'll ask for whatever's missing and log it.
              </h2>
              <p className="mt-2 text-sm text-muted">
                Tap the mic (or press space) and talk normally. Equipment codes help, but I'll ask if you don't have one.
              </p>
              <div className="mt-6 grid gap-2">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => sendText(s)}
                    disabled={busy}
                    className="rounded-lg border border-line bg-card px-3.5 py-2.5 text-left text-sm text-ink-soft transition hover:border-ink hover:text-ink"
                  >
                    “{s}”
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="mx-auto max-w-3xl">
              <MessageLog messages={messages} pendingText={visibleText} thinkingLabel={thinkingLabel} />
              {lastActions.length > 0 && (
                <div className="mt-4 flex flex-wrap gap-2">
                  {lastActions.map((a) => (
                    <Link
                      key={a.ticket_number}
                      to={`/tickets?search=${a.ticket_number}`}
                      className="inline-flex items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-800"
                    >
                      ✓ {a.tool === 'create_maintenance_ticket' ? 'Saved as' : 'Updated'} {a.ticket_number}
                    </Link>
                  ))}
                </div>
              )}
              <div ref={bottomRef} />
            </div>
          )}
        </div>

        <footer className="border-t border-line bg-paper/50 px-4 pt-4 pb-5">
          <div className="mx-auto max-w-xl space-y-3">
            {(error || recorder.error) && <ErrorNote message={error || MIC_ERRORS[recorder.error!]} />}
            <MicButton
              recording={recorder.recording}
              busy={busy}
              levels={recorder.levels}
              seconds={recorder.seconds}
              maxSeconds={recorder.maxSeconds}
              onClick={toggleRecording}
            />
            {typing ? (
              <form
                className="flex gap-2"
                onSubmit={(e: FormEvent) => {
                  e.preventDefault()
                  sendText(text)
                }}
              >
                <input
                  className="field"
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  placeholder="Type a message…"
                  autoFocus
                  maxLength={4000}
                />
                <button type="submit" disabled={busy || !text.trim()} className="rounded-lg bg-ink px-3 text-paper disabled:opacity-40" aria-label="Send">
                  <SendHorizontal className="size-4" />
                </button>
              </form>
            ) : (
              <button onClick={() => setTyping(true)} className="mx-auto flex items-center gap-1.5 text-xs text-muted hover:text-ink">
                <Keyboard className="size-3.5" /> Can't talk right now? Type instead
              </button>
            )}
          </div>
        </footer>
      </section>
    </div>
  )
}
