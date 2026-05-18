import type { FleetView } from '../types'
import { AgentCard } from './AgentCard'

export function AgentGrid({
  view, selected, onSelect,
}: {
  view: FleetView
  selected: string | null
  onSelect: (id: string) => void
}) {
  return (
    <div className="agent-grid">
      {view.order.map((id) => (
        <AgentCard
          key={id}
          agent={view.agents[id]}
          selected={selected === id}
          alert={view.pendingEscalation?.agent_id === id}
          onSelect={() => onSelect(id)}
        />
      ))}
    </div>
  )
}
