import type { ReactNode } from 'react'

import { Logo } from '../components/Logo'

const SAMPLE_LOG = [
  { who: 'Tech', text: 'The water pump on the third floor is making a loud noise.' },
  { who: 'FieldFlow', text: 'I can log that. Is the pump still running?' },
  { who: 'Tech', text: "Yes, but the vibration's getting worse." },
  { who: 'FieldFlow', text: 'Understood. What does the equipment tag say?' },
]

/** Two-column frame for login/register: a quiet product story on the left, the form on the right. */
export function AuthLayout({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-[1.05fr_1fr]">
      <section className="relative hidden overflow-hidden bg-night p-12 text-paper lg:flex lg:flex-col">
        {/* faint engineering-paper grid */}
        <div
          className="pointer-events-none absolute inset-0 opacity-[0.07]"
          style={{
            backgroundImage:
              'linear-gradient(#f5f3ee 1px, transparent 1px), linear-gradient(90deg, #f5f3ee 1px, transparent 1px)',
            backgroundSize: '28px 28px',
          }}
        />
        <div className="relative">
          <Logo dark />
        </div>

        <div className="relative mt-auto max-w-md">
          <p className="label-caps mb-4 !text-stone-500">Shift log · Plant room B</p>
          <ol className="space-y-3 font-mono text-[13px] leading-relaxed">
            {SAMPLE_LOG.map((line, i) => (
              <li key={i} className="flex gap-3">
                <span className={`w-20 shrink-0 ${line.who === 'FieldFlow' ? 'text-accent' : 'text-stone-500'}`}>
                  {line.who}
                </span>
                <span className="text-stone-300">{line.text}</span>
              </li>
            ))}
          </ol>
          <h2 className="mt-10 text-[28px] leading-snug font-semibold tracking-tight">
            Report it out loud.
            <br />
            <span className="text-stone-400">The ticket writes itself.</span>
          </h2>
        </div>
      </section>

      <section className="flex items-center justify-center px-5 py-12">
        <div className="w-full max-w-[380px] animate-rise">
          <div className="mb-10 lg:hidden">
            <Logo />
          </div>
          <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
          <p className="mt-1 mb-8 text-sm text-muted">{subtitle}</p>
          {children}
        </div>
      </section>
    </div>
  )
}
