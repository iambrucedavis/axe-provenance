// Optional operator-station sound — synthesized via Web Audio, no asset files.
// Off by default; toggled from the header.

let ctx: AudioContext | null = null
let on = false

function audio(): AudioContext | null {
  if (!on) return null
  if (!ctx) {
    const Ctor = window.AudioContext || (window as any).webkitAudioContext
    ctx = new Ctor()
  }
  return ctx
}

function blip(freq: number, dur: number, type: OscillatorType, gain: number) {
  const c = audio()
  if (!c) return
  const osc = c.createOscillator()
  const amp = c.createGain()
  osc.type = type
  osc.frequency.value = freq
  osc.connect(amp)
  amp.connect(c.destination)
  const t = c.currentTime
  amp.gain.setValueAtTime(0, t)
  amp.gain.linearRampToValueAtTime(gain, t + 0.012)
  amp.gain.exponentialRampToValueAtTime(0.0001, t + dur)
  osc.start(t)
  osc.stop(t + dur)
}

export const sound = {
  get enabled() { return on },
  setEnabled(v: boolean) {
    on = v
    if (v) audio()?.resume()
  },
  online() { blip(523, 0.18, 'sine', 0.05) },
  tool() { blip(330, 0.06, 'triangle', 0.025) },
  alert() {
    blip(233, 0.22, 'sawtooth', 0.05)
    setTimeout(() => blip(185, 0.32, 'sawtooth', 0.045), 150)
  },
  approve() {
    blip(659, 0.13, 'sine', 0.05)
    setTimeout(() => blip(880, 0.22, 'sine', 0.05), 110)
  },
  deny() { blip(196, 0.34, 'sawtooth', 0.05) },
  complete() {
    blip(587, 0.16, 'sine', 0.045)
    setTimeout(() => blip(784, 0.26, 'sine', 0.045), 130)
  },
}
