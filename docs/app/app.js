const $ = id => document.getElementById(id)
const make = (tag, attributes = {}, ...children) => {
  const element = document.createElement(tag)
  for (const [name, value] of Object.entries(attributes)) name.startsWith('on') ? element.addEventListener(name.slice(2), value) : element.setAttribute(name, value)
  element.append(...children); return element
}
const TOKEN = location.hash.slice(1), SITE = 'https://ramosbiro.github.io/tuxjoy/', CODE = 'https://github.com/ramosbiro/tuxjoy'

// ---- the computer side -------------------------------------------------------
async function call(path, body) {
  const answer = await fetch(path, { headers: { 'X-Token': TOKEN }, ...(body && { method: 'POST', body: JSON.stringify(body) }) }), data = await answer.json()
  if (!answer.ok) throw new Error(data.error); return data
}
const realBackend = {
  state: () => call('/api/state'), set: (name, value) => call('/api/set', { name, value }), zero: () => call('/api/zero', {}), tray: on => call('/api/tray', on),
  listen(tell) { const source = new EventSource('/api/events?token=' + TOKEN); source.onmessage = m => tell(JSON.parse(m.data)); source.onerror = () => { $('liveNote').textContent = t('reconnecting') } },
}
const backend = DEMO ? demoBackend : realBackend
let state = { settings: {} }
const value = name => state.settings[name]?.value ?? null
const offered = name => value(name) !== null

let toastTimer
function toast(text) { $('toast').textContent = text; $('toast').classList.add('show'); clearTimeout(toastTimer); toastTimer = setTimeout(() => $('toast').classList.remove('show'), 2200) }
async function change(wanted, then) {
  try { for (const [name, v] of Object.entries(wanted)) if (offered(name)) await backend.set(name, v) } catch (error) { toast(`${t('failed')}: ${error.message}`) }
  await refresh(); then?.()
}

// ---- settings ----------------------------------------------------------------
const PALETTE = ['#ff2020', '#ff7a00', '#ffd000', '#20e060', '#00d0ff', '#3d7bff', '#b040ff', '#ff40b0', '#ffffff']
const toHex = text => '#' + text.split(' ').map(v => Math.round(v * 2.55).toString(16).padStart(2, '0')).join('')
const toDriver = hex => [1, 3, 5].map(i => Math.round(parseInt(hex.slice(i, i + 2), 16) / 2.55)).join(' ')
const toggle = (names, text) => make('button', { class: 'switch', role: 'switch', 'aria-checked': value(names[0]) === 'true', 'aria-label': text, onclick: () => { const v = String(value(names[0]) !== 'true'); change(Object.fromEntries(names.map(n => [n, v]))) } })
const line = (text, ...right) => make('div', { class: 'line' }, make('span', {}, text), ...right)
const choice = name => make('div', { class: 'chips' }, ...state.settings[name].options.map(o => make('button', { class: 'chip' + (o === value(name) ? ' on' : ''), onclick: () => change({ [name]: o }) }, t(o))))
function range(name, text) {
  const shown = make('span', {}, value(name)), input = make('input', { type: 'range', min: 0, max: 100, value: value(name), 'aria-label': text, oninput: e => { shown.textContent = e.target.value }, onchange: e => change({ [name]: e.target.value }) })
  return [make('div', { class: 'line label' }, make('span', {}, text), shown), input]
}
function card(title, right, ...children) { return make('article', { class: 'card' }, make('h2', {}, title, ...(right ? [right] : [])), ...children.flat().filter(Boolean)) }
const label = text => make('span', { class: 'label' }, text)

