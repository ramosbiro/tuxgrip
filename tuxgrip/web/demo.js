// A simulated device: for trying TuxGrip without one, for developing, and for the website.
// A controller connected to this computer moves the drawing.
const DEMO = new URLSearchParams(location.search).get('demo')
const simulated = {
  settings: {
    light_enabled: { kind: 'switch', value: 'true' }, light_effect: { kind: 'choice', value: 'rainbow', options: ['monocolor', 'breathe', 'chroma', 'rainbow'] }, light_color: { kind: 'color', value: '100 57 44' },
    light_brightness: { kind: 'range', value: '80' }, light_speed: { kind: 'range', value: '60' }, rumble: { kind: 'choice', value: 'medium', options: ['off', 'low', 'medium', 'high'] },
    left_notify: { kind: 'switch', value: 'true' }, right_notify: { kind: 'switch', value: 'true' }, left_gyro: { kind: 'switch', value: 'true' }, right_gyro: { kind: 'switch', value: 'true' },
    touchpad_enabled: { kind: 'switch', value: 'true' }, touchpad_rumble: { kind: 'switch', value: 'true' }, touchpad_strength: { kind: 'choice', value: 'low', options: ['off', 'low', 'medium', 'high'] },
    mouse_dpi: { kind: 'choice', value: '800', options: ['500', '800', '1200', '1800'] },
    ...Object.fromEntries(['stick', 'trigger', 'gyro'].flatMap(k => ['left', 'right'].map(s => [`${s}_calibrate_${k}`, { kind: 'calibration', value: 'unknown' }]))),
  },
  facts: { firmware_base: '0.1', firmware_left: '0.1', firmware_right: '0.1', mode: 'xinput', fps_switch: 'gamepad' },
}
const PAD = ['South', 'East', 'West', 'North', 'LeftBumper', 'RightBumper', 'LeftTriggerBtn', 'RightTriggerBtn', 'Select', 'Start', 'LeftStick', 'RightStick', 'DPadUp', 'DPadDown', 'DPadLeft', 'DPadRight', 'Guide']
const TOUR = ['South', 'East', 'West', 'North', 'LeftBumper', 'RightBumper', 'DPadUp', 'DPadRight', 'DPadDown', 'DPadLeft', 'LeftPaddle1', 'LeftPaddle2', 'RightPaddle1', 'RightPaddle2', 'M1', 'RightPaddle3', 'Wheel', 'Start', 'Select', 'Guide', 'QuickAccess', 'LeftStick', 'RightStick']
let padSeen = 0
function simulate(seconds) {
  const pad = [...(navigator.getGamepads?.() || [])].find(Boolean), wave = (speed, shift = 0) => Math.sin(seconds * speed + shift)
  const used = pad && (pad.buttons.some(b => b.value > .1) || pad.axes.some(a => Math.abs(a) > .25))
  if (used) padSeen = seconds
  const gyro = side => ({ pitch: +(18 * wave(.9, side)).toFixed(1), roll: +(26 * wave(.6, side * 2)).toFixed(1), yaw: +(40 * wave(.4, side)).toFixed(1) })
  const shared = { gyro: { L: gyro(0), R: gyro(.3) }, touch: null, wheel: 0 }
  if (pad && seconds - padSeen < 8) {
    const dead = v => Math.abs(v) < .08 ? 0 : v
    return { ...shared, b: Object.fromEntries(pad.buttons.map((b, i) => [PAD[i], b.pressed]).filter(([n, on]) => n && on).map(([n]) => [n, 1])), LT: pad.buttons[6]?.value || 0, RT: pad.buttons[7]?.value || 0, LX: dead(pad.axes[0]), LY: dead(pad.axes[1]), RX: dead(pad.axes[2] || 0), RY: dead(pad.axes[3] || 0) }
  }
  const beat = seconds / .55, part = seconds % 16, b = beat % 1 < .7 ? { [TOUR[Math.floor(beat) % TOUR.length]]: 1 } : {}
  const round = part < 6 ? 1 : .35 + .3 * wave(.7), touch = part > 9 && part < 13 ? [.7 * wave(2), .7 * wave(3, 1)] : null
  if (touch) b.TouchpadTouch = 1
  return { ...shared, b, touch, wheel: Math.floor(seconds * 2) % 14 === 9 ? 1 : 0, LT: Math.max(0, wave(.9)) ** 2, RT: Math.max(0, wave(.9, 2.4)) ** 2, LX: round * Math.cos(seconds * 2.2), LY: round * Math.sin(seconds * 2.2), RX: round * Math.cos(seconds * 1.7 + 2), RY: -round * Math.sin(seconds * 1.7 + 2) }
}
const demoBackend = {
  state: async () => ({ version: 'demo', connected: true, demo: true, computer: {}, device: { id: DEMO, name: 'Legion Go', maker: 'Lenovo', drawing: 'legion-go.svg' }, ...simulated }),
  async set(name, value) { const s = simulated.settings[name]; s.value = s.kind === 'calibration' ? value === 'stop' ? 'success' : s.value : value },
  zero: async () => {},
  listen(tell) { const start = performance.now(), step = () => { tell(simulate((performance.now() - start) / 1000)); requestAnimationFrame(step) }; step() },
}
