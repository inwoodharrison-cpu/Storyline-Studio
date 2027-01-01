// The universe the town hangs in: a computed HDR sky, an eroded alien landscape far below,
// and the machined deck the town is built on. No image files: every surface is worked out from noise.
import * as THREE from 'three';
import {shared} from './walkKit.js';

const rnd=s=>()=>(s=(s*16807)%2147483647)/2147483647;
const small=()=>matchMedia('(pointer:coarse)').matches;

// ---- noise ----
const hash=(x,y)=>{let h=Math.imul(x|0,374761393)+Math.imul(y|0,668265263)|0;h=Math.imul(h^(h>>>13),1274126177);return((h^(h>>>16))>>>0)/4294967295};
function noise(x,y,wrap=0){const ix=Math.floor(x),iy=Math.floor(y),fx=x-ix,fy=y-iy,u=fx*fx*(3-2*fx),v=fy*fy*(3-2*fy),w=n=>wrap?((n%wrap)+wrap)%wrap:n;
  const a=hash(w(ix),w(iy)),b=hash(w(ix+1),w(iy)),c=hash(w(ix),w(iy+1)),d=hash(w(ix+1),w(iy+1));return a+(b-a)*u+(c-a)*v+(a-b-c+d)*u*v}
const fbm=(x,y,o=5,wrap=0)=>{let s=0,a=.5,f=1;for(let i=0;i<o;i++){s+=a*noise(x*f,y*f,wrap*f);a*=.5;f*=2}return s};
const ridged=(x,y,o=5)=>{let s=0,a=.55,f=1,prev=1;for(let i=0;i<o;i++){let n=1-Math.abs(noise(x*f+i*19,y*f-i*7)*2-1);n*=n;s+=n*a*prev;prev=n;a*=.5;f*=2.07}return s};

// ---- HDR sky: nebula, three depths of stars, a ringed giant, a moon and a low sun ----
export const SUN=new THREE.Vector3(-.55,.42,.72).normalize();
const skyShader=()=>new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,fog:false,uniforms:{time:shared.time,sunD:{value:SUN}},
  vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:`uniform float time;uniform vec3 sunD;varying vec3 d;
  float h(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
  float ns(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+1.),f.x),f.y),f.z);}
  float fbm(vec3 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*ns(p);p=p*2.03+1.7;a*=.5;}return s;}
  float stars(vec3 n,float k,float keep){vec3 p=n*k,c=floor(p);float r=h(c);if(r<keep)return 0.;vec3 o=vec3(h(c+1.3),h(c+4.1),h(c+7.7))*.6+.2;float l=length(fract(p)-o);return smoothstep(.22,.0,l)*(.6+.4*sin(time*2.+r*90.))*(r-keep)/(1.-keep);}
  // a lit ball in the sky: returns colour and how much of it covers this ray
  vec4 planet(vec3 n,vec3 at,float size,vec3 a,vec3 b,float bands,float air,vec3 tint){float c=dot(n,at);if(c<0.)return vec4(0);vec3 u=normalize(cross(at,vec3(0,1,0))),v=cross(u,at);vec2 p=vec2(dot(n,u),dot(n,v))/size;float r=length(p);
    float halo=exp(-max(r-1.,0.)*9.)*step(1.,r)*air;if(r>1.)return vec4(tint*halo,halo*.8);vec3 N=vec3(p,sqrt(1.-r*r)),L=normalize(vec3(dot(sunD,u),dot(sunD,v),.35));
    float w=fbm(vec3(p*2.,1.))*.5;float s=fbm(vec3(p.x*1.4,(p.y+w*.4)*bands,3.));vec3 col=mix(a,b,smoothstep(.3,.7,s));col*=max(dot(N,L),0.)*1.15+.04;col+=tint*pow(r,6.)*.7*(.35+max(dot(N,L),0.));return vec4(col,smoothstep(1.,.992,r));}
  void main(){vec3 n=normalize(d);
    vec3 c=mix(vec3(.030,.020,.075),vec3(.004,.006,.022),smoothstep(-.1,.7,n.y));
    vec3 q=n*2.2;float w=fbm(q+fbm(q*1.7)*1.8);float cloud=smoothstep(.42,.86,w);
    c+=mix(vec3(.05,.16,.62),vec3(.55,.10,.62),fbm(n*1.3+4.))*cloud*.85;c+=vec3(1.,.38,.10)*pow(smoothstep(.55,.95,fbm(n*3.1+w)),2.)*.55*cloud;
    float lane=exp(-pow(dot(n,normalize(vec3(.35,.8,.48))),2.)*22.);c+=vec3(.16,.18,.34)*lane*fbm(n*7.);c*=1.-smoothstep(.5,.75,fbm(n*6.+w*2.))*lane*.6;
    c+=vec3(.75,.85,1.)*stars(n,90.,.965)*1.6+vec3(1.,.9,.75)*stars(n,190.,.95)*.9+vec3(.6,.7,1.)*stars(n,370.,.93)*.5*(1.+lane*2.);
    // the ringed giant: ring behind, planet, ring in front
    vec3 at=normalize(vec3(.46,.33,-.82));float size=.2;vec3 axis=normalize(vec3(.18,.92,.34));
    float den=dot(n,axis),t=dot(at,axis)/den;vec3 hit=n*t-at;float rr=length(hit)/size;float ring=t>0.?smoothstep(1.32,1.38,rr)*smoothstep(2.35,2.2,rr)*(.35+.65*ns(vec3(rr*26.,0,0)))*(1.-.8*smoothstep(.04,.0,abs(rr-1.82))):0.;
    vec4 pl=planet(n,at,size,vec3(.72,.36,.16),vec3(.95,.82,.66),7.,.7,vec3(.35,.55,1.));bool front=t<dot(n,at);
    vec3 rc=mix(vec3(.75,.6,.48),vec3(.55,.68,.95),smoothstep(1.4,2.2,rr))*(.45+.7*abs(dot(axis,sunD)));
    if(!front)c=mix(c,rc,ring*.75);c=mix(c,pl.rgb,pl.a);if(front)c=mix(c,rc,ring*.75);
    vec4 mo=planet(n,normalize(vec3(-.78,.46,-.4)),.062,vec3(.22,.24,.34),vec3(.62,.66,.78),3.,.5,vec3(.4,.7,1.));c=mix(c,mo.rgb,mo.a);
    float s=max(dot(n,sunD),0.);c+=vec3(1.,.72,.45)*(pow(s,3000.)*14.+pow(s,60.)*.6+pow(s,6.)*.12);
    c+=vec3(.08,.22,.55)*exp(-abs(n.y+.02)*11.);
    gl_FragColor=vec4(c,1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }`});
