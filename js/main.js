import { TEXTE, LISTE, PLANETEN } from './texte.js';
import { ton } from './ton.js';
const $ = (s) => document.querySelector(s), html = document.documentElement, ruhig = matchMedia('(prefers-reduced-motion: reduce)').matches, grob = matchMedia('(pointer: coarse)').matches;
const zettel = $('#zettel'), status = $('#status'), liste = $('#dinge'), gesehen = new Set(); let welt = null, offen = null, antwort = 0, spr = 'de', meldung = 'laden', wert = 0, merk;
try { spr = localStorage.sprache || (navigator.language?.startsWith('de') ? 'de' : 'en'); } catch {}
const T = () => TEXTE[spr], esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');

function zeigeStatus() { const u = T().ui; status.textContent = { laden: `${u.laden} … ${Math.round(wert * 100)} %`, hinweis: grob ? u.hinweisTouch : u.hinweis, fertig: u.fertig, leer: '' }[meldung]; }
function sage(m, w = 0, dauer = 0) { meldung = m; wert = w; zeigeStatus(); clearTimeout(merk); if (dauer) merk = setTimeout(() => sage(gesehen.size > 2 ? 'leer' : 'hinweis'), dauer); }

function grafik() {     // die zehn bewohnbaren Planeten des Tests, zwei wurden übersehen
  let x = 0; const teile = PLANETEN.map(([r, ok]) => { const R = r * 12.5, cx = x + R; x += R * 2 + 5.5; return `<circle cx="${cx.toFixed(1)}" cy="21" r="${(ok ? R : R - 1).toFixed(1)}" ${ok ? 'fill="#2a1a0e"' : 'fill="none" stroke="#2a1a0e" stroke-width="2" stroke-dasharray="4 3"'}/>`; }); return `<svg viewBox="0 0 ${(x - 5.5).toFixed(0)} 42" role="img" aria-label="${esc(T().planet.grafik)}">${teile.join('')}</svg>`;
}
function fuelle(n) {
  const t = T()[n], u = T().ui; let h = `<h2>${esc(t.titel)}</h2>` + t.text.map((p) => `<p>${esc(p)}</p>`).join('');
  if (t.kleber) h += `<ul class="kleber">${t.kleber.map(([b, s]) => `<li><img src="assets/bilder/${b}.webp" alt="">${esc(s)}</li>`).join('')}</ul>`; if (t.grafik) h += `<figure>${grafik()}<figcaption>${esc(t.grafik)}</figcaption></figure>`;
  if (t.daten) h += `<dl>${t.daten.map(([a, b]) => `<div><dt>${esc(a)}</dt><dd>${esc(b)}</dd></div>`).join('')}</dl>`; if (t.links) h += `<p class="links">${t.links.map(([a, b]) => `<a href="${b}">${esc(a)}</a>`).join('')}</p>`; if (t.klein) h += `<p class="klein">${esc(t.klein)}</p>`; if (t.knopf) h += `<p class="antwort">${antwort ? esc(t.antworten[(antwort - 1) % t.antworten.length]) : ''}</p><button type="button" class="oeffnen">${esc(t.knopf)}</button>`;
  zettel.innerHTML = h + `<button type="button" class="zu">${esc(u.schliessen)}</button>`;
}
function auf(n) { offen = n; $('#buehne').classList.add('zeigt'); antwort = 0; gesehen.add(n); fuelle(n); zettel.hidden = true; void zettel.offsetWidth; zettel.hidden = false; zettel.scrollTop = 0; if (meldung === 'hinweis') sage('leer'); knoepfe(); }
function zu() { offen = null; $('#buehne').classList.remove('zeigt'); zettel.hidden = true; knoepfe(); }
function knoepfe() { for (const b of liste.querySelectorAll('button')) { const n = b.dataset.n; b.classList.toggle('gesehen', gesehen.has(n) && n !== offen); if (n === offen) { b.setAttribute('aria-current', 'true'); liste.scrollTo({ left: b.offsetLeft - liste.clientWidth / 2 + b.offsetWidth / 2, behavior: ruhig ? 'auto' : 'smooth' }); } else b.removeAttribute('aria-current'); } }
function sprache(s) {
  spr = s; html.lang = s; try { localStorage.sprache = s; } catch {} const u = T().ui; $('#sprache').textContent = s === 'de' ? 'English' : 'Deutsch'; $('#sprache').lang = s === 'de' ? 'en' : 'de'; tonKnopf();
  liste.innerHTML = LISTE.map((n) => `<li><button type="button" data-n="${n}">${esc(T()[n].kurz)}</button></li>`).join(''); knoepfe(); zeigeStatus(); if (offen) fuelle(offen);
}
function tonKnopf() { const u = T().ui; $('#ton').textContent = ton.an ? u.tonAn : u.tonAus; $('#ton').setAttribute('aria-pressed', ton.an); $('#ton').title = 'M'; }

$('#sprache').onclick = () => sprache(spr === 'de' ? 'en' : 'de'); $('#ton').onclick = () => { ton.schalten(); tonKnopf(); };
liste.onclick = (e) => { const n = e.target.dataset.n; if (!n) return; if (welt) { if (offen === n) return; welt.greif(n); } else auf(n); };
zettel.onclick = (e) => { if (e.target.closest('.zu')) { welt?.zu(); zu(); } else if (e.target.closest('.oeffnen')) { antwort++; const a = T().kiste.antworten; zettel.querySelector('.antwort').textContent = a[(antwort - 1) % a.length]; welt?.nein(); } };
addEventListener('keydown', (e) => { if (e.ctrlKey || e.metaKey || e.altKey) return; if (e.key === 'Escape' && offen) { welt?.zu(); zu(); } if (e.key.toLowerCase() === 'm') { ton.schalten(); tonKnopf(); } });
sprache(TEXTE[spr] ? spr : 'de');

const melde = (was, w) => { if (was === 'zeige') auf(w); else if (was === 'zu') zu(); else if (was === 'fertig') sage('fertig', 0, 9000); };
try {
  const { baue } = await import('./welt.js'); await document.fonts?.load('700 20px Greifer');
  const w = await baue($('#szene'), { mobil: grob || innerWidth < 700, ruhig, melde, fortschritt: (x) => { if (meldung === 'laden') { wert = x; zeigeStatus(); } } }); w.texte(() => T().ui); $('#buehne').classList.add('da'); const lauf = w.starte(); welt = w; if (new URLSearchParams(location.search).has('test')) window.welt = w; sage('hinweis'); await lauf;
} catch (e) { console.error(e); welt = null; $('#buehne').classList.add('ohne'); sage('leer'); }
