// The fleet hook — one interface, two transports.
//
//   demo mode → fetch a recorded event bundle, replay it on a timer
//   live mode → open an SSE stream to the local backend (server.py)
//
// Both feed the exact same reducer. The UI never knows which transport ran.

import { useCallback, useEffect, useReducer, useRef } from 'react'
import type { AxeEvent, DemoBundle, FleetView } from '../types'
import { INITIAL, applyOperator, reduce } from './reduce'

export type Mode = 'demo' | 'live'
export type OperatorAction = 'revoke' | 'elevate' | 'suspend'

type Action =
  | { kind: 'event'; ev: AxeEvent }
  | { kind: 'reset' }
  | { kind: 'operator'; id: string; action: OperatorAction }
  | { kind: 'error'; msg: string }

function root(view: FleetView, action: Action): FleetView {
  switch (action.kind) {
    case 'event': return reduce(view, action.ev)
    case 'reset': return { ...INITIAL, phase: 'ready' }
    case 'operator': return applyOperator(view, action.id, action.action)
    case 'error': return { ...view, phase: 'error', error: action.msg }
  }
}

export interface FleetControls {
  mode: Mode
  paused: boolean
  pause(): void
  resume(): void
  restart(): void
  resolveEscalation(approved: boolean): void
  operator(id: string, action: OperatorAction): void
}

// Cinematic pacing — same-tick events read fast, tick boundaries breathe,
// and the consequential beats get a deliberate hold.
function delayFor(cur: AxeEvent, next: AxeEvent | undefined): number {
  if (!next) return 0
  const base = next.tick !== cur.tick ? 360 : 150
  if (cur.type === 'tool_result') return base + 240
  if (cur.type === 'agent_online') return base + 120
  if (cur.type === 'handoff') return base + 160
  if (cur.type === 'escalation_resolved') return base + 280
  if (cur.type === 'scope_check' && cur.data.granted === false) return base + 220
  return base
}

export function useFleet(mode: Mode) {
  const [view, dispatch] = useReducer(root, { ...INITIAL })
  const [, force] = useReducer((n: number) => n + 1, 0)

  const bundle = useRef<DemoBundle | null>(null)
  const events = useRef<AxeEvent[]>([])
  const idx = useRef(0)
  const paused = useRef(false)
  const timer = useRef<number | null>(null)
  const es = useRef<EventSource | null>(null)
  const resumeIdx = useRef<number | null>(null)

  const clearTimer = () => {
    if (timer.current) window.clearTimeout(timer.current)
    timer.current = null
  }

  // ── demo: timed replay ─────────────────────────────────────────────
  const step = useCallback(() => {
    timer.current = null
    if (paused.current || idx.current >= events.current.length) return
    const ev = events.current[idx.current]
    dispatch({ kind: 'event', ev })
    idx.current += 1
    if (ev.type === 'escalation_request') {
      resumeIdx.current = idx.current // both branches share this index
      return // stall until the operator decides
    }
    const next = events.current[idx.current]
    if (next) timer.current = window.setTimeout(step, delayFor(ev, next))
  }, [])

  // ── live: SSE stream ───────────────────────────────────────────────
  const openStream = useCallback(() => {
    es.current?.close()
    const source = new EventSource('/api/events')
    es.current = source
    let received = 0
    source.onmessage = (m) => {
      received += 1
      try { dispatch({ kind: 'event', ev: JSON.parse(m.data) as AxeEvent }) }
      catch { /* skip malformed frame */ }
    }
    source.addEventListener('end', () => source.close())
    source.onerror = () => {
      source.close()
      if (received === 0) {
        dispatch({
          kind: 'error',
          msg: 'Live backend unreachable on :8420 — run backend/server.py, or switch to demo mode.',
        })
      }
    }
  }, [])

  const startDemo = useCallback(() => {
    if (!bundle.current) return
    clearTimer()
    events.current = bundle.current.branches.approved
    idx.current = 0
    resumeIdx.current = null
    paused.current = false
    dispatch({ kind: 'reset' })
    timer.current = window.setTimeout(step, 520)
  }, [step])

  // ── lifecycle ──────────────────────────────────────────────────────
  useEffect(() => {
    let cancelled = false

    if (mode === 'live') {
      dispatch({ kind: 'reset' })
      openStream()
    } else {
      fetch('/scripts/scenario-1.json')
        .then((r) => {
          if (!r.ok) throw new Error(`HTTP ${r.status}`)
          return r.json()
        })
        .then((b: DemoBundle) => {
          if (cancelled) return
          bundle.current = b
          startDemo()
        })
        .catch((e) => {
          if (!cancelled) {
            dispatch({ kind: 'error', msg: `Could not load scenario — ${e.message}` })
          }
        })
    }

    return () => {
      cancelled = true
      clearTimer()
      es.current?.close()
      es.current = null
    }
  }, [mode, openStream, startDemo])

  // ── controls ───────────────────────────────────────────────────────
  const pause = useCallback(() => {
    if (mode !== 'demo') return
    paused.current = true
    clearTimer()
    force()
  }, [mode])

  const resume = useCallback(() => {
    if (mode !== 'demo' || !paused.current) return
    paused.current = false
    force()
    if (!timer.current) step()
  }, [mode, step])

  const restart = useCallback(() => {
    clearTimer()
    es.current?.close()
    es.current = null
    if (mode === 'demo') startDemo()
    else { dispatch({ kind: 'reset' }); openStream() }
  }, [mode, startDemo, openStream])

  const resolveEscalation = useCallback((approved: boolean) => {
    if (mode === 'live') {
      fetch('/api/decide', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ approved }),
      }).catch(() => {})
      return
    }
    if (!bundle.current || resumeIdx.current === null) return
    events.current = approved
      ? bundle.current.branches.approved
      : bundle.current.branches.denied
    idx.current = resumeIdx.current
    resumeIdx.current = null
    paused.current = false
    if (!timer.current) timer.current = window.setTimeout(step, 440)
  }, [mode, step])

  const operator = useCallback(
    (id: string, action: OperatorAction) =>
      dispatch({ kind: 'operator', id, action }),
    [],
  )

  const controls: FleetControls = {
    mode,
    paused: paused.current,
    pause, resume, restart, resolveEscalation, operator,
  }

  return { view, controls }
}
