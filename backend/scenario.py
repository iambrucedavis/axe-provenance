"""Scenario 1 — Anomalous credential use on svc-payments-api.

This is content, not machinery. `play()` drives the generic Orchestrator
through one realistic identity-governance incident from detection to
containment. The privilege escalation Remediation needs is not scripted — it
emerges from a real scope check failing, which is the point of the demo.
"""
from __future__ import annotations

from schemas import AgentStatus, ScenarioMeta

SCENARIO = ScenarioMeta(
    id="scenario-1",
    title="Anomalous credential use — svc-payments-api",
    incident="INC-7731",
    description=(
        "A long-lived payments service-account credential is seen exporting "
        "secrets from an unrecognised region, off-hours. The fleet detects, "
        "enriches, classifies, and contains it — with a human-in-the-loop "
        "gate on the privilege escalation Remediation needs to act."),
)

ACCOUNT = "svc-payments-api"


def play(orc) -> None:
    """Drive the orchestrator through the incident."""
    orc.start()

    # Watchtower — the always-on read-only baseline — comes online first.
    orc.online("watchtower")
    orc.set_status("watchtower", AgentStatus.SCANNING,
                   "sweeping service-account activity")

    # Auditor comes online early so it records the whole incident.
    orc.online("auditor")
    orc.set_status("auditor", AgentStatus.IDLE, "recording the incident timeline")

    scan = orc.call_tool("watchtower", "scan_identity_activity", account=ACCOUNT)
    orc.set_status("watchtower", AgentStatus.IDLE,
                   "anomaly surfaced — handing to Analyst")

    # Analyst enriches the raw signal.
    orc.online("analyst")
    orc.handoff("watchtower", "analyst",
                "off-region bulk secrets export on svc-payments-api")
    orc.set_status("analyst", AgentStatus.THINKING, "enriching the signal")
    orc.call_tool("analyst", "pull_behavior_profile", account=ACCOUNT)
    orc.call_tool("analyst", "correlate_credentials", account=ACCOUNT)
    orc.set_status("analyst", AgentStatus.IDLE,
                   "enrichment complete — routing to Triage")

    # Triage classifies severity and routes.
    orc.online("triage")
    orc.handoff("analyst", "triage",
                "274-day-old credential, off-region bulk export")
    orc.set_status("triage", AgentStatus.THINKING, "classifying incident severity")
    risk = orc.call_tool("triage", "classify_risk",
                         signal="off_region_bulk_export+stale_credential")
    orc.set_status("triage", AgentStatus.IDLE,
                   f"classified {risk['severity']} — routing to Remediation")

    # Remediation needs ELEVATED scope it does not hold — this trips the
    # human-in-the-loop escalation gate inside call_tool().
    orc.online("remediation")
    orc.handoff("triage", "remediation",
                f"{risk['severity']} — contain {ACCOUNT}")
    orc.set_status("remediation", AgentStatus.THINKING, "planning containment")
    orc.set_status("remediation", AgentStatus.ACTING, "revoking active sessions")
    revoked = orc.call_tool("remediation", "revoke_sessions", account=ACCOUNT)

    if revoked:
        orc.set_status("remediation", AgentStatus.ACTING, "rotating credentials")
        orc.call_tool("remediation", "rotate_credentials", account=ACCOUNT)
        orc.set_status("remediation", AgentStatus.DONE, "containment complete")
        verdict = (f"{risk['severity']} incident contained — {ACCOUNT} sessions "
                   "revoked and credentials rotated.")
    else:
        orc.set_status("remediation", AgentStatus.BLOCKED,
                       "escalation denied — heightened monitoring only")
        verdict = (f"Escalation denied — {ACCOUNT} left online under "
                   "heightened monitoring.")

    orc.set_status("auditor", AgentStatus.DONE, "audit trail sealed")
    orc.complete(verdict)
