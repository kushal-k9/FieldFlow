import { useState } from 'react'

/** Round an axis maximum up to a clean value (1, 2, 5 x 10^n) and return evenly spaced ticks. */
function niceTicks(max: number, count = 4): number[] {
  if (max <= 0) return [0, 1]
  const rough = max / count
  const magnitude = 10 ** Math.floor(Math.log10(rough))
  const step = [1, 2, 5, 10].map((m) => m * magnitude).find((s) => s >= rough) ?? rough
  const ticks = []
  for (let v = 0; v <= max + step * 0.001 || ticks.length < 2; v += step) ticks.push(Math.round(v))
  if (ticks[ticks.length - 1] < max) ticks.push(ticks[ticks.length - 1] + step)
  return ticks
}

interface Series {
  key: string
  label: string
  color: string
}

interface ColumnChartProps {
  data: Record<string, number | string>[]
  xKey: string
  series: Series[]
  formatX: (value: string) => string
  formatTooltip: (value: string) => string
  height?: number
}

/** Grouped columns with a hover tooltip, a legend, and a table view. */
export function ColumnChart({ data, xKey, series, formatX, formatTooltip, height = 190 }: ColumnChartProps) {
  const [hover, setHover] = useState<number | null>(null)
  const [asTable, setAsTable] = useState(false)

  const max = Math.max(1, ...data.flatMap((row) => series.map((s) => Number(row[s.key]))))
  const ticks = niceTicks(max)
  const top = ticks[ticks.length - 1]

  return (
    <div>
      <div className="mb-4 flex items-center justify-between gap-4">
        <ul className="flex gap-4 text-xs text-ink-soft">
          {series.map((s) => (
            <li key={s.key} className="flex items-center gap-1.5">
              <span className="size-2.5 rounded-[3px]" style={{ background: s.color }} />
              {s.label}
            </li>
          ))}
        </ul>
        <button onClick={() => setAsTable(!asTable)} className="text-xs text-muted underline-offset-4 hover:text-ink hover:underline">
          {asTable ? 'Show chart' : 'View as table'}
        </button>
      </div>

      {asTable ? (
        <div className="max-h-[230px] overflow-auto rounded-lg border border-line">
          <table className="w-full text-sm">
            <thead className="sticky top-0 bg-paper text-left text-xs text-muted">
              <tr>
                <th className="px-3 py-2 font-medium">Day</th>
                {series.map((s) => (
                  <th key={s.key} className="px-3 py-2 text-right font-medium">{s.label}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {data.map((row) => (
                <tr key={String(row[xKey])}>
                  <td className="px-3 py-1.5">{formatTooltip(String(row[xKey]))}</td>
                  {series.map((s) => (
                    <td key={s.key} className="px-3 py-1.5 text-right font-mono tabular-nums">{row[s.key]}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="flex gap-2 pt-3">
          {/* y-axis */}
          <div className="relative w-6 shrink-0 text-right font-mono text-[10px] text-muted" style={{ height }}>
            {ticks.map((t) => (
              <span key={t} className="absolute right-0 -translate-y-1/2" style={{ bottom: `${(t / top) * 100}%` }}>
                {t}
              </span>
            ))}
          </div>

          <div className="relative flex-1">
            {/* hairline gridlines */}
            <div className="pointer-events-none absolute inset-x-0 top-0" style={{ height }}>
              {ticks.map((t) => (
                <div key={t} className="absolute inset-x-0 border-t border-line" style={{ bottom: `${(t / top) * 100}%` }} />
              ))}
            </div>

            <div className="relative flex items-end" style={{ height }} onMouseLeave={() => setHover(null)}>
              {data.map((row, i) => (
                <div
                  key={String(row[xKey])}
                  className={`flex h-full flex-1 cursor-default items-end justify-center gap-[2px] rounded-t-md transition-colors ${hover === i ? 'bg-ink/[0.04]' : ''}`}
                  onMouseEnter={() => setHover(i)}
                >
                  {series.map((s) => {
                    const value = Number(row[s.key])
                    return (
                      <div
                        key={s.key}
                        className="w-full max-w-[11px] rounded-t-[4px] transition-[height] duration-500"
                        style={{ height: value ? `${(value / top) * 100}%` : 0, background: s.color }}
                      />
                    )
                  })}
                </div>
              ))}

              {hover !== null && (
                <div
                  className="pointer-events-none absolute -top-2 z-10 min-w-32 -translate-x-1/2 -translate-y-full rounded-lg bg-ink px-3 py-2 text-xs text-paper shadow-lg"
                  style={{ left: `${((hover + 0.5) / data.length) * 100}%` }}
                >
                  <p className="mb-1 font-medium">{formatTooltip(String(data[hover][xKey]))}</p>
                  {series.map((s) => (
                    <p key={s.key} className="flex items-center justify-between gap-4">
                      <span className="flex items-center gap-1.5 text-stone-300">
                        <span className="size-2 rounded-[2px]" style={{ background: s.color }} />
                        {s.label}
                      </span>
                      <span className="font-mono">{data[hover][s.key]}</span>
                    </p>
                  ))}
                </div>
              )}
            </div>

            <div className="mt-2 flex">
              {data.map((row, i) => (
                <span key={String(row[xKey])} className="flex-1 text-center font-mono text-[10px] text-muted">
                  {i % 2 === 0 || data.length <= 8 ? formatX(String(row[xKey])) : ''}
                </span>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

/** Horizontal bars for one measure; the value sits at the bar's tip. */
export function BarList({ rows, color = 'var(--color-ink)' }: { rows: { label: string; value: number }[]; color?: string }) {
  const max = Math.max(1, ...rows.map((r) => r.value))
  return (
    <ul className="space-y-2.5">
      {rows.map((row) => (
        <li key={row.label} className="grid grid-cols-[96px_1fr] items-center gap-3 text-sm" title={`${row.label}: ${row.value}`}>
          <span className="truncate text-ink-soft">{row.label}</span>
          <span className="flex items-center gap-2">
            <span
              className="h-[10px] rounded-r-[4px] transition-[width] duration-500"
              style={{ width: `${Math.max((row.value / max) * 85, row.value ? 2 : 0)}%`, background: color }}
            />
            <span className="font-mono text-xs tabular-nums text-ink-soft">{row.value}</span>
          </span>
        </li>
      ))}
    </ul>
  )
}
