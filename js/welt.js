// Szene: der langsame Regen, die Kamera und alles, was der Arm tut.
import * as THREE from 'three';
import { GLTFLoader, RGBELoader, MeshoptDecoder } from 'three';
import { bildpass, weicheSchatten } from './bild.js';
import { Moor, imDunst, WASSER, NEIGUNG } from './moor.js';
import { Arm, POSEN } from './arm.js';
import { GRIFFE } from './griffe.js';
import { ton } from './ton.js';
const { Vector3: V, Quaternion: Q, Matrix4: M4, Euler, MathUtils: MU } = THREE;
const PFAD = './assets/modelle/', STAND = new URL(import.meta.url).search, X = new V(1, 0, 0), Y = new V(0, 1, 0), Z = new V(0, 0, 1), LAMPE = { nah: 3, fern: 15, tan: Math.tan(MU.degToRad(33)), lampe: .8 };
// Aussehen und Verhalten je Gegenstand. dreh: Drehung beim Zeigen, zoom: größer heißt weiter weg, fall: Tempo im Regen
const ARTEN = {
  kajak: { dreh: [.3, -.42, .06], klar: .35, zoom: 1.12, fall: .3 }, planet: { dreh: [.05, 0, 0], zoom: .8, fall: .36 }, koffer: { dreh: [.05, -.38, 0], zoom: 1, fall: .4 }, rakete: { dreh: [.04, .5, -.12], zoom: 1.12, fall: .42 }, biber: { dreh: [.04, -.3, 0], zoom: .82, fall: .36 },
  sap: { dreh: [.02, -.3, 0], klar: .2, zoom: 1, fall: .38 }, ekg: { dreh: [.05, -.32, 0], zoom: .98, fall: .41 }, kiste: { dreh: [.08, -.28, 0], zoom: .95, fall: .46 }, hackpad: { dreh: [-.04, -.36, .03], zoom: 1.05, fall: .34 }, hubschrauber: { dreh: [.1, -.5, 0], zoom: 1.02, fall: .33 }, schlaeger: { dreh: [-.03, .4, -.1], zoom: .8, fall: .31, daumen: [.55, .7, .6] },
};
export const NAMEN = Object.keys(ARTEN);
const wuerfeln = (a, b) => a + Math.random() * (b - a), weich = (rate, dt) => 1 - Math.exp(-rate * dt);

