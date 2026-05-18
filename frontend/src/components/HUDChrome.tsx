// The HUD overlay that ties the station to the AXE visual world —
// scanlines, a slow light sweep, corner brackets, and a threat pulse.

export function HUDChrome({ alert }: { alert: boolean }) {
  return (
    <div className="hud">
      <div className="hud-scan" />
      <div className="hud-sweep" />
      <span className="hud-corner tl" />
      <span className="hud-corner tr" />
      <span className="hud-corner bl" />
      <span className="hud-corner br" />
      {alert && <div className="hud-alert" />}
    </div>
  )
}
