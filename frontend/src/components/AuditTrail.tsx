import { useEffect, useRef } from 'react'
import { motion } from 'framer-motion'
import type { AxeEvent } from '../types'

// The receipt-keeper's rail — a terminal-flavored log of every governance
// event, newest at the bottom, auto-scrolling.

const GLYPH: Record<string, string> = {
  scenario_start: '◆', agent_online: '●', status_change: '·',
  tool_call: '→', tool_result: '←', scope_check: '⊘', token_spend: '◷',
  handoff: '⇄', escalation_request: '▲', escalation_resolved: '▼',
  audit_entry: '▦', scenario_complete: '◆', operator_action: '◈',
}

function kindOf(e: AxeEvent): string {
  if (e.type === 'operator_action') return 'operator'
  if (e.type === 'escalation_request' || e.type === 'escalation_resolved') {
    return 'escalation'
  }
  if (e.type === 'scope_check' && e.data.granted === false) return 'blocked'
  return 'audit'
}

export function AuditTrail({ events }: { events: AxeEvent[] }) {
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    ref.current?.scrollTo({ top: ref.current.scrollHeight, behavior: 'smooth' })
  }, [events.length])

  return (
    <aside className="audit">
      <div className="audit-head">
        <div className="title">
          <span style={{ color: 'var(--cyan)' }}>▦</span>
          <span className="name">Audit Trail</span>
        </div>
        <span className="label">{events.length} entries</span>
      </div>
      <div className="audit-log" ref={ref}>
        {events.length === 0 && (
          <div className="audit-empty">awaiting fleet activity…</div>
        )}
        {events.map((e) => (
          <motion.div
            key={e.seq}
            className={`audit-line ${kindOf(e)}`}
            initial={{ opacity: 0, x: -6 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.25 }}
          >
            <span className="t">t{String(e.tick).padStart(2, '0')}</span>
            <span className="g">{GLYPH[e.type] ?? '·'}</span>
            <span className="m">{e.summary}</span>
          </motion.div>
        ))}
      </div>
    </aside>
  )
}
