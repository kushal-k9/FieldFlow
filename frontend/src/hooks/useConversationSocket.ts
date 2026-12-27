import { useEffect, useState } from 'react'

import { wsUrl } from '../services/api'

export type PipelineStage = 'idle' | 'transcribing' | 'thinking' | 'tool' | 'synthesizing'

export interface SocketState {
  connected: boolean
  stage: PipelineStage
  tool: string | null
  liveTranscript: string | null
}

const INITIAL: SocketState = { connected: false, stage: 'idle', tool: null, liveTranscript: null }

/**
 * Subscribes to live pipeline events for one conversation over WebSocket.
 * Reconnects with a short backoff if the connection drops.
 */
export function useConversationSocket(conversationId: number | null) {
  const [state, setState] = useState<SocketState>(INITIAL)

  useEffect(() => {
    if (!conversationId) return
    let socket: WebSocket | null = null
    let retry = 0
    let closedByUs = false
    let pingTimer = 0
    let retryTimer = 0

    const connect = () => {
      socket = new WebSocket(wsUrl(`/ws/conversations/${conversationId}`))
      socket.onopen = () => {
        retry = 0
        pingTimer = window.setInterval(() => socket?.readyState === WebSocket.OPEN && socket.send('ping'), 25_000)
      }
      socket.onmessage = (message) => {
        const event = JSON.parse(message.data)
        setState((prev) => {
          switch (event.type) {
            case 'connected':
              return { ...prev, connected: true }
            case 'transcribing':
              return { ...prev, stage: 'transcribing', liveTranscript: null }
            case 'transcript':
              return { ...prev, liveTranscript: event.text }
            case 'thinking':
              return { ...prev, stage: 'thinking', tool: null }
            case 'tool_call':
              return { ...prev, stage: 'tool', tool: event.tool }
            case 'synthesizing':
              return { ...prev, stage: 'synthesizing' }
            case 'done':
            case 'reply':
              return event.type === 'done' ? { ...prev, stage: 'idle', tool: null } : prev
            default:
              return prev
          }
        })
      }
      socket.onclose = () => {
        window.clearInterval(pingTimer)
        setState((prev) => ({ ...prev, connected: false }))
        if (!closedByUs && retry < 5) {
          retry += 1
          retryTimer = window.setTimeout(connect, 1000 * retry)
        }
      }
    }

    connect()
    return () => {
      closedByUs = true
      window.clearInterval(pingTimer)
      window.clearTimeout(retryTimer)
      socket?.close()
      setState(INITIAL)
    }
  }, [conversationId])

  const reset = () => setState((prev) => ({ ...prev, stage: 'idle', tool: null, liveTranscript: null }))
  return { ...state, reset }
}
