"""AXE Provenance — the structured-state contract.

These Pydantic models are the contract between the agent backend and the
generative UI. Every agent emits state that conforms to these schemas; the
frontend renders against them and knows nothing about the agents themselves.

The ordered list of `Event`s is also the demo-mode script: replaying it on a
timer reproduces a run exactly, with no mocking and no live API calls.
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, computed_field


class Scope(str, Enum):
    """Permission tiers. An agent may call a tool only if the scope it holds
    ranks at or above the scope the tool requires."""
    READ_ONLY = "read_only"
    READ_WRITE = "read_write"
    ELEVATED = "elevated"


_SCOPE_RANK = {Scope.READ_ONLY: 0, Scope.READ_WRITE: 1, Scope.ELEVATED: 2}


def scope_satisfies(held: Scope, required: Scope) -> bool:
    """True if an agent holding `held` may perform a `required`-scope action."""
    return _SCOPE_RANK[held] >= _SCOPE_RANK[required]


class AgentStatus(str, Enum):
    OFFLINE = "offline"
    IDLE = "idle"
    SCANNING = "scanning"
    THINKING = "thinking"
    ACTING = "acting"
    BLOCKED = "blocked"
    AWAITING_APPROVAL = "awaiting_approval"
    DONE = "done"


class EventType(str, Enum):
    SCENARIO_START = "scenario_start"
    AGENT_ONLINE = "agent_online"
    STATUS_CHANGE = "status_change"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    SCOPE_CHECK = "scope_check"
    TOKEN_SPEND = "token_spend"
    HANDOFF = "handoff"
    ESCALATION_REQUEST = "escalation_request"
    ESCALATION_RESOLVED = "escalation_resolved"
    AUDIT_ENTRY = "audit_entry"
    SCENARIO_COMPLETE = "scenario_complete"


class AgentIdentity(BaseModel):
    """The governed identity of one agent. Static for the agent's lifetime —
    this is the thing the demo makes visible."""
    id: str
    name: str
    role: str
    sigil: str = Field(description="Single glyph rendered in the identity badge.")
    owner: str = Field(description="The human team accountable for this identity.")
    base_scope: Scope = Field(description="Standing permission held by default.")
    token_budget: int = Field(gt=0, description="Token allowance for one run.")
    tools: List[str] = Field(default_factory=list)


class AgentState(BaseModel):
    """Live, mutable state of one agent — what the UI renders as a card."""
    identity: AgentIdentity
    status: AgentStatus = AgentStatus.OFFLINE
    current_scope: Scope
    current_task: str = ""
    tokens_used: int = 0
    elevation_expires_tick: Optional[int] = None
    last_event_seq: int = 0

    @computed_field  # type: ignore[prop-decorator]
    @property
    def tokens_remaining(self) -> int:
        return max(0, self.identity.token_budget - self.tokens_used)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def budget_fraction(self) -> float:
        """Fraction of the token budget still available — drives the meter."""
        return round(self.tokens_remaining / self.identity.token_budget, 4)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def elevated(self) -> bool:
        """True while the agent holds scope above its standing identity."""
        return self.current_scope != self.identity.base_scope


class Event(BaseModel):
    """One discrete governance event. `data` carries the type-specific payload;
    the frontend switches on `type`."""
    seq: int = Field(description="Monotonic sequence number — total event order.")
    tick: int = Field(description="Coarse logical clock — groups related events.")
    type: EventType
    agent_id: Optional[str] = None
    summary: str = Field(description="Human-readable one-line description.")
    data: Dict[str, Any] = Field(default_factory=dict)


class ScenarioMeta(BaseModel):
    id: str
    title: str
    incident: str
    description: str


class FleetSnapshot(BaseModel):
    """A complete point-in-time view: scenario + every agent + the full event
    log. `run.py` writes this to disk; demo mode replays `events`."""
    scenario: ScenarioMeta
    tick: int
    agents: List[AgentState]
    events: List[Event]
    pending_escalation: Optional[Dict[str, Any]] = None