export function cosmosSky(){const m=new THREE.Mesh(new THREE.SphereGeometry(320,48,32),skyShader());m.renderOrder=-10;m.frustumCulled=false;return m}
// The same sky, prefiltered, is what lights and shines off everything.
let env=null;
export function cosmosLight(renderer){if(!env){const p=new THREE.PMREMGenerator(renderer),s=new THREE.Scene(),m=new THREE.Mesh(new THREE.SphereGeometry(10,48,32),skyShader());s.add(m);env=p.fromScene(s,0,.1,40).texture;m.geometry.dispose();m.material.dispose();p.dispose()}return env}
export const forgetCosmos=()=>{env=null};

// ---- tiling maps drawn in code: a height field becomes a normal map ----
function maps(n,paint){
  const make=srgb=>{const c=document.createElement('canvas');c.width=c.height=n;const g=c.getContext('2d'),img=g.createImageData(n,n);const t=new THREE.CanvasTexture(c);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=8;if(srgb)t.colorSpace=THREE.SRGBColorSpace;return{c,g,img,t}};
  const col=make(true),nor=make(false),orm=make(false),glo=make(true),H=new Float32Array(n*n);
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){const s=paint(x/n,y/n),i=(y*n+x)*4;H[y*n+x]=s.h;col.img.data.set([s.c[0],s.c[1],s.c[2],255],i);orm.img.data.set([255,s.r*255,s.m*255,255],i);glo.img.data.set([...(s.e||[0,0,0]),255],i)}
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){const at=(a,b)=>H[((b+n)%n)*n+(a+n)%n],dx=(at(x+1,y)-at(x-1,y))*n/90,dy=(at(x,y+1)-at(x,y-1))*n/90,l=Math.hypot(dx,dy,1);nor.img.data.set([(-dx/l*.5+.5)*255,(dy/l*.5+.5)*255,(1/l*.5+.5)*255,255],(y*n+x)*4)}
  for(const m of[col,nor,orm,glo])m.g.putImageData(m.img,0,0);
  return{map:col.t,normalMap:nor.t,orm:orm.t,emissiveMap:glo.t};
}
// Deck plating: panels of different sizes with bevelled seams, bolts, vents, brushed grain and a few live light channels.
let plate=null;
function plating(){
  if(plate)return plate;const n=small()?512:1024,R=rnd(5),panels=[];
  (function cut(x,y,w,h,k){if(k<=0||(k<3&&R()<.3)){panels.push({x,y,w,h,tone:R(),kind:R()});return}const s=.35+R()*.3;if(w>h){cut(x,y,w*s,h,k-1);cut(x+w*s,y,w*(1-s),h,k-1)}else{cut(x,y,w,h*s,k-1);cut(x,y+h*s,w,h*(1-s),k-1)}})(0,0,1,1,5);
  const grid=new Array(64*64);for(const p of panels)for(let y=Math.floor(p.y*64);y<=Math.min(63,Math.floor((p.y+p.h)*64));y++)for(let x=Math.floor(p.x*64);x<=Math.min(63,Math.floor((p.x+p.w)*64));x++)(grid[y*64+x]||=[]).push(p);
  return plate=maps(n,(u,v)=>{const p=grid[Math.floor(v*64)*64+Math.floor(u*64)].find(p=>u>=p.x&&u<p.x+p.w&&v>=p.y&&v<p.y+p.h)||panels[0];
    const ex=Math.min(u-p.x,p.x+p.w-u),ey=Math.min(v-p.y,p.y+p.h-v),e=Math.min(ex,ey),grain=fbm(u*64,v*64,4,64),brush=noise(u*512,v*24,512);
    let h=Math.min(1,e/.006)*(.7+p.tone*.12)+grain*.05,base=p.kind<.16?[72,82,112]:p.kind<.22?[205,208,218]:[132,141,166],r=.34+grain*.3+brush*.08,m=.62,glow=null;
    base=base.map(c=>c*(.86+p.tone*.24)*(.9+fbm(u*8,v*8,4,8)*.22));
    if(e<.0028){base=[26,30,46];h=0;r=.8;if(p.kind>.86){glow=[40,150,255];base=[60,160,255];r=.3}}
    const bx=ex-.018,by=ey-.018;if(bx*bx+by*by<.000034){h+=.18;base=[150,156,176];r=.25;m=.9}
    if(p.kind>.62&&p.kind<.72&&ex>.03&&ey>.03&&Math.floor(v*150)%3===0){h-=.3;base=[30,34,52];r=.7}
    if(p.kind>.72&&p.kind<.76&&ex>.025&&ey>.025){const s=Math.floor((u+v)*70)%2;if(ey<.04){base=s?[255,122,26]:[28,30,44];m=.2;r=.5}}
    return{h,c:base,r,m,e:glow}});
}
export function deckMaterial(repeat=1,tint='#ffffff'){
  const p=plating(),t=k=>{const c=p[k].clone();c.repeat.set(repeat,repeat);c.needsUpdate=true;return c},orm=t('orm');
  return new THREE.MeshStandardMaterial({color:tint,map:t('map'),normalMap:t('normalMap'),roughnessMap:orm,metalnessMap:orm,roughness:1,metalness:1,emissive:'#ffffff',emissiveMap:t('emissiveMap'),emissiveIntensity:1.6,envMapIntensity:1.25});
}

