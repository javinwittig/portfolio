// Bildausgabe: weiche Schatten (PCSS) und eine Linse mit Tiefenunschärfe, Korn und Vignette.
export function weicheSchatten(THREE, [suche, proben]) {
  const c = THREE.ShaderChunk;
  if (c.shadowmap_pars_fragment.includes('kegelLinear')) return;
  const start = c.shadowmap_pars_fragment.indexOf('#if defined( SHADOWMAP_TYPE_PCF )');
  const ende = c.shadowmap_pars_fragment.indexOf('#endif', c.shadowmap_pars_fragment.indexOf('#else', c.shadowmap_pars_fragment.indexOf('SHADOWMAP_TYPE_VSM'))) + 6;
  if (start < 0 || ende < 6) throw new Error('Schatten-Shader passt nicht zur three.js-Version');
  const neu = `
    { const float N=.9, F=30.; const float G=.27;                         // Nah, Fern, Lampengröße
      float zR=kegelLinear(shadowCoord.z,N,F);
      float uvPro=1./(2.*1.804);                                         // tan(61°)
      float dreh=6.2832*fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
      float rs=1.2*G*uvPro/zR, sum=0., anz=0.;
      for(int i=0;i<${suche};i++){ vec2 o=scheibe(i,${suche}.,dreh)*rs; float d=unpackRGBAToDepth(texture2D(shadowMap,shadowCoord.xy+o));
        if(d<shadowCoord.z){ sum+=kegelLinear(d,N,F); anz+=1.; } }
      if(anz>0.){ float zB=sum/anz; float rad=clamp((zR-zB)/zB*G*uvPro/zR*1.15,.7/shadowMapSize.x,.05); shadow=0.;
        for(int i=0;i<${proben};i++) shadow+=texture2DCompare(shadowMap,shadowCoord.xy+scheibe(i,${proben}.,dreh+1.7)*rad,shadowCoord.z);
        shadow/=${proben}.; } }
  `;
  let s = c.shadowmap_pars_fragment.slice(0, start) + neu + c.shadowmap_pars_fragment.slice(ende);
  s = s.replace('float getShadow(', `float kegelLinear(float z,float n,float f){ return n*f/(f-z*(f-n)); }
  vec2 scheibe(int i,float n,float a){ float r=sqrt((float(i)+.5)/n), t=float(i)*2.399963+a; return r*vec2(cos(t),sin(t)); }
  float getShadow(`);
  c.shadowmap_pars_fragment = s;
}

