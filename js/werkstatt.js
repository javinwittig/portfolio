// Die Werkstatt: lädt die in Blender gebaute und gebackene Szene, macht die Maus zur Lampe
// und kümmert sich um Buchstaben, Planetenmodell und Tuch.
import * as THREE from 'three';
import { GLTFLoader } from '../lib/GLTFLoader.js';
import { RGBELoader } from '../lib/RGBELoader.js';
import { Tuch } from './tuch.js';
import { bildpass, weicheSchatten } from './bild.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const klemm = THREE.MathUtils.clamp, misch = THREE.MathUtils.lerp;
const weich = (a, b, x) => { x = klemm((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const ORDNER = 'assets/szene/';
const LICHT = 3 * Math.PI * .92;                       // Skala aus backen.py mal π
const MITTE = V(-9.55, 0, -.5), SONNE = V(-9.55, 3.17, -.5);
const BAHN = [.8, 1.173, 1.523, 1.939, 2.323, 2.63, 3.003, 3.394, 3.717, 4.041];

// Kamerafahrt: Position, Blickpunkt, Bildwinkel, minimale sichtbare Breite, Lampenhöhe, Versatz (Anteil der Bildbreite)
const STATIONEN = [
  { p: V(0, 5.6, 17.5), z: V(0, 2.35, -.3), f: 31, breite: 10.6, lampe: 7.0, seite: 0, tief: .02 },
  { p: V(-7.2, 5.3, 12.4), z: V(-9.4, 1.95, -.5), f: 34, breite: 9.6, lampe: 6.5, seite: .19, tief: .2 },
  { p: V(6.6, 4.6, 12.4), z: V(8.5, 1.85, -.4), f: 34, breite: 7.4, lampe: 7.1, seite: -.19, tief: .2 },
  { p: V(1.5, 4.2, 23), z: V(0, .1, 0), f: 34, breite: 10.6, lampe: 7.2, seite: 0, tief: -.1 },
];

async function textur(name, farbe, klein) {
  const b = await (await fetch(`${ORDNER}${name}.webp`)).blob();
  let bild = await createImageBitmap(b, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
  if (klein && bild.width > 1024) {
    const k = await createImageBitmap(bild, { resizeWidth: bild.width / 2, resizeHeight: bild.height / 2, resizeQuality: 'high' });
    bild.close(); bild = k;
  }
  const t = new THREE.Texture(bild);
  t.flipY = false; t.anisotropy = klein ? 4 : 8; t.colorSpace = farbe ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.needsUpdate = true;
  return t;
}

export async function starte({ canvas, zeigSchild, versuch, ruhig }) {
  const mobil = matchMedia('(pointer: coarse)').matches || Math.min(screen.width, screen.height) < 700;
  const r = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
  r.shadowMap.enabled = true; r.shadowMap.type = THREE.BasicShadowMap;
  r.toneMapping = THREE.AgXToneMapping; r.toneMappingExposure = 1.3;
  weicheSchatten(THREE, mobil ? [8, 12] : [14, 26]);

  const szene = new THREE.Scene();
  szene.background = new THREE.Color(0x1a2623);
  const kam = new THREE.PerspectiveCamera(31, 1, .5, 80);

  // ---------------------------------------------------------------- Laden
  const gruppen = ['tisch_l', 'tisch_r', 'wand', 'regal', 'matte', 'klein', 'name', 'modell', 'planeten', 'tuch', 'lampe'];
  const [glb, hdr, ...tex] = await Promise.all([
    new GLTFLoader().loadAsync(ORDNER + 'werkstatt.glb'), new RGBELoader().loadAsync(ORDNER + 'raum.hdr'),
    ...gruppen.map(async (g) => {
      const [a, n, o, l] = await Promise.all([textur(g + '_a', 1, mobil), textur(g + '_n', 0, mobil), textur(g + '_o', 0, mobil), g === 'planeten' ? null : textur(g + '_l', 1, false)]);
      return { a, n, o, l };
    })]);
  hdr.mapping = THREE.EquirectangularReflectionMapping;
  const pm = new THREE.PMREMGenerator(r);
  const env = pm.fromEquirectangular(hdr).texture; hdr.dispose(); pm.dispose();

  const u = { sonne: { value: SONNE }, sonneKraft: { value: 1 }, dunkel: { value: 1 } };
  const mat = {};
  gruppen.forEach((g, i) => {
    const t = tex[i];
    const m = new THREE.MeshStandardMaterial({
      map: t.a, normalMap: t.n, roughnessMap: t.o, metalnessMap: t.o, aoMap: t.o, roughness: 1, metalness: 1, envMap: env,
      envMapIntensity: g === 'wand' ? .5 : 1, lightMap: t.l, lightMapIntensity: LICHT * (g === 'wand' ? .5 : 1), side: g === 'tuch' || g === 'klein' ? THREE.DoubleSide : THREE.FrontSide,
    });
    if (g === 'tuch') m.metalness = 0;
    m.normalScale.setScalar(g === 'tuch' ? .9 : g === 'name' ? .75 : 1.1);
    const bewegt = g === 'planeten' || g === 'modell';
    m.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, { uSonne: u.sonne, uSonneKraft: u.sonneKraft, uDunkel: u.dunkel });
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWelt;').replace('#include <project_vertex>', '#include <project_vertex>\nvWelt=(modelMatrix*vec4(transformed,1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWelt;uniform vec3 uSonne;uniform float uSonneKraft,uDunkel;')
        .replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
          ${g === 'planeten' ? 'iblIrradiance*=1.25;' : 'iblIrradiance*=0.;'}
          irradiance*=uDunkel; iblIrradiance*=uDunkel; radiance*=uDunkel;
          ${bewegt ? `{ vec3 q=uSonne-vWelt; float d2=dot(q,q); vec3 nW=inverseTransformDirection(normal,viewMatrix);
            irradiance+=vec3(1.,.62,.3)*uSonneKraft*9.*max(dot(nW,q)/sqrt(d2)*.85+.15,0.)/(d2+.25); }` : ''}`);
    };
    m.customProgramCacheKey = () => g === 'planeten' ? 'p' : bewegt ? 'm' : 's';
    mat[g] = m;
  });

  const teil = {};
  glb.scene.updateMatrixWorld(true);
  for (const o of [...glb.scene.children]) {
    const n = o.name;
    if (!o.isMesh) continue;
    const g = gruppen.includes(n) ? n : n.startsWith('buchstabe') || n === 'brett' ? 'name' : n.startsWith('planet_') ? 'planeten' : n === 'sonne' || n === 'birne' ? null : 'modell';
    if (g) o.material = mat[g];
    else o.material = new THREE.MeshBasicMaterial({ color: new THREE.Color(1, .7, .38).multiplyScalar(n === 'sonne' ? 3.4 : 7) });
    o.castShadow = !!g && !['tisch_l', 'tisch_r', 'wand', 'lampe', 'matte'].includes(g);
    o.receiveShadow = !!g && g !== 'lampe';
    teil[n] = o; szene.add(o);
  }

  // ---------------------------------------------------------------- Lampe
  const lampe = new THREE.Group();
  for (const n of ['lampe', 'birne']) { const o = teil[n]; o.position.set(0, 0, 0); lampe.add(o); }
  // die gebackenen Teile liegen relativ zum Kabelansatz (1.6, 7.0, 1.6)
  for (const n of ['lampe', 'birne']) {
    teil[n].geometry.computeBoundingBox();
    if (teil[n].geometry.boundingBox.min.y > 3) teil[n].geometry.translate(-1.6, -7, -1.6);
  }
  szene.add(lampe);
  const spot = new THREE.SpotLight(new THREE.Color(1, .72, .43), 330, 0, THREE.MathUtils.degToRad(61), .55, 2);
  spot.castShadow = true;
  const sm = mobil ? 1024 : 2048;
  spot.shadow.mapSize.set(sm, sm); spot.shadow.camera.near = .9; spot.shadow.camera.far = 30;
  spot.shadow.bias = -.0004; spot.shadow.normalBias = .035;
  spot.position.set(0, -1.12, 0); spot.target.position.set(0, -6, 0);
  lampe.add(spot, spot.target);
  const abprall = new THREE.PointLight(new THREE.Color(1, .62, .36), 5, 0, 2);   // Licht, das vom Tisch zurückkommt
  szene.add(abprall);
  const kabel = new THREE.Mesh(new THREE.CylinderGeometry(.035, .035, 1, 8).translate(0, .5, 0), new THREE.MeshStandardMaterial({ color: 0x14110f, roughness: .7, envMap: env, envMapIntensity: .4 }));
  szene.add(kabel);

  const schein = (farbe, gr, kraft) => {
    const c = document.createElement('canvas'); c.width = c.height = 128;
    const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
    for (let i = 0; i <= 16; i++) { const t = i / 16; g.addColorStop(t, `rgba(255,255,255,${Math.pow(1 - t, 3.2)})`); }
    x.fillStyle = g; x.fillRect(0, 0, 128, 128);
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), color: new THREE.Color(...farbe).multiplyScalar(kraft), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
    s.scale.setScalar(gr); return s;
  };
  const scheinL = schein([1, .62, .3], 5.4, .2), scheinS = schein([1, .6, .28], 4.4, .22);
  scheinL.position.set(0, -1.25, 0); lampe.add(scheinL); scheinS.position.copy(SONNE); szene.add(scheinS);

  const L = { ziel: V(1.6, 7, 1.6), pos: V(1.6, 7, 1.6), v: V(0, 0, 0), kipp: V(0, 0, 0), kv: V(0, 0, 0), an: 1 };

  // ---------------------------------------------------------------- Buchstaben
  const buchstaben = Object.values(teil).filter((o) => o.name.startsWith('buchstabe')).map((o) => {
    o.geometry.applyQuaternion(o.quaternion); o.quaternion.identity();   // Buchstaben stehen aufrecht, Drehung ist frei
    o.geometry.computeBoundingBox();
    const b = o.geometry.boundingBox;
    o.rotation.order = 'YXZ';
    return { o, oben: o.position.y > 1, y0: o.position.y, ry: o.rotation.y, hw: (b.max.x - b.min.x) / 2, hd: (b.max.z - b.min.z) / 2, k: V(0, 0, 0), v: V(0, 0, 0), h: 0, hv: 0, heb: 0 };
  });
  const brett = { o: teil.brett, y0: teil.brett.position.y, y: 0 };
  const byMesh = new Map(buchstaben.map((b) => [b.o, b]));

  // ---------------------------------------------------------------- Planetenmodell
  const arme = BAHN.map((_, i) => teil['arm_' + i]);
  const kugeln = BAHN.map((_, i) => teil['planet_' + i]);
  const drehung = (o) => { const w = 2 * Math.atan2(o.quaternion.y, o.quaternion.w); o.rotation.set(0, w, 0); return w; };
  const modell = { winkel: arme.map(drehung), lage: kugeln.map((k, i) => { const d = k.position.clone().sub(MITTE); return { r: Math.hypot(d.x, d.z), y: k.position.y, a0: Math.atan2(-d.z, d.x) - drehung(arme[i]) }; }), antrieb: 0, zieh: false, eigen: kugeln.map((k) => k.quaternion.clone()) };
  const raeder = [['rad_haupt', 1, 0], ['rad_a', -44 / 20, .07], ['rad_b', -44 / 26, 0]].map(([n, f]) => ({ o: teil[n], f, a0: drehung(teil[n]) }));
  let radWinkel = 0;

  // ---------------------------------------------------------------- Tuch
  const tuch = new Tuch(teil.tuch.geometry);

  // ---------------------------------------------------------------- Bild
  const bild = bildpass(THREE, r, mobil);
  let B = 1, H = 1, pr = 1, guete = 1;
  function groesse() {
    B = canvas.clientWidth; H = canvas.clientHeight;
    pr = Math.min(devicePixelRatio, mobil ? 1.6 : 1.75) * guete;
    r.setPixelRatio(pr); r.setSize(B, H, false);
    bild.groesse(Math.round(B * pr), Math.round(H * pr));
  }
  new ResizeObserver(groesse).observe(canvas); groesse();

  // ---------------------------------------------------------------- Zeiger
  const Z = { x: .1, y: .15, vx: 0, vy: 0, aktiv: false, zuletzt: -9, ndc: new THREE.Vector2(.1, .15), roh: new THREE.Vector2(), alt: new THREE.Vector2(.1, .15), frei: true };
  const strahl = new THREE.Raycaster();
  const uhr = () => performance.now() / 1000;
  function bewegt(e) {
    Z.roh.set(e.clientX / B * 2 - 1, 1 - e.clientY / H * 2);
    if (!Z.aktiv) Z.alt.copy(Z.roh);
    Z.aktiv = true; Z.zuletzt = uhr(); Z.frei = !(e.target.closest && e.target.closest('.zettel, .kopf, a, button'));
  }
  addEventListener('pointermove', bewegt, { passive: true });
  addEventListener('pointerdown', (e) => { bewegt(e); if (Z.frei) druck(e); }, { passive: true });
  addEventListener('pointerup', () => { modell.zieh = false; });
  addEventListener('pointercancel', () => { modell.zieh = false; });
  addEventListener('touchmove', (e) => { const t = e.touches[0]; if (t) bewegt({ clientX: t.clientX, clientY: t.clientY, target: e.target }); }, { passive: true });

  function treffer(liste) { strahl.setFromCamera(Z.roh, kam); return strahl.intersectObjects(liste, false)[0]; }
  function druck(e) {
    const t = treffer([...buchstaben.map((b) => b.o), teil.tuch]);
    if (t && byMesh.has(t.object)) { stups(byMesh.get(t.object), e.clientX % 2 ? 1 : -1, 1.6); return; }
    if (t && t.object === teil.tuch) { if (lupfen(t.point)) versuch(); return; }
    if (station > .5 && station < 1.5) modell.zieh = true;
  }
  function stups(b, richtung, kraft) {
    if (ruhig.matches) kraft *= .4;
    const k = b.oben ? 1 : .42;
    b.v.z -= richtung * kraft * 2.3 * k; b.v.x -= kraft * 1.1 * k; b.v.y += richtung * kraft * .9 * k; b.hv += kraft * 1.2 * k;
  }

  // Tuch anheben: Es klappt nie, stattdessen fliegt die Sicherung raus.
  let aus = -9;
  function lupfen(punkt) {
    const t = uhr();
    if (t - aus < 2.6) return false;
    aus = t;
    const q = punkt ? punkt.clone() : V(7.7, .4, 1.6);
    tuch.zupfen(teil.tuch.worldToLocal(q), ruhig.matches ? .4 : 1);
    return true;
  }
  const strom = (t) => {            // Helligkeit der Lampe nach dem Kurzschluss
    const d = t - aus;
    if (d > 2.3 || d < .28) return 1;
    if (ruhig.matches) return misch(0, 1, weich(1.6, 2.2, d));
    if (d < .36) return .25;
    if (d < 1.62) return 0;
    return d < 1.7 ? .5 : d < 1.95 ? .06 : weich(1.95, 2.25, d);
  };

  // ---------------------------------------------------------------- Scrollen
  const akte = [...document.querySelectorAll('.akt')];
  let station = 0, zielStation = 0;
  // Jeder Abschnitt hält die Kamera fest, solange er den Bildschirm füllt; dazwischen fährt sie weiter.
  function leseScroll() {
    const y = scrollY, h = innerHeight;
    zielStation = akte.length - 1;
    for (let i = 0; i < akte.length - 1; i++) {
      const ende = Math.max(akte[i].offsetTop, akte[i].offsetTop + akte[i].offsetHeight - h), weiter = Math.min(akte[i + 1].offsetTop, document.documentElement.scrollHeight - h);
      if (y < weiter) { zielStation = i + (y <= ende ? 0 : weich(.1, .92, (y - ende) / Math.max(1, weiter - ende))); break; }
    }
  }
  addEventListener('scroll', leseScroll, { passive: true }); addEventListener('resize', leseScroll); leseScroll(); station = zielStation;

  const cam = { p: V(0, 0, 0), z: V(0, 0, 0), f: 31, lampe: 7, seite: 0, tief: 0, breite: 10 };
  function kamera(s) {
    const i = Math.min(STATIONEN.length - 2, Math.floor(s)), t = s - i, a = STATIONEN[i], b = STATIONEN[i + 1];
    cam.p.lerpVectors(a.p, b.p, t); cam.z.lerpVectors(a.z, b.z, t);
    const bogen = Math.sin(t * Math.PI); cam.p.z += bogen * 2.2; cam.p.y += bogen * .7;
    for (const k of ['f', 'lampe', 'seite', 'tief', 'breite']) cam[k] = misch(a[k], b[k], t);
    const asp = B / H, hoch = asp < 1;
    kam.fov = cam.f; kam.aspect = asp;
    // im Hochformat weiter zurück, bis das Motiv in die Breite passt
    const d = cam.p.distanceTo(cam.z), sicht = 2 * d * Math.tan(THREE.MathUtils.degToRad(cam.f / 2)) * asp;
    const frei = asp > 1 ? 1 - 1.9 * Math.abs(cam.seite) : 1;           // Platz neben dem Zettel
    const fak = Math.max(1, cam.breite / (sicht * frei));
    cam.p.sub(cam.z).multiplyScalar(fak).add(cam.z);
    const mx = ruhig.matches ? 0 : Z.ndc.x, my = ruhig.matches ? 0 : Z.ndc.y;
    kam.position.copy(cam.p).add(V(mx * .75, my * .35, 0).multiplyScalar(fak));
    kam.lookAt(cam.z);
    const versatz = asp > 1 ? cam.seite * (.6 + .4 * weich(1, 1.2, asp)) : 0;
    kam.setViewOffset(B, H, versatz * B, (hoch ? cam.tief : 0) * H, B, H);
    kam.updateMatrixWorld();
    return kam.position.distanceTo(cam.z);
  }

  // ---------------------------------------------------------------- Schleife
  const ebene = new THREE.Plane(), hilf = V(0, 0, 0), hilf2 = V(0, 0, 0), vor = V(0, 0, 0);
  const auf = V(0, 1, 0), qa = new THREE.Quaternion();
  let letzte = uhr(), schnitt = 16, nr = 0, gezeigt = -1, ruheZeit = 0;

  function schritt(jetzt) {
    const dt = Math.min(.05, Math.max(.001, jetzt - letzte)); letzte = jetzt; nr++;
    station = ruhig.matches ? zielStation : misch(station, zielStation, 1 - Math.exp(-dt * 4.2));

    // Zeiger glätten; ohne Eingabe wandert die Lampe langsam von selbst
    const still = jetzt - Z.zuletzt;
    if (!ruhig.matches && (!Z.aktiv || (mobil && still > 2.5))) Z.roh.set(.14 + Math.sin(jetzt * .5) * .42, .12 + Math.sin(jetzt * .37) * .22);
    Z.ndc.lerp(Z.roh, 1 - Math.exp(-dt * 9));
    Z.vx = (Z.roh.x - Z.alt.x) / dt; Z.vy = (Z.roh.y - Z.alt.y) / dt; Z.alt.copy(Z.roh);
    const fokus = kamera(station);

    // Lampe über den Zeiger hängen
    const tiefe = misch(2.6, -2.3, weich(-1, .75, Z.ndc.y));
    strahl.setFromCamera(Z.ndc, kam);
    ebene.setComponents(0, 0, 1, -tiefe);
    if (strahl.ray.intersectPlane(ebene, hilf)) {
      const grenze = 13.5;
      L.ziel.set(klemm(hilf.x, -grenze, grenze), cam.lampe + Z.ndc.y * .45, tiefe);
      if (B / H < 1) L.ziel.y += .6;
    }
    const k = ruhig.matches ? 60 : 34, c = ruhig.matches ? 16 : 8.4;
    vor.copy(L.v);
    hilf.copy(L.ziel).sub(L.pos).multiplyScalar(k).addScaledVector(L.v, -c); L.v.addScaledVector(hilf, dt); L.pos.addScaledVector(L.v, dt);
    // Pendel: Beschleunigung kippt den Schirm
    const ax = (L.v.x - vor.x) / dt, az = (L.v.z - vor.z) / dt, st = ruhig.matches ? 0 : 1;
    L.kv.z += (-L.kipp.z * 42 - L.kv.z * 2.6 + klemm(ax, -90, 90) * -.11 * st) * dt; L.kv.x += (-L.kipp.x * 42 - L.kv.x * 2.6 + klemm(az, -90, 90) * .11 * st) * dt;
    L.kipp.x = klemm(L.kipp.x + L.kv.x * dt, -.6, .6); L.kipp.z = klemm(L.kipp.z + L.kv.z * dt, -.6, .6);
    lampe.position.copy(L.pos); lampe.rotation.set(L.kipp.x, 0, L.kipp.z);
    hilf.set(L.pos.x - Math.sin(-L.kipp.z) * 3, 19, L.pos.z - Math.sin(L.kipp.x) * 3).sub(L.pos);
    kabel.position.copy(L.pos); kabel.scale.y = hilf.length(); kabel.quaternion.setFromUnitVectors(auf, hilf2.copy(hilf).normalize());
    L.an = strom(jetzt);
    // über hohen Dingen (Tuch) hängt die Birne nah dran, deshalb etwas gedimmt
    const kraft = 330 * (1 - .42 * (1 - klemm(Math.abs(station - 2) * 1.3, 0, 1)) * (1 - weich(1.5, 4.5, Math.abs(L.pos.x - 8.6))));
    spot.intensity = kraft * L.an; abprall.intensity = 7 * L.an; abprall.position.set(L.pos.x, .9, L.pos.z + .4);
    mat.lampe.lightMapIntensity = LICHT * (.02 + .98 * L.an); teil.birne.material.color.setRGB(1, .7, .38).multiplyScalar(.12 + 6.9 * L.an); scheinL.material.opacity = L.an;
    const nacht = misch(.22, 1, L.an > .9 ? 1 : L.an * .5 + (jetzt - aus > 2.3 ? .5 : 0));
    u.dunkel.value = misch(u.dunkel.value, nacht, 1 - Math.exp(-dt * 22));
    u.sonneKraft.value = u.dunkel.value; scheinS.material.opacity = u.dunkel.value; teil.sonne.material.color.setRGB(1, .7, .38).multiplyScalar(.2 + 3.2 * u.dunkel.value);

    // Buchstaben: Streifen kippelt sie an
    const tempo = Math.hypot(Z.vx, Z.vy);
    let zeiger = '';
    if (Z.aktiv && Z.frei && (station < .6 || station > 2.6)) {
      const t = treffer(buchstaben.map((b) => b.o));
      if (t) { zeiger = 'pointer'; if (tempo > .15) stups(byMesh.get(t.object), Math.sign(Z.vx || 1), Math.min(.34, tempo * .055)); }
    }
    let hub = 0;
    for (const b of buchstaben) {
      b.v.addScaledVector(b.k, -95 * dt); b.v.multiplyScalar(Math.exp(-dt * 4.4)); b.k.addScaledVector(b.v, dt);
      const m = b.oben ? .34 : .1; b.k.x = klemm(b.k.x, -m, m); b.k.z = klemm(b.k.z, -m, m); b.k.y = klemm(b.k.y, -.4, .4);
      b.hv -= 26 * dt; b.h += b.hv * dt; if (b.h < 0) { b.h = 0; b.hv *= -.28; }
      b.heb = b.h + Math.abs(Math.sin(b.k.z)) * b.hw + Math.abs(Math.sin(b.k.x)) * b.hd;
      if (!b.oben) hub = Math.max(hub, b.heb);
    }
    brett.y = misch(brett.y, hub, 1 - Math.exp(-dt * 40)); brett.o.position.y = brett.y0 + brett.y;
    for (const b of buchstaben) { b.o.position.y = b.y0 + b.heb + (b.oben ? brett.y : 0); b.o.rotation.set(b.k.x, b.ry + b.k.y, b.k.z); }

    // Planetenmodell: läuft langsam, die Maus dreht mit
    const nahModell = 1 - klemm(Math.abs(station - 1) * 1.6, 0, 1);
    if (Z.aktiv) modell.antrieb += Z.vx * dt * nahModell * (modell.zieh ? 5 : Z.frei ? 1.1 : .2);
    modell.antrieb *= Math.exp(-dt * 1.5);
    let gewaehlt = -1;
    if (nahModell > .3 && Z.aktiv && Z.frei) {
      let best = 34;
      kugeln.forEach((o, i) => { hilf.copy(o.position).project(kam); const d = Math.hypot((hilf.x - Z.roh.x) * B / 2, (hilf.y - Z.roh.y) * H / 2); if (d < best) { best = d; gewaehlt = i; } });
      if (gewaehlt >= 0) zeiger = 'pointer';
    }
    ruheZeit = misch(ruheZeit, gewaehlt >= 0 && !modell.zieh ? 0 : 1, 1 - Math.exp(-dt * 8));
    const w = ((ruhig.matches ? 0 : .11) + modell.antrieb) * dt * ruheZeit;
    BAHN.forEach((b, i) => {
      modell.winkel[i] += w * Math.pow(1.9 / b, 1.1);
      const l = modell.lage[i], a = modell.winkel[i] + l.a0;
      arme[i].rotation.y = modell.winkel[i];
      kugeln[i].position.set(MITTE.x + Math.cos(a) * l.r, l.y, MITTE.z - Math.sin(a) * l.r);
      kugeln[i].quaternion.copy(qa.setFromAxisAngle(auf, modell.winkel[i] * 3)).multiply(modell.eigen[i]);
    });
    radWinkel += w * 1.6; for (const q of raeder) q.o.rotation.y = q.a0 + radWinkel * q.f;
    if (gewaehlt >= 0) { hilf.copy(kugeln[gewaehlt].position); hilf.y += .3; hilf.project(kam); zeigSchild(gewaehlt, (hilf.x + 1) * B / 2, (1 - hilf.y) * H / 2 - 84); }
    else if (gezeigt >= 0) zeigSchild(-1);
    gezeigt = gewaehlt;

    // Tuch
    const nahTuch = 1 - klemm(Math.abs(station - 2) * 1.2, 0, 1);
    if (nahTuch > .1 && Z.aktiv && Z.frei) {
      const t = treffer([teil.tuch]);
      if (t) { zeiger = 'pointer'; if (tempo > .05) { hilf.set(Z.vx, Z.vy * .6, 0).applyQuaternion(kam.quaternion); tuch.wischen(teil.tuch.worldToLocal(t.point.clone()), hilf, dt * (ruhig.matches ? .35 : 1)); } }
    }
    tuch.schritt(dt);
    document.documentElement.style.cursor = zeiger;

    bild.zeichne(szene, kam, fokus, jetzt, nr);

    // Auflösung an die Grafikkarte anpassen
    schnitt = misch(schnitt, dt * 1000, .04);
    if (nr > 90 && nr % 60 === 0) {
      if (schnitt > 24 && guete > .55) { guete *= .85; groesse(); schnitt = 17; }
    }
  }
  r.compile(szene, kam);
  let laeuft = true;
  r.setAnimationLoop(() => { if (laeuft) schritt(uhr()); });
  document.addEventListener('visibilitychange', () => { laeuft = !document.hidden; letzte = uhr(); });
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); laeuft = false; document.body.classList.remove('bereit'); });
  schritt(uhr());
  return { lupfen: () => lupfen(), blende: (v) => bild.blende(v), info: () => ({ ms: schnitt, guete, station, draw: r.info.render.calls, tris: r.info.render.triangles }) };
}