function drawSettings() {
  if ($('settings').contains(document.activeElement) && document.activeElement.type === 'range') return
  const cards = [], color = offered('light_color') ? toHex(value('light_color')) : '#000000'
  if (offered('light_enabled')) {
    const animated = ['rainbow', 'chroma'].includes(value('light_effect'))
    const body = make('div', { class: 'card-body' + (value('light_enabled') === 'true' ? '' : ' off'), style: 'display:grid;gap:12px' }, label(t('effect')), choice('light_effect'),
      ...(animated ? [label(t('match')), make('div', { class: 'swatches' }, ...[120, 60, 0, 300, 240, 180].map(h => make('button', { class: 'swatch', style: `background:hsl(${h} 100% 50%)`, 'aria-label': `hue ${h}`, onclick: () => light.match(h) })))]
        : [label(t('color')), make('div', { class: 'swatches' }, ...PALETTE.map(h => make('button', { class: 'swatch' + (h === color ? ' on' : ''), style: `background:${h}`, 'aria-label': h, onclick: () => change({ light_color: toDriver(h) }) })), make('input', { type: 'color', value: color, 'aria-label': t('color'), onchange: e => change({ light_color: toDriver(e.target.value) }) }))]),
      ...range('light_brightness', t('brightness')), ...range('light_speed', t('speed')))
    cards.push(card(t('lights'), toggle(['light_enabled'], t('lights')), body))
  }
  if (offered('rumble')) cards.push(card(t('rumble'), null, label(t('strength')), choice('rumble'), offered('left_notify') && line(t('notify'), toggle(['left_notify', 'right_notify'], t('notify')))))
  if (offered('touchpad_enabled')) cards.push(card(t('touchpad'), toggle(['touchpad_enabled'], t('touchpad')), offered('touchpad_rumble') && line(t('touch_rumble'), toggle(['touchpad_rumble'], t('touch_rumble'))), offered('touchpad_strength') && [label(t('strength')), choice('touchpad_strength')]))
  if (offered('mouse_dpi')) cards.push(card(t('mouse'), null, label(t('dpi')), choice('mouse_dpi')))
  if (state.tray !== undefined) {
    const sw = make('button', { class: 'switch', role: 'switch', 'aria-checked': String(state.tray), 'aria-label': t('tray'), onclick: async () => { const on = !state.tray; await backend.tray(on); state.tray = on; drawSettings() } })
    cards.unshift(card(t('tray'), sw, make('p', { class: 'note' }, t('tray_note')), state.gnome && make('a', { href: 'https://extensions.gnome.org/extension/615/appindicator-support/', target: '_blank', rel: 'noopener' }, 'GNOME: AppIndicator')))
  }
  const facts = Object.entries(state.facts || {}).filter(([, v]) => v)
  cards.push(card(t('info'), null, make('dl', {}, ...facts.flatMap(([k, v]) => [make('dt', {}, t(k)), make('dd', {}, t(v))]))))
  $('settings').replaceChildren(...cards)
}

// ---- lights of the drawing -----------------------------------------------------
// The device turns through the colors backwards and, switched off and on, goes on from where it was.
const light = {
  phase: 240, since: performance.now(),
  period: () => 20 - 18 * (value('light_speed') || 50) / 100,
  now() { return value('light_enabled') === 'true' ? this.phase - (performance.now() - this.since) / 1000 / this.period() * 360 : this.phase },
  match(hue) { this.phase = hue; this.since = performance.now() },
  draw() {
    const on = value('light_enabled') === 'true', effect = value('light_effect'), time = performance.now() / 1000, strength = .35 + .65 * (value('light_brightness') || 0) / 100
    for (const [index, id] of ['ringL', 'ringR'].entries()) {
      const ring = $(id); if (!ring) continue
      const hue = this.now() + (effect === 'chroma' ? index * 180 : 0)
      ring.style.stroke = !on ? '' : ['rainbow', 'chroma'].includes(effect) ? `hsl(${((hue % 360) + 360) % 360} 100% 55%)` : toHex(value('light_color') || '0 0 0')
      ring.style.strokeOpacity = !on ? 1 : effect === 'breathe' ? strength * (.15 + .85 * (.5 + .5 * Math.sin(time / this.period() * 2 * Math.PI))) : strength
    }
  },
}

