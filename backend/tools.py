"""Tool implementations available to the agent fleet.

Each tool is a pure function over a simulated enterprise identity environment
(stands in for an IAM control plane + identity-threat feed). TOOL_REGISTRY
records, per tool, the scope an agent must hold to call it and the token cost
of the call — the orchestrator enforces both.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, NamedTuple

from schemas import Scope

# Token cost of one audit-trail write. The Auditor logs continuously, so this
# is deliberately cheap. Audit writes are an append-only sink, not a scoped
# tool call, so the cost lives here rather than in TOOL_REGISTRY.
AUDIT_COST = 90


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ── simulated environment ────────────────────────────────────────────────

_ACCOUNTS: Dict[str, Dict[str, Any]] = {
    "svc-payments-api": {
        "type": "service account",
        "owner": "Payments Platform",
        "home_region": "us-east-1",
        "normal_hours": "weekdays 06:00-22:00 UTC",
        "credential_age_days": 274,
        "rotation_policy_days": 90,
    },
}

_ACTIVITY: Dict[str, list] = {
    "svc-payments-api": [
        {"ts": "2026-05-18T02:14:00Z", "region": "us-east-1", "action": "token.refresh", "result": "ok"},
        {"ts": "2026-05-18T02:41:00Z", "region": "eu-west-3", "action": "secrets.read", "result": "ok"},
        {"ts": "2026-05-18T02:43:00Z", "region": "eu-west-3", "action": "iam.list_roles", "result": "ok"},
        {"ts": "2026-05-18T02:44:00Z", "region": "eu-west-3", "action": "secrets.bulk_export", "result": "ok"},
    ],
}


# ── tools ────────────────────────────────────────────────────────────────

def scan_identity_activity(account: str) -> Dict[str, Any]:
    """Sweep recent activity for an identity and flag off-region events."""
    acct = _ACCOUNTS.get(account, {})
    events = _ACTIVITY.get(account, [])
    home = acct.get("home_region")
    off_region = [e for e in events if e["region"] != home]
    return {
        "account": account,
        "events_scanned": len(events),
        "home_region": home,
        "off_region_events": off_region,
        "verdict": "ANOMALOUS" if off_region else "nominal",
    }


def pull_behavior_profile(account: str) -> Dict[str, Any]:
    """Pull the baseline behavior profile and credential hygiene for an identity."""
    acct = _ACCOUNTS.get(account, {})
    age = acct.get("credential_age_days", 0)
    policy = acct.get("rotation_policy_days", 90)
    return {
        "account": account,
        "type": acct.get("type"),
        "owner": acct.get("owner"),
        "home_region": acct.get("home_region"),
        "normal_hours": acct.get("normal_hours"),
        "credential_age_days": age,
        "assessment": (f"Credential is {age} days old — {age - policy} days past "
                       f"the {policy}-day rotation policy."),
        "verdict": "STALE CREDENTIAL" if age > policy else "within policy",
    }


def correlate_credentials(account: str) -> Dict[str, Any]:
    """Correlate active sessions and credential use across regions."""
    return {
        "account": account,
        "active_sessions": 3,
        "regions_seen_24h": ["us-east-1", "eu-west-3"],
        "anomaly": "eu-west-3 has no prior history for this identity in 274 days",
        "exfil_indicator": "secrets.bulk_export — 1 call at 2026-05-18T02:44:00Z",
        "verdict": "COMPROMISE LIKELY",
    }


def classify_risk(signal: str) -> Dict[str, Any]:
    """Classify an enriched signal into a severity and a routing decision."""
    critical = "bulk_export" in signal or "exfil" in signal
    return {
        "signal": signal,
        "severity": "CRITICAL" if critical else "ELEVATED",
        "rationale": ("Off-region bulk secret export on a stale credential — "
                      "consistent with credential compromise and active "
                      "exfiltration." if critical else
                      "Anomalous but non-destructive activity."),
        "route_to": "remediation" if critical else "watchtower",
        "recommended_action": ("revoke active sessions and rotate credentials "
                               "immediately" if critical else
                               "continue monitoring"),
        "verdict": ("CRITICAL" if critical else "ELEVATED"),
    }


def revoke_sessions(account: str) -> Dict[str, Any]:
    """Kill every active session for an identity. ELEVATED scope required."""
    return {
        "account": account,
        "verdict": "SESSIONS REVOKED",
        "sessions_killed": 3,
        "revoked_at": _now(),
        "method": "OAuth access-token + refresh-token revocation",
    }


def rotate_credentials(account: str) -> Dict[str, Any]:
    """Disable and reissue an identity's credentials. ELEVATED scope required."""
    return {
        "account": account,
        "verdict": "CREDENTIALS ROTATED",
        "old_key_disabled": True,
        "new_key_age_days": 0,
        "rotated_at": _now(),
    }


def issue_scoped_credential(holder: str, scope: str, ttl_ticks: int) -> Dict[str, Any]:
    """Mint a time-boxed, single-agent credential. The Provisioner's only tool."""
    return {
        "verdict": "CREDENTIAL ISSUED",
        "credential_id": f"cred-{uuid.uuid4().hex[:8]}",
        "holder": holder,
        "scope": scope,
        "ttl_ticks": ttl_ticks,
        "issued_at": _now(),
        "binding": "single-agent, time-boxed, non-transferable",
    }


# ── registry ─────────────────────────────────────────────────────────────

class ToolSpec(NamedTuple):
    fn: Callable[..., Dict[str, Any]]
    required_scope: Scope
    cost: int
    summary: str


TOOL_REGISTRY: Dict[str, ToolSpec] = {
    "scan_identity_activity": ToolSpec(
        scan_identity_activity, Scope.READ_ONLY, 320,
        "Sweep identity activity for off-region events."),
    "pull_behavior_profile": ToolSpec(
        pull_behavior_profile, Scope.READ_ONLY, 540,
        "Pull baseline behavior profile and credential hygiene."),
    "correlate_credentials": ToolSpec(
        correlate_credentials, Scope.READ_ONLY, 610,
        "Correlate sessions and credential use across regions."),
    "classify_risk": ToolSpec(
        classify_risk, Scope.READ_ONLY, 280,
        "Classify an enriched signal into a severity."),
    "revoke_sessions": ToolSpec(
        revoke_sessions, Scope.ELEVATED, 720,
        "Kill every active session for an identity."),
    "rotate_credentials": ToolSpec(
        rotate_credentials, Scope.ELEVATED, 680,
        "Disable and reissue an identity's credentials."),
    "issue_scoped_credential": ToolSpec(
        issue_scoped_credential, Scope.ELEVATED, 240,
        "Mint a time-boxed, single-agent credential."),
}
