import { useCallback, useEffect, useRef, useState } from 'react'

const MUTE_KEY = 'fieldflow_muted'

/**
 * Plays the assistant's reply: server audio (Kokoro WAV) when provided,
 * otherwise the browser's built-in speech synthesis as a fallback.
 */
export function useSpeech() {
  const [speaking, setSpeaking] = useState(false)
  const [muted, setMuted] = useState(() => localStorage.getItem(MUTE_KEY) === '1')
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const urlRef = useRef<string | null>(null)

  const stop = useCallback(() => {
    audioRef.current?.pause()
    if (urlRef.current) URL.revokeObjectURL(urlRef.current)
    urlRef.current = null
    window.speechSynthesis?.cancel()
    setSpeaking(false)
  }, [])

  useEffect(() => stop, [stop])

  const speakWithBrowser = useCallback((text: string) => {
    if (!('speechSynthesis' in window)) return
    const utterance = new SpeechSynthesisUtterance(text)
    const voices = window.speechSynthesis.getVoices()
    utterance.voice =
      voices.find((v) => /en[-_](US|GB)/i.test(v.lang) && /natural|neural|google|samantha|daniel/i.test(v.name)) ??
      voices.find((v) => v.lang.startsWith('en')) ??
      null
    utterance.rate = 1.02
    utterance.onstart = () => setSpeaking(true)
    utterance.onend = () => setSpeaking(false)
    utterance.onerror = () => setSpeaking(false)
    window.speechSynthesis.speak(utterance)
  }, [])

  const play = useCallback(
    async (text: string, audioBase64?: string | null, mime = 'audio/wav') => {
      stop()
      if (muted || !text) return
      if (audioBase64) {
        const bytes = Uint8Array.from(atob(audioBase64), (c) => c.charCodeAt(0))
        urlRef.current = URL.createObjectURL(new Blob([bytes], { type: mime }))
        const audio = new Audio(urlRef.current)
        audioRef.current = audio
        audio.onplay = () => setSpeaking(true)
        audio.onended = () => setSpeaking(false)
        try {
          await audio.play()
          return
        } catch {
          // Autoplay blocked or decode failed: fall through to browser speech.
        }
      }
      speakWithBrowser(text)
    },
    [muted, speakWithBrowser, stop],
  )

  const toggleMute = useCallback(() => {
    setMuted((current) => {
      const next = !current
      localStorage.setItem(MUTE_KEY, next ? '1' : '0')
      if (next) stop()
      return next
    })
  }, [stop])

  return { play, stop, speaking, muted, toggleMute }
}
