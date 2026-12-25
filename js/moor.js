// Die Landschaft: ein gerendertes Bild, das durch Tiefe, Wellen, Spiegelung und Nebel lebendig wird.
import * as THREE from 'three';
const { Vector2, Vector3: V, Vector4, Quaternion: Q, Matrix3, Matrix4: M4 } = THREE;
export const WASSER = -1.5, AUGE = new V(0, .3, 7), NEIGUNG = THREE.MathUtils.degToRad(3.6);
const TAN = Math.tan(THREE.MathUtils.degToRad(20)), SEITEN = 2.2, RQ = new Q().setFromAxisAngle(new V(1, 0, 0), NEIGUNG), ZURUECK = new Matrix3().setFromMatrix4(new M4().makeRotationFromQuaternion(RQ.clone().invert()));

const BILDORT = `uniform mat3 zurueck; vec2 bildort(vec3 d){ vec3 q=zurueck*d; return q.xy/max(.001,-q.z); } vec2 bilduv(vec2 s){ return .5+.5*s/vec2(${(TAN * SEITEN).toFixed(5)},${TAN.toFixed(5)}); }`;
const RAUSCH = `float hs(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); } float ra(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y); } float fb(vec2 p){ return ra(p)*.55+ra(p*2.1+7.3)*.28+ra(p*4.3+3.1)*.17; }`;

// Gemeinsame Werte für alles, was im Dunst steht
export const uDunst = { platteK: { value: null }, zurueck: { value: ZURUECK }, dunstAb: { value: AUGE.z - .6 } };
// Lässt ein Material im Nebel verschwinden: Die Nebelfarbe kommt aus dem unscharfen Landschaftsbild dahinter.
export function imDunst(m, satt = { value: 1 }, fell = false) {
  m.userData.satt = satt; m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, uDunst, { satt }); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vOrt;').replace('#include <project_vertex>', `#include <project_vertex>
      { vec4 o=vec4(transformed,1.);
      #ifdef USE_INSTANCING
        o=instanceMatrix*o;
      #endif
      vOrt=(modelMatrix*o).xyz; }`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vOrt; uniform sampler2D platteK; uniform float satt,dunstAb; ${BILDORT}`).replace('#include <fog_fragment>', `
      { vec3 d=vOrt-cameraPosition; float a=length(d), h=dot(gl_FragColor.rgb,vec3(.3,.59,.11)); gl_FragColor.rgb=mix(vec3(h)*vec3(1.08,.98,.86),gl_FragColor.rgb,satt);
        float n=1.-exp(-max(0.,a-dunstAb)*.062); n+=(1.-n)*exp(-max(0.,vOrt.y-(${WASSER.toFixed(2)}))*1.9)*smoothstep(1.1,5.6,a-dunstAb)*.8;
        gl_FragColor.rgb=mix(gl_FragColor.rgb,texture2D(platteK,clamp(bilduv(bildort(d)),.01,.99),4.).rgb,n); }`);
    if (fell) s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', 'float faceDirection=1.; vec3 normal=normalize(vNormal); vec3 nonPerturbedNormal=normal;');
  }; m.customProgramCacheKey = () => 'dunst' + fell; return m;
}

