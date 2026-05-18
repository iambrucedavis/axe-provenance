"""Optional LLM narrator — gives agents an in-character voice via google-genai.

The governance engine does NOT depend on this. Identity, scope enforcement,
token accounting and the event stream all run with no API key. When AXE_LLM=1
and a key is present, the narrator adds a short in-character line to status
events — the optional real-API-call path described in the build brief.
"""
from __future__ import annotations

import os
from typing import Optional

_MODEL = "gemini-2.5-flash"


class Narrator:
    def __init__(self, client: object):
        self._client = client

    def line(self, agent_name: str, role: str, situation: str) -> str:
        """One terse in-character sentence. Returns '' on any failure."""
        prompt = (f"You are {agent_name}, a {role} in an enterprise AI agent "
                  f"fleet. In ONE terse sentence (max 14 words), in character, "
                  f"narrate this: {situation}. No preamble, no quotes.")
        try:
            from google.genai import types
            resp = self._client.models.generate_content(  # type: ignore[attr-defined]
                model=_MODEL, contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.7, max_output_tokens=40,
                    thinking_config=types.ThinkingConfig(thinking_budget=0)))
            return (resp.text or "").strip()
        except Exception:
            return ""


def build_narrator() -> Optional[Narrator]:
    """Return a Narrator only when explicitly enabled and a key is present."""
    if os.environ.get("AXE_LLM") != "1":
        return None
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("AXE_API_KEY")
    if not key:
        return None
    try:
        from google import genai
        return Narrator(genai.Client(api_key=key))
    except Exception:
        return None
