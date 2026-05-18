import type { AgentStatus } from '../types'

const META: Record<AgentStatus, { label: string; color: string }> = {
  offline:           { label: 'offline',           color: 'var(--mute)' },
  idle:              { label: 'idle',              color: 'var(--dim)' },
  scanning:          { label: 'scanning',          color: 'var(--cyan)' },
  thinking:          { label: 'thinking',          color: 'var(--blue)' },
  acting:            { label: 'acting',            color: 'var(--cyan)' },
  blocked:           { label: 'blocked',           color: 'var(--red)' },
  awaiting_approval: { label: 'awaiting approval', color: 'var(--red)' },
  done:              { label: 'done',              color: 'var(--cyan)' },
}

const LIVE: AgentStatus[] = ['scanning', 'thinking', 'acting', 'awaiting_approval']

export function StatusBadge({ status }: { status: AgentStatus }) {
  const m = META[status]
  return (
    <span
      className={`status-badge${LIVE.includes(status) ? ' live' : ''}`}
      style={{ color: m.color }}
    >
      <span className="status-dot" />
      {m.label}
    </span>
  )
}
