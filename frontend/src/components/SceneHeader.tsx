import type { FleetView, Phase } from '../types'
import type { Mode } from '../state/useFleet'

const PHASE_PILL: Record<Phase, [string, string]> = {
  loading:           ['mute', 'booting'],
  ready:             ['mute', 'ready'],
  playing:           ['cyan', 'live'],
  awaiting_operator: ['red', 'approval'],
  complete:          ['cyan', 'sealed'],
  error:             ['red', 'fault'],
}

export function SceneHeader({
  view, mode, onMode, soundOn, onSound,
}: {
  view: FleetView
  mode: Mode
  onMode: (m: Mode) => void
  soundOn: boolean
  onSound: () => void
}) {
  const [pillColor, pillText] = PHASE_PILL[view.phase]
  const online = Object.values(view.agents)
    .filter((a) => a.status !== 'offline').length
  const total = view.order.length || 6

  return (
    <header className="scene-header">
      <div className="brand">
        <span className="brand-mark">
          <span className="x">▰</span> AXE PROVENANCE
        </span>
        <span className="brand-tag">identity governance</span>
      </div>

      <div className="cp-divider" />

      <div className="scene-meta">
        <span className="scene-title">
          {view.scenario?.title ?? 'Awaiting scenario'}
        </span>
        <span className="scene-incident">
          {view.scenario?.incident ?? '—'} · fleet {online}/{total} online
        </span>
      </div>

      <div className="scene-spacer" />

      <div className="gauge">
        <span className="label">Clock</span>
        <span className="gauge-value">
          t{String(view.tick).padStart(2, '0')}
        </span>
      </div>

      <span className={`pill ${pillColor}`}>{pillText}</span>

      <div className="seg">
        <button
          className={mode === 'demo' ? 'active' : ''}
          onClick={() => onMode('demo')}
        >
          demo
        </button>
        <button
          className={mode === 'live' ? 'active' : ''}
          onClick={() => onMode('live')}
        >
          live
        </button>
      </div>

      <button
        className={`icon-btn${soundOn ? ' on' : ''}`}
        onClick={onSound}
        title={soundOn ? 'Sound on' : 'Sound off'}
      >
        ♪
      </button>
    </header>
  )
}
