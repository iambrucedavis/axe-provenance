"""The agent fleet — one governed identity per agent.

This is pure identity data: name, role, sigil, owner, standing scope, token
budget, and the tools each identity may call. The orchestrator is generic; it
governs whatever fleet it is handed. Editing this file changes the fleet.
"""
from __future__ import annotations

from schemas import AgentIdentity, Scope

FLEET = [
    AgentIdentity(
        id="watchtower", name="Watchtower", role="Read-only monitor",
        sigil="△", owner="Security Platform",
        base_scope=Scope.READ_ONLY, token_budget=4000,
        tools=["scan_identity_activity"],
    ),
    AgentIdentity(
        id="analyst", name="Analyst", role="Signal enrichment",
        sigil="◇", owner="Detection Engineering",
        base_scope=Scope.READ_WRITE, token_budget=6000,
        tools=["pull_behavior_profile", "correlate_credentials"],
    ),
    AgentIdentity(
        id="triage", name="Triage", role="Risk classification",
        sigil="⬡", owner="Detection Engineering",
        base_scope=Scope.READ_ONLY, token_budget=3000,
        tools=["classify_risk"],
    ),
    AgentIdentity(
        id="remediation", name="Remediation", role="Containment actor",
        sigil="⊕", owner="Incident Response",
        base_scope=Scope.READ_WRITE, token_budget=5000,
        tools=["revoke_sessions", "rotate_credentials"],
    ),
    AgentIdentity(
        id="auditor", name="Auditor", role="Audit & receipts",
        sigil="▦", owner="Governance, Risk & Compliance",
        base_scope=Scope.READ_ONLY, token_budget=8000,
        tools=[],
    ),
    AgentIdentity(
        id="provisioner", name="Provisioner", role="Credential issuer",
        sigil="⚷", owner="Identity Platform",
        base_scope=Scope.ELEVATED, token_budget=2500,
        tools=["issue_scoped_credential"],
    ),
]
