import { motion } from 'framer-motion'

export function VerdictBanner({ verdict }: { verdict: string }) {
  const denied = /denied|monitoring/i.test(verdict)
  return (
    <motion.div
      className={`verdict ${denied ? 'denied' : 'contained'}`}
      initial={{ opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: 16 }}
      transition={{ type: 'spring', stiffness: 240, damping: 24 }}
    >
      <span className="v-glyph">{denied ? '◑' : '◆'}</span>
      <span className="v-text">{verdict}</span>
    </motion.div>
  )
}
