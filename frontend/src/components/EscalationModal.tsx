import { motion } from 'framer-motion'
import type { AgentView, Escalation } from '../types'
import { ScopeRing } from './ScopeRing'

// The human-in-the-loop gate. When an agent needs scope it does not hold,
// this rises into the operator's view. Nothing happens until they decide.

export function EscalationModal({
  escalation, agent, onApprove, onDeny,
}: {
  escalation: Escalation
  agent: AgentView | undefined
  onApprove: () => void
  onDeny: () => void
}) {
  return (
    <motion.div
      className="modal-scrim"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
    >
      <motion.div
        className="modal"
        initial={{ opacity: 0, y: 32, scale: 0.95 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: 20, scale: 0.97 }}
        transition={{ type: 'spring', stiffness: 280, damping: 26 }}
      >
        <div className="modal-head">
          <span style={{ color: 'var(--red)' }}>▲</span>
          <span className="label">Human-in-the-loop · approval required</span>
        </div>

        <div className="modal-body">
          <div className="modal-agent">
            {agent && (
              <ScopeRing
                sigil={agent.identity.sigil}
                scope={escalation.required_scope}
                status="awaiting_approval"
                blocked
                size={56}
              />
            )}
            <div className="who">
              <div className="n">{escalation.agent_name}</div>
              <div className="r">
                {agent?.identity.role ?? 'agent'}
                {agent && <> · owner {agent.identity.owner}</>}
              </div>
            </div>
          </div>

          <div className="scope-shift">
            <span className="scope-tag held">
              {escalation.held_scope.replace('_', ' ')}
            </span>
            <span className="scope-arrow">▶</span>
            <span className="scope-tag want">
              {escalation.required_scope.replace('_', ' ')}
            </span>
          </div>

          <div className="modal-line">{escalation.reason}</div>

          <div className="modal-call">
            {escalation.tool}() — blocked, pending elevation
          </div>

          <div
            className="modal-line"
            style={{ color: 'var(--mute)', fontSize: 11 }}
          >
            Approving has the Provisioner mint a single-agent, time-boxed
            credential ({escalation.ttl_ticks} ticks). Denying holds the agent
            at its standing scope and recommends a monitoring posture.
          </div>

          <div className="modal-actions">
            <button className="btn danger" onClick={onDeny}>
              Deny
            </button>
            <button className="btn primary" onClick={onApprove}>
              Approve &amp; elevate
            </button>
          </div>
        </div>
      </motion.div>
    </motion.div>
  )
}
