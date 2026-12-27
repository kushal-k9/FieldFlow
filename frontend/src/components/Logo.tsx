/** FieldFlow mark: an "F" with a status dot. Same drawing as the favicon. */
export function Logo({ dark = false }: { dark?: boolean }) {
  return (
    <span className="flex items-center gap-2.5">
      <svg viewBox="0 0 32 32" className="size-8" aria-hidden="true">
        <rect width="32" height="32" rx="7" fill={dark ? '#f5f3ee' : '#1f2421'} />
        <path
          d="M9 21.5V10.5h9M9 16h6.5"
          stroke={dark ? '#1f2421' : '#f5f3ee'}
          strokeWidth="2.6"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
        <circle cx="22.5" cy="20.5" r="3" fill="#e8590c" />
      </svg>
      <span className={`text-[17px] font-semibold tracking-tight ${dark ? 'text-paper' : 'text-ink'}`}>FieldFlow</span>
    </span>
  )
}
