#!/usr/bin/env python3
"""AXE Provenance — backend entry point.

Runs the agent fleet through the incident, streams governance events to the
console, and writes the demo bundle to out/scenario-1.json — both the approved
and denied escalation branches, each captured from a real orchestrator run.
That bundle is what the frontend replays in demo mode.

    python run.py            deterministic run
    AXE_LLM=1 python run.py  with the optional LLM narrator (needs an API key)
"""
from __future__ import annotations

import json
import os
import shutil

from fleet import FLEET
from llm import build_narrator
from orchestrator import Orchestrator
from scenario import SCENARIO, play
from schemas import Event, EventType

_C = {"reset": "\033[0m", "dim": "\033[2m", "bold": "\033[1m",
      "red": "\033[31m", "grn": "\033[32m", "yel": "\033[33m",
      "blu": "\033[34m", "mag": "\033[35m", "cyn": "\033[36m",
      "gry": "\033[90m"}


def c(s: str, col: str) -> str:
    return f"{_C.get(col, '')}{s}{_C['reset']}"


_STYLE = {
    EventType.SCENARIO_START:      ("bold", "SCENARIO"),
    EventType.AGENT_ONLINE:        ("cyn", "ONLINE"),
    EventType.STATUS_CHANGE:       ("gry", "STATUS"),
    EventType.TOOL_CALL:           ("blu", "TOOL"),
    EventType.TOOL_RESULT:         ("grn", "RESULT"),
    EventType.SCOPE_CHECK:         ("yel", "SCOPE"),
    EventType.TOKEN_SPEND:         ("gry", "TOKENS"),
    EventType.HANDOFF:             ("cyn", "HANDOFF"),
    EventType.ESCALATION_REQUEST:  ("mag", "ESCALATION"),
    EventType.ESCALATION_RESOLVED: ("mag", "RESOLVED"),
    EventType.AUDIT_ENTRY:         ("gry", "AUDIT"),
    EventType.SCENARIO_COMPLETE:   ("bold", "COMPLETE"),
}


def render(ev: Event) -> None:
    col, label = _STYLE.get(ev.type, ("reset", ev.type.value.upper()))
    if ev.type == EventType.SCOPE_CHECK and not ev.data.get("granted", True):
        col = "red"
    seq = c(f"#{ev.seq:>3}", "dim")
    tick = c(f"t{ev.tick:>2}", "dim")
    print(f"  {seq} {tick}  {c(label.ljust(11), col)}  {ev.summary}")


def _meter(frac: float, width: int = 12) -> str:
    filled = round(frac * width)
    return c("█" * filled, "grn") + c("░" * (width - filled), "dim")


def run_branch(approval_handler, narrator=None, on_event=None) -> Orchestrator:
    orc = Orchestrator(SCENARIO, FLEET, approval_handler=approval_handler,
                       narrator=narrator, on_event=on_event)
    play(orc)
    return orc


def main() -> None:
    narrator = build_narrator()

    def operator_approve(req: dict) -> bool:
        print("  " + c("[ OPERATOR ]", "bold")
              + c(f"  APPROVE escalation — {req['agent_name']} "
                  f"→ {req['required_scope']}", "mag"))
        return True

    print()
    print("  " + c("AXE PROVENANCE", "bold")
          + c("  ·  identity governance for agent fleets", "dim"))
    print("  " + c(f"backend · llm-narrator {'ON' if narrator else 'off'}", "dim"))
    print()

    # Approved branch — rendered to the console.
    approved = run_branch(operator_approve, narrator, on_event=render)
    # Denied branch — captured silently for the demo bundle.
    denied = run_branch(lambda req: False)

    bundle = {
        "scenario": SCENARIO.model_dump(mode="json"),
        "fleet": [ident.model_dump(mode="json") for ident in FLEET],
        "branches": {
            "approved": [e.model_dump(mode="json") for e in approved.events],
            "denied": [e.model_dump(mode="json") for e in denied.events],
        },
    }

    backend_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(backend_dir, "out")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "scenario-1.json")
    with open(out_path, "w") as f:
        json.dump(bundle, f, indent=2)

    # Mirror into the frontend so demo mode can fetch it.
    fe_scripts = os.path.join(backend_dir, "..", "frontend", "public", "scripts")
    copied = ""
    if os.path.isdir(os.path.join(backend_dir, "..", "frontend")):
        os.makedirs(fe_scripts, exist_ok=True)
        shutil.copy(out_path, os.path.join(fe_scripts, "scenario-1.json"))
        copied = " → frontend/public/scripts/"

    print()
    print("  " + c("FLEET — final state (approved branch)", "bold"))
    for a in approved.snapshot().agents:
        print(f"    {a.identity.sigil} {a.identity.name.ljust(12)} "
              f"{a.status.value.ljust(18)} "
              f"scope={a.current_scope.value.ljust(11)} "
              f"{_meter(a.budget_fraction)} "
              f"{a.tokens_used}/{a.identity.token_budget} tok")
    print()
    print("  " + c(f"approved: {len(approved.events)} events  ·  "
                   f"denied: {len(denied.events)} events", "bold"))
    print("  " + c(f"bundle → out/scenario-1.json{copied}", "dim"))
    print()


if __name__ == "__main__":
    main()
