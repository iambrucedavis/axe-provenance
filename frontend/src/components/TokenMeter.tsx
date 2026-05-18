import { motion } from 'framer-motion'

// The token-budget meter. Depletes left-to-right; shifts cyan → amber → red
// as the agent's remaining budget runs down.

export function TokenMeter({ used, budget }: { used: number; budget: number }) {
  const remaining = Math.max(0, budget - used)
  const frac = budget > 0 ? remaining / budget : 0
  const color =
    frac > 0.4 ? 'var(--cyan)' : frac > 0.15 ? 'var(--amber)' : 'var(--red)'

  return (
    <div className="meter">
      <div className="meter-track">
        <motion.div
          className="meter-fill"
          initial={false}
          animate={{ width: `${frac * 100}%`, backgroundColor: color }}
          transition={{ duration: 0.5, ease: 'easeOut' }}
        />
      </div>
      <div className="meter-row">
        <span>TOKEN BUDGET</span>
        <span className="count">
          {used.toLocaleString()} / {budget.toLocaleString()}
        </span>
      </div>
    </div>
  )
}
