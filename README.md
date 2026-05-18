# AXE Provenance

Real-time identity governance for fleets of autonomous AI agents — the control
room operators will need when "AI agent" becomes a real headcount line.

A human operator watches a fleet of AI agents work an enterprise identity
incident. Each agent is a governed identity: a standing permission scope, a
token budget, an accountable owner. When an agent needs to act beyond its
scope, it must request escalation — and the operator decides. Every action,
every escalation, every approval lands in an append-only audit trail.

## Status

**Day 1 — backend scaffold.** Six-agent fleet, Pydantic state contract, scope
enforcement, token accounting, human-in-the-loop escalation gate, structured
event stream. Frontend (generative UI) lands Day 2.

## Backend

```
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

`run.py` streams every governance event to the console and writes the full
run to `backend/out/scenario-1.json` — the structured-state contract the UI
renders against, and (replayed on a timer) the demo-mode script.

### How it works

- `schemas.py` — the Pydantic contract: `AgentIdentity`, `AgentState`,
  `Event`, `FleetSnapshot`. The agents *must* emit state conforming to these.
- `fleet.py` — the six agent identities (Watchtower, Analyst, Triage,
  Remediation, Auditor, Provisioner).
- `tools.py` — tool implementations; each declares the scope it requires.
- `orchestrator.py` — the generic governance engine: scope enforcement, token
  accounting, escalation gating, event emission. Knows no scenario.
- `scenario.py` — content: one realistic incident, start to containment.
- `llm.py` — optional `google-genai` narrator (`AXE_LLM=1`); the engine does
  not depend on it.

The privilege escalation is not scripted — it emerges from a real scope check
failing inside `call_tool()`. That is the claim the project demonstrates:
governance that is enforced, not decorative.
