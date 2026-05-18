#!/usr/bin/env python3
"""AXE Provenance — backend entry point.

Runs the agent fleet through the scripted incident, streams every governance
event to the console, and writes the full FleetSnapshot to out/scenario-1.json
— the structured-state contract the generative UI renders against, and (replayed
on a timer) the demo-mode script.

    python run.py            deterministic run
    AXE_LLM=1 python run.py  with the optional LLM narrator (needs an API key)
"""
from __future__ import annotations

import os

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
    EventType.SCENARIO_START:     ("bold", "SCENARIO"),
    EventType.AGENT_ONLINE:       ("cyn", "ONLINE"),
    EventType.STATUS_CHANGE:      ("gry", "STATUS"),
    EventType.TOOL_CALL:          ("blu", "TOOL"),
    EventType.TOOL_RESULT:        ("grn", "RESULT"),
    EventType.SCOPE_CHECK:        ("yel", "SCOPE"),
    EventType.TOKEN_SPEND:        ("gry", "TOKENS"),
    EventType.HANDOFF:            ("cyn", "HANDOFF"),
    EventType.ESCALATION_REQUEST: ("mag", "ESCALATION"),
    EventType.ESCALATION_RESOLVED:("mag", "RESOLVED"),
    EventType.AUDIT_ENTRY:        ("gry", "AUDIT"),
    EventType.SCENARIO_COMPLETE:  ("bold", "COMPLETE"),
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


def main() -> None:
    narrator = build_narrator()

    def approve(req: dict) -> bool:
        print("  " + c("[ OPERATOR ]", "bold")
              + c(f"  APPROVE escalation — {req['agent_name']} "
                  f"→ {req['required_scope']}", "mag"))
        return True

    print()
    print("  " + c("AXE PROVENANCE", "bold")
          + c("  ·  identity governance for agent fleets", "dim"))
    print("  " + c(f"backend · day-1 scaffold · "
                   f"llm-narrator {'ON' if narrator else 'off'}", "dim"))
    print()

    orc = Orchestrator(SCENARIO, FLEET, approval_handler=approve,
                       narrator=narrator, on_event=render)
    play(orc)
    snap = orc.snapshot()

    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "scenario-1.json")
    with open(out_path, "w") as f:
        f.write(snap.model_dump_json(indent=2))

    print()
    print("  " + c("FLEET — final state", "bold"))
    for a in snap.agents:
        print(f"    {a.identity.sigil} {a.identity.name.ljust(12)} "
              f"{a.status.value.ljust(18)} "
              f"scope={a.current_scope.value.ljust(11)} "
              f"{_meter(a.budget_fraction)} "
              f"{a.tokens_used}/{a.identity.token_budget} tok")
    print()
    print("  " + c(f"{len(snap.events)} events", "bold")
          + c(f"  ·  snapshot → {os.path.relpath(out_path)}", "dim"))
    print()


if __name__ == "__main__":
    main()
