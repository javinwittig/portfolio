// Alle Geräusche werden im Browser erzeugt, es gibt keine Tondateien.
let ctx, aus, motor, an = false, rausch; const letzte = {};
const start = () => {
  ctx = new (window.AudioContext || window.webkitAudioContext)(); aus = ctx.createGain(); aus.gain.value = 0; const k = ctx.createDynamicsCompressor(); k.threshold.value = -16; k.ratio.value = 5; aus.connect(k).connect(ctx.destination);
  rausch = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate); const d = rausch.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  // Servo-Surren: zwei leicht verstimmte Sägezähne durch ein Bandpassfilter
  const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.Q.value = 1.6; const g = ctx.createGain(); g.gain.value = 0; const o = [1, 1.507, 3.02].map((v, i) => { const x = ctx.createOscillator(); x.type = i ? 'sawtooth' : 'triangle'; const h = ctx.createGain(); h.gain.value = [.6, .22, .1][i]; x.connect(h).connect(f); x.start(); return [x, v]; }); f.connect(g).connect(aus); motor = { f, g, o };
};
const huelle = (g, l, t, d) => { g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(l, t + .003); g.gain.exponentialRampToValueAtTime(.0004, t + d); };
const klang = (hz, l, d, typ = 'sine', t = ctx.currentTime, bis) => { const o = ctx.createOscillator(), g = ctx.createGain(); o.type = typ; o.frequency.setValueAtTime(hz, t); if (bis) o.frequency.exponentialRampToValueAtTime(bis, t + d); huelle(g, l, t, d); o.connect(g).connect(aus); o.start(t); o.stop(t + d + .02); };
const zisch = (hz, q, l, d, typ = 'bandpass', t = ctx.currentTime) => { const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(); s.buffer = rausch; s.loop = true; f.type = typ; f.frequency.value = hz; f.Q.value = q; huelle(g, l, t, d); s.connect(f).connect(g).connect(aus); s.start(t, Math.random()); s.stop(t + d + .02); };
// Eigenklänge der Materialien: Grundton, Obertöne, Nachhall, Rauschanteil
const STOFF = { kajak: [150, [1, 2.3, 3.9], .22, .5], sap: [300, [1, 2.7, 4.4], .16, .35], ekg: [120, [1, 2.1], .12, .6], planet: [220, [1, 1.9, 3.1], .2, .4], schlaeger: [620, [1, 2.4], .07, .5], hubschrauber: [900, [1, 1.58, 2.7, 4.1], .4, .25], koffer: [92, [1, 1.7], .16, .7], biber: [480, [1, 2.6, 4.9], .09, .3], kiste: [80, [1, 2.2, 3.4], .2, .7], hackpad: [400, [1, 2.9], .08, .8], rakete: [260, [1, 2.76, 5.4], .35, .3], ball: [1150, [1, 2.1], .045, .25] };
export const ton = {
  get an() { return an; },
  schalten(v = !an) { if (v && !ctx) start(); an = v; if (ctx) { if (v) ctx.resume(); aus.gain.setTargetAtTime(v ? .8 : 0, ctx.currentTime, .04); } return an; },
  surren(v) { if (!an) return; const t = ctx.currentTime, s = Math.min(1, v); motor.g.gain.setTargetAtTime(s < .015 ? 0 : .014 + s * .05, t, .05); motor.f.frequency.setTargetAtTime(320 + s * 1500, t, .05); for (const [o, k] of motor.o) o.frequency.setTargetAtTime((74 + s * 210) * k, t, .06); },
  aufprall(name, wucht) { if (!an) return; const t = ctx.currentTime; if (t - (letzte[name] || 0) < .06) return; letzte[name] = t; const [hz, ob, d, ra] = STOFF[name] || STOFF.kiste, l = Math.min(1, wucht) ** 1.3 * .32, v = .96 + Math.random() * .08; ob.forEach((k, i) => klang(hz * k * v, l / (1 + i * 1.3), d / (1 + i * .5), 'sine', t, hz * k * v * .94)); zisch(name === 'ball' ? 2600 : 900 + Math.random() * 500, .7, l * ra, .05); if (name !== 'ball') klang(68, l * .5, .11, 'sine', t, 44); },
  greifen() { if (!an) return; const t = ctx.currentTime; for (let i = 0; i < 4; i++) zisch(2400 + i * 260, 5, .09, .028, 'bandpass', t + i * .021); klang(190, .09, .07, 'triangle', t + .06, 120); },
  loslassen() { if (!an) return; zisch(1700, 3, .07, .05); klang(240, .04, .06, 'triangle'); },
  piep() { if (an) klang(988, .06, .085); }, taste() { if (an) { zisch(3200, 2.5, .13, .022); klang(310, .05, .03, 'triangle'); } },
  tropfen() { if (an) klang(700 + Math.random() * 900, .035, .07, 'sine', ctx.currentTime, 1700 + Math.random() * 700); }, muenze() { if (an) { const h = 2300 + Math.random() * 1200; klang(h, .035, .35); klang(h * 1.51, .022, .25); } },
  knabbern() { if (an) zisch(1500 + Math.random() * 500, 4, .12, .035); }, rotor() { if (an) { zisch(170, 1.2, .16, .06, 'lowpass'); zisch(900, 1, .025, .04); } }, triebwerk() { if (an) zisch(190 + Math.random() * 60, .6, .15, .2, 'lowpass'); },
  nein() { if (!an) return; const t = ctx.currentTime; klang(196, .09, .16, 'square', t); klang(147, .09, .26, 'square', t + .19); }, ruckeln() { if (an) { zisch(420, 2, .12, .06); klang(95, .1, .08, 'triangle'); } },
  fertig() { if (!an) return; const t = ctx.currentTime; [523, 659, 784, 1047].forEach((h, i) => klang(h, .07, .3, 'triangle', t + i * .11)); }, zeitlupe() { if (an) klang(330, .05, .9, 'sine', ctx.currentTime, 70); },
  gluehen() { if (!an) return; const t = ctx.currentTime; klang(98, .07, 1.1, 'sine', t, 147); klang(196, .03, .9, 'triangle', t + .05, 294); zisch(3400, 1.4, .03, .5, 'bandpass', t); },
  platsch(z = -6) { if (!an) return; const l = .05 * Math.min(1, 4 / Math.abs(z)), t = ctx.currentTime; zisch(700, .8, l, .35, 'lowpass', t); klang(330, l * .7, .16, 'sine', t + .03, 160); },
};
