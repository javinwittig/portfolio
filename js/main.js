import { EN, DE, PLANETEN } from './texte.js';
const $ = (s) => document.querySelector(s);
const touch = matchMedia('(hover: none)').matches;

// ---------- Sprache: Deutsch steht im HTML, Englisch kommt aus texte.js
for (const el of document.querySelectorAll('[data-t]')) DE[el.dataset.t] = el.textContent;
DE.nav = 'Navigation';
let T = DE;
const merken = { get() { try { return localStorage.sprache; } catch { return null; } }, set(v) { try { localStorage.sprache = v; } catch { /* privat */ } } };
function sprache(l) {
  T = l === 'en' ? EN : DE;
  document.documentElement.lang = l;
  document.title = T.titel;
  for (const el of document.querySelectorAll('[data-t]')) el.textContent = T[el.dataset.t];
  for (const el of document.querySelectorAll('[data-t-label]')) el.setAttribute('aria-label', T[el.dataset.tLabel]);
  if (touch) $('#hinweis').textContent = T.hinweisTouch;
  const b = $('#sprache'), en = l === 'en';
  b.textContent = en ? 'DE' : 'EN'; b.lang = en ? 'de' : 'en';
  b.setAttribute('aria-label', en ? 'Auf Deutsch umschalten' : 'Switch to English');
  $('#antwort').textContent = '';
}
sprache(merken.get() || ((navigator.language || 'de').startsWith('de') ? 'de' : 'en'));
$('#sprache').addEventListener('click', () => { const l = T === DE ? 'en' : 'de'; merken.set(l); sprache(l); });

// ---------- Schild an den Planeten
const schild = $('#schild');
let aktiv = -1;
function zeigSchild(i, x, y) {
  if (i < 0) { schild.hidden = true; aktiv = -1; return; }
  if (i !== aktiv) { schild.replaceChildren(...T.schild(PLANETEN[i]).map((t) => Object.assign(document.createElement('span'), { textContent: t }))); aktiv = i; schild.hidden = false; }
  const w = schild.offsetWidth;
  schild.style.transform = `translate(${Math.round(Math.min(innerWidth - w - 12, Math.max(12, x - w / 2)))}px, ${Math.round(y)}px)`;
}

// ---------- Tuch
let versuche = 0, werkstatt = null;
function versuch() {
  $('#antwort').textContent = '';
  const t = T.antworten[Math.min(versuche++, T.antworten.length - 1)];
  setTimeout(() => { $('#antwort').textContent = t; }, werkstatt ? 900 : 0);
}
$('#lupfen').addEventListener('click', () => { if (werkstatt && !werkstatt.lupfen()) return; versuch(); });

// ---------- 3D starten; ohne WebGL bleibt das gerenderte Bild stehen
const kann = (() => { try { return !!document.createElement('canvas').getContext('webgl2'); } catch { return false; } })();
if (kann) {
  import('./werkstatt.js')
    .then((m) => m.starte({ canvas: $('#szene'), zeigSchild, versuch, ruhig: matchMedia('(prefers-reduced-motion: reduce)') }))
    .then((w) => { werkstatt = w; document.body.classList.add('bereit'); window.__werkstatt = w; })
    .catch((e) => { console.error('3D-Szene konnte nicht starten:', e); document.body.classList.add('ohne3d'); });
} else document.body.classList.add('ohne3d');