export function Moor(szene, { platte, platteK, karte, graeser, mobil }) {
  uDunst.platteK.value = platteK; const spiegelRT = mobil ? null : new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 2 });
  const u = { platte: { value: platte }, karte: { value: karte }, spiegel: { value: spiegelRT?.texture || null }, spiegelM: { value: new M4() }, zurueck: uDunst.zurueck, dP: { value: new V() }, kamM: { value: new Matrix3() }, kamP: { value: new V() }, pro: { value: new Vector2() }, zeit: { value: 0 }, glut: { value: 0 }, glutOrt: { value: new V() }, ringe: { value: Array.from({ length: 8 }, () => new Vector4(0, 0, 99, 0)) } };
  const flaeche = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: u, depthTest: false, depthWrite: false, defines: mobil ? {} : { SPIEGEL: 1 },
    vertexShader: 'varying vec2 vP; void main(){ vP=position.xy; gl_Position=vec4(position.xy,1.,1.); }', fragmentShader: `
    varying vec2 vP; uniform sampler2D platte,karte,spiegel; uniform mat4 spiegelM; uniform vec3 dP,kamP,glutOrt; uniform mat3 kamM; uniform vec2 pro; uniform float zeit,glut; uniform vec4 ringe[8]; ${BILDORT} ${RAUSCH}
    vec2 K(vec2 s){ return clamp(bilduv(s),.002,.998); }
    void main(){ vec3 d=normalize(kamM*vec3(vP*pro,-1.)); vec2 s0=bildort(d), off=dP.xy+dP.z*s0, s=s0;
      for(int i=0;i<4;i++){ float r=texture2D(karte,K(s)).r; s=s0+off*r*r*.125; }
      vec3 c=texture2D(platte,K(s)).rgb; float w=smoothstep(.55,.9,texture2D(karte,K(s)).g);
      if(w>0.&&d.y<-.004){ float t=(${WASSER.toFixed(2)}-kamP.y)/d.y; vec3 P=kamP+d*t; float nah=1./(1.+t*.09);
        float h=(ra(vec2(P.x*1.1+zeit*.16,P.z*2.7-zeit*.42))-.5)+.55*(ra(vec2(P.x*2.7-zeit*.22,P.z*6.3-zeit*.8))-.5);
        for(int i=0;i<8;i++){ vec4 q=ringe[i]; if(q.w>0.){ float r=length(P.xz-q.xy), v=r-q.z*.85; h+=sin(v*13.)*exp(-abs(v)*3.6)*exp(-q.z*.75)*q.w*2.6/(1.+r*.8); } }
        vec2 s2=s+vec2(h*.35,h)*.0105*nah; float ok=smoothstep(.55,.9,texture2D(karte,K(s2)).g); c=mix(c,texture2D(platte,K(s2)).rgb,ok*w); c*=1.+h*.1*nah;
        #ifdef SPIEGEL
          vec4 sp=spiegelM*vec4(P,1.); vec2 su=sp.xy/sp.w+vec2(h*.25,h)*.03*nah; vec4 re=texture2D(spiegel,su); c=mix(c,c*.35+re.rgb*.62/max(re.a,.001),re.a*.72*w);
        #endif
        if(glut>.002){ vec3 L=kamP+(glutOrt-kamP)*3.1, N=normalize(vec3(h*.10,1.,h*.34)), R=reflect(d,N), l=normalize(L-P); float g=max(0.,dot(R,l)); c+=vec3(1.,.36,.07)*glut*w*(pow(g,900.)*5.+pow(g,120.)*.5); } }
      // Nebelschwaden ziehen über das Wasser
      float ho=s.y+.063, band=exp(-pow((ho-.012)/.05,2.)), fn=smoothstep(.36,.78,fb(vec2(s0.x*3.4+zeit*.021+dP.x*.05,ho*13.-zeit*.006))); c=mix(c,vec3(.71,.55,.41),band*fn*.42); c=mix(c,vec3(.74,.58,.43),smoothstep(.45,.8,fb(vec2(s0.x*1.7-zeit*.013,s0.y*3.4+4.)))*.1);
      gl_FragColor=vec4(c,1.); }` }));
  flaeche.frustumCulled = false; flaeche.renderOrder = -100; szene.add(flaeche);

  // Unscharfe Gräser ganz vorn am Bildrand
  const uGras = { zeit: u.zeit, wind: { value: 0 } }, gras = graeser.map((t, i) => {
    const g = new THREE.PlaneGeometry(2.4, 1.85, 1, 14); g.translate(0, .925, 0); const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { ...uGras, t: { value: t }, spiegeln: { value: i ? -1 : 1 }, warm: { value: 0 } }, vertexShader: `varying vec2 vU; uniform float zeit,wind,spiegeln; void main(){ vU=vec2(spiegeln>0.?uv.x:1.-uv.x,uv.y); vec3 p=position; float b=uv.y*uv.y; p.x+=b*(sin(zeit*.7+p.x*1.3+uv.y)*.05+sin(zeit*1.9+p.x*3.)*.014+wind); gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.); }`, fragmentShader: 'varying vec2 vU; uniform sampler2D t; uniform float warm; void main(){ vec4 c=texture2D(t,vU,2.4); vec3 f=pow(c.rgb,vec3(2.2)); float h=dot(f,vec3(.3,.59,.11)); f=mix(vec3(h)*vec3(1.1,.95,.78),f,.6)*.8+vec3(.03,.018,.01); f+=vec3(1.,.34,.07)*warm*(h*1.6+.01); gl_FragColor=vec4(f,c.a*.97); }' })); m.renderOrder = 40; m.frustumCulled = false; szene.add(m); return m;
  });
  // Pollen und Staub in der Luft
  const n = mobil ? 50 : 130, po = new Float32Array(n * 3), zu = new Float32Array(n); for (let i = 0; i < n; i++) { po.set([(Math.random() - .5) * 7, Math.random() * 4 - 1.2, Math.random() * 7.5 - 3], i * 3); zu[i] = Math.random(); }
  const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.BufferAttribute(po, 3)); sg.setAttribute('zu', new THREE.BufferAttribute(zu, 1)); const uS = { zeit: u.zeit, hoehe: { value: 800 }, wind: uGras.wind }, staub = new THREE.Points(sg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: uS, vertexShader: 'attribute float zu; varying float a; uniform float zeit,hoehe,wind; void main(){ vec3 p=position; p.x+=sin(zeit*.11+zu*40.)*.5+wind*1.4; p.y=mod(p.y+1.2-zeit*(.02+zu*.035),4.)-1.2+sin(zeit*.4+zu*50.)*.06; p.z+=cos(zeit*.09+zu*30.)*.4; vec4 q=modelViewMatrix*vec4(p,1.); gl_Position=projectionMatrix*q; float d=-q.z; gl_PointSize=clamp(hoehe*(.0045+zu*.007)/d,1.,26.); a=smoothstep(.7,2.,d)*(.16+.4*fract(zu*7.))*smoothstep(-1.2,-.6,p.y)*(1.-smoothstep(2.2,2.8,p.y)); }', fragmentShader: 'varying float a; void main(){ float r=length(gl_PointCoord-.5); gl_FragColor=vec4(.95,.8,.6,a*smoothstep(.5,.1,r)); }' })); staub.frustumCulled = false; staub.renderOrder = 30; szene.add(staub);

  // Karte auch für das Programm lesbar machen: Wo ist Wasser, was steht davor?
  const leinen = document.createElement('canvas'), kb = leinen.width = karte.image.width, kh = leinen.height = karte.image.height, stift = leinen.getContext('2d', { willReadFrequently: true }); stift.drawImage(karte.image, 0, 0); const kd = stift.getImageData(0, 0, kb, kh).data, auge = AUGE.clone(), pq = new V();
  const probe = (x, y, z) => { pq.set(x, y, z).sub(auge).applyMatrix3(ZURUECK); const t = -pq.z, i = Math.round((.5 + .5 * pq.x / t / (TAN * SEITEN)) * kb), j = Math.round((.5 - .5 * pq.y / t / TAN) * kh); if (i < 0 || j < 0 || i >= kb || j >= kh) return null; const k = (j * kb + i) * 4, w = kd[k] / 255; return { davor: w > .02 && 8 / (w * w) < t - .2, wasser: kd[k + 1] > 150 }; };
  const sk = new THREE.PerspectiveCamera(), z = new V(); sk.layers.set(1); let naechster = 0;
  return {
    u, uGras,
    ring(x, z, k) { const r = u.ringe.value[naechster++ % 8]; r.set(x, z, 0, k); },
    basis(p) { auge.copy(p); uDunst.dunstAb.value = p.z - .6; },
    frei(x, z, hoch) { const u = probe(x, WASSER, z); if (!u?.wasser) return false; for (let y = WASSER + .1; y < hoch; y += .25) if (probe(x, y, z)?.davor) return false; return true; },
    groesse(b, h) { spiegelRT?.setSize(b >> 1, h >> 1); uS.hoehe.value = h; },
    // Gräser an die Bildecken stellen
    stelle(kam, p = AUGE, tiefe = 3.3) { const t = Math.tan(kam.fov * Math.PI / 360), hb = t * kam.aspect * tiefe, un = p.y - Math.tan(kam.fov * Math.PI / 360 - NEIGUNG) * tiefe, k = Math.min(.86, .42 + hb * .36); gras.forEach((g, i) => { g.scale.setScalar(k * (i ? .9 : 1)); g.position.set((i ? 1 : -1) * (hb - (i ? .28 : .12) * k), un - (i ? .34 : .5) * k, p.z - tiefe - i * .12); }); },
    tick(kam, dt, glut, glutOrt) {
      u.zeit.value += dt; for (const r of u.ringe.value) if (r.w > 0) { r.z += dt; if (r.z > 7) r.w = 0; }
      u.dP.value.copy(kam.position).sub(auge).applyMatrix3(ZURUECK); u.kamM.value.setFromMatrix4(kam.matrixWorld); u.kamP.value.copy(kam.position); const t = Math.tan(kam.fov * Math.PI / 360); u.pro.value.set(t * kam.aspect, t); u.glut.value = glut; u.glutOrt.value.copy(glutOrt); gras.forEach((g) => { g.material.uniforms.warm.value = glut * .35; });
    },
    // Gegenstände im Regen spiegeln sich im Wasser
    spiegle(r, kam, ziel) {
      if (!spiegelRT) return; const sp = (p) => { p.y = 2 * WASSER - p.y; return p; }; sk.position.copy(sp(z.copy(kam.position))); sk.up.set(0, -1, 0); sk.lookAt(sp(ziel.clone())); sk.projectionMatrix.copy(kam.projectionMatrix); sk.updateMatrixWorld(); u.spiegelM.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(sk.projectionMatrix).multiply(sk.matrixWorldInverse);
      const alt = r.shadowMap.autoUpdate; r.shadowMap.autoUpdate = false; r.setRenderTarget(spiegelRT); r.setClearColor(0, 0); r.clear(); r.render(szene, sk); r.shadowMap.autoUpdate = alt;
    },
  };
}
