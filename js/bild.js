// Bildausgabe: weiche Schatten (PCSS), Kontaktschatten (SSAO), Glühen (Bloom), Tiefenunschärfe, Tonwerte, Korn.
export function weicheSchatten(THREE, [suche, proben], { nah, fern, tan, lampe }) {
  const c = THREE.ShaderChunk; if (c.shadowmap_pars_fragment.includes('kegelLinear')) return;
  const a = c.shadowmap_pars_fragment.indexOf('#if defined( SHADOWMAP_TYPE_PCF )');
  const e = c.shadowmap_pars_fragment.indexOf('#endif', c.shadowmap_pars_fragment.indexOf('#else', c.shadowmap_pars_fragment.indexOf('SHADOWMAP_TYPE_VSM'))) + 6;
  if (a < 0 || e < 6) throw new Error('Schatten-Shader passt nicht zur three.js-Version');
  const f = (x) => x.toFixed(4);
  let s = c.shadowmap_pars_fragment.slice(0, a) + `
    { const float N=${f(nah)}, F=${f(fern)}, G=${f(lampe)}; float zR=kegelLinear(shadowCoord.z,N,F), uvPro=${f(1 / (2 * tan))};
      float dreh=6.2832*fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
      float rs=.22*G*uvPro/zR, sum=0., anz=0.;
      for(int i=0;i<${suche};i++){ vec2 o=scheibe(i,${suche}.,dreh)*rs; float d=unpackRGBAToDepth(texture2D(shadowMap,shadowCoord.xy+o)); if(d<shadowCoord.z){ sum+=kegelLinear(d,N,F); anz+=1.; } }
      if(anz>0.){ float zB=sum/anz, rad=clamp((zR-zB)/zB*G*uvPro/zR,.9/shadowMapSize.x,.03); shadow=0.;
        for(int i=0;i<${proben};i++) shadow+=texture2DCompare(shadowMap,shadowCoord.xy+scheibe(i,${proben}.,dreh+1.7)*rad,shadowCoord.z); shadow/=${proben}.; } }
  ` + c.shadowmap_pars_fragment.slice(e);
  c.shadowmap_pars_fragment = s.replace('float getShadow(', `float kegelLinear(float z,float n,float f){ return n*f/(f-z*(f-n)); }
  vec2 scheibe(int i,float n,float a){ float r=sqrt((float(i)+.5)/n), t=float(i)*2.399963+a; return r*vec2(cos(t),sin(t)); }
  float getShadow(`);
}

