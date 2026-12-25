// Der Roboterarm: Aufbau, inverse Kinematik, Finger, Glut.
import * as THREE from 'three';
const { Vector3: V, Quaternion: Q, Matrix4: M4, MathUtils: MU } = THREE;
export const L1 = 2.2, L2A = .95, L2B = .6, L2 = L2A + L2B, LH = .13, FL = [.15, .105, .088];
const KNOECHEL = [[-.108, .318], [-.036, .34], [.036, .334], [.108, .306]], X = new V(1, 0, 0), Y = new V(0, 1, 0), Z = new V(0, 0, 1);

// Lage der Fingerwurzeln in der Hand. opp: wie weit der Daumen unter die Handfläche dreht (0 bis 1)
function wurzel(f, opp, spreiz, m) {
  if (f < 4) { const [x, y] = KNOECHEL[f]; return m.makeRotationAxis(Z, -(f - 1.5) * spreiz).setPosition(x, y, 0); }
  const a = new M4().makeRotationAxis(Z, -(.95 - .33 * opp)), b = new M4().makeRotationAxis(Y, -(.75 + .85 * opp));
  return m.makeTranslation(.112, .112, .018).multiply(a).multiply(b).multiply(new M4().makeTranslation(0, .03, 0));
}
export const POSEN = {
  locker: { w: [[.34, .44, .32], [.24, .36, .28], [.26, .38, .28], [.4, .5, .34], [.12, .3, .22]], opp: .3, sp: .075 },
  offen: { w: [[.06, .2, .16], [-.02, .15, .12], [.0, .17, .13], [.09, .23, .15], [-.2, .06, .06]], opp: .35, sp: .13 },
  gruss: { w: [[-.05, .04, .03], [-.06, .03, .02], [-.05, .04, .03], [-.02, .06, .04], [-.1, .05, .05]], opp: 0, sp: .13 },
  faust: { w: [[1.3, 1.5, .9], [1.35, 1.5, .9], [1.33, 1.5, .9], [1.3, 1.5, .9], [.6, .8, .7]], opp: .9, sp: .02 },
};