export async function baue(leinwand, { mobil, ruhig, fortschritt, melde }) {
  weicheSchatten(THREE, mobil ? [8, 12] : [12, 22], LAMPE);
  const r = new THREE.WebGLRenderer({ canvas: leinwand, antialias: false, powerPreference: 'high-performance' }); r.toneMapping = THREE.NoToneMapping; r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.info.autoReset = false; r.localClippingEnabled = true;
  const szene = new THREE.Scene(), kam = new THREE.PerspectiveCamera(30, 1, .5, 40), bild = bildpass(THREE, r, mobil), aniso = Math.min(8, r.capabilities.getMaxAnisotropy());
  const laderT = new THREE.TextureLoader(), laderG = new GLTFLoader(); laderG.setMeshoptDecoder(MeshoptDecoder);
  const VORAB = 5; let geladen = 0; const schritt = () => fortschritt(++geladen / (8 + VORAB)), mit = (p) => p.then((x) => { schritt(); return x; });
  const tex = (n, farbe, modell = true) => laderT.loadAsync(PFAD + n + '.webp' + STAND).then((t) => { if (modell) t.flipY = false; t.anisotropy = aniso; if (farbe) t.colorSpace = THREE.SRGBColorSpace; return t; });
  const ueberWasser = [new THREE.Plane(new V(0, 1, 0), -WASSER)];
  const zerlege = (g) => { const teile = {}, extra = {}; for (const k of [...g.scene.children]) (k.name === 'griff' || k.name.startsWith('ort_') || k.name.endsWith('_anzeige') ? extra : teile)[k.name] = k; return { teile, extra }; };
  const fell = (satt) => imDunst(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .82, side: THREE.DoubleSide }), satt, true);
  const stoffAuf = (teile, m, mF, schatten) => { for (const n in teile) teile[n].traverse((o) => { if (o.isMesh) { o.material = n.endsWith('_fell') ? mF : m; o.castShadow = schatten; o.receiveShadow = true; } }); };
  const texturen = {}; const texte3 = (n) => (texturen[n] ||= Promise.all([tex(n + '_a', true), tex(n + '_n'), tex(n + '_o')]));
  async function modell(n, { klar = 0, normal = 1, satt = 1, datei = mobil ? n + '_klein' : n, clip = true, schatten = true } = {}) {
    const [g, [a, nn, o]] = await Promise.all([laderG.loadAsync(PFAD + datei + '.glb' + STAND), texte3(n)]), s = { value: satt };
    const m = klar ? new THREE.MeshPhysicalMaterial({ clearcoat: klar, clearcoatRoughness: .3 }) : new THREE.MeshStandardMaterial(); Object.assign(m, { map: a, normalMap: nn, roughnessMap: o, metalnessMap: o, aoMap: o, roughness: 1, metalness: 1 }); m.normalScale.set(normal, -normal); imDunst(m, s); const mF = fell(s); if (clip) m.clippingPlanes = mF.clippingPlanes = ueberWasser;
    const z = zerlege(g); stoffAuf(z.teile, m, mF, schatten); return { ...z, m, s };
  }
  // ------------------------------------------------------------ Licht, Landschaft, Arm
  const licht = new THREE.SpotLight('#ffe2bd', 250, 0, Math.atan(LAMPE.tan), .8, 2); licht.position.set(-4.9, 5.4, 4.3); licht.target.position.set(.1, .5, -.1); licht.castShadow = true; const sm = mobil ? 1024 : 2048; licht.shadow.mapSize.set(sm, sm); licht.shadow.camera.near = LAMPE.nah; licht.shadow.camera.far = LAMPE.fern; licht.shadow.bias = -.0006; licht.shadow.normalBias = .014;
  const kante = new THREE.DirectionalLight('#ffd2a0', 1.5); kante.position.set(2.6, 2.6, -4.5); const glutLicht = new THREE.PointLight('#ff8a38', 0, 4, 1.6); for (const l of [licht, kante, glutLicht]) l.layers.enable(1); szene.add(licht, licht.target, kante, glutLicht);
  const [hdr, platteK, platte, karte, g1, g2, armM, handM] = await Promise.all([new RGBELoader().loadAsync(PFAD + 'umgebung.hdr' + STAND), tex('platte_klein', true, false), mobil ? null : tex('platte', true, false), tex('karte', false, false), tex('gras_1', false, false), tex('gras_2', false, false), modell('arm', { clip: false }), modell('hand', { clip: false })].map((p) => mit(Promise.resolve(p))));
  const pm = new THREE.PMREMGenerator(r); hdr.mapping = THREE.EquirectangularReflectionMapping; szene.environment = pm.fromEquirectangular(hdr).texture; szene.environmentIntensity = 1; hdr.dispose(); pm.dispose();
  const moor = Moor(szene, { platte: platte || platteK, platteK, karte, graeser: [g1, g2], mobil });
  const arm = new Arm(armM.teile, handM.teile, () => new THREE.ShaderMaterial({ uniforms: { glut: { value: 0 } }, vertexShader: 'void main(){ gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'uniform float glut; void main(){ gl_FragColor=vec4(mix(vec3(.022,.014,.009),vec3(4.4,1.5,.22),glut),1.); }' })); szene.add(arm.gruppe);

  // ------------------------------------------------------------ Regen
  const dinge = [], ferne = [], baelle = []; let zeit = 0, tempo = ruhig ? .3 : 1, tempoSoll = 1, gezeigt = null, gehalten = null, ueber = null;
  const sicht = { auge: new V(0, .3, 7), fov: 30, x: 1, y: 1 };       // freier Blick: was bei Tiefe z zu sehen ist
  const ab = (z) => sicht.auge.z - z, oben = (z) => sicht.auge.y + ab(z) * Math.tan(NEIGUNG + sicht.y), unterhalb = (z) => sicht.auge.y - ab(z) * Math.tan(sicht.y - NEIGUNG), halb = (z) => ab(z) * sicht.x;
  function neu(d, hoehe) {          // oben neu einsetzen, dort wo gerade Platz ist
    const reihe = d.fern ? ferne : d.ball ? baelle : dinge; let best = -1; const p = d.g.position;
    for (let i = 0; i < 14; i++) {
      const z = d.fern ? wuerfeln(-9, -3) : wuerfeln(-1.7, .45), x = wuerfeln(-.95, .95) * halb(z), y = hoehe ?? oben(z) + d.rad * 1.1 + wuerfeln(0, .7); if (d.fern && !moor.frei(x, z, oben(z)) && i < 13) continue;
      let platz = 9; for (const o of reihe) if (o !== d && o.zustand === 'regen') { const q = o.g.position; platz = Math.min(platz, Math.hypot(q.x - x, (q.y - y) * .8, (q.z - z) * .5)); } if (platz > best) { best = platz; p.set(x, y, z); }
    }
    d.v.set(0, -d.vt, 0); d.w.set(wuerfeln(-.17, .17), wuerfeln(.14, .4) * (Math.random() < .5 ? -1 : 1), wuerfeln(-.15, .15)); d.g.quaternion.setFromEuler(new Euler(wuerfeln(-.45, .45), wuerfeln(-.7, .7), wuerfeln(-.5, .5))); d.zustand = 'regen'; d.nass = false; d.g.visible = true;
  }
  const basis = (n, g, rad, vt, o = {}) => ({ n, g, rad, vt, v: new V(), w: new V(), zustand: 'weg', phase: Math.random() * 9, ...o });
  function ding(n, { teile, extra, m, s }) {
    const a = ARTEN[n], g = new THREE.Group(); for (const k in teile) g.add(teile[k]); if (teile.taste) g.remove(teile.taste); for (const k in extra) if (k.endsWith('_anzeige')) g.add(extra[k]); g.updateMatrixWorld(true); const box = new THREE.Box3().setFromObject(g); extra.griff.updateMatrix(); const griff = extra.griff.matrix.clone();
    const mitte = box.getCenter(new V()), rad = box.getSize(new V()).length() / 2; szene.add(g); const d = basis(n, g, rad, a.fall, { a, box, mitte, griff, griffInv: griff.clone().invert(), pose: a.daumen ? { ...GRIFFE[n], w: [...GRIFFE[n].w.slice(0, 4), a.daumen] } : GRIFFE[n], teile, extra, m, s, aktiv: 0, t: Math.random() * 9, takt: 0 }); dinge.push(d); return d;
  }
  async function ferner(n) {        // dieselben Sachen weit hinten im Nebel
    const x = await modell(n, { datei: n + '_klein', satt: .55, schatten: false }), g = new THREE.Group(); for (const k in x.teile) if (k !== 'taste') g.add(x.teile[k]); g.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(g), rad = b.getSize(new V()).length() / 2; g.traverse((o) => { o.layers.enable(1); }); szene.add(g); const f = basis(n, g, rad, ARTEN[n].fall * wuerfeln(1.15, 1.6), { fern: true }); ferne.push(f); return f;
  }
  const ballG = new THREE.SphereGeometry(.042, 32, 20), ballM = imDunst(new THREE.MeshStandardMaterial({ color: '#d9c7a8', roughness: .55 })); ballM.clippingPlanes = ueberWasser; for (let i = 0; i < (mobil ? 3 : 6); i++) { const m = new THREE.Mesh(ballG, ballM); m.castShadow = m.receiveShadow = true; szene.add(m); baelle.push(basis('schlaeger', m, .05, wuerfeln(.3, .5), { ball: true })); }
  const dq = new Q(), ax = new V(), pa = new V(), pb = new V(), pc = new V(), seg = new THREE.Line3(); let wind = 0, wisch = 0;
  function regenTick(dt, roh) {
    const zeigtDing = gezeigt && gezeigt.g ? gezeigt.g.position : null; pa.set(0, .5, 0).applyMatrix4(arm.hand.matrixWorld); seg.set(pa, arm.unter.position);
    for (const l of [dinge, ferne, baelle]) for (const d of l) {
      if (d.zustand !== 'regen') continue; const p = d.g.position, v = d.v, fall = d.vt * tempo * (d === ueber ? .3 : 1) * (d.nass ? .6 : 1), k = weich(d.ball ? 1.1 : 1.7, dt); v.x += (wind * .25 - v.x) * k; v.z += -v.z * k; v.y += (-fall - v.y) * k;
      if (!d.fern) {
        if (Math.abs(wisch) > .002) { strahl.ray.closestPointToPoint(p, pb); const a = pb.distanceTo(p) - d.rad * .5; if (a < .55) { const f = (1 - Math.max(0, a) / .55) * (d.ball ? 1.5 : .55); v.x += wisch * f; d.w.y = MU.clamp(d.w.y + wisch * f * 1.4, -2.5, 2.5); } }      // Die Maus wirbelt Sachen auf
        seg.closestPointToPoint(p, true, pc); pc.sub(p); const a = pc.length(), g = (d.ball ? .19 : d.rad * .62 + .16); if (a < g && a > .001) { pc.multiplyScalar(-1 / a); if (d.ball) { const s = arm.v.dot(pc); if (v.dot(pc) < s + .5) { if (zeit - (d.klang || -1) > .2) { d.klang = zeit; ton.aufprall('ball', .4); } v.addScaledVector(pc, Math.max(0, s) * 1.2 + .9 - v.dot(pc)); } } else v.addScaledVector(pc, (g - a) * dt * 14); }
        if (!d.ball) for (const o of dinge) if (o !== d && o.zustand !== 'weg') { pb.copy(p).sub(o.g.position); const e = pb.length(), mind = (d.rad + o.rad) * .62; if (e < mind && e > .001) v.addScaledVector(pb, (mind - e) / e * dt * 2.2); }
        if (zeigtDing) { const x = p.x - zeigtDing.x, y = p.y - zeigtDing.y, e = Math.hypot(x, y), frei = 1.05 + d.rad * .6; if (e < frei && p.z > -1.5) { v.z -= (frei - e) * dt * 5; v.x += Math.sign(x || 1) * (frei - e) * dt * 1.5; } }
        d.w.multiplyScalar(1 - .1 * dt);
      }
      p.addScaledVector(v, dt); p.y += Math.sin(zeit * .8 + d.phase) * .022 * dt * (1.6 - tempo); const wl = d.w.length(); if (wl > .001) d.g.quaternion.premultiply(dq.setFromAxisAngle(ax.copy(d.w).divideScalar(wl), wl * dt * (.22 + .78 * tempo)));
      if (d.fern && !d.nass && p.y - d.rad * .35 < WASSER) { d.nass = true; moor.ring(p.x, p.z, .5 + d.rad); ton.platsch(p.z); }
      if (p.y < (d.fern ? WASSER : unterhalb(p.z)) - d.rad * 1.15 || Math.abs(p.x) > halb(p.z) + d.rad * 1.6 || p.z < -14) neu(d);
    }
  }

  // ------------------------------------------------------------ Anzeigen, Tasten, Teilchen
  const tafel = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = aniso; return { c, x: c.getContext('2d'), t }; };
  const glas = (netz, t, kraft) => { t.flipY = false; const m = imDunst(new THREE.MeshPhysicalMaterial({ color: '#050607', roughness: .2, clearcoat: .6, clearcoatRoughness: .12, emissive: '#ffffff', emissiveMap: t, emissiveIntensity: kraft })); netz.traverse((o) => { if (o.isMesh) { o.material = m; o.receiveShadow = true; } }); };
  const kurve = (t) => { t -= Math.floor(t); const f = (m, b, h) => h * Math.exp(-(((t - m) / b) ** 2)); return f(.2, .028, .13) + f(.335, .01, -.12) + f(.36, .012, 1) + f(.388, .012, -.24) + f(.6, .045, .24); };
  let ekg, oled, uiText = () => ({ display: ['Hallo!'] });
  function maleEkg(d) { const { c, x, t } = ekg, w = c.width, h = c.height, zt = d.t, kopf = (zt * 150) % w, puls = d.aktiv > .5 ? 96 : 68; x.fillStyle = '#04110d'; x.fillRect(0, 0, w, h); x.strokeStyle = '#0d2b22'; x.lineWidth = 1; x.beginPath(); for (let i = 0; i < w; i += 32) { x.moveTo(i, 0); x.lineTo(i, h); } for (let i = 0; i < h; i += 32) { x.moveTo(0, i); x.lineTo(w, i); } x.stroke(); x.lineJoin = 'round'; for (const [y0, hh, farbe, f] of [[h * .52, 118, '#4dffa4', 1], [h * .86, 40, '#ffb35b', .5]]) { x.strokeStyle = farbe; x.lineWidth = 4; x.beginPath(); let start = true; for (let i = 0; i < w; i += 2) { const a = (kopf - i + w) % w; if (a > w - 34) { start = true; continue; } const s = d.puls - a / 150 * puls / 60, y = y0 - (f === 1 ? kurve(s) : Math.sin(s * 6.28) * .5 + .3 * Math.sin(s * 12.6)) * hh; start ? x.moveTo(i, y) : x.lineTo(i, y); start = false; } x.stroke(); } x.fillStyle = '#4dffa4'; x.font = '700 62px Greifer, sans-serif'; x.textAlign = 'right'; x.fillText(String(Math.round(puls + Math.sin(zt) * 1.4)), w - 18, 62); x.font = '600 20px Greifer, sans-serif'; x.fillText('/min', w - 18, 86); t.needsUpdate = true; }
  function maleOled(d) { const { c, x, t } = oled, z = uiText().display, i = Math.floor(d.t / 1.5) % z.length; x.fillStyle = '#020304'; x.fillRect(0, 0, c.width, c.height); x.fillStyle = '#ffd9a0'; x.font = '700 40px Greifer, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; const s = d.aktiv > .3 ? z[i] : 'JAVIN'; x.fillText(s.slice(0, Math.ceil((d.t % 1.5) * 16 + (d.aktiv > .3 ? 0 : 20))), c.width / 2, c.height / 2 + 2); t.needsUpdate = true; }
  const tMat = { tropfen: new THREE.MeshPhysicalMaterial({ color: '#cdbb9d', roughness: .05, transparent: true, opacity: .7, clearcoat: 1 }), muenze: new THREE.MeshStandardMaterial({ color: '#c08a35', roughness: .36, metalness: 1 }), span: new THREE.MeshStandardMaterial({ color: '#a9763f', roughness: .85 }) };
  const tGeo = { tropfen: new THREE.SphereGeometry(.012, 10, 8), muenze: new THREE.CylinderGeometry(.034, .034, .008, 28), span: new THREE.BoxGeometry(.022, .003, .009) }, teilchen = {}, HW = new THREE.Object3D();
  for (const k in tMat) { const i = new THREE.InstancedMesh(tGeo[k], tMat[k], 46); i.castShadow = true; i.frustumCulled = false; i.count = 0; szene.add(i); teilchen[k] = { netz: i, l: [] }; }
  const spritz = (k, p, v) => { const l = teilchen[k].l; if (l.length > 44) l.shift(); l.push({ p: p.clone(), v, r: new V(Math.random() * 6, Math.random() * 6, 0), w: new V(wuerfeln(-6, 6), wuerfeln(-6, 6), 0), t: 0 }); };
  function teilchenTick(dt) { for (const k in teilchen) { const { netz, l } = teilchen[k]; for (let i = l.length - 1; i >= 0; i--) { const q = l[i]; q.t += dt; q.v.y -= 3.4 * dt; q.p.addScaledVector(q.v, dt); q.r.addScaledVector(q.w, dt); if (q.p.y < unterhalb(q.p.z) - .2 || q.t > 6) { l.splice(i, 1); if (k === 'tropfen' && Math.random() < .4) ton.tropfen(); if (k === 'muenze' && Math.random() < .5) ton.muenze(); } } netz.count = l.length; l.forEach((q, i) => { HW.position.copy(q.p); HW.rotation.set(q.r.x, q.r.y, 0); HW.updateMatrix(); netz.setMatrixAt(i, HW.matrix); }); netz.instanceMatrix.needsUpdate = true; } }
  // Flammen der Rakete
  const flammeM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { t: { value: 0 }, k: { value: 0 } }, vertexShader: 'varying vec2 u; uniform float t,k; void main(){ u=uv; vec3 p=position; float a=1.-uv.y; p.xz*=1.+sin(a*19.-t*31.)*.13*a; p.y=(p.y-.5)*k; gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.); }', fragmentShader: 'varying vec2 u; uniform float t,k; float h(vec2 p){ return fract(sin(dot(p,vec2(41.3,289.1)))*43758.5); } float n(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y); } void main(){ float a=1.-u.y, r=n(vec2(u.x*9.,a*5.-t*9.))*.6+n(vec2(u.x*19.,a*11.-t*17.))*.4; vec3 c=mix(vec3(6.,4.,1.9),vec3(4.2,.8,.06),smoothstep(0.,.75,a+r*.3-.1)); gl_FragColor=vec4(c,smoothstep(1.,.45,a+(r-.5)*.75)*step(.01,k)); }' });

  function besonderes(d) {      // einmalige Vorbereitung je Gegenstand
    if (d.n === 'ekg') { ekg = tafel(560, 404); glas(d.extra.ekg_anzeige, ekg.t, 1.25); d.puls = 0; }
    if (d.n === 'hackpad') { oled = tafel(270, 96); glas(d.extra.hackpad_anzeige, oled.t, 1.7); const orte = Object.keys(d.extra).filter((k) => k.startsWith('ort_')).sort(), farben = ['#b9552e', '#d8cbb4', '#d8cbb4', '#d8cbb4', '#d8cbb4', '#d8cbb4', '#d8cbb4', '#d8cbb4', '#7ba3b0'], st = {}; d.tasten = orte.map((o, i) => { const k = d.teile.taste.clone(), m = (st[farben[i]] ||= (() => { const x = d.m.clone(); x.color.set(farben[i]); return imDunst(x, d.s); })()); k.traverse((q) => { if (q.isMesh) q.material = m; }); k.position.copy(d.extra[o].position); k.userData.z = k.position.z; d.g.add(k); return k; }); }
    if (d.n === 'rakete') d.flammen = [-1, 1].map((q) => { const c = new THREE.Mesh(new THREE.CylinderGeometry(.021, .007, 1, 20, 14, true), flammeM); c.position.set(0, -.545, q * .069); c.scale.set(1, .4, 1); c.renderOrder = 3; c.visible = false; d.g.add(c); return c; });
    if (d.n === 'planet') { const h = new THREE.Mesh(new THREE.SphereGeometry(.246, 64, 32), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec3 n,p; void main(){ n=normalize(normalMatrix*normal); vec4 q=modelViewMatrix*vec4(position,1.); p=q.xyz; gl_Position=projectionMatrix*q; }', fragmentShader: 'varying vec3 n,p; void main(){ float f=pow(1.-max(0.,dot(normalize(n),normalize(-p))),2.8); gl_FragColor=vec4(.98,.86,.66,f*.5); }' })); d.g.add(h); }
  }
  const ort = new V();
  function leben(d, dt) {       // läuft jedes Bild; aktiv geht auf 1, wenn der Arm den Gegenstand zeigt
    d.t += dt; const an = d === gezeigt && d.n !== 'kiste' ? 1 : 0; d.aktiv += (an - d.aktiv) * Math.min(1, dt * 3.2); const k = d.aktiv, takt = (s) => { d.takt += dt; if (d.takt > s) { d.takt = 0; return true; } return false; }, hier = (x, y, z) => ort.set(x, y, z).applyMatrix4(d.g.matrixWorld);
    if (d.n === 'ekg') { const alt = d.puls; d.puls += dt * (k > .5 ? 96 : 68) / 60; if (Math.floor(alt + .64) !== Math.floor(d.puls + .64) && k > .4) ton.piep(); if (takt(.03)) maleEkg(d); }
    if (d.n === 'hackpad') { if (takt(.05)) maleOled(d); d.tasten.forEach((x, i) => { const u = (d.t * 1.1 - ((i % 3) + Math.floor(i / 3)) * .09) % 1.4, s = k > .4 && u > 0 && u < .22 ? Math.sin(u / .22 * Math.PI) : 0; if (s > .9 && !x.userData.ab) { x.userData.ab = 1; ton.taste(); } if (s < .2) x.userData.ab = 0; x.position.z = x.userData.z - s * .017; }); }
    if (d.n === 'hubschrauber') { d.dreh = MU.lerp(d.dreh || 0, k > .3 ? 24 : 1.2 * tempo, dt * 1.3); d.teile.rotor.rotation.y += d.dreh * dt; d.teile.heckrotor.rotation.z += d.dreh * 1.6 * dt; if (d.dreh > 3 && takt(2.4 / d.dreh)) ton.rotor(); }
    if (d.n === 'planet' && k > .01) d.teile.planet.rotation.y += dt * .5 * k;
    if (d.n === 'biber') { const s = k > .3 ? Math.max(0, Math.sin(d.t * 1.5)) * Math.abs(Math.sin(d.t * 17)) : 0; for (const t of ['biber_kopf', 'biber_kopf_fell']) d.teile[t].rotation.set(s * .13 - k * .04, -.3 * k * Math.sin(d.t * .8), 0); if (s > .85 && takt(.11)) { ton.knabbern(); spritz('span', hier(0, .12, .16), new V(wuerfeln(-.3, .3), wuerfeln(.1, .7), wuerfeln(0, .5))); } }
    if (d.n === 'rakete') { const s = MU.smoothstep(k, .25, 1); for (const f of d.flammen) f.visible = s > .01; flammeM.uniforms.k.value = s; flammeM.uniforms.t.value = d.t; if (s > .2 && takt(.13)) ton.triebwerk(); }
    if (d.n === 'kajak' && k > .25 && d.wasser > 0 && takt(.05)) { d.wasser -= .05; spritz('tropfen', hier(wuerfeln(-.7, .7), -.05, wuerfeln(-.08, .08)), new V(wuerfeln(-.1, .1), 0, wuerfeln(-.1, .1))); }
    if (d.n === 'sap' && k > .3 && d.geld > 0 && takt(.1)) { d.geld--; spritz('muenze', hier(wuerfeln(-.35, .1), -.24, .05), new V(wuerfeln(-.4, .4), wuerfeln(0, .5), wuerfeln(.1, .6))); }
  }

  // ------------------------------------------------------------ Zeiger
  const maus = new THREE.Vector2(.25, .1), glatt = new THREE.Vector2(.25, .1), strahl = new THREE.Raycaster(), ziel = new V(); let mausZeit = -99, unten = false, unterZeit = 0, weg = 0, naechstes = null, schluss = false, gesperrt = true, fokus = 7, bildNr = 0, schnapp = 0; const gesehen = new Set(), inv = new M4(), lokal = new THREE.Ray(), kiste = new THREE.Box3(), tv = new V();
  function treffer() {     // Was liegt unter dem Zeiger? Mit etwas Toleranz.
    strahl.setFromCamera(maus, kam); const ray = strahl.ray; let best = null, nah = 99; for (const d of dinge) { if (d.zustand === 'weg') continue; lokal.copy(ray).applyMatrix4(inv.copy(d.g.matrixWorld).invert()); if (lokal.intersectBox(kiste.copy(d.box).expandByScalar(mobil ? .07 : .02), tv)) { const a = tv.distanceTo(lokal.origin); if (a < nah) { nah = a; best = d; } } } if (best) return best;
    const armNah = Math.sqrt(Math.min(ray.distanceSqToSegment(arm.unter.position, arm.pos), ray.distanceSqToSegment(arm.schulter, arm.unter.position))) < .17; if (armNah) return 'arm';
    let mind = 1; for (const l of [dinge, baelle, ferne]) for (const d of l) { if (d.zustand !== 'regen') continue; tv.copy(d.g.position).project(kam); const e = Math.hypot((tv.x - maus.x) * kam.aspect, tv.y - maus.y), gross = d.rad / (kam.position.distanceTo(d.g.position) * Math.tan(kam.fov * Math.PI / 360)) * (d.fern ? .7 : .6) + (mobil ? .07 : .035); if (e / gross < mind) { mind = e / gross; best = d; } }
    return best && (best.fern || best.ball) ? dinge.find((d) => d.n === best.n) || null : best;
  }
  // Handhaltung: neig 0 = Finger nach oben, Pi/2 = Finger zur Kamera, Handfläche oben. gier dreht um die Senkrechte.
  const haltung = (neig = .4, gier = 0, kipp = 0) => new Q().setFromAxisAngle(Z, kipp).multiply(new Q().setFromAxisAngle(Y, gier)).multiply(new Q().setFromAxisAngle(X, neig)).multiply(new Q().setFromAxisAngle(Y, Math.PI));
  const K = new V(0, .2, .06), zuHand = (p, q) => p.sub(tv.copy(K).applyQuaternion(q)), hoechst = () => arm.grund + 3.62;
  const zeigerZiel = (aus) => { strahl.setFromCamera(glatt, kam); const { origin: o, direction: d } = strahl.ray; aus.copy(o).addScaledVector(d, (.2 - o.z) / d.z); aus.y = MU.clamp(aus.y, unterhalb(.2) + .5, hoechst()); aus.x = MU.clamp(aus.x, -halb(.2) * .96, halb(.2) * .96); return aus; };

  // ------------------------------------------------------------ Abläufe des Arms (Generatoren, ein Schritt pro Bild)
  let ablauf = null, leer = false, fertig = false, schuettel = 0; const D = { dt: .016 }, halt = { von: new M4(), t: 0 }, e3 = new V(), eins = new V(1, 1, 1), lage = new M4(), layout = { x: .7, y: .8, z: .42 };
  const warten = function* (s, fn) { for (let t = 0; t < s; t += D.dt) { fn && fn(t / s, t); yield; } };
  function fassen(d) { gehalten = d; d.zustand = 'hand'; arm.pose = d.pose; arm.tempoFinger = 15; arm.glutSoll = 1; halt.von.copy(arm.matrix().invert()).multiply(lage.compose(d.g.position, d.g.quaternion, eins)); halt.t = 0; ton.greifen(); ton.gluehen(); d.wasser = 2.6; d.geld = 14; }
  function loslassen(v) { const d = gehalten; if (!d) return; gehalten = null; d.zustand = 'regen'; d.v.copy(v || arm.v).clampLength(0, 5); d.w.set(wuerfeln(-.5, .5), wuerfeln(-.6, .6), wuerfeln(-.5, .5)); arm.pose = POSEN.offen; arm.tempoFinger = 13; arm.glutSoll = 0; ton.loslassen(); }
  const p0 = new V(), q0 = new Q(), p1 = new V(), q1 = new Q(), s0 = new V();
  function halteFest() { halt.von.decompose(p0, q0, s0); gehalten.griffInv.decompose(p1, q1, s0); const u = MU.smootherstep(halt.t, 0, 1); arm.matrix(lage).multiply(inv.compose(p0.lerp(p1, u), q0.slerp(q1, u), eins)).decompose(gehalten.g.position, gehalten.g.quaternion, s0); }
  const zeigeQ = (d, t, q) => { const [a, b, c] = d.a.dreh, s = schuettel > 0 ? Math.sin(schuettel * 15) * .42 * Math.min(1, schuettel * 1.4) : 0; return q.setFromEuler(new Euler(a - glatt.y * .14 + Math.sin(t * .9) * .015, b + glatt.x * .4 + s, c + Math.sin(t * .7) * .01)); };
  function* holen(d) {              // Arm und Gegenstand kommen sich entgegen, daneben greifen geht nicht
    d.zustand = 'holen'; const p = d.g.position, q = d.g.quaternion; if (p.y > oben(p.z) + d.rad * .4 || p.y < unterhalb(p.z)) { p.set(layout.x * .7, oben(-.2) + d.rad, -.2); }
    const von = p.clone(), vq = q.clone(), zq = new Q(), m = new M4(), griffQ = new Q().setFromRotationMatrix(d.griff), treff = new V(MU.clamp(von.x, -halb(0) * .72, halb(0) * .72), 0, MU.clamp(von.z, -.5, .35)), hochG = p1.setFromMatrixPosition(d.griff).y; treff.y = MU.clamp(von.y - .12, unterhalb(0) + .75, hoechst() - .1 - Math.min(0, hochG + .25)); arm.pose = POSEN.offen; arm.tempoFinger = 11; let t = 0; const lang = MU.clamp(.62 + von.distanceTo(treff) * .22, .7, 1.15);
    while (t < lang + .5) { t += D.dt; const u = MU.smootherstep(t, 0, lang); p.lerpVectors(von, treff, u); q.slerpQuaternions(vq, zeigeQ(d, t, zq), u); m.compose(p, q, eins).multiply(d.griff).decompose(arm.sollPos, arm.sollQuat, s0); const los = 1 - MU.smoothstep(t, lang * .55, lang * 1.05); arm.sollPos.add(e3.set(0, -.1, -.24).applyQuaternion(arm.sollQuat).multiplyScalar(los)); arm.omega = 8 + t * 13; if (t > lang && arm.pos.distanceTo(arm.sollPos) < .07) break; yield; }
    fassen(d); return griffQ;
  }
  function* zeigen(d) {
    gezeigt = d; schluss = false; gesehen.add(d.n); melde('zeige', d.n); ton.zeitlupe(); arm.omega = 5.5; const q = new Q(), p = new V(); let t = 0;
    while (!schluss && !naechstes) { t += D.dt; if (schuettel > 0) schuettel -= D.dt; const zi = d.n === 'rakete' ? d.aktiv * .005 : 0; zeigeQ(d, t, q); p.copy(d.mitte).applyQuaternion(q).negate().add(e3.set(layout.x + wuerfeln(-zi, zi), layout.y + Math.sin(t * 1.3) * .014 + wuerfeln(-zi, zi), layout.z)); lage.compose(p, q, eins).multiply(d.griff).decompose(arm.sollPos, arm.sollQuat, s0); if (t > .9) arm.omega = schuettel > 0 ? 24 : 10; yield; }
    gezeigt = null; schuettel = 0; melde('zu'); loslassen(new V(wuerfeln(-.15, .25), .75, -.15)); const q2 = arm.quat.clone(), p2 = arm.pos.clone(); arm.omega = 9; yield* warten(.42, () => { arm.sollPos.copy(p2).add(e3.set(.1, -.75, -.35)); arm.sollQuat.copy(q2); });
    if (gesehen.size >= NAMEN.length && !fertig) { fertig = true; yield* winken(); }
  }
  function* nehmen(d) {             // Klick: zeigen. Halten: tragen und werfen.
    const gedrueckt = !d.liste; yield* holen(d);
    if (gedrueckt && unten) { const p = new V(), q = new Q(); let t = 0; arm.omega = 9; while (unten) { t += D.dt; zeigerZiel(p); lage.compose(p, zeigeQ(d, t, q).premultiply(q1.setFromAxisAngle(Z, MU.clamp(-arm.v.x * .09, -.5, .5))), eins).multiply(d.griff).decompose(arm.sollPos, arm.sollQuat, s0); if (t > .3) arm.omega = 13; yield; } if (unterZeit > .32 && weg > .05) { loslassen(); yield* warten(.25); return; } }
    yield* zeigen(d);
  }
  const aufrecht = (w, gier = 0) => haltung(.05, Math.PI + gier, w);          // Handfläche zur Kamera
  function* winken() { ton.fertig(); melde('fertig'); arm.pose = POSEN.gruss; arm.tempoFinger = 8; arm.omega = 7; arm.glutSoll = 1; yield* warten(2.8, (u, t) => { arm.sollPos.set(layout.x * .4, Math.min(.9, hoechst() - .2), .1); arm.sollQuat.copy(aufrecht(Math.sin(t * 6.5) * .36, .2)); }); arm.glutSoll = 0; }
  function* armZeigen() { gezeigt = 'arm'; schluss = false; gesehen.add('arm'); melde('zeige', 'arm'); ton.zeitlupe(); ton.gluehen(); arm.glutSoll = 1; arm.omega = 6; let t = 0; while (!schluss && !naechstes) { t += D.dt; arm.pose = t % 9 < 6.4 ? POSEN.gruss : POSEN.faust; arm.tempoFinger = 5; arm.sollPos.set(layout.x + .02, layout.y - .28, .25); arm.sollQuat.copy(aufrecht(-.1 + Math.sin(t * 1.1) * .07, Math.sin(t * .6) * .9 + glatt.x * .7)); yield; } gezeigt = null; arm.glutSoll = 0; melde('zu'); }
  function* spielen() {             // Langeweile: etwas fangen, ansehen, wieder fallen lassen
    const l = dinge.filter((d) => d.zustand === 'regen' && d.g.position.y < oben(0) - .3 && d.g.position.y > .1); if (!l.length) return; const d = l[Math.floor(Math.random() * l.length)]; yield* holen(d); arm.omega = 4.5; const x = MU.clamp(d.g.position.x * .6, -1.2, 1.2), q = new Q(); yield* warten(2.6, (u, t) => { lage.compose(e3.set(x, .65, .3), zeigeQ(d, t, q).premultiply(q1.setFromAxisAngle(Y, Math.sin(t * 1.3) * .5)), eins).multiply(d.griff).decompose(arm.sollPos, arm.sollQuat, s0); }); loslassen(new V(wuerfeln(-.2, .2), .8, -.1)); const p2 = arm.pos.clone(); yield* warten(.45, () => arm.sollPos.copy(p2).add(e3.set(.1, -.7, -.35)));
  }

  // ------------------------------------------------------------ Bildgröße und Kamera
  const kPos = new V(0, .3, 7), kZiel = new V(0, .74, 0), kp = new V(), kz = new V(), schau = { p: new V(), z: new V(), tan: .21 }; let kTan = Math.tan(MU.degToRad(15)), freiTan = kTan, dichte = Math.min(devicePixelRatio || 1, mobil ? 1.6 : 1.75), hochkant = false;
  function groesse() {
    const W = leinwand.clientWidth, H = leinwand.clientHeight; if (!W || !H) return; const b = Math.round(W * dichte), h = Math.round(H * dichte); r.setPixelRatio(1); r.setSize(b, h, false); bild.groesse(b, h); moor.groesse(b, h); kam.aspect = W / H; hochkant = kam.aspect < .95; const G = Math.tan(NEIGUNG), auge = sicht.auge;
    if (hochkant) { freiTan = Math.tan(MU.degToRad(19)); auge.z = MU.clamp(1.5 / (freiTan * kam.aspect), 6, 10.4) + .3; schau.tan = MU.clamp(.86 / ((auge.z - .8) * kam.aspect), .13, .3); const ab = auge.z - .8; schau.p.set(0, .3, auge.z - .4); layout.z = .4; layout.x = 0; layout.y = .55; schau.z.set(0, .3 + (layout.y - .3 - schau.tan * ab * .46) * (auge.z - .4) / ab, 0); }
    else { freiTan = Math.min(Math.tan(MU.degToRad(19)), Math.tan(MU.degToRad(15)) * MU.clamp(1.6 / kam.aspect, 1, 1.5)); auge.z = 7; schau.tan = .213 * MU.clamp(1.6 / kam.aspect, 1, 1.35); schau.p.set(0, .36, 6.2); schau.z.set(0, .36 + 6.2 * G, 0); layout.z = .42; const ab = 5.78; layout.x = .33 * schau.tan * kam.aspect * ab; layout.y = .36 + ab * G + .1 * schau.tan * ab; }
    sicht.y = Math.atan(freiTan); sicht.x = freiTan * kam.aspect; moor.basis(auge); arm.grund = Math.min(-1.95, unterhalb(-.5) - .5); kam.fov = MU.radToDeg(Math.atan(freiTan)) * 2; moor.stelle(kam, auge);
  }
  function kameraTick(dt) {
    const z = gezeigt, G = Math.tan(NEIGUNG); let tan = freiTan; if (z) { kp.copy(schau.p); kz.copy(schau.z); tan = schau.tan * (z === 'arm' ? 1 : z.a.zoom || 1); } else { kp.copy(sicht.auge); kz.set(hochkant ? 0 : -.17, sicht.auge.y + sicht.auge.z * G, 0); }
    const s = ruhig ? 0 : z ? .1 : .3; kp.x += glatt.x * s; kp.y += glatt.y * s * .35; kz.x += glatt.x * s * .35; const k = weich(ruhig ? 30 : 2.6, dt); kPos.lerp(kp, k); kZiel.lerp(kz, k); kTan += (tan - kTan) * k; kam.position.copy(kPos); kam.fov = MU.radToDeg(Math.atan(kTan)) * 2; kam.lookAt(kZiel); kam.updateProjectionMatrix(); kam.updateMatrixWorld();
  }

  // ------------------------------------------------------------ Hauptschleife
  let letzte = 0, laeuft = false, sichtbar = true, langsam = 0, gezaehlt = 0, altX = .25; const handOrt = new V();
  function bildTick(roh) {
    zeit += roh; D.dt = roh; tempoSoll = (gezeigt ? 0 : 1) * (ruhig ? .3 : 1); tempo += (tempoSoll - tempo) * weich(tempoSoll < tempo ? 2.4 : 1.1, roh); glatt.lerp(maus, weich(11, roh)); if (unten) unterZeit += roh;
    wisch = ruhig || gezeigt ? 0 : MU.clamp((glatt.x - altX) * halb(0) / Math.max(roh, .004), -6, 6) * weich(3, roh); altX = glatt.x; wind += (MU.clamp(wisch * 14, -1, 1) - wind) * weich(1.4, roh); moor.uGras.wind.value = wind * .09;
    if (!gesperrt) { if (naechstes && !ablauf) { const n = naechstes; naechstes = null; ablauf = n === 'arm' ? armZeigen() : nehmen(n); } if (!ablauf && !ruhig && zeit - mausZeit > 7) { ablauf = spielen(); mausZeit = zeit - 3.5; leer = true; } }
    if (ablauf) { if (ablauf.next().done) { ablauf = null; leer = false; } }
    else {
      zeigerZiel(ziel); const d = ueber && ueber !== 'arm' && ueber.zustand === 'regen' ? ueber : null; arm.glutSoll = 0; schnapp = Math.max(0, schnapp - roh);
      if (d) { arm.pose = POSEN.offen; arm.tempoFinger = 8; arm.omega = 7; arm.sollQuat.copy(haltung(1.02, -d.g.position.x * .12)); arm.sollPos.copy(d.g.position); arm.sollPos.y = MU.clamp(arm.sollPos.y - d.rad * .55 - .3, unterhalb(0) + .3, hoechst()); arm.sollPos.z = MU.clamp(arm.sollPos.z, -.6, .4); zuHand(arm.sollPos, arm.sollQuat); }
      else { arm.pose = schnapp > 0 ? POSEN.faust : POSEN.locker; arm.tempoFinger = schnapp > 0 ? 18 : 7; arm.omega = 8.5; arm.sollQuat.copy(haltung(MU.mapLinear(glatt.y, -1, 1, 1.05, .2), -.62 - ziel.x * .16, MU.clamp(-arm.v.x * .12, -.55, .55))); arm.sollPos.copy(ziel); zuHand(arm.sollPos, arm.sollQuat); }
    }
    arm.tick(Math.min(roh, .033)); ton.surren(arm.schnell * .5); if (gehalten) { halt.t = Math.min(1, halt.t + roh / .3); halteFest(); }
    strahl.setFromCamera(glatt, kam); regenTick(roh, roh); for (const d of dinge) { d.g.updateMatrixWorld(); leben(d, roh * (d === gezeigt ? 1 : .25 + .75 * tempo)); } teilchenTick(roh);
    if (!gesperrt && !unten && !ablauf) { ueber = zeit - mausZeit < 5 ? treffer() : null; leinwand.style.cursor = ueber ? 'pointer' : 'default'; }
    handOrt.set(0, .0, .2).applyMatrix4(arm.hand.matrixWorld); glutLicht.position.copy(handOrt); glutLicht.intensity = arm.glut * 1.1; kameraTick(roh); const fz = gezeigt ? kPos.distanceTo(gezeigt === 'arm' ? handOrt : gezeigt.g.position) : ab(-.2); fokus += (fz - fokus) * weich(4.5, roh); const u = weich(3, roh); blende += ((gezeigt ? .03 : .0062) - blende) * u; hinten += ((gezeigt ? .55 : .1) - hinten) * u; bild.unschaerfe(blende, hinten); moor.tick(kam, roh, arm.glut, handOrt);
  }
  let blende = .0062, hinten = .1;
  function zeichne() { r.info.reset(); if (!mobil) moor.spiegle(r, kam, kZiel); bild.zeichne(szene, kam, fokus, bildNr++); }
  function schleife(t) {
    if (!laeuft) return; requestAnimationFrame(schleife); if (!sichtbar || document.hidden) { letzte = t; return; } const roh = MU.clamp((t - letzte) / 1000, .001, .05); letzte = t; bildTick(roh); zeichne();
    // Ruckelt es, sinkt die Auflösung stufenweise
    if (zeit > 4) { gezaehlt++; langsam += roh; if (gezaehlt === 50) { const ms = langsam * 20; if (ms > 25 && dichte > .75) { dichte = Math.max(.75, dichte * .84); groesse(); } gezaehlt = langsam = 0; } }
  }
  const pos = (e) => { const b = leinwand.getBoundingClientRect(); return [((e.clientX - b.left) / b.width) * 2 - 1, 1 - ((e.clientY - b.top) / b.height) * 2]; };
  const abbrechen = () => { if (gehalten) loslassen(); for (const d of dinge) if (d.zustand === 'holen') { d.zustand = 'regen'; d.v.set(0, 0, 0); } ablauf = null; leer = false; };
  leinwand.addEventListener('pointermove', (e) => { const [x, y] = pos(e); if (unten) weg += Math.hypot(x - maus.x, y - maus.y); maus.set(x, y); mausZeit = zeit; if (leer) abbrechen(); });
  leinwand.addEventListener('pointerdown', (e) => { if (e.button) return; const [x, y] = pos(e); maus.set(x, y); if (e.pointerType !== 'mouse') glatt.copy(maus); mausZeit = zeit; unten = true; unterZeit = weg = 0; if (gesperrt) return; const d = treffer(); if (gezeigt) { if (d && d !== gezeigt && !(d === 'arm' && gehalten)) { naechstes = d; if (d.g) d.liste = false; } else if (!d) schluss = true; return; } if (leer) abbrechen(); if (ablauf) return; if (d) { naechstes = d; if (d.g) d.liste = false; } else { schnapp = .28; ton.greifen(); } });
  const los = () => { unten = false; mausZeit = zeit; }; addEventListener('pointerup', los); addEventListener('pointercancel', los);
  groesse(); kPos.copy(sicht.auge); kZiel.set(0, sicht.auge.y + sicht.auge.z * Math.tan(NEIGUNG), 0); kTan = freiTan; new ResizeObserver(groesse).observe(leinwand); new IntersectionObserver((e) => { sichtbar = e[0].isIntersecting; }).observe(leinwand);

  // Die ersten Sachen schweben schon im Bild, wenn der Vorhang aufgeht, der Rest kommt von oben
  const hole = (n) => modell(n, { klar: ARTEN[n].klar }), rein = (n, x, hoehe) => { const d = ding(n, x); besonderes(d); neu(d, hoehe); return d; };
  const vorab = await Promise.all(NAMEN.slice(0, VORAB).map((n) => mit(hole(n)))); vorab.forEach((x, i) => rein(NAMEN[i], x, [1.5, .55, 1.95, .15, 1.1][i])); baelle.forEach((b, i) => neu(b, wuerfeln(-.6, 2.2)));
  r.compile(szene, kam);
  return {
    texte(f) { uiText = f; },
    async starte() {
      laeuft = true; gesperrt = false; letzte = performance.now(); requestAnimationFrame(schleife); for (const n of NAMEN.slice(VORAB)) rein(n, await hole(n)); melde('bereit');
      for (const n of mobil ? ['planet', 'koffer', 'kajak', 'sap'] : NAMEN) neu(await ferner(n), undefined);
    },
    greif(n) { mausZeit = zeit; const d = n === 'arm' ? 'arm' : dinge.find((x) => x.n === n); if (!d || gezeigt === d) return; if (leer) abbrechen(); if (d.g) d.liste = true; naechstes = d; },
    zu() { schluss = true; mausZeit = zeit; }, nein() { schuettel = 1.25; ton.nein(); },
    // nur für Tests
    test: { szene, licht, kante, bild, dinge, ferne, baelle, arm, kam, r, moor, layout, get zeit() { return zeit; }, get gezeigt() { return gezeigt && (gezeigt.n || gezeigt); }, get zustand() { return { ablauf: !!ablauf, gehalten: gehalten?.n, tempo, dichte, leer, zeit, glut: arm.glut, ueber: ueber?.n || ueber }; }, schirm(n) { const p = dinge.find((x) => x.n === n).g.position.clone().project(kam), b = leinwand.getBoundingClientRect(); return [(p.x + 1) / 2 * b.width + b.left, (1 - p.y) / 2 * b.height + b.top]; }, neu, maus, schritt(dt) { bildTick(dt); }, zeichne, set fest(v) { laeuft = !v; if (!v) { letzte = performance.now(); requestAnimationFrame(schleife); } } },
  };
}