export function bildpass(THREE, r, mobil) {
  const rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: mobil ? 2 : 4 });
  rt.depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType);
  const ldr = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false });
  const px = { value: new THREE.Vector2() }, vertexShader = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }';
  const tonwert = THREE.ShaderChunk.tonemapping_pars_fragment.replace(/toneMappingExposure/g, 'belichtung');
  const m = new THREE.ShaderMaterial({
    depthTest: false, depthWrite: false, toneMapped: false, vertexShader,
    defines: { PROBEN: mobil ? 18 : 40 },
    uniforms: { t: { value: rt.texture }, z: { value: rt.depthTexture }, px, nah: { value: .5 }, fern: { value: 80 }, fokus: { value: 18 }, blende: { value: 1 }, belichtung: { value: 1 } },
    fragmentShader: `
      varying vec2 vUv; uniform sampler2D t,z; uniform vec2 px; uniform float nah,fern,fokus,blende;
      ${tonwert}
      // Kantenpixel zählen zum Vordergrund, sonst zieht die Unschärfe helle Säume
      float tiefe(vec2 u){ float d=min(texture2D(z,u).x,min(min(texture2D(z,u+vec2(px.x,0.)).x,texture2D(z,u-vec2(px.x,0.)).x),min(texture2D(z,u+vec2(0.,px.y)).x,texture2D(z,u-vec2(0.,px.y)).x)));
        return nah*fern/(fern-d*(fern-nah)); }
      // Zerstreuungskreis in Bildhöhen, um den Fokus herum bleibt ein scharfer Bereich
      float kreis(float d){ float k=fokus*(1./fokus-1./d); return sign(k)*max(abs(k)-.055,0.)*blende; }
      void main(){
        float maxR=.0085, d0=tiefe(vUv), c0=clamp(kreis(d0),-maxR,maxR);
        vec3 col=texture2D(t,vUv).rgb, sum=min(col,vec3(9.)); float w=1.;
        vec2 asp=vec2(px.x/px.y,1.);
        for(int i=0;i<PROBEN;i++){
          float an=float(i)*2.399963, rad=sqrt((float(i)+.5)/float(PROBEN))*maxR;
          vec2 u=vUv+vec2(cos(an),sin(an))*rad*asp;
          float d=tiefe(u), r=abs(clamp(kreis(d),-maxR,maxR));
          if(d>d0) r=min(r,abs(c0));
          float g=smoothstep(rad-.0012,rad+.0006,r);
          sum+=min(texture2D(t,u).rgb,vec3(9.))*g; w+=g;
        }
        vec2 v=vUv-.5; col=sum/w*(1.-dot(v,v)*.62);
        vec3 k=clamp(AgXToneMapping(col),0.,1.);
        k=mix(k,k*k*(3.-2.*k),.3); float l=dot(k,vec3(.2126,.7152,.0722)); k=max(mix(vec3(l),k,1.2),0.);
        gl_FragColor=sRGBTransferOETF(vec4(k,1.));
      }`,
  });
  // Letzter Schritt: Kanten glätten (FXAA) und feines Korn
  const ende = new THREE.ShaderMaterial({
    depthTest: false, depthWrite: false, toneMapped: false, vertexShader, uniforms: { t: { value: ldr.texture }, px, saat: { value: 0 } },
    fragmentShader: `
      varying vec2 vUv; uniform sampler2D t; uniform vec2 px; uniform float saat;
      float rausch(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
      float hell(vec3 c){ return dot(c,vec3(.299,.587,.114)); }
      void main(){
        vec3 m=texture2D(t,vUv).rgb; float M=hell(m), a=hell(texture2D(t,vUv+vec2(-1.,1.)*px).rgb), b=hell(texture2D(t,vUv+px).rgb), c=hell(texture2D(t,vUv-px).rgb), d=hell(texture2D(t,vUv+vec2(1.,-1.)*px).rgb);
        float lo=min(M,min(min(a,b),min(c,d))), hi=max(M,max(max(a,b),max(c,d)));
        if(hi-lo>max(.03,hi*.09)){
          vec2 r=vec2(-((a+b)-(c+d)),(a+c)-(b+d)); float q=max((a+b+c+d)*.03125,.0078);
          r=clamp(r/(min(abs(r.x),abs(r.y))+q),-8.,8.)*px;
          vec3 A=.5*(texture2D(t,vUv+r*(1./3.-.5)).rgb+texture2D(t,vUv+r*(2./3.-.5)).rgb), B=A*.5+.25*(texture2D(t,vUv-r*.5).rgb+texture2D(t,vUv+r*.5).rgb);
          float L=hell(B); m=L<lo||L>hi?A:B;
        }
        gl_FragColor=vec4(m+(rausch(gl_FragCoord.xy+saat)-.5)*.026,1.);
      }`,
  });
  const c = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), flaeche = new THREE.PlaneGeometry(2, 2);
  const [s1, s2] = [m, ende].map((x) => { const s = new THREE.Scene(), q = new THREE.Mesh(flaeche, x); q.frustumCulled = false; s.add(q); return s; });
  let offen = .026;
  return {
    blende(v) { offen = v; },
    groesse(b, h) { rt.setSize(b, h); ldr.setSize(b, h); px.value.set(1 / b, 1 / h); },
    zeichne(szene, kam, fokus, zeit, nr) {
      const u = m.uniforms; u.nah.value = kam.near; u.fern.value = kam.far; u.fokus.value = fokus; u.blende.value = offen; u.belichtung.value = r.toneMappingExposure; ende.uniforms.saat.value = (nr % 61) * 1.37;
      r.setRenderTarget(rt); r.render(szene, kam); r.setRenderTarget(ldr); r.render(s1, c); r.setRenderTarget(null); r.render(s2, c);
    },
  };
}
