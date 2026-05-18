import { useEffect, useRef, useState } from 'react'
import { AnimatePresence } from 'framer-motion'
import { useFleet, type Mode } from './state/useFleet'
import { sound } from './sound'
import { HUDChrome } from './components/HUDChrome'
import { SceneHeader } from './components/SceneHeader'
import { AgentGrid } from './components/AgentGrid'
import { AuditTrail } from './components/AuditTrail'
import { ControlPanel } from './components/ControlPanel'
import { EscalationModal } from './components/EscalationModal'
import { VerdictBanner } from './components/VerdictBanner'
import { StationOverlay } from './components/StationOverlay'

export function App() {
  const [mode, setMode] = useState<Mode>('demo')
  const [selected, setSelected] = useState<string | null>(null)
  const [soundOn, setSoundOn] = useState(false)
  const { view, controls } = useFleet(mode)

  // Drive sound cues off the event stream.
  const seen = useRef(0)
  useEffect(() => {
    const fresh = view.events.slice(seen.current)
    seen.current = view.events.length
    if (!sound.enabled) return
    for (const e of fresh) {
      if (e.type === 'agent_online') sound.online()
      else if (e.type === 'tool_call') sound.tool()
      else if (e.type === 'escalation_request') sound.alert()
      else if (e.type === 'scenario_complete') sound.complete()
    }
  }, [view.events])

  const toggleSound = () => {
    const next = !soundOn
    setSoundOn(next)
    sound.setEnabled(next)
  }

  const selectedAgent = selected ? view.agents[selected] ?? null : null

  return (
    <>
      <HUDChrome alert={view.phase === 'awaiting_operator'} />

      <div className="station">
        <SceneHeader
          view={view}
          mode={mode}
          onMode={setMode}
          soundOn={soundOn}
          onSound={toggleSound}
        />

        <div className="stage">
          <AgentGrid
            view={view}
            selected={selected}
            onSelect={(id) => setSelected((s) => (s === id ? null : id))}
          />
          <AuditTrail events={view.events} />
        </div>

        <ControlPanel
          controls={controls}
          phase={view.phase}
          selected={selectedAgent}
        />

        <AnimatePresence>
          {view.phase === 'awaiting_operator' && view.pendingEscalation && (
            <EscalationModal
              key="escalation"
              escalation={view.pendingEscalation}
              agent={view.agents[view.pendingEscalation.agent_id]}
              onApprove={() => {
                if (sound.enabled) sound.approve()
                controls.resolveEscalation(true)
              }}
              onDeny={() => {
                if (sound.enabled) sound.deny()
                controls.resolveEscalation(false)
              }}
            />
          )}
        </AnimatePresence>

        <AnimatePresence>
          {view.phase === 'complete' && view.verdict && (
            <VerdictBanner key="verdict" verdict={view.verdict} />
          )}
        </AnimatePresence>

        {(view.phase === 'loading' || view.phase === 'error') && (
          <StationOverlay
            phase={view.phase}
            error={view.error}
            mode={mode}
          />
        )}
      </div>
    </>
  )
}
