import { Loader2, Mic, Square } from 'lucide-react'

interface Props {
  recording: boolean
  busy: boolean
  levels: number[]
  seconds: number
  maxSeconds: number
  onClick: () => void
}

/** The big round push-to-talk button with a live waveform drawn from the mic level. */
export function MicButton({ recording, busy, levels, seconds, maxSeconds, onClick }: Props) {
  const label = recording ? 'Stop and send' : busy ? 'Working…' : 'Tap to talk'
  return (
    <div className="flex flex-col items-center">
      <div className="relative flex size-32 items-center justify-center">
        {recording && (
          <>
            <span className="absolute inset-3 animate-ripple rounded-full bg-accent" />
            <span className="absolute inset-3 animate-ripple rounded-full bg-accent [animation-delay:0.9s]" />
          </>
        )}
        <button
          onClick={onClick}
          disabled={busy}
          aria-label={label}
          aria-pressed={recording}
          className={`relative z-10 flex size-24 items-center justify-center rounded-full text-white shadow-[0_10px_30px_-8px_rgba(29,29,27,0.55)] transition
            focus-visible:ring-4 focus-visible:ring-accent/30 focus-visible:outline-none active:scale-95 disabled:cursor-wait
            ${recording ? 'bg-accent hover:bg-accent-dark' : busy ? 'bg-ink-soft' : 'bg-ink hover:bg-night-soft'}`}
        >
          {busy ? (
            <Loader2 className="size-8 animate-spin" />
          ) : recording ? (
            <Square className="size-7 fill-current" />
          ) : (
            <Mic className="size-9" strokeWidth={1.75} />
          )}
        </button>
      </div>

      <div className="flex h-8 items-center gap-[3px]" aria-hidden="true">
        {levels.map((level, i) => (
          <span
            key={i}
            className={`w-[3px] rounded-full transition-[height] duration-75 ${recording ? 'bg-accent' : 'bg-line-strong'}`}
            style={{ height: `${recording ? 4 + level * 28 : 4}px` }}
          />
        ))}
      </div>

      <p className="mt-1 h-5 text-sm text-ink-soft">
        {recording ? (
          <span className="font-mono tabular-nums">
            0:{String(seconds).padStart(2, '0')} <span className="text-muted">/ {maxSeconds}s</span>
          </span>
        ) : (
          label
        )}
      </p>
    </div>
  )
}
