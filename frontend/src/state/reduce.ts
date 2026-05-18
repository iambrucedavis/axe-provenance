// The projection: fold the governance event stream into renderable state.
// This mirrors the backend orchestrator's transitions, but is purely a view —
// the same events drive demo mode and live mode identically.

import type {
  AgentIdentity, AgentView, AxeEvent, Escalation, FleetView, Scope,
} from '../types'

export const INITIAL: FleetView = {
  scenario: null,
  order: [],
  agents: {},
  events: [],
  tick: 0,
  pendingEscalation: null,
  phase: 'loading',
  verdict: null,
  error: null,
}

function freshAgent(identity: AgentIdentity): AgentView {
  return {
    identity,
    status: 'offline',
    currentScope: identity.base_scope,
    currentTask: '',
    tokensUsed: 0,
    elevationExpiresTick: null,
    activeTool: null,
    scopeBlocked: false,
  }
}

function patch(
  view: FleetView, id: string | null, fn: (a: AgentView) => AgentView,
): FleetView {
  if (!id || !view.agents[id]) return view
  return { ...view, agents: { ...view.agents, [id]: fn(view.agents[id]) } }
}

export function reduce(view: FleetView, ev: AxeEvent): FleetView {
  let v: FleetView = { ...view, events: [...view.events, ev], tick: ev.tick }

  switch (ev.type) {
    case 'scenario_start': {
      const fleet = ev.data.fleet as AgentIdentity[]
      const agents: Record<string, AgentView> = {}
      const order: string[] = []
      for (const identity of fleet) {
        agents[identity.id] = freshAgent(identity)
        order.push(identity.id)
      }
      return { ...v, scenario: ev.data.scenario, agents, order, phase: 'playing' }
    }

    case 'agent_online':
      return patch(v, ev.agent_id, (a) => ({ ...a, status: 'idle' }))

    case 'status_change':
      return patch(v, ev.agent_id, (a) => ({
        ...a,
        status: ev.data.status ?? a.status,
        currentTask: ev.data.current_task ?? a.currentTask,
        currentScope: (ev.data.current_scope as Scope) ?? a.currentScope,
        elevationExpiresTick:
          ev.data.elevation_expires_tick ?? a.elevationExpiresTick,
      }))

    case 'token_spend':
      return patch(v, ev.agent_id, (a) => ({
        ...a, tokensUsed: ev.data.tokens_used ?? a.tokensUsed,
      }))

    case 'tool_call':
      return patch(v, ev.agent_id, (a) => ({ ...a, activeTool: ev.data.tool }))

    case 'tool_result':
      return patch(v, ev.agent_id, (a) => ({ ...a, activeTool: null }))

    case 'scope_check':
      if (ev.data.granted) return v
      return patch(v, ev.agent_id, (a) => ({ ...a, scopeBlocked: true }))

    case 'escalation_request':
      return {
        ...v,
        pendingEscalation: ev.data.escalation as Escalation,
        phase: 'awaiting_operator',
      }

    case 'escalation_resolved': {
      // The dramatic beat is over — clear the red scope-block flags.
      const agents: Record<string, AgentView> = {}
      for (const [id, a] of Object.entries(v.agents)) {
        agents[id] = a.scopeBlocked ? { ...a, scopeBlocked: false } : a
      }
      return {
        ...v, agents, pendingEscalation: null,
        phase: v.phase === 'awaiting_operator' ? 'playing' : v.phase,
      }
    }

    case 'scenario_complete':
      return { ...v, phase: 'complete', verdict: ev.data.verdict ?? null }

    default:
      return v // handoff, audit_entry, operator_action — kept in `events`
  }
}

// Operator overrides issued from the ControlPanel. They mutate the projected
// fleet and append a synthetic audit line — the visitor is the operator.
export function applyOperator(
  view: FleetView, id: string, action: 'revoke' | 'elevate' | 'suspend',
): FleetView {
  const agent = view.agents[id]
  if (!agent) return view

  const next: AgentView = { ...agent }
  let summary = ''
  if (action === 'revoke') {
    next.currentScope = 'read_only'
    next.elevationExpiresTick = null
    summary = `operator revoked ${agent.identity.name} to read_only`
  } else if (action === 'elevate') {
    next.currentScope = 'elevated'
    next.elevationExpiresTick = view.tick + 6
    summary = `operator granted ${agent.identity.name} elevated scope`
  } else {
    next.status = 'offline'
    summary = `operator suspended ${agent.identity.name}`
  }

  const synthetic: AxeEvent = {
    seq: -(view.events.length + 1),
    tick: view.tick,
    type: 'operator_action',
    agent_id: id,
    summary,
    data: { action },
  }
  return {
    ...view,
    agents: { ...view.agents, [id]: next },
    events: [...view.events, synthetic],
  }
}
