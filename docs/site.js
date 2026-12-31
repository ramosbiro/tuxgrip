const app = document.getElementById('app'), button = document.querySelector('.lang')
let tongue = 'en'
function speak(pt, to) {
  document.documentElement.lang = pt ? 'pt-BR' : 'en'; tongue = to ?? (pt ? 'pt' : 'en'); button.textContent = pt ? 'EN' : 'PT'; button.ariaLabel = pt ? 'English' : 'Português'
  document.title = pt ? 'TuxGrip: os controles do seu portátil com Linux' : 'TuxGrip: the controllers of your Linux handheld'
  for (const e of document.querySelectorAll('[data-pt]')) { e.dataset.en ??= e.innerHTML; e.innerHTML = pt ? e.dataset.pt : e.dataset.en }
  show()
}
function show() { const to = `app/?demo=legion-go&lang=${tongue}`; if (app.getAttribute('src') !== to) app.src = to }
const asked = new URLSearchParams(location.search).get('lang') || navigator.language
let pt = asked.startsWith('pt'); speak(pt)
button.onclick = () => { speak(pt = !pt); history.replaceState(null, '', pt ? '?lang=pt' : '?lang=en') }
// browsers only tell the page in front about controllers: after a press, hand the focus to the program
addEventListener('gamepadconnected', () => app.contentWindow.focus())
// the other languages, with the flags; without them the button above goes on
import('/idiomas/vida.js?v=2').then(m => m.page(button, new URL('textos.js?v=1', document.baseURI).href, (k, say) => { speak(k === 'pt', k === 'es' ? k : undefined); if (k !== 'pt') document.title = say('TuxGrip: the controllers of your Linux handheld') },
  { cards: '.list article, .gift', leads: '.does > h2, .models > h2, .install > h2, .made > h2' })).catch(() => {})
