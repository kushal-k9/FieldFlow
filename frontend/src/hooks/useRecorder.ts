import { useCallback, useEffect, useRef, useState } from 'react'

const MAX_SECONDS = 60
const PREFERRED_TYPES = ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', 'audio/mp4']

export type RecorderError = 'unsupported' | 'denied' | 'no-device' | 'failed'

/**
 * Microphone recording with MediaRecorder, plus a live input level from the Web Audio API
 * (used to draw the waveform while the technician speaks).
 */
export function useRecorder() {
  const [recording, setRecording] = useState(false)
  const [seconds, setSeconds] = useState(0)
  const [levels, setLevels] = useState<number[]>(() => Array(28).fill(0))
  const [error, setError] = useState<RecorderError | null>(null)

  const recorderRef = useRef<MediaRecorder | null>(null)
  const chunksRef = useRef<Blob[]>([])
  const streamRef = useRef<MediaStream | null>(null)
  const audioCtxRef = useRef<AudioContext | null>(null)
  const frameRef = useRef<number>(0)
  const timerRef = useRef<number>(0)
  const resolveRef = useRef<((blob: Blob | null) => void) | null>(null)

  const cleanup = useCallback(() => {
    cancelAnimationFrame(frameRef.current)
    window.clearInterval(timerRef.current)
    streamRef.current?.getTracks().forEach((track) => track.stop())
    audioCtxRef.current?.close().catch(() => undefined)
    streamRef.current = null
    audioCtxRef.current = null
    setLevels(Array(28).fill(0))
  }, [])

  useEffect(() => cleanup, [cleanup])

  const stop = useCallback((): Promise<Blob | null> => {
    const recorder = recorderRef.current
    if (!recorder || recorder.state === 'inactive') return Promise.resolve(null)
    return new Promise((resolve) => {
      resolveRef.current = resolve
      recorder.stop()
    })
  }, [])

  const start = useCallback(async () => {
    setError(null)
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      setError('unsupported')
      return false
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 },
      })
      streamRef.current = stream

      const mimeType = PREFERRED_TYPES.find((type) => MediaRecorder.isTypeSupported(type))
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined)
      chunksRef.current = []
      recorder.ondataavailable = (event) => event.data.size && chunksRef.current.push(event.data)
      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType || 'audio/webm' })
        cleanup()
        setRecording(false)
        resolveRef.current?.(blob.size ? blob : null)
        resolveRef.current = null
      }

      // Live level meter
      const audioCtx = new AudioContext()
      audioCtxRef.current = audioCtx
      const analyser = audioCtx.createAnalyser()
      analyser.fftSize = 64
      audioCtx.createMediaStreamSource(stream).connect(analyser)
      const buffer = new Uint8Array(analyser.frequencyBinCount)
      const draw = () => {
        analyser.getByteFrequencyData(buffer)
        setLevels(Array.from(buffer.slice(1, 29), (v) => v / 255))
        frameRef.current = requestAnimationFrame(draw)
      }
      draw()

      recorder.start(250)
      recorderRef.current = recorder
      setSeconds(0)
      setRecording(true)
      const startedAt = Date.now()
      timerRef.current = window.setInterval(() => {
        const elapsed = Math.floor((Date.now() - startedAt) / 1000)
        setSeconds(elapsed)
        if (elapsed >= MAX_SECONDS) recorder.stop()
      }, 250)
      return true
    } catch (err) {
      cleanup()
      const name = (err as DOMException)?.name
      setError(name === 'NotAllowedError' ? 'denied' : name === 'NotFoundError' ? 'no-device' : 'failed')
      return false
    }
  }, [cleanup])

  return { recording, seconds, levels, error, start, stop, maxSeconds: MAX_SECONDS }
}
