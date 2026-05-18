// Mirror of the backend Pydantic contract (schemas.py). The agents emit state
// conforming to this; the UI renders against it and knows nothing else.

export type Scope = 'read_only' | 'read_write' | 'elevated'

export type AgentStatus =
  | 'offline' | 'idle' | 'scanning' | 'thinking'
  | 'acting' | 'blocked' | 'awaiting_approval' | 'done'

export type EventType =
  | 'scenario_start' | 'agent_online' | 'status_change' | 'tool_call'
  | 'tool_result' | 'scope_check' | 'token_spend' | 'handoff'
  | 'escalation_request' | 'escalation_resolved' | 'audit_entry'
  | 'scenario_complete' | 'operator_action'

export interface AgentIdentity {
  id: string
  name: string
  role: string
  sigil: string
  owner: string
  base_scope: Scope
  token_budget: number
  tools: string[]
}

export interface AxeEvent {
  seq: number
  tick: number
  type: EventType
  agent_id: string | null
  summary: string
  data: Record<string, any>
}

export interface ScenarioMeta {
  id: string
  title: string
  incident: string
  description: string
}

export interface DemoBundle {
  scenario: ScenarioMeta
  fleet: AgentIdentity[]
  branches: { approved: AxeEvent[]; denied: AxeEvent[] }
}

export interface Escalation {
  agent_id: string
  agent_name: string
  tool: string
  required_scope: Scope
  held_scope: Scope
  reason: string
  ttl_ticks: number
}

// ── projected view state ─────────────────────────────────────────────────

export interface AgentView {
  identity: AgentIdentity
  status: AgentStatus
  currentScope: Scope
  currentTask: string
  tokensUsed: number
  elevationExpiresTick: number | null
  activeTool: string | null
  scopeBlocked: boolean
}

export type Phase =
  | 'loading' | 'ready' | 'playing' | 'awaiting_operator'
  | 'complete' | 'error'

export interface FleetView {
  scenario: ScenarioMeta | null
  order: string[]
  agents: Record<string, AgentView>
  events: AxeEvent[]
  tick: number
  pendingEscalation: Escalation | null
  phase: Phase
  verdict: string | null
  error: string | null
}