export class Arm {
  constructor(arm, hand, glutstoff) {
    this.gruppe = new THREE.Group(); const g = (n, quelle, eltern, y = 0) => { const x = new THREE.Group(); x.position.y = y; for (const k of [n, n + '_glut']) if (quelle[k]) x.add(quelle[k]); eltern.add(x); return x; };
    this.stoffe = {}; for (const [q, n] of [[arm, 'oberarm'], [arm, 'unterarm'], [hand, 'rolle'], [hand, 'hand'], [hand, 'glied_1'], [hand, 'glied_2'], [hand, 'glied_3']]) { const s = this.stoffe[n] = glutstoff(); q[n + '_glut']?.traverse((o) => { if (o.isMesh) { o.material = s; o.castShadow = false; } }); }
    this.ober = g('oberarm', arm, this.gruppe); this.unter = g('unterarm', arm, this.gruppe); this.rolle = g('rolle', hand, this.unter, L2A); this.gelenk = g('gelenk', hand, this.rolle, L2B); this.hand = g('hand', hand, this.gelenk, LH);
    this.finger = [0, 1, 2, 3, 4].map(() => { const k = new THREE.Group(); k.matrixAutoUpdate = false; this.hand.add(k); let n = k; return { wurzel: k, glied: FL.map((l, i) => { const x = new THREE.Group(); for (const e of ['', '_glut']) { const t = hand['glied_' + (i + 1) + e]; if (t) x.add(t.clone()); } if (i) x.position.y = FL[i - 1]; n.add(x); n = x; return x; }) }; });
    this.pos = new V(.5, -2.4, .3); this.v = new V(); this.quat = new Q(); this.sollPos = new V(.5, .4, .3); this.sollQuat = new Q(); this.omega = 6; this.schulter = new V(.9, -5, -.4); this.pol = new V(.62, -.1, -.72).normalize();
    this.w = POSEN.locker.w.map((x) => [...x]); this.opp = .3; this.sp = .07; this.pose = POSEN.locker; this.tempoFinger = 9; this.roll = 0; this.handrolle = 0; this.schnell = 0; this.t = 0; this.alt = [new Q(), new Q()]; this.glut = 0; this.glutSoll = 0; this.grund = -1.95; this.setzeFinger();
  }
  setzeFinger() { this.finger.forEach((f, i) => { wurzel(i, this.opp, this.sp, f.wurzel.matrix); f.glied.forEach((g, k) => { g.rotation.x = this.w[i][k]; }); }); }
  // Feder zum Ziel, dann exakte Kinematik
  tick(dt) {
    this.t += dt; const o = this.omega, a = new V().subVectors(this.sollPos, this.pos).multiplyScalar(o * o).addScaledVector(this.v, -2 * o); this.v.addScaledVector(a, dt); if (this.v.length() > 9) this.v.setLength(9); this.pos.addScaledVector(this.v, dt); this.quat.slerp(this.sollQuat, 1 - Math.exp(-o * .8 * dt));
    // Die Schulter liegt immer unter dem Bildrand und zieht träge nach
    const s = this.schulter, k0 = 1 - Math.exp(-3.4 * dt); s.x += (this.pos.x * .62 + .3 - s.x) * k0; s.y += (Math.min(this.grund, this.pos.y - 3.2) - s.y) * k0; s.z += (this.pos.z * .3 - .5 - s.z) * k0;
    this.loese(dt); this.gluehe(dt);
    const k = 1 - Math.exp(-this.tempoFinger * dt), puls = this.pose === POSEN.locker || this.pose === POSEN.gruss || this.pose === POSEN.offen ? .05 : 0;
    this.w.forEach((w, f) => w.forEach((v, i) => { w[i] += (this.pose.w[f][i] + Math.sin(this.t * 1.5 + f * .9 + i * .4) * puls - v) * k; })); this.opp += (this.pose.opp - this.opp) * k; this.sp += (this.pose.sp - this.sp) * k; this.setzeFinger();
  }
  // Die Glut läuft vom Unterarm bis in die Fingerspitzen
  gluehe(dt) {
    this.glut += (this.glutSoll - this.glut) * (1 - Math.exp(-dt * (this.glutSoll > this.glut ? 2.6 : 1.7))); const flackern = 1 + .07 * Math.sin(this.t * 23) * Math.sin(this.t * 7.3) + .09 * Math.sin(this.t * 2.1);
    ['oberarm', 'unterarm', 'rolle', 'hand', 'glied_1', 'glied_2', 'glied_3'].forEach((n, i) => { this.stoffe[n].uniforms.glut.value = MU.smoothstep(this.glut * 1.65 - i * .1, 0, 1) * flackern; });
  }
  loese(dt) {
    const S = this.schulter, W = this.pos.clone().sub(new V(0, LH, 0).applyQuaternion(this.quat)), d = W.clone().sub(S); let l = d.length(); const max = L1 + L2 - .015; if (l > max) { d.multiplyScalar(max / l); l = max; W.copy(S).add(d); } if (l < .8) { d.setLength(.8); l = .8; W.copy(S).add(d); }
    // Ellbogen aus zwei Kreisen, er zeigt immer zur Seite des Pols
    const u = d.clone().divideScalar(l), a = (L1 * L1 + l * l - L2 * L2) / (2 * l), h = Math.sqrt(Math.max(0, L1 * L1 - a * a)), n = this.pol.clone().addScaledVector(u, -this.pol.dot(u)).normalize(), E = S.clone().addScaledVector(u, a).addScaledVector(n, h);
    const x = new V().crossVectors(n, u).normalize(), lage = (g, von, bis) => { const y = bis.clone().sub(von).normalize(); g.position.copy(von); g.quaternion.setFromRotationMatrix(new M4().makeBasis(x, y, new V().crossVectors(x, y))); }; lage(this.ober, S, E); lage(this.unter, E, W);
    const e = new M4().makeRotationFromQuaternion(this.unter.quaternion.clone().invert().multiply(this.quat)).elements;   // R = Ry(a) Rx(b) Ry(c)
    let b = Math.acos(MU.clamp(e[5], -1, 1)), r = Math.atan2(e[4], e[6]), c = Math.atan2(e[1], -e[9]); const nah = (p, q) => p + Math.round((q - p) / (2 * Math.PI)) * 2 * Math.PI, a1 = nah(r, this.roll), a2 = nah(r + Math.PI, this.roll);
    if (Math.abs(a2 - this.roll) < Math.abs(a1 - this.roll)) { r = a2; b = -b; c += Math.PI; } else r = a1;
    const s = Math.abs(Math.sin(b)), kk = Math.min(1, dt * 16 * MU.smoothstep(s, .02, .3) + (s > .3 ? 1 : 0)), alt = this.roll; this.roll += (r - this.roll) * kk; if (kk < 1) c += (r - this.roll) * Math.cos(b); c = nah(c, this.handrolle); this.handrolle = c;
    this.rolle.rotation.y = this.roll; this.gelenk.rotation.x = b; this.hand.rotation.y = c;
    const w = this.alt[0].angleTo(this.ober.quaternion) + this.alt[1].angleTo(this.unter.quaternion) + Math.abs(this.roll - alt) * .3; this.alt[0].copy(this.ober.quaternion); this.alt[1].copy(this.unter.quaternion); this.schnell = MU.lerp(this.schnell, w / Math.max(dt, .004) * .2 + this.v.length() * .06, .25);
    this.gruppe.updateMatrixWorld(true);
  }
  matrix(m = new M4()) { return m.copy(this.hand.matrixWorld); }      // tatsächliche Handlage
}
