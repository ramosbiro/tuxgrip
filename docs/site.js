const app = document.getElementById('app'), button = document.querySelector('.lang')
function speak(pt) {
  document.documentElement.lang = pt ? 'pt-BR' : 'en'; button.textContent = pt ? 'EN' : 'PT'; button.ariaLabel = pt ? 'English' : 'Português'
  document.title = pt ? 'TuxGrip: os controles do seu portátil com Linux' : 'TuxGrip: the controllers of your Linux handheld'
  for (const e of document.querySelectorAll('[data-pt]')) { e.dataset.en ??= e.innerHTML; e.innerHTML = pt ? e.dataset.pt : e.dataset.en }
  app.src = `app/?demo=legion-go&lang=${pt ? 'pt' : 'en'}`
}
const asked = new URLSearchParams(location.search).get('lang') || navigator.language
let pt = asked.startsWith('pt'); speak(pt)
button.onclick = () => { speak(pt = !pt); history.replaceState(null, '', pt ? '?lang=pt' : '?lang=en') }
// browsers only tell the page in front about controllers: after a press, hand the focus to the program
addEventListener('gamepadconnected', () => app.contentWindow.focus())
