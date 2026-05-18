#!/usr/bin/env python3
"""AXE Provenance — live-mode SSE server.

Streams governance events from a real orchestrator run over Server-Sent
Events. The frontend's live transport consumes GET /events; the
human-in-the-loop escalation is resolved by POST /decide. Local development
and video recording only — never deployed.

    python server.py        serves http://127.0.0.1:8420
"""
from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from fleet import FLEET
from orchestrator import Orchestrator
from scenario import SCENARIO, play

HOST, PORT = "127.0.0.1", 8420

# Pacing makes a live run watchable (and recordable). The escalation wait is
# unpaced — the stream simply stalls until the operator decides.
_EVENT_GAP = 0.16
_TICK_GAP = 0.30


class _Decision:
    """A one-shot gate the orchestrator blocks on until the operator decides."""

    def __init__(self) -> None:
        self._gate = threading.Event()
        self._value = True

    def wait(self) -> bool:
        self._gate.wait()
        return self._value

    def resolve(self, approved: bool) -> None:
        self._value = approved
        self._gate.set()


def _headers(handler: BaseHTTPRequestHandler, *pairs) -> None:
    for key, value in pairs:
        handler.send_header(key, value)
    handler.send_header("Access-Control-Allow-Origin", "*")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args) -> None:  # quiet
        pass

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        _headers(self, ("Access-Control-Allow-Methods", "GET, POST, OPTIONS"),
                 ("Access-Control-Allow-Headers", "Content-Type"))
        self.end_headers()

    def do_GET(self) -> None:
        if self.path.rstrip("/") not in ("/events", ""):
            self.send_error(404)
            return

        self.send_response(200)
        _headers(self, ("Content-Type", "text/event-stream"),
                 ("Cache-Control", "no-cache"), ("Connection", "keep-alive"))
        self.end_headers()

        decision = _Decision()
        self.server.decision = decision  # type: ignore[attr-defined]
        last_tick = {"v": 0}

        def on_event(ev) -> None:
            gap = _TICK_GAP if ev.tick != last_tick["v"] else _EVENT_GAP
            last_tick["v"] = ev.tick
            time.sleep(gap)
            frame = f"data: {json.dumps(ev.model_dump(mode='json'))}\n\n"
            self.wfile.write(frame.encode())
            self.wfile.flush()

        orc = Orchestrator(SCENARIO, FLEET,
                           approval_handler=lambda req: decision.wait(),
                           on_event=on_event)
        try:
            play(orc)
            self.wfile.write(b"event: end\ndata: {}\n\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass  # client navigated away mid-stream

    def do_POST(self) -> None:
        if self.path.rstrip("/") != "/decide":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", 0) or 0)
        body = json.loads(self.rfile.read(length) or b"{}")
        decision = getattr(self.server, "decision", None)
        if decision is not None:
            decision.resolve(bool(body.get("approved", True)))
        payload = b'{"ok":true}'
        self.send_response(200)
        _headers(self, ("Content-Type", "application/json"),
                 ("Content-Length", str(len(payload))))
        self.end_headers()
        self.wfile.write(payload)


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"AXE Provenance live server  ·  GET http://{HOST}:{PORT}/events")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
