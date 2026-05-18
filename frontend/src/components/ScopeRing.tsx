import { motion } from 'framer-motion'
import type { AgentStatus, Scope } from '../types'

// The scope ring: a color-coded, segmented permission halo around the agent's
// identity sigil. Read-only is sparse; read-write denser; elevated near-solid.
// It rotates while the agent works and pulses red when an action is blocked.

const SCOPE_COLOR: Record<Scope, string> = {
  read_only: '#3dd9c0',
  read_write: '#3dd9c0',
  elevated: '#e5a84b',
}

const ACTIVE: AgentStatus[] = ['scanning', 'thinking', 'acting']

export function ScopeRing({
  sigil, scope, status, blocked, size = 64,
}: {
  sigil: string
  scope: Scope
  status: AgentStatus
  blocked: boolean
  size?: number
}) {
  const offline = status === 'offline'
  const color = blocked ? '#f0616d' : SCOPE_COLOR[scope]
  const r = size / 2 - 5
  const circ = 2 * Math.PI * r
  const spinning = ACTIVE.includes(status) || status === 'awaiting_approval'

  const dash =
    scope === 'read_only' ? `${circ / 20} ${circ / 20}` :
    scope === 'read_write' ? `${circ / 11} ${circ / 26}` :
    `${circ / 5} ${circ / 28}`

  return (
    <div className="scope-ring" style={{ width: size, height: size }}>
      <motion.svg
        width={size} height={size}
        animate={spinning ? { rotate: 360 } : { rotate: 0 }}
        transition={
          spinning
            ? { duration: 7, repeat: Infinity, ease: 'linear' }
            : { duration: 0.4 }
        }
      >
        <circle
          cx={size / 2} cy={size / 2} r={r}
          fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth={3}
        />
        <circle
          cx={size / 2} cy={size / 2} r={r}
          fill="none" stroke={color} strokeWidth={3}
          strokeDasharray={dash} strokeLinecap="round"
          opacity={offline ? 0.18 : 1}
          style={{ transition: 'stroke 0.4s ease' }}
        />
      </motion.svg>
      <motion.div
        className="sigil"
        style={{ color: offline ? 'var(--mute)' : color }}
        animate={blocked ? { scale: [1, 1.13, 1] } : { scale: 1 }}
        transition={blocked ? { duration: 1, repeat: Infinity } : { duration: 0.3 }}
      >
        {sigil}
      </motion.div>
    </div>
  )
}
