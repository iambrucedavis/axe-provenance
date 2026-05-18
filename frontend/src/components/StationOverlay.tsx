import type { Mode } from '../state/useFleet'

// Full-station loading and fault states.

export function StationOverlay({
  phase, error, mode,
}: {
  phase: 'loading' | 'error'
  error: string | null
  mode: Mode
}) {
  if (phase === 'error') {
    return (
      <div className="overlay">
        <div className="overlay-inner">
          <div className="overlay-glyph" style={{ color: 'var(--red)' }}>⊘</div>
          <div className="overlay-title">station fault</div>
          <div className="overlay-sub">
            {error ?? 'The control room could not initialise.'}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="overlay">
      <div className="overlay-inner">
        <div className="overlay-glyph spin">⟳</div>
        <div className="overlay-title">
          {mode === 'live' ? 'establishing uplink' : 'loading scenario'}
        </div>
        <div className="overlay-sub">
          {mode === 'live'
            ? 'Connecting to the live agent backend on :8420'
            : 'Initialising the operator control room'}
        </div>
      </div>
    </div>
  )
}
