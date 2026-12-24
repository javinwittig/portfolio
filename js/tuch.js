// Stoff als Netz aus Federn: Jeder Punkt will zurück in seine in Blender simulierte Ruhelage,
// gibt aber Bewegung an seine Nachbarn weiter. So laufen Wellen durchs Tuch, ohne dass es verrutscht.
export class Tuch {
  constructor(geo) {
    this.geo = geo;
    const uv = geo.attributes.uv, N = uv.count;
    this.n = Math.round(Math.sqrt(N)); const n = this.n;
    this.pos = geo.attributes.position; this.nor = geo.attributes.normal; this.pos.setUsage(35048); this.nor.setUsage(35048);
    this.idx = new Int32Array(n * n).fill(-1);
    for (let i = 0; i < N; i++) this.idx[Math.round(uv.getY(i) * (n - 1)) * n + Math.round(uv.getX(i) * (n - 1))] = i;
    if (this.idx.includes(-1)) throw new Error('Tuchnetz unvollständig');
    this.ruhe = new Float32Array(n * n * 3); this.d = new Float32Array(n * n * 3); this.v = new Float32Array(n * n * 3);
    this.nr = new Float32Array(n * n * 3); this.halt = new Float32Array(n * n);
    let ymax = 0;
    for (let k = 0; k < n * n; k++) for (let c = 0; c < 3; c++) { this.ruhe[k * 3 + c] = this.pos.array[this.idx[k] * 3 + c]; this.nr[k * 3 + c] = this.nor.array[this.idx[k] * 3 + c]; if (c === 1) ymax = Math.max(ymax, this.ruhe[k * 3 + 1]); }
    // Oben liegt der Stoff auf, unten auf dem Tisch; dazwischen hängt er frei
    for (let k = 0; k < n * n; k++) { const h = this.ruhe[k * 3 + 1] / ymax, flach = Math.abs(this.nr[k * 3 + 1]); this.halt[k] = 22 + 150 * Math.max(0, h - .72) + (h < .06 ? 70 : 0) + 40 * flach; }
    this.energie = 0; this.zug = null;
  }
  wischen(p, r, dt) {
    const { ruhe, d, v, n } = this, l = Math.min(Math.hypot(r.x, r.y, r.z), 9), s = l ? l / Math.hypot(r.x, r.y, r.z) : 0;
    for (let k = 0; k < n * n; k++) {
      const a = k * 3, x = ruhe[a] + d[a] - p.x, y = ruhe[a + 1] + d[a + 1] - p.y, z = ruhe[a + 2] + d[a + 2] - p.z, q = x * x + y * y + z * z;
      if (q > 1.6) continue;
      const w = Math.exp(-q * 3.2) * 26 * dt;
      v[a] += (r.x * s + this.nr[a] * l * .35) * w; v[a + 1] += (r.y * s + .15 * l) * w; v[a + 2] += (r.z * s + this.nr[a + 2] * l * .35) * w;
    }
    this.energie = 1;
  }
  zupfen(p, kraft) { this.zug = { x: p.x, y: p.y, z: p.z, t: 0, kraft }; this.energie = 1; }
  schritt(dt) {
    if (this.energie < .0004) return;
    const { ruhe, d, v, n, halt, nr } = this, h = dt / 2; let e = 0;
    for (let s = 0; s < 2; s++) {
      if (this.zug) {
        const z = this.zug; z.t += h; const f = z.t < .34 ? 58 * z.kraft : z.t < .5 ? -14 * z.kraft : 0;
        if (z.t > .5) this.zug = null;
        else for (let k = 0; k < n * n; k++) { const a = k * 3, q = (ruhe[a] - z.x) ** 2 + (ruhe[a + 1] - z.y) ** 2 + (ruhe[a + 2] - z.z) ** 2; if (q < 5) { const w = Math.exp(-q * .95) * f * h; v[a] += nr[a] * w * .5; v[a + 1] += w * .75; v[a + 2] += nr[a + 2] * w * .5; } }
      }
      const dm = Math.exp(-h * 3.1);
      for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) {
        const k = r * n + c, a = k * 3, l = c ? a - 3 : a, m = c < n - 1 ? a + 3 : a, o = r ? a - n * 3 : a, b = r < n - 1 ? a + n * 3 : a, ks = halt[k];
        for (let i = 0; i < 3; i++) { const x = d[a + i]; v[a + i] = (v[a + i] + ((d[l + i] + d[m + i] + d[o + i] + d[b + i] - 4 * x) * 620 - x * ks) * h) * dm; }
      }
      for (let k = 0; k < n * n * 3; k += 3) {
        d[k] += v[k] * h; d[k + 1] += v[k + 1] * h; d[k + 2] += v[k + 2] * h;
        // nie nach innen: Der Stoff bleibt außerhalb seiner Ruheform
        const i = d[k] * nr[k] + d[k + 1] * nr[k + 1] + d[k + 2] * nr[k + 2];
        if (i < -.05) { const w = -.05 - i; d[k] += nr[k] * w; d[k + 1] += nr[k + 1] * w; d[k + 2] += nr[k + 2] * w; const vi = v[k] * nr[k] + v[k + 1] * nr[k + 1] + v[k + 2] * nr[k + 2]; if (vi < 0) { v[k] -= nr[k] * vi; v[k + 1] -= nr[k + 1] * vi; v[k + 2] -= nr[k + 2] * vi; } }
        if (ruhe[k + 1] + d[k + 1] < .012) { d[k + 1] = .012 - ruhe[k + 1]; if (v[k + 1] < 0) v[k + 1] = 0; }
        e = Math.max(e, Math.abs(d[k]) + Math.abs(d[k + 1]) + Math.abs(d[k + 2]) + .1 * (Math.abs(v[k]) + Math.abs(v[k + 1]) + Math.abs(v[k + 2])));
      }
    }
    this.energie = this.zug ? 1 : e; this.schreiben();
  }
  schreiben() {
    const { ruhe, d, n, idx } = this, P = this.pos.array, N = this.nor.array;
    for (let k = 0; k < n * n; k++) { const i = idx[k] * 3, a = k * 3; P[i] = ruhe[a] + d[a]; P[i + 1] = ruhe[a + 1] + d[a + 1]; P[i + 2] = ruhe[a + 2] + d[a + 2]; }
    const g = (r, c) => idx[r * n + c] * 3;
    if (this.vz === undefined) this.vz = 0;
    for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) {
      const l = g(r, c ? c - 1 : c), m = g(r, c < n - 1 ? c + 1 : c), o = g(r ? r - 1 : r, c), b = g(r < n - 1 ? r + 1 : r, c);
      const ax = P[m] - P[l], ay = P[m + 1] - P[l + 1], az = P[m + 2] - P[l + 2], bx = P[b] - P[o], by = P[b + 1] - P[o + 1], bz = P[b + 2] - P[o + 2];
      let x = ay * bz - az * by, y = az * bx - ax * bz, z = ax * by - ay * bx; const q = Math.hypot(x, y, z) || 1, i = g(r, c), a = (r * n + c) * 3;
      if (!this.vz) this.vz = Math.sign(x * this.nr[a] + y * this.nr[a + 1] + z * this.nr[a + 2]) || 1;
      N[i] = x / q * this.vz; N[i + 1] = y / q * this.vz; N[i + 2] = z / q * this.vz;
    }
    this.pos.needsUpdate = this.nor.needsUpdate = true;
  }
}