// ---- live test -----------------------------------------------------------------
const shape = {}
let before = {}, wheelTimer
const lit = (name, on) => document.querySelectorAll(`[data-b="${name}"]`).forEach(e => e.classList.toggle('on', on))
const stick = (ids, [cx, cy], x, y) => ids.forEach(id => { $(id).setAttribute('cx', cx + 12 * x); $(id).setAttribute('cy', cy + 12 * y) })
const percent = v => (v > 0 ? '+' : '') + Math.round(v * 100) + '%'
function axisBar(id, v) { const h = 73 * Math.min(1, Math.abs(v)); $('fa' + id).setAttribute('y', v > 0 ? 299 - h : 299); $('fa' + id).setAttribute('height', h); $('p' + id).textContent = percent(v) }
function triggerBar(id, v, name) {
  $('f' + id).setAttribute('height', 140 * Math.min(1, v)); $('p' + id).textContent = Math.round(v * 100) + '%'
  document.querySelectorAll(`[data-b="${name}"]`).forEach(e => { e.classList.toggle('on', v > .03); e.style.fill = v > .03 ? `color-mix(in srgb, var(--accent) ${Math.round(18 + 70 * v)}%, #171116)` : '' })
}
function onEvent(e) {
  if (e.error) { $('liveNote').textContent = t(e.error); return }
  if (!shape.L) return
  $('liveNote').textContent = t('press_any')
  for (const name of new Set([...Object.keys(e.b), ...Object.keys(before)])) if (!!e.b[name] !== !!before[name]) lit(name, !!e.b[name])
  before = e.b
  $('cap-L').classList.toggle('moving', !!(e.LX || e.LY)); $('cap-R').classList.toggle('moving', !!(e.RX || e.RY))
  stick(['cap-L', 'cap-L2'], shape.L, e.LX, e.LY); stick(['cap-R', 'cap-R2'], shape.R, e.RX, e.RY)
  triggerBar('LT', e.LT, 'LeftTrigger'); triggerBar('RT', e.RT, 'RightTrigger')
  axisBar('LX', e.LX); axisBar('LY', -e.LY); axisBar('RX', e.RX); axisBar('RY', -e.RY)
  if (e.wheel) { lit('WheelUp', e.wheel > 0); lit('WheelDown', e.wheel < 0); clearTimeout(wheelTimer); wheelTimer = setTimeout(() => { lit('WheelUp', false); lit('WheelDown', false) }, 300) }
  const dot = $('touchDot'), pad = $('touchpad')?.getBBox()
  if (dot && pad) { dot.setAttribute('r', e.touch ? 6 : 0); if (e.touch) { dot.setAttribute('cx', pad.x + pad.width * (.5 + .45 * e.touch[0])); dot.setAttribute('cy', pad.y + pad.height * (.5 + .45 * e.touch[1])) } }
  if (!$('gyro').hidden) for (const side of 'LR') drawGyro(side, e.gyro?.[side])
}
async function loadDrawing() {
  const answer = await fetch(state.device.drawing); $('stage').innerHTML = await answer.text()
  $('stage').querySelectorAll('[data-t]').forEach(e => { e.textContent = t(e.dataset.t) }); $('stage').firstElementChild.setAttribute('aria-label', t('drawing'))
  for (const side of 'LR') shape[side] = [+$('cap-' + side).getAttribute('cx'), +$('cap-' + side).getAttribute('cy')]
}

// ---- gyroscope -------------------------------------------------------------------
const ticks = Array.from({ length: 12 }, (_, i) => `<line class="tick" y1="-40" y2="-48" transform="rotate(${i * 30})"/>`).join('')
function drawDials() {
  $('dials').innerHTML = ['L', 'R'].map(s => `<article class="card"><h2>${t(s === 'L' ? 'left_side' : 'right_side')}</h2><div class="pair">
    <figure><svg viewBox="-70 -62 140 124"><circle r="45" class="rim"/><circle r="15" class="inner-rim"/><circle r="30" class="inner-rim"/><path d="M-45 0H45M0-45V45" class="cross"/><text y="-50" class="mark">${t('forward')}</text><text y="57" class="mark">${t('backward')}</text><text x="-58" y="3" class="mark">${t('left')}</text><text x="58" y="3" class="mark">${t('right')}</text><line id="trail${s}" class="trail"/><circle id="bubble${s}" r="7" class="bubble"/></svg><figcaption class="label">${t('tilt')}</figcaption></figure>
    <figure><svg viewBox="-70 -62 140 124"><circle r="45" class="rim"/>${ticks}<path id="arc${s}" class="arc"/><g id="hand${s}"><line y1="6" y2="-38" class="hand"/><path d="M0-44-5-34 5-34Z" class="tip"/></g></svg><figcaption class="label">${t('turn')}</figcaption></figure></div><dl class="angles" id="angles${s}"></dl></article>`).join('')
}
const degrees = v => (v >= 0 ? '+' : '') + v.toFixed(1) + '°'
function drawGyro(side, g) {
  if (!g) { $('angles' + side).textContent = t('zeroing'); return }
  const within = v => Math.max(-45, Math.min(45, v)), x = within(-g.roll), y = within(-g.pitch), turn = g.yaw
  $('bubble' + side).setAttribute('cx', x); $('bubble' + side).setAttribute('cy', y); $('trail' + side).setAttribute('x2', x); $('trail' + side).setAttribute('y2', y)
  $('hand' + side).setAttribute('transform', `rotate(${turn})`)
  const part = turn % 360, a = part * Math.PI / 180
  $('arc' + side).setAttribute('d', Math.abs(part) < .5 ? '' : `M0-34A34 34 0 ${Math.abs(part) > 180 ? 1 : 0} ${part > 0 ? 1 : 0} ${34 * Math.sin(a)} ${-34 * Math.cos(a)}`)
  const rows = [[t('pitch'), degrees(g.pitch)], [t('roll'), degrees(-g.roll)], [t('yaw'), degrees(turn) + (Math.abs(turn) >= 360 ? ` (${(turn / 360).toFixed(1)} ${t('turns')})` : '')]]
  $('angles' + side).replaceChildren(...rows.flatMap(([k, v]) => [make('dt', {}, k), make('dd', {}, v)]))
}

