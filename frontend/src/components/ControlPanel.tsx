import type { AgentView, Phase } from '../types'
import type { FleetControls } from '../state/useFleet'

// The operator's console — playback transport on the left, and (when an agent
// is selected) its identity dossier plus operator-override actions.

export function ControlPanel({
  controls, phase, selected,
}: {
  controls: FleetControls
  phase: Phase
  selected: AgentView | null
}) {
  const isDemo = controls.mode === 'demo'
  const playing = phase === 'playing'

  return (
    <div className="control-panel">
      <div className="cp-group">
        <button className="btn sm" onClick={controls.restart}>
          ↻ Restart
        </button>
        {isDemo && (
          controls.paused ? (
            <button
              className="btn sm"
              onClick={controls.resume}
              disabled={phase === 'complete'}
            >
              ▶ Resume
            </button>
          ) : (
            <button
              className="btn sm"
              onClick={controls.pause}
              disabled={!playing}
            >
              ❚❚ Pause
            </button>
          )
        )}
      </div>

      <div className="cp-divider" />

      {selected ? (
        <>
          <div className="dossier">
            <div className="dossier-field">
              <span className="label">Identity</span>
              <span className="v">{selected.identity.name}</span>
            </div>
            <div className="dossier-field">
              <span className="label">Owner</span>
              <span className="v">{selected.identity.owner}</span>
            </div>
            <div className="dossier-field">
              <span className="label">Base scope</span>
              <span className="v">
                {selected.identity.base_scope.replace('_', ' ')}
              </span>
            </div>
            <div className="dossier-field">
              <span className="label">Tools</span>
              <span className="v">{selected.identity.tools.length || '—'}</span>
            </div>
          </div>

          <div className="cp-spacer" />

          <div className="cp-group">
            <span className="label">Operator override</span>
            <button
              className="btn sm"
              onClick={() => controls.operator(selected.identity.id, 'revoke')}
            >
              Revoke
            </button>
            <button
              className="btn sm"
              onClick={() => controls.operator(selected.identity.id, 'elevate')}
            >
              Elevate
            </button>
            <button
              className="btn sm danger"
              onClick={() => controls.operator(selected.identity.id, 'suspend')}
            >
              Suspend
            </button>
          </div>
        </>
      ) : (
        <span className="cp-hint">
          select an agent to inspect its identity and issue operator overrides
        </span>
      )}
    </div>
  )
}