// ---- the landscape: warped noise, ridges, then rock falling and water running over it ----
function heights(N,half){
  const H=new Float32Array(N*N),cell=half*2/(N-1),R=rnd(91);
  for(let j=0;j<N;j++)for(let i=0;i<N;i++){const x=-half+i*cell,z=-half+j*cell,d=Math.hypot(x,z);const wx=x+fbm(x/90+3,z/90,4)*70,wz=z+fbm(x/90,z/90+8,4)*70;
    const out=THREE.MathUtils.smoothstep(d,120,300);H[j*N+i]=-62+fbm(wx/70,wz/70,5)*22+ridged(wx/105,wz/105,6)*(10+out*92)}
  // thermal: anything steeper than the angle rubble can rest at slides down
  const talus=cell*1.25;for(let k=0;k<18;k++)for(let j=1;j<N-1;j++)for(let i=1;i<N-1;i++){const a=j*N+i;let low=a,drop=0;for(const b of[a-1,a+1,a-N,a+N]){const d=H[a]-H[b];if(d>drop){drop=d;low=b}}if(drop>talus){const m=(drop-talus)*.35;H[a]-=m;H[low]+=m}}
  // hydraulic: drops run downhill, picking up where they are fast and leaving it where they slow
  for(let k=0,drops=small()?9000:N*N*.6;k<drops;k++){let x=1+R()*(N-3),y=1+R()*(N-3),dx=0,dy=0,speed=1,water=1,load=0;
    for(let s=0;s<40;s++){const ix=x|0,iy=y|0,fx=x-ix,fy=y-iy,a=iy*N+ix,h00=H[a],h10=H[a+1],h01=H[a+N],h11=H[a+N+1];
      const gx=(h10-h00)*(1-fy)+(h11-h01)*fy,gy=(h01-h00)*(1-fx)+(h11-h10)*fx,h=h00*(1-fx)*(1-fy)+h10*fx*(1-fy)+h01*(1-fx)*fy+h11*fx*fy;
      dx=dx*.05-gx*.95;dy=dy*.05-gy*.95;const l=Math.hypot(dx,dy);if(l<1e-6)break;x+=dx/l;y+=dy/l;if(x<1||y<1||x>=N-2||y>=N-2)break;
      const nx=x|0,ny=y|0,u=x-nx,v=y-ny,b=ny*N+nx,nh=H[b]*(1-u)*(1-v)+H[b+1]*u*(1-v)+H[b+N]*(1-u)*v+H[b+N+1]*u*v,fall=nh-h,cap=Math.max(-fall,.05)*speed*water*3;
      const put=v=>{H[a]+=v*(1-fx)*(1-fy);H[a+1]+=v*fx*(1-fy);H[a+N]+=v*(1-fx)*fy;H[a+N+1]+=v*fx*fy};
      if(load>cap||fall>0){const m=fall>0?Math.min(fall,load):(load-cap)*.25;load-=m;put(m)}else{const m=Math.min((cap-load)*.3,-fall);load+=m;put(-m)}
      speed=Math.sqrt(Math.max(0,speed*speed-fall*.6));water*=.97}}
  return{H,cell};
}
function landscape(){
  const N=small()?161:321,half=340,{H,cell}=heights(N,half),pos=new Float32Array(N*N*3),cav=new Float32Array(N*N),index=[];
  for(let j=0;j<N;j++)for(let i=0;i<N;i++){const a=j*N+i;pos.set([-half+i*cell,H[a],-half+j*cell],a*3);
    // baked shade: lower than its neighbours means tucked away
    let sum=0,c=0;for(const[u,v]of[[-4,0],[4,0],[0,-4],[0,4],[-2,-2],[2,2],[-2,2],[2,-2]]){const x=i+u,y=j+v;if(x>=0&&y>=0&&x<N&&y<N){sum+=H[y*N+x];c++}}cav[a]=THREE.MathUtils.clamp(1+(H[a]-sum/c)*.11,.35,1.15)}
  for(let j=0;j<N-1;j++)for(let i=0;i<N-1;i++){const a=j*N+i;if(Math.hypot(-half+i*cell,-half+j*cell)>half-2)continue;index.push(a,a+N,a+1,a+1,a+N,a+N+1)}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));g.setAttribute('cav',new THREE.BufferAttribute(cav,1));g.setIndex(index);g.computeVertexNormals();
  // a wrapping grain texture: height in one channel, used three ways round for detail and bumps
  const n=256,c=document.createElement('canvas');c.width=c.height=n;const x2=c.getContext('2d'),img=x2.createImageData(n,n);
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){const a=fbm(x/16,y/16,5,16),b=1-Math.abs(fbm(x/32+5,y/32,4,8)*2-1);img.data.set([a*255,b*255,noise(x/2,y/2,128)*255,255],(y*n+x)*4)}x2.putImageData(img,0,0);
  const grain=new THREE.CanvasTexture(c);grain.wrapS=grain.wrapT=THREE.RepeatWrapping;grain.anisotropy=4;
  const m=new THREE.MeshStandardMaterial({roughness:.92,metalness:.05,envMapIntensity:.7});
  m.onBeforeCompile=s=>{Object.assign(s.uniforms,{grain:{value:grain},time:shared.time});
    s.vertexShader='attribute float cav;varying float vCav;varying vec3 vW,vN;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvCav=cav;vW=(modelMatrix*vec4(position,1.)).xyz;vN=normalize(mat3(modelMatrix)*normal);');
    s.fragmentShader=`uniform sampler2D grain;uniform float time;varying float vCav;varying vec3 vW,vN;
      vec4 tri_(vec3 p,vec3 w){return texture2D(grain,p.zy)*w.x+texture2D(grain,p.xz)*w.y+texture2D(grain,p.xy)*w.z;}
      float vein_=0.,snow_=0.;
      `+s.fragmentShader
      .replace('#include <map_fragment>',`vec3 w_=pow(abs(normalize(vN)),vec3(6.));w_/=w_.x+w_.y+w_.z;vec4 a_=tri_(vW/23.,w_),b_=tri_(vW/4.7,w_),big_=texture2D(grain,vW.xz/260.);
        float slope_=1.-normalize(vN).y,high_=vW.y+(big_.r-.5)*30.;
        vec3 rock_=mix(vec3(.055,.050,.095),vec3(.17,.13,.23),smoothstep(.25,.75,a_.r));rock_=mix(rock_,vec3(.24,.14,.18),smoothstep(.5,.8,big_.g)*.6);
        rock_*=.75+.5*smoothstep(.3,.7,abs(fract(vW.y*.11+a_.r*.9)-.5)*2.);
        vec3 dust_=mix(vec3(.10,.07,.19),vec3(.23,.16,.34),b_.r);vec3 c_=mix(dust_,rock_,smoothstep(.14,.34,slope_));
        snow_=smoothstep(-6.,14.,high_)*smoothstep(.55,.25,slope_);c_=mix(c_,vec3(.55,.66,.95)*(.8+.4*b_.r),snow_);
        diffuseColor.rgb=c_*(.7+.6*b_.r)*vCav;
        vein_=pow(smoothstep(.9,1.,texture2D(grain,vW.xz/95.+a_.r*.06).g),3.)*smoothstep(-24.,-44.,vW.y)*smoothstep(.45,.15,slope_);`)
      .replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.32,snow_);')
      .replace('#include <normal_fragment_maps>',`{float h_=b_.r*.9+tri_(vW/1.6,w_).r*.35;vec3 dx_=dFdx(-vViewPosition),dy_=dFdy(-vViewPosition);vec3 r1_=cross(dy_,normal),r2_=cross(normal,dx_);float det_=dot(dx_,r1_);vec3 gr_=sign(det_)*(dFdx(h_)*r1_+dFdy(h_)*r2_);normal=normalize(abs(det_)*normal-gr_*1.5);}`)
      .replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\ntotalEmissiveRadiance+=mix(vec3(.05,.5,1.),vec3(1.,.35,.06),step(.62,big_.r))*vein_*(1.6+.7*sin(time*1.4+vW.x*.05+vW.z*.07));');};
  const mesh=new THREE.Mesh(g,m);mesh.receiveShadow=false;mesh.frustumCulled=false;
  return{mesh,at:(x,z)=>H[Math.round(THREE.MathUtils.clamp((z+half)/cell,0,N-1))*N+Math.round(THREE.MathUtils.clamp((x+half)/cell,0,N-1))]};
}
// Crystal clusters growing out of the ground, lit from inside (a stand-in for light passing through them).
function crystals(land){
  const g=new THREE.CylinderGeometry(0,1,6,6,1);g.translate(0,3,0);const R=rnd(17),n=small()?250:800;
  const m=new THREE.MeshStandardMaterial({roughness:.12,metalness:.15,flatShading:true,envMapIntensity:1.8});
  m.onBeforeCompile=s=>{s.fragmentShader=s.fragmentShader.replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\ntotalEmissiveRadiance+=vColor.rgb*(.25+pow(1.-abs(dot(normal,normalize(vViewPosition))),2.)*1.6);')};
  const mesh=new THREE.InstancedMesh(g,m,n),M=new THREE.Matrix4(),q=new THREE.Quaternion(),e=new THREE.Euler(),p=new THREE.Vector3(),sc=new THREE.Vector3(),col=new THREE.Color();
  let cx=0,cz=0,tone='#1e7bff';for(let i=0;i<n;i++){if(i%7===0){const a=R()*6.28,d=100+R()*190;cx=Math.cos(a)*d;cz=Math.sin(a)*d;tone=['#1e7bff','#1e7bff','#8a4dff','#ff7a1a','#2fd8d0'][Math.floor(R()*5)]}
    const x=cx+(R()-.5)*9,z=cz+(R()-.5)*9,s=(i%7===0?2.2:.7)+R()*1.1;M.compose(p.set(x,land.at(x,z)-.8,z),q.setFromEuler(e.set((R()-.5)*.8,R()*6,(R()-.5)*.8)),sc.set(s*.75,s*(.8+R()),s*.75));mesh.setMatrixAt(i,M);mesh.setColorAt(i,col.set(tone).multiplyScalar(.55))}
  mesh.computeBoundingSphere();mesh.frustumCulled=false;return mesh;
}
// Far-off towers and ring gates: things to steer by, each one different.
function skyline(land){
  const group=new THREE.Group(),R=rnd(53);
  const hull=new THREE.MeshStandardMaterial({color:'#6f789c',roughness:.38,metalness:.85,envMapIntensity:1.3}),dark=new THREE.MeshStandardMaterial({color:'#2a2f4c',roughness:.55,metalness:.7});
  const lit=c=>new THREE.MeshStandardMaterial({color:'#000',emissive:c,emissiveIntensity:2.6}),blue=lit('#2f9bff'),orange=lit('#ff7a1a');
  const add=(parent,geo,mat,x,y,z,rx=0,ry=0,rz=0)=>{const m=new THREE.Mesh(geo,mat);m.position.set(x,y,z);m.rotation.set(rx,ry,rz);parent.add(m);return m};
  const spin=[];
  for(let i=0;i<11;i++){const a=i/11*6.2832+.3+R()*.3,d=165+R()*105,x=Math.cos(a)*d,z=Math.sin(a)*d,base=land.at(x,z)-4,H=48+R()*62,t=new THREE.Group();t.position.set(x,base,z);group.add(t);
    const sides=[3,5,6,8,4][i%5],r=3+R()*3.5;
    // stacked, twisting, narrowing storeys with a glowing seam between each
    let y=0,k=0;while(y<H){const h=5+R()*8,s=r*(1-y/H*.6)*(.8+R()*.4);add(t,new THREE.CylinderGeometry(s*.82,s,h,sides),k%3===2?dark:hull,0,y+h/2,0,0,k*(i%2?.35:-.22));add(t,new THREE.CylinderGeometry(s*.7,s*.7,.5,sides),k%4===3?orange:blue,0,y+h+.25,0,0,k*.3);
      if(k%3===1)for(let f=0;f<sides;f+=2){const b=f/sides*6.2832;add(t,new THREE.BoxGeometry(s*1.5,.5,1),hull,Math.cos(b)*s*1.2,y+h*.5,Math.sin(b)*s*1.2,0,-b);add(t,new THREE.BoxGeometry(.6,h*1.3,.6),dark,Math.cos(b)*s*1.9,y+h*.5,Math.sin(b)*s*1.9)}
      y+=h+.6;k++}
    add(t,new THREE.CylinderGeometry(.08,.45,16,5),dark,0,y+8,0);add(t,new THREE.SphereGeometry(.55,10,8),i%2?orange:blue,0,y+16.4,0);
    // its crown is its own
    const crown=new THREE.Group();crown.position.y=y*(.72+R()*.22);t.add(crown);
    if(i%4===0){add(crown,new THREE.TorusGeometry(r*2.4,.55,8,48),hull,0,0,0,1.5708);add(crown,new THREE.TorusGeometry(r*2.4,.16,6,48),blue,0,.7,0,1.5708)}
    else if(i%4===1)for(let f=0;f<3;f++){const ring=add(crown,new THREE.TorusGeometry(r*(1.5+f*.55),.28,8,40),f===1?orange:hull,0,f*2,0,1.2+f*.35,f)}
    else if(i%4===2)for(let f=0;f<5;f++){const b=f*1.2566;add(crown,new THREE.OctahedronGeometry(1.8),f%2?blue:hull,Math.cos(b)*r*2.3,Math.sin(f*2)*3,Math.sin(b)*r*2.3).scale.y=2.4}
    else for(const s of[-1,1]){add(crown,new THREE.BoxGeometry(r*6,.6,2.2),hull,s*r*1.6,s*5,0,0,i+s,s*.18);add(crown,new THREE.BoxGeometry(r*5,.2,.3),orange,s*r*1.6,s*5+.55,0,0,i+s,s*.18)}
    spin.push([crown,(i%2?1:-1)*(.05+R()*.12)]);
  }
  // two great gates standing on the horizon
  for(const[a,d,r]of[[2.2,235,46],[5.2,250,34]]){const g=new THREE.Group();g.position.set(Math.cos(a)*d,land.at(Math.cos(a)*d,Math.sin(a)*d)+r*.7,Math.sin(a)*d);g.lookAt(0,g.position.y,0);group.add(g);
    add(g,new THREE.TorusGeometry(r,2.6,10,96),hull,0,0,0);add(g,new THREE.TorusGeometry(r-3,.45,6,96),blue,0,0,0);const inner=new THREE.Group();g.add(inner);for(let i=0;i<24;i++){const b=i/24*6.2832;add(inner,new THREE.BoxGeometry(3.4,6.5,4.6),i%4?dark:hull,Math.cos(b)*(r+2),Math.sin(b)*(r+2),0,0,0,b-1.5708);add(g,new THREE.BoxGeometry(.5,1.8,.4),orange,Math.cos(b+.13)*r,Math.sin(b+.13)*r,2.5,0,0,b-1.5708)}spin.push([inner,.03,'z'])}
  return{group,tick:t=>{for(const[o,v,axis='y']of spin)o.rotation[axis]=t*v}};
}
// Traffic: ships crossing the sky on their own lanes, trailing light.
function traffic(){
  const group=new THREE.Group(),R=rnd(29),ships=[];
  const hull=new THREE.MeshStandardMaterial({color:'#e8e6f0',roughness:.25,metalness:.8}),glow=new THREE.MeshStandardMaterial({color:'#000',emissive:'#48b4ff',emissiveIntensity:4});
  const trail=new THREE.MeshBasicMaterial({color:'#2f8fff',transparent:true,opacity:.35,blending:THREE.AdditiveBlending,depthWrite:false});
  const body=new THREE.ConeGeometry(.9,5,6);body.rotateX(1.5708);const wing=new THREE.BoxGeometry(5,.12,1.4),jet=new THREE.SphereGeometry(.42,8,6),tail=new THREE.ConeGeometry(.35,13,6,1,true);tail.rotateX(-1.5708);
  for(let i=0;i<(small()?6:16);i++){const s=new THREE.Group(),b=new THREE.Mesh(body,hull),w=new THREE.Mesh(wing,hull);w.position.z=-1;s.add(b,w);for(const x of[-1.5,1.5]){const j=new THREE.Mesh(jet,glow);j.position.set(x,0,-2);const tl=new THREE.Mesh(tail,trail);tl.position.set(x,0,-8.6);s.add(j,tl)}
    group.add(s);ships.push({s,r:105+R()*120,y:22+R()*55,v:(.035+R()*.06)*(i%2?1:-1),a:R()*6.28,k:.6+R()*.9});s.scale.setScalar(ships[i].k)}
  return{group,tick:t=>{for(const q of ships){const a=q.a+t*q.v;q.s.position.set(Math.cos(a)*q.r,q.y+Math.sin(a*3)*3,Math.sin(a)*q.r);q.s.rotation.set(0,Math.atan2(-Math.sin(a)*q.v,Math.cos(a)*q.v),-.18*Math.sign(q.v))}}};
}
export function cosmos(){
  const group=new THREE.Group(),land=landscape(),far=skyline(land),air=traffic();group.add(land.mesh,crystals(land),far.group,air.group);
  return{group,tick(t){far.tick(t);air.tick(t)}};
}

// ---- the town's deck: plated ground, a lit edge, and the machinery hanging under it ----
export function deck(R0){
  const group=new THREE.Group(),R=rnd(41);
  const add=(geo,mat,x=0,y=0,z=0,rx=0,ry=0)=>{const m=new THREE.Mesh(geo,mat);m.position.set(x,y,z);m.rotation.set(rx,ry,0);group.add(m);return m};
  const top=add(new THREE.CircleGeometry(R0,128),deckMaterial(R0/9),0,0,0,-Math.PI/2);top.receiveShadow=true;
  const hull=new THREE.MeshStandardMaterial({color:'#79819f',roughness:.4,metalness:.85}),dark=new THREE.MeshStandardMaterial({color:'#242945',roughness:.6,metalness:.7});
  const blue=new THREE.MeshStandardMaterial({color:'#000',emissive:'#2f9bff',emissiveIntensity:3}),orange=new THREE.MeshStandardMaterial({color:'#000',emissive:'#ff7a1a',emissiveIntensity:2.6});
  // stepped rim and belly, turned in one profile
  const prof=[[R0,0],[R0+2.2,-.25],[R0+2.6,-1.6],[R0+1,-2.1],[R0-1,-4.4],[R0-7,-5.2],[R0-12,-9],[R0-30,-12],[R0-36,-17],[26,-22],[16,-30],[9,-33],[0,-34]].map(([x,y])=>new THREE.Vector2(x,y));
  const belly=add(new THREE.LatheGeometry(prof.reverse(),96),dark);belly.material=dark.clone();belly.material.side=THREE.DoubleSide;
  for(const[r,y,m,t]of[[R0+.15,.02,blue,.14],[R0+2.55,-1,orange,.12],[R0-.9,-4.3,blue,.25],[R0-12,-9,orange,.3],[R0-36,-17,blue,.4],[16,-30,blue,.5]])add(new THREE.TorusGeometry(r,t,6,128),m,0,y,0,Math.PI/2);
  // ribs, tanks, pipes and aerials: one InstancedMesh per kind of part
  const kinds=[[new THREE.BoxGeometry(1.6,4.6,3.4),hull,120,(a,i)=>[R0+1.2,-3.2,1,1,1]],[new THREE.BoxGeometry(3,1.4,9),hull,72,(a,i)=>[R0-18-R()*12,-11-R()*3,.6+R(),.6+R()*1.6,1]],[new THREE.CylinderGeometry(1.5,1.5,6,10),hull,40,()=>[R0-10-R()*22,-10-R()*5,1,.6+R(),1]],[new THREE.CylinderGeometry(.08,.3,11,5),dark,90,()=>{const r=14+R()*(R0-22);return[r,r>R0-32?-14-R()*4:-27-R()*6,1,.5+R(),1]}],[new THREE.BoxGeometry(.5,.25,1.4),blue,160,()=>[R0+2.65,-1.9-R()*.1,1,1,1]]];
  const M=new THREE.Matrix4(),q=new THREE.Quaternion(),p=new THREE.Vector3(),s=new THREE.Vector3(),up=new THREE.Vector3(0,1,0);
  for(const[geo,mat,n,place]of kinds){const m=new THREE.InstancedMesh(geo,mat,n);for(let i=0;i<n;i++){const a=i/n*6.2832+R()*.02,[r,y,sx,sy,sz]=place(a,i);M.compose(p.set(Math.sin(a)*r,y,Math.cos(a)*r),q.setFromAxisAngle(up,a),s.set(sx,sy,sz));m.setMatrixAt(i,M)}m.computeBoundingSphere();group.add(m)}
  // four great lift engines holding it all up
  const jetGlow=new THREE.MeshBasicMaterial({color:'#4fb4ff',transparent:true,opacity:.3,blending:THREE.AdditiveBlending,depthWrite:false,side:THREE.DoubleSide}),plumes=[];
  for(let i=0;i<4;i++){const a=i*1.5708+.785,x=Math.sin(a)*(R0-22),z=Math.cos(a)*(R0-22);add(new THREE.CylinderGeometry(7,8.5,8,24),hull,x,-14,z);add(new THREE.CylinderGeometry(5,6.5,3,24,1,true),dark,x,-19.5,z);add(new THREE.CircleGeometry(5.6,24),blue,x,-20,z,Math.PI/2);add(new THREE.TorusGeometry(8.4,.35,8,40),orange,x,-16,z,Math.PI/2);plumes.push(add(new THREE.ConeGeometry(5,24,24,1,true),jetGlow,x,-32,z,Math.PI))}
  return{group,tick(t){plumes.forEach((m,i)=>m.scale.set(1,1+Math.sin(t*9+i)*.06+Math.sin(t*23+i*2)*.03,1))}};
}
