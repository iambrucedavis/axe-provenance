import { motion } from 'framer-motion'
import type { AgentView } from '../types'
import { ScopeRing } from './ScopeRing'
import { TokenMeter } from './TokenMeter'
import { StatusBadge } from './StatusBadge'

// One governed identity, rendered. Composes the identity badge + scope ring,
// status, current task, and token meter — the whole point made legible.

export function AgentCard({
  agent, selected, alert, onSelect,
}: {
  agent: AgentView
  selected: boolean
  alert: boolean
  onSelect: () => void
}) {
  const { identity, status } = agent
  const online = status !== 'offline'
  const elevated = agent.currentScope !== identity.base_scope

  const cls = [
    'agent-card',
    online ? 'online' : 'offline',
    online ? 'selectable' : '',
    selected ? 'selected' : '',
    alert ? 'alert' : '',
  ].filter(Boolean).join(' ')

  return (
    <motion.div
      className={cls}
      onClick={() => online && onSelect()}
      initial={{ opacity: 0.5 }}
      animate={{ opacity: online ? 1 : 0.5 }}
      transition={{ duration: 0.4 }}
    >
      <span className="corner-tab" />

      <div className="card-head">
        <ScopeRing
          sigil={identity.sigil}
          scope={agent.currentScope}
          status={status}
          blocked={agent.scopeBlocked}
        />
        <div className="card-id">
          <span className="card-name">{identity.name}</span>
          <span className="card-role">{identity.role}</span>
        </div>
      </div>

      <StatusBadge status={status} />

      <div className="card-task">
        {agent.activeTool ? (
          <>calling <span className="tool">{agent.activeTool}()</span></>
        ) : (
          agent.currentTask || (online ? 'standing by' : 'offline — standby')
        )}
      </div>

      <TokenMeter used={agent.tokensUsed} budget={identity.token_budget} />

      <div className="card-foot">
        <span>{identity.owner}</span>
        {elevated && online ? (
          <span className="elev-chip">
            SCOPE&nbsp;↑&nbsp;{agent.currentScope.replace('_', ' ').toUpperCase()}
          </span>
        ) : (
          <span>{agent.currentScope.replace('_', ' ').toUpperCase()}</span>
        )}
      </div>
    </motion.div>
  )
}
