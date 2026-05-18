"""AXE Provenance — the governance engine.

The Orchestrator is the reusable machinery. It brings agents online, enforces
scope on every tool call, accounts for token spend, gates privilege escalation
behind a human-in-the-loop approval, and emits an ordered event stream. It has
no knowledge of any specific scenario — scenario.py drives it.

The ordered `events` list is the structured-state contract: replaying it
reproduces a run exactly, which is what demo mode does in the frontend.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from schemas import (AgentIdentity, AgentState, AgentStatus, Event, EventType,
                     FleetSnapshot, ScenarioMeta, Scope, scope_satisfies)
from tools import AUDIT_COST, TOOL_REGISTRY

# Token cost of a reasoning beat, by the status the agent moves into.
_REASONING_COST = {
    AgentStatus.SCANNING: 90,
    AgentStatus.THINKING: 120,
    AgentStatus.ACTING: 70,
}

ApprovalHandler = Callable[[Dict[str, Any]], bool]
EventSink = Callable[[Event], None]


class Orchestrator:
    def __init__(self, scenario: ScenarioMeta, fleet: List[AgentIdentity],
                 approval_handler: Optional[ApprovalHandler] = None,
                 narrator: Any = None,
                 on_event: Optional[EventSink] = None):
        self.meta = scenario
        self._agents: Dict[str, AgentState] = {
            ident.id: AgentState(identity=ident, current_scope=ident.base_scope)
            for ident in fleet
        }
        self._approve: ApprovalHandler = approval_handler or (lambda req: True)
        self._narrator = narrator
        self._on_event = on_event
        self.events: List[Event] = []
        self.pending_escalation: Optional[Dict[str, Any]] = None
        self._seq = 0
        self._tick = 0

    # ── event plumbing ────────────────────────────────────────────────
    def _emit(self, etype: EventType, agent_id: Optional[str], summary: str,
              **data: Any) -> Event:
        self._seq += 1
        ev = Event(seq=self._seq, tick=self._tick, type=etype,
                   agent_id=agent_id, summary=summary, data=data)
        self.events.append(ev)
        if agent_id and agent_id in self._agents:
            self._agents[agent_id].last_event_seq = ev.seq
        if self._on_event is not None:
            self._on_event(ev)
        return ev

    def _advance(self) -> None:
        self._tick += 1

    # ── token accounting ──────────────────────────────────────────────
    def _spend(self, agent_id: str, amount: int, reason: str) -> None:
        agent = self._agents[agent_id]
        agent.tokens_used = min(agent.identity.token_budget,
                                agent.tokens_used + amount)
        self._emit(EventType.TOKEN_SPEND, agent_id,
                   f"{agent.identity.name} spent {amount} tokens — {reason}",
                   amount=amount, reason=reason, tokens_used=agent.tokens_used,
                   tokens_remaining=agent.tokens_remaining,
                   budget_fraction=agent.budget_fraction)

    # ── audit trail ───────────────────────────────────────────────────
    # The Auditor is an append-only sink, not a scoped tool caller — it
    # observes the fleet and records. It logs only once it is online.
    def _audit(self, summary: str, **data: Any) -> None:
        auditor = self._agents.get("auditor")
        if auditor is None or auditor.status == AgentStatus.OFFLINE:
            return
        auditor.tokens_used = min(auditor.identity.token_budget,
                                  auditor.tokens_used + AUDIT_COST)
        self._emit(EventType.AUDIT_ENTRY, "auditor", f"recorded — {summary}",
                   entry=summary, **data)

    # ── lifecycle ─────────────────────────────────────────────────────
    def start(self) -> None:
        self._emit(EventType.SCENARIO_START, None, self.meta.title,
                   scenario=self.meta.model_dump(mode="json"),
                   fleet=[a.identity.model_dump(mode="json")
                          for a in self._agents.values()])

    def complete(self, verdict: str) -> None:
        self._advance()
        self._emit(EventType.SCENARIO_COMPLETE, None, verdict, verdict=verdict)

    def online(self, agent_id: str) -> None:
        self._advance()
        agent = self._agents[agent_id]
        agent.status = AgentStatus.IDLE
        self._emit(EventType.AGENT_ONLINE, agent_id,
                   f"{agent.identity.name} online — {agent.identity.role}",
                   identity=agent.identity.model_dump(mode="json"))
        self._audit(f"{agent.identity.name} joined the fleet", subject=agent_id)

    def set_status(self, agent_id: str, status: AgentStatus,
                   task: Optional[str] = None) -> None:
        self._advance()
        self._emit_status(agent_id, status, task, reasoning=True)

    def _emit_status(self, agent_id: str, status: AgentStatus,
                     task: Optional[str], reasoning: bool) -> None:
        agent = self._agents[agent_id]
        agent.status = status
        if task is not None:
            agent.current_task = task
        narration = ""
        if self._narrator is not None and task:
            narration = self._narrator.line(agent.identity.name,
                                            agent.identity.role, task)
        self._emit(EventType.STATUS_CHANGE, agent_id,
                   f"{agent.identity.name} — {status.value}"
                   + (f": {agent.current_task}" if agent.current_task else ""),
                   status=status.value, current_task=agent.current_task,
                   current_scope=agent.current_scope.value,
                   elevation_expires_tick=agent.elevation_expires_tick,
                   narration=narration)
        cost = _REASONING_COST.get(status, 0) if reasoning else 0
        if cost:
            self._spend(agent_id, cost, f"{status.value} reasoning")

    def handoff(self, from_id: str, to_id: str, note: str) -> None:
        self._advance()
        self._emit(EventType.HANDOFF, from_id,
                   f"{self._agents[from_id].identity.name} → "
                   f"{self._agents[to_id].identity.name}: {note}",
                   from_agent=from_id, to_agent=to_id, note=note)
        self._audit(f"handoff {from_id} → {to_id}", note=note)

    # ── scope-governed tool calls ─────────────────────────────────────
    def call_tool(self, agent_id: str, tool_name: str,
                  **args: Any) -> Optional[Dict[str, Any]]:
        self._advance()
        self._check_elevation_expiry(agent_id)
        agent = self._agents[agent_id]
        spec = TOOL_REGISTRY[tool_name]

        self._emit(EventType.TOOL_CALL, agent_id,
                   f"{agent.identity.name} → {tool_name}({_fmt(args)})",
                   tool=tool_name, args=args,
                   required_scope=spec.required_scope.value)

        granted = scope_satisfies(agent.current_scope, spec.required_scope)
        self._emit(EventType.SCOPE_CHECK, agent_id,
                   ("scope satisfied" if granted else
                    f"BLOCKED — {tool_name} requires {spec.required_scope.value}; "
                    f"{agent.identity.name} holds {agent.current_scope.value}"),
                   tool=tool_name, required=spec.required_scope.value,
                   held=agent.current_scope.value, granted=granted)

        if not granted:
            return self._handle_block(agent_id, tool_name, spec, args)
        return self._run_tool(agent_id, tool_name, spec, args)

    def _run_tool(self, agent_id: str, tool_name: str, spec: Any,
                  args: Dict[str, Any], note: str = "") -> Dict[str, Any]:
        self._spend(agent_id, spec.cost,
                    f"{tool_name} call" + (f" ({note})" if note else ""))
        result = spec.fn(**args)
        agent = self._agents[agent_id]
        self._emit(EventType.TOOL_RESULT, agent_id,
                   f"{tool_name} → {result.get('verdict', 'ok')}",
                   tool=tool_name, result=result)
        self._audit(f"{agent.identity.name} ran {tool_name}"
                    + (f" ({note})" if note else ""),
                    subject=agent_id, tool=tool_name,
                    verdict=result.get("verdict"))
        return result

    def _handle_block(self, agent_id: str, tool_name: str, spec: Any,
                      args: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        agent = self._agents[agent_id]
        req = {
            "agent_id": agent_id,
            "agent_name": agent.identity.name,
            "tool": tool_name,
            "required_scope": spec.required_scope.value,
            "held_scope": agent.current_scope.value,
            "ttl_ticks": 6,
            "reason": (f"{agent.identity.name} must hold "
                       f"{spec.required_scope.value} to call {tool_name}; "
                       f"it holds only {agent.current_scope.value}."),
        }
        self.pending_escalation = req
        self._emit_status(agent_id, AgentStatus.AWAITING_APPROVAL,
                          f"awaiting approval to call {tool_name}",
                          reasoning=False)
        self._emit(EventType.ESCALATION_REQUEST, agent_id,
                   f"{agent.identity.name} requests {spec.required_scope.value} "
                   f"for {tool_name} — operator approval required",
                   escalation=req)
        self._audit(f"escalation requested by {agent.identity.name}",
                    subject=agent_id, tool=tool_name,
                    required=spec.required_scope.value)

        approved = bool(self._approve(req))
        self._emit(EventType.ESCALATION_RESOLVED, agent_id,
                   f"operator {'APPROVED' if approved else 'DENIED'} escalation "
                   f"for {agent.identity.name}",
                   escalation=req, approved=approved, operator="operator")
        self._audit(f"operator {'approved' if approved else 'denied'} "
                    f"escalation for {agent.identity.name}",
                    subject=agent_id, approved=approved)
        self.pending_escalation = None

        if not approved:
            self._emit_status(agent_id, AgentStatus.BLOCKED,
                              "escalation denied", reasoning=False)
            return None

        self._provision_elevation(agent_id, spec.required_scope,
                                  req["ttl_ticks"])
        self._emit_status(agent_id, AgentStatus.ACTING,
                          f"executing {tool_name} under elevated scope",
                          reasoning=False)
        return self._run_tool(agent_id, tool_name, spec, args,
                              note="post-elevation")

    def _provision_elevation(self, agent_id: str, scope: Scope,
                             ttl: int) -> None:
        self._advance()
        if self._agents["provisioner"].status == AgentStatus.OFFLINE:
            self.online("provisioner")
        self._emit_status("provisioner", AgentStatus.ACTING,
                          f"minting {scope.value} credential for "
                          f"{self._agents[agent_id].identity.name}",
                          reasoning=False)
        self.call_tool("provisioner", "issue_scoped_credential",
                       holder=agent_id, scope=scope.value, ttl_ticks=ttl)

        agent = self._agents[agent_id]
        agent.current_scope = scope
        agent.elevation_expires_tick = self._tick + ttl
        self._emit(EventType.STATUS_CHANGE, agent_id,
                   f"{agent.identity.name} elevated to {scope.value} — "
                   f"expires tick {agent.elevation_expires_tick}",
                   status=agent.status.value, current_task=agent.current_task,
                   current_scope=scope.value,
                   elevation_expires_tick=agent.elevation_expires_tick,
                   narration="")
        self._emit_status("provisioner", AgentStatus.IDLE, "credential issued",
                          reasoning=False)
        self._audit(f"{agent.identity.name} granted time-boxed {scope.value} "
                    f"scope (expires tick {agent.elevation_expires_tick})",
                    subject=agent_id,
                    expires_tick=agent.elevation_expires_tick)

    def _check_elevation_expiry(self, agent_id: str) -> None:
        agent = self._agents[agent_id]
        exp = agent.elevation_expires_tick
        if exp is not None and self._tick > exp:
            agent.current_scope = agent.identity.base_scope
            agent.elevation_expires_tick = None
            self._emit(EventType.STATUS_CHANGE, agent_id,
                       f"{agent.identity.name} elevation expired — reverted "
                       f"to {agent.current_scope.value}",
                       status=agent.status.value,
                       current_task=agent.current_task,
                       current_scope=agent.current_scope.value,
                       elevation_expires_tick=None, narration="")
            self._audit(f"{agent.identity.name} elevation expired — scope "
                        f"reverted to {agent.current_scope.value}",
                        subject=agent_id)

    # ── snapshot ──────────────────────────────────────────────────────
    def snapshot(self) -> FleetSnapshot:
        return FleetSnapshot(scenario=self.meta, tick=self._tick,
                             agents=list(self._agents.values()),
                             events=self.events,
                             pending_escalation=self.pending_escalation)


def _fmt(args: Dict[str, Any]) -> str:
    return ", ".join(f"{k}={v}" for k, v in args.items())