export function bildpass(THREE, r, mobil) {
  const rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: mobil ? 2 : 4 }); rt.depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType);
  const klein = () => new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false, format: THREE.RGBAFormat }); const ao = klein(), ao2 = klein(), ldr = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false });
  const px = { value: new THREE.Vector2() }, px2 = { value: new THREE.Vector2() }, nah = { value: .5 }, fern = { value: 40 }, pro = { value: new THREE.Vector2() }, z = { value: rt.depthTexture };
  const vertexShader = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }', fest = { depthTest: false, depthWrite: false, toneMapped: false, vertexShader };
  const lin = 'uniform sampler2D z; uniform float nah,fern; float tief(vec2 u){ return nah*fern/(fern-texture2D(z,u).x*(fern-nah)); }';
  const mAO = new THREE.ShaderMaterial({ ...fest, defines: { N: mobil ? 9 : 16 }, uniforms: { z, nah, fern, pro, px }, fragmentShader: `
    varying vec2 vUv; uniform vec2 pro,px; ${lin}
    vec3 ort(vec2 u){ float d=tief(u); return vec3((u*2.-1.)*pro*d,-d); }
    void main(){ vec3 p=ort(vUv);
      vec3 l=ort(vUv-vec2(px.x,0.)),r=ort(vUv+vec2(px.x,0.)),o=ort(vUv+vec2(0.,px.y)),u=ort(vUv-vec2(0.,px.y));
      vec3 dx=abs(l.z-p.z)<abs(r.z-p.z)?p-l:r-p, dy=abs(u.z-p.z)<abs(o.z-p.z)?p-u:o-p; vec3 n=normalize(cross(dx,dy));
      float a=6.2832*fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))), R=.34, s=0.;
      for(int i=0;i<N;i++){ float t=(float(i)+.5)/float(N), w=a+float(i)*2.399963; vec2 q=vUv+vec2(cos(w),sin(w))*t*R/(p.z*-1.)/(2.*pro); vec3 v=ort(q)-p; float d=length(v);
        s+=max(0.,dot(v,n)/d-.12)*(1.-smoothstep(R*.4,R*1.3,d)); }
      gl_FragColor=vec4(vec3(clamp(1.-s/float(N)*2.1,0.,1.)),1.); }` });
  const mWeich = new THREE.ShaderMaterial({ ...fest, uniforms: { t: { value: null }, z, nah, fern, ri: { value: new THREE.Vector2() } }, fragmentShader: `
    varying vec2 vUv; uniform sampler2D t; uniform vec2 ri; ${lin}
    void main(){ float d=tief(vUv), s=0., w=0.; for(int i=-3;i<=3;i++){ vec2 u=vUv+ri*float(i); float g=exp(-float(i*i)*.12)*max(0.,1.-abs(tief(u)-d)*9.); s+=texture2D(t,u).r*g; w+=g; } gl_FragColor=vec4(vec3(s/max(w,.001)),1.); }` });
  // Glühen: helle Stellen herausziehen, in Stufen verkleinern und weich wieder hochrechnen
  const stufen = [0, 1, 2, 3, 4].map(() => new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false })), hochG = stufen.map(() => new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false }));
  const mHell = new THREE.ShaderMaterial({ ...fest, uniforms: { t: { value: null }, p: { value: new THREE.Vector2() }, erst: { value: 0 } }, fragmentShader: `
    varying vec2 vUv; uniform sampler2D t; uniform vec2 p; uniform float erst; vec3 h(vec2 u){ vec3 c=min(texture2D(t,u).rgb,vec3(14.)); if(erst>.5){ float b=max(c.r,max(c.g,c.b)); c*=smoothstep(1.05,2.2,b); c/=1.+dot(c,vec3(.3,.59,.11))*.08; } return c; }
    void main(){ gl_FragColor=vec4((h(vUv)*4.+h(vUv+p*vec2(1.,1.))+h(vUv+p*vec2(-1.,1.))+h(vUv+p*vec2(1.,-1.))+h(vUv-p))/8.,1.); }` });
  const mHoch = new THREE.ShaderMaterial({ ...fest, uniforms: { t: { value: null }, a: { value: null }, p: { value: new THREE.Vector2() }, k: { value: 1 } }, fragmentShader: `
    varying vec2 vUv; uniform sampler2D t,a; uniform vec2 p; uniform float k;
    void main(){ vec3 s=(texture2D(t,vUv+p*vec2(-2.,0.)).rgb+texture2D(t,vUv+p*vec2(2.,0.)).rgb+texture2D(t,vUv+p*vec2(0.,2.)).rgb+texture2D(t,vUv+p*vec2(0.,-2.)).rgb+2.*(texture2D(t,vUv+p).rgb+texture2D(t,vUv-p).rgb+texture2D(t,vUv+p*vec2(1.,-1.)).rgb+texture2D(t,vUv+p*vec2(-1.,1.)).rgb))/12.; gl_FragColor=vec4(texture2D(a,vUv).rgb+s*k,1.); }` });
  const m = new THREE.ShaderMaterial({ ...fest, defines: { PROBEN: mobil ? 14 : 34 }, uniforms: { t: { value: rt.texture }, ao: { value: ao.texture }, gl: { value: hochG[0].texture }, z, px, nah, fern, fokus: { value: 7 }, blende: { value: .02 }, belichtung: { value: 1 }, hinten: { value: 1 } }, fragmentShader: `
    varying vec2 vUv; uniform sampler2D t,ao,gl; uniform vec2 px; uniform float fokus,blende,belichtung,hinten; ${lin}
    float tiefe(vec2 u){ return min(tief(u),min(min(tief(u+vec2(px.x,0.)),tief(u-vec2(px.x,0.))),min(tief(u+vec2(0.,px.y)),tief(u-vec2(0.,px.y))))); }
    float kreis(float d){ float k=fokus*(1./fokus-1./d); return sign(k)*max(abs(k)-.05,0.)*blende*(d>fern*.97?hinten:1.); }
    vec3 hol(vec2 u){ return min(texture2D(t,u).rgb,vec3(9.)); }
    // Tonwerte: Khronos PBR Neutral, dazu leichter Kontrast. Hält Lackfarben sauber.
    vec3 ton(vec3 c){ float x=min(c.r,min(c.g,c.b)), o=x<.08?x-6.25*x*x:.04; c-=o; float p=max(c.r,max(c.g,c.b)); const float S=.76; if(p<S) return c; float d=1.-S, n=1.-d*d/(p+d-S); c*=n/p; float g=1.-1./(.15*(p-n)+1.); return mix(c,vec3(n),g); }
    void main(){ float R=.0075, d0=tiefe(vUv), c0=clamp(kreis(d0),-R,R); vec3 sum=hol(vUv); float w=1.; vec2 asp=vec2(px.x/px.y,1.);
      for(int i=0;i<PROBEN;i++){ float an=float(i)*2.399963, rad=sqrt((float(i)+.5)/float(PROBEN))*R; vec2 u=vUv+vec2(cos(an),sin(an))*rad*asp; float d=tiefe(u), r=abs(clamp(kreis(d),-R,R)); if(d>d0) r=min(r,abs(c0)); float g=smoothstep(rad-.0011,rad+.0005,r); sum+=hol(u)*g; w+=g; }
      vec2 v=vUv-.5; vec3 c=sum/w*mix(1.,texture2D(ao,vUv).r,.85); c=(c+texture2D(gl,vUv).rgb*.34)*(1.-dot(v,v)*.42)*belichtung;
      c=clamp(ton(c),0.,1.); c=mix(c,c*c*(3.-2.*c),.1); gl_FragColor=sRGBTransferOETF(vec4(c,1.)); }` });
  const mEnde = new THREE.ShaderMaterial({ ...fest, uniforms: { t: { value: ldr.texture }, px, saat: { value: 0 } }, fragmentShader: `
    varying vec2 vUv; uniform sampler2D t; uniform vec2 px; uniform float saat; float rausch(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); } float hell(vec3 c){ return dot(c,vec3(.299,.587,.114)); }
    void main(){ vec3 m=texture2D(t,vUv).rgb; float M=hell(m), a=hell(texture2D(t,vUv+vec2(-1.,1.)*px).rgb), b=hell(texture2D(t,vUv+px).rgb), c=hell(texture2D(t,vUv-px).rgb), d=hell(texture2D(t,vUv+vec2(1.,-1.)*px).rgb), lo=min(M,min(min(a,b),min(c,d))), hi=max(M,max(max(a,b),max(c,d)));
      if(hi-lo>max(.035,hi*.1)){ vec2 r=vec2(-((a+b)-(c+d)),(a+c)-(b+d)); float q=max((a+b+c+d)*.03125,.0078); r=clamp(r/(min(abs(r.x),abs(r.y))+q),-8.,8.)*px; vec3 A=.5*(texture2D(t,vUv+r*(1./3.-.5)).rgb+texture2D(t,vUv+r*(2./3.-.5)).rgb), B=A*.5+.25*(texture2D(t,vUv-r*.5).rgb+texture2D(t,vUv+r*.5).rgb); float L=hell(B); m=L<lo||L>hi?A:B; }
      gl_FragColor=vec4(m+(rausch(gl_FragCoord.xy+saat)-.5)*.018,1.); }` });
  const kam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), flaeche = new THREE.PlaneGeometry(2, 2); const szene = (x) => { const s = new THREE.Scene(), q = new THREE.Mesh(flaeche, x); q.frustumCulled = false; s.add(q); return s; };
  const [sAO, sW, sM, sE, sHe, sHo] = [mAO, mWeich, m, mEnde, mHell, mHoch].map(szene); const lauf = (s, ziel) => { r.setRenderTarget(ziel); r.render(s, kam); };
  return {
    unschaerfe(v, h = 1) { m.uniforms.blende.value = v; m.uniforms.hinten.value = h; }, belichtung(v) { m.uniforms.belichtung.value = v; },
    groesse(b, h) { rt.setSize(b, h); ldr.setSize(b, h); const x = b >> 1, y = h >> 1; ao.setSize(x, y); ao2.setSize(x, y); stufen.forEach((s, i) => { const f = 4 << i, u = Math.max(2, Math.round(b / f)), w = Math.max(2, Math.round(h / f)); s.setSize(u, w); hochG[i].setSize(u, w); }); px.value.set(1 / b, 1 / h); px2.value.set(1 / x, 1 / y); },
    zeichne(s, k, fokus, nr) {
      nah.value = k.near; fern.value = k.far; const t = Math.tan(k.fov * Math.PI / 360) / k.zoom; pro.value.set(t * k.aspect, t); m.uniforms.fokus.value = fokus; mEnde.uniforms.saat.value = (nr % 61) * 1.37;
      r.setRenderTarget(rt); r.render(s, k); lauf(sAO, ao); mWeich.uniforms.t.value = ao.texture; mWeich.uniforms.ri.value.set(px2.value.x, 0); lauf(sW, ao2); mWeich.uniforms.t.value = ao2.texture; mWeich.uniforms.ri.value.set(0, px2.value.y); lauf(sW, ao);
      for (let i = 0; i < stufen.length; i++) { const q = i ? stufen[i - 1] : rt; mHell.uniforms.t.value = q.texture; mHell.uniforms.p.value.set((i ? .75 : 1.2) / q.width, (i ? .75 : 1.2) / q.height); mHell.uniforms.erst.value = i ? 0 : 1; lauf(sHe, stufen[i]); }
      for (let i = stufen.length - 2; i >= 0; i--) { const q = i === stufen.length - 2 ? stufen[i + 1] : hochG[i + 1]; mHoch.uniforms.t.value = q.texture; mHoch.uniforms.a.value = stufen[i].texture; mHoch.uniforms.p.value.set(.6 / q.width, .6 / q.height); mHoch.uniforms.k.value = .92; lauf(sHo, hochG[i]); }
      lauf(sM, ldr); lauf(sE, null);
    },
  };
}