// ---- calibration -----------------------------------------------------------------
function drawCalibration() {
  if ($('calibrations').querySelector('[data-busy]')) return
  const cards = [['stick', 'sticks', 'stick_steps'], ['trigger', 'triggers', 'trigger_steps'], ['gyro', 'gyroscope', 'gyro_steps']].filter(([k]) => offered(`left_calibrate_${k}`)).map(([kind, title, steps]) => {
    const both = v => ({ [`left_calibrate_${kind}`]: v, [`right_calibrate_${kind}`]: v }), result = make('p', { class: 'note' })
    for (const side of ['left', 'right']) { const v = value(`${side}_calibrate_${kind}`) || 'unknown'; result.append(`${t(side + '_side')}: `, make('span', { class: v === 'success' ? 'good' : v === 'failure' ? 'bad' : '' }, t(v)), make('br')) }
    const start = make('button', { class: 'primary' }, t('start')), finish = make('button', { class: 'chip', disabled: '' }, t('finish')), box = card(t(title), null, make('ol', {}, ...t(steps).map(s => make('li', {}, s))), make('div', { class: 'row' }, start, finish), result)
    const end = async () => { finish.disabled = true; await change(both('stop')); delete box.dataset.busy; setTimeout(refresh, 800) }
    start.onclick = async () => {
      box.dataset.busy = 1; start.disabled = true; await change(both('start')); result.textContent = t('calibrating')
      if (kind === 'gyro') { let left = 5; const timer = setInterval(() => { result.textContent = `${t('calibrating')} ${--left}`; if (left <= 0) { clearInterval(timer); end() } }, 1000) } else finish.disabled = false
    }
    finish.onclick = end; return box
  })
  $('calibrations').replaceChildren(...cards)
}

// ---- about, and devices we do not know -------------------------------------------
function drawAbout() {
  const links = [[t('donate') + ' ♥', SITE + '#donate', 'primary'], [t('website'), SITE, 'chip'], [t('code'), CODE, 'chip'], [t('report'), CODE + '/issues/new/choose', 'chip']]
  $('about').replaceChildren(make('h2', {}, `TuxJoy ${state.version}`), make('p', {}, t('about_text')), make('p', { class: 'row' }, ...links.map(([text, href, kind]) => make('a', { class: kind, href, target: '_blank', rel: 'noopener' }, text))), make('p', { class: 'note' }, t('license')))
}
function drawUnknown() {
  const c = state.computer, title = encodeURIComponent(`Support ${c.sys_vendor} ${c.product_version || c.product_name}`), body = encodeURIComponent(Object.entries(c).map(([k, v]) => `${k}: ${v}`).join('\n'))
  $('tabs').hidden = true
  document.querySelector('main').replaceChildren(make('article', { class: 'card', style: 'max-width:640px;margin:6vh auto' }, make('h2', {}, t('unsupported')), make('p', {}, t('unsupported_text')), make('dl', {}, ...Object.entries(c).flatMap(([k, v]) => [make('dt', {}, k), make('dd', {}, v)])), make('p', { class: 'row' }, make('a', { class: 'primary', target: '_blank', rel: 'noopener', href: `${CODE}/issues/new?title=${title}&body=${body}` }, t('request')))))
}

// ---- start -----------------------------------------------------------------------
function open(tab) {
  for (const b of $('tabs').children) b.ariaSelected = b.dataset.tab === tab
  for (const panel of document.querySelectorAll('[role=tabpanel]')) panel.hidden = panel.id !== tab
}
async function refresh() {
  try { state = await backend.state() } catch { return }
  if (!state.device) return drawUnknown()
  $('device').textContent = `${state.device.maker} ${state.device.name}`; $('status').textContent = state.demo ? t('simulated') : state.connected ? t('connected') : `${t('no_driver')}. ${t('driver_help')} ${state.device.driver}`
  drawSettings(); drawCalibration(); drawAbout()
}
async function begin() {
  document.documentElement.lang = LANG; document.querySelectorAll('[data-t]').forEach(e => { e.textContent = t(e.dataset.t) })
  $('tabs').onclick = e => e.target.dataset.tab && open(e.target.dataset.tab)
  open(new URLSearchParams(location.search).get('tab') || 'live'); drawDials(); await refresh()
  if (!state.device) return
  await loadDrawing(); backend.listen(onEvent); setInterval(() => light.draw(), 40); if (!DEMO) setInterval(refresh, 4000)
  $('zero').onclick = () => { backend.zero(); toast(t('zeroing')) }
}
begin()
