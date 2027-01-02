// Three Arena maps. Blue (Director's Cut) starts in the west, orange (Final Take) in the east.
// Everything solid is a box the game can walk on, hide behind and shoot at.
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {mat} from '../walkDeck.js';
import {REAL_MAPS,buildRealMap} from './realMaps.js';

const{PI,sin,cos,min,max,abs,floor,hypot}=Math,TAU=PI*2,V=(x,y,z)=>new THREE.Vector3(x,y,z);
const BLUE='#1e7bff',ORANGE='#ff7a1a',GLOW='#46b4ff',WHITE='#f3f1ec';
const hash=(x,y)=>{const h=sin(x*127.1+y*311.7)*43758.5453;return h-floor(h)};
const noise=(x,y)=>{const xi=floor(x),yi=floor(y),xf=x-xi,yf=y-yi,u=xf*xf*(3-2*xf),v=yf*yf*(3-2*yf);return(hash(xi,yi)*(1-u)+hash(xi+1,yi)*u)*(1-v)+(hash(xi,yi+1)*(1-u)+hash(xi+1,yi+1)*u)*v};
const fbm=(x,y)=>noise(x,y)*.5+noise(x*2.1,y*2.1)*.3+noise(x*4.3,y*4.3)*.2;

export const MAPS={
  ...REAL_MAPS,
  town:{name:'Reel Town',say:'Two houses, one street, no hiding',x:27,z:18,sky:{zen:[.03,.07,.22],hor:[.55,.3,.36],neb:[.7,.25,.12],neb2:[.08,.25,.75],sun:[-.55,.42,.5],sunCol:[1,.78,.55]},sunLight:'#ffd2a1',fill:'#6f8fff'},
  reactor:{name:'Reactor',say:'Hold the core, watch the towers',x:31,z:21,sky:{zen:[.008,.015,.06],hor:[.07,.2,.4],neb:[.05,.4,.7],neb2:[.35,.08,.6],sun:[.4,.62,.55],sunCol:[.75,.85,1]},sunLight:'#cfe0ff',fill:'#ff8a4a'},
  skydock:{name:'Skydock',say:'Long sight lines and a long way down',x:33,z:19,sky:{zen:[.06,.16,.45],hor:[.95,.62,.4],neb:[.9,.45,.25],neb2:[.25,.4,.8],sun:[.65,.35,-.4],sunCol:[1,.86,.62]},sunLight:'#ffe0b0',fill:'#7aa8ff'},
};

// A high-range sky built from noise, used both to light the map and to stand behind it.
function sky(s){
  const W=1024,H=512,d=new Float32Array(W*H*4),sun=V(...s.sun).normalize();
  for(let y=0;y<H;y++){const lat=(y/(H-1)-.5)*PI,cl=cos(lat),sl=sin(lat),up=max(0,sl),hor=Math.pow(1-min(1,abs(sl)),3);
    for(let x=0;x<W;x++){const lon=x/W*TAU,dx=cos(lon)*cl,dz=sin(lon)*cl,n=fbm(dx*2.6+sl*1.7+9,dz*2.6-sl*3+4),m=fbm(dx*3.4-sl*4+31,dz*3.4+17),a=max(0,n-.46)*1.8,b=max(0,m-.52)*2,
      star=up>.15&&hash(x*.91,y*1.37)>.997?hash(x,y)*2:0,dt=max(0,dx*sun.x+sl*sun.y+dz*sun.z),light=Math.pow(dt,1400)*40+Math.pow(dt,24)*.7,ground=sl<0?max(.25,1+sl*1.6):1,i=(y*W+x)*4;
      for(let c=0;c<3;c++)d[i+c]=(s.zen[c]+(s.hor[c]-s.zen[c])*hor+s.neb[c]*a+s.neb2[c]*b+star+light*s.sunCol[c])*ground;d[i+3]=1}}
  const t=new THREE.DataTexture(d,W,H,THREE.RGBAFormat,THREE.FloatType);t.mapping=THREE.EquirectangularReflectionMapping;t.minFilter=t.magFilter=THREE.LinearFilter;t.needsUpdate=true;return t
}
// Deck plating: plates with seams, wear and grit, as colour, roughness and normal maps.
function plating(tint,pw,ph,metres){
  const N=1024,make=()=>{const c=document.createElement('canvas');c.width=c.height=N;return c},col=make(),rou=make(),nor=make(),H=new Float32Array(N*N),a=col.getContext('2d').createImageData(N,N),r=rou.getContext('2d').createImageData(N,N),cols=Math.round(metres/pw),rows=Math.round(metres/ph);
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){const v=y/N*rows,row=floor(v),u=x/N*cols+(row%2)*.5,cx=floor(u),fu=u-cx,fv=v-row,edge=min(min(fu,1-fu)*pw,min(fv,1-fv)*ph),seam=edge<.018,bev=min(1,max(0,(edge-.018)/.04)),id=hash(cx%cols,row),g=fbm(x/N*metres*22,y/N*metres*22),wear=max(0,fbm(x/N*metres*1.4,y/N*metres*1.4)-.48)*2,
    stud=hash(cx%cols+5,row)>.72&&fu>.12&&fu<.88&&fv>.18&&fv<.82&&((fu*pw/.11)%1-.5)**2+((fv*ph/.11)%1-.5)**2<.07,i=y*N+x,k=i*4,t=(id-.5)*.2+(g-.5)*.34-wear*.14+(stud?.1:0);
    H[i]=bev*.8+g*.16+(stud?.35:0)-max(0,noise(x/N*metres*60+y*.31,y/N*metres*3)-.82)*1.4;
    for(let c=0;c<3;c++)a.data[k+c]=seam?tint[c]*.28:max(0,min(255,tint[c]*(1+t)));a.data[k+3]=255;const ro=seam?.92:.3+id*.2+wear*.34+(g-.5)*.16-(stud?.1:0);r.data[k]=r.data[k+1]=r.data[k+2]=max(0,min(255,ro*255));r.data[k+3]=255}
  col.getContext('2d').putImageData(a,0,0);rou.getContext('2d').putImageData(r,0,0);
  const n=nor.getContext('2d').createImageData(N,N),at=(x,y)=>H[((y+N)%N)*N+(x+N)%N];
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){const dx=(at(x+1,y)-at(x-1,y))*2.6,dy=(at(x,y+1)-at(x,y-1))*2.6,l=hypot(dx,dy,1),k=(y*N+x)*4;n.data[k]=(-dx/l*.5+.5)*255;n.data[k+1]=(dy/l*.5+.5)*255;n.data[k+2]=(1/l*.5+.5)*255;n.data[k+3]=255}
  nor.getContext('2d').putImageData(n,0,0);
  const tex=(c,srgb)=>{const t=new THREE.CanvasTexture(c);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=16;if(srgb)t.colorSpace=THREE.SRGBColorSpace;return t};
  return{map:tex(col,true),roughnessMap:tex(rou),normalMap:tex(nor)}
}
const sss=(m,color,k)=>{m.onBeforeCompile=s=>{s.uniforms.sC={value:new THREE.Color(color)};s.uniforms.sK={value:k};s.fragmentShader='uniform vec3 sC;uniform float sK;\n'+s.fragmentShader.replace('#include <opaque_fragment>','float rim=pow(1.-abs(dot(normalize(normal),normalize(vViewPosition))),2.);outgoingLight+=sC*(rim*1.1+.1)*sK;\n#include <opaque_fragment>')};m.customProgramCacheKey=()=>'sss';return m};
const dot=()=>{const c=document.createElement('canvas');c.width=c.height=64;const g=c.getContext('2d'),r=g.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,'#fff');r.addColorStop(.4,'rgba(255,255,255,.5)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,64,64);return new THREE.CanvasTexture(c)};
function sign(lines,color,w=4,h=1.4){const c=document.createElement('canvas');c.width=512;c.height=Math.round(512*h/w);const g=c.getContext('2d');g.fillStyle='#070b1c';g.fillRect(0,0,c.width,c.height);g.strokeStyle=color;g.lineWidth=10;g.strokeRect(12,12,c.width-24,c.height-24);
  g.fillStyle=color;g.textAlign='center';g.textBaseline='middle';lines.forEach((l,i)=>{g.font=(i?'600 ':'800 ')+Math.round(c.height*(i?.16:.34))+'px "Mona Sans Variable",system-ui';g.fillText(l,c.width/2,c.height*(lines.length>1?i?.72:.4:.52))});
  for(let y=0;y<c.height;y+=5){g.fillStyle='rgba(0,0,0,.22)';g.fillRect(0,y,c.width,2)}const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;return new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({map:t,color:new THREE.Color(1.5,1.5,1.5)}))}

export function buildArenaMap(key){
  if(MAPS[key].real)return buildRealMap(key);
  const def=MAPS[key],group=new THREE.Group(),boxes=[],pads=[],ticks=[],perches=[],voids=[],DOT=dot();
  const env=sky(def.sky);
  const M={white:mat('paint',WHITE,{repeat:3.4,coat:.6,bump:.5}),pearl:mat('paint','#cfd4e8',{repeat:2.8,metal:.25,coat:.9,bump:.6}),dark:mat('brushed','#323a5c',{metal:.7}),steel:mat('brushed','#9aa5c0',{metal:.9}),brass:mat('brass','#d7a854',{metal:1}),
    blue:mat('paint',BLUE,{coat:1,bump:.7}),orange:mat('paint',ORANGE,{coat:1,bump:.7}),navy:mat('paint','#1b2250',{repeat:1.4,coat:.8,bump:.8}),wood:mat('wood','#a9703f',{repeat:1}),leather:mat('leather','#7d3f28',{repeat:1}),weaveB:mat('weave','#2456b8',{repeat:2,bump:1.5}),weaveO:mat('weave','#c75a12',{repeat:2,bump:1.5}),
    glass:new THREE.MeshPhysicalMaterial({color:'#a9d8ff',roughness:.05,transparent:true,opacity:.24,clearcoat:1,envMapIntensity:2,depthWrite:false,side:THREE.DoubleSide})};
  const lit=(c,k=2.6)=>M['l'+c+k]||(M['l'+c+k]=new THREE.MeshStandardMaterial({color:'#05070d',emissive:c,emissiveIntensity:k,roughness:.3}));
  const mesh=(geo,m,x,y,z,to=group)=>{const o=new THREE.Mesh(geo,m);o.position.set(x,y,z);o.castShadow=!m.transparent;o.receiveShadow=true;to.add(o);return o};
  // Scale a box's texture by its size so the grain is the same everywhere.
  const boxGeo=(w,h,d,r)=>{const g=new RoundedBoxGeometry(w,h,d,2,min(r,w/2.05,h/2.05,d/2.05)),p=g.attributes.position,n=g.attributes.normal,uv=g.attributes.uv;for(let i=0;i<uv.count;i++){const ax=abs(n.getX(i)),ay=abs(n.getY(i)),az=abs(n.getZ(i));uv.setXY(i,(ax>ay&&ax>az?p.getZ(i):p.getX(i))*.5,(ay>ax&&ay>az?p.getZ(i):p.getY(i))*.5)}return g};
  const solid=(x,y,z,w,h,d,o={})=>{const b={x0:x-w/2,x1:x+w/2,y0:y,y1:y+h,z0:z-d/2,z1:z+d/2,...o};boxes.push(b);return b};
  // A visible, solid block. x and z are its middle, y its base.
  const block=(m,x,y,z,w,h,d,{r=.06,ghost=false,to,...o}={})=>{const me=mesh(boxGeo(w,h,d,r),m,x,y+h/2,z,to);if(!ghost)solid(x,y,z,w,h,d,o);return me};
  const deco=(m,x,y,z,w,h,d,r=.03,to)=>block(m,x,y,z,w,h,d,{r,ghost:true,to});
  const cyl=(m,x,y,z,rt,rb,h,seg=32,to)=>mesh(new THREE.CylinderGeometry(rt,rb,h,seg),m,x,y+h/2,z,to);
  const tor=(m,x,y,z,r,t,rx=PI/2,to)=>{const o=mesh(new THREE.TorusGeometry(r,t,10,64),m,x,y,z,to);o.rotation.x=rx;o.castShadow=false;return o};
  const motes=(n,color,size,x,y,z,w,h,d,speed=.06)=>{const pos=new Float32Array(n*3),g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));const p=new THREE.Points(g,new THREE.PointsMaterial({color,size,map:DOT,transparent:true,opacity:.8,depthWrite:false,blending:THREE.AdditiveBlending}));p.frustumCulled=false;group.add(p);
    ticks.push(t=>{for(let i=0;i<n;i++){const u=(hash(i,2)+t*speed*(.5+hash(i,4)))%1;pos[i*3]=x+(hash(i,1)-.5)*w+sin(t*.5+i)*.2;pos[i*3+1]=y+u*h;pos[i*3+2]=z+(hash(i,3)-.5)*d+cos(t*.4+i)*.2}g.attributes.position.needsUpdate=true})};
  // Volumetric light: a soft cone with drifting dust in it.
  const beam=(color,x,y,z,rt,rb,h,k=.4)=>{const m=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,uniforms:{c:{value:new THREE.Color(color)},k:{value:k},time:{value:0},h:{value:h}},
      vertexShader:'varying vec3 n,v,p;void main(){p=position;vec4 mv=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);v=-mv.xyz;gl_Position=projectionMatrix*mv;}',
      fragmentShader:'uniform vec3 c;uniform float k,time,h;varying vec3 n,v,p;float r(vec2 q){return fract(sin(dot(q,vec2(12.9,78.2)))*43758.5);}float ns(vec2 q){vec2 i=floor(q),f=fract(q);f=f*f*(3.-2.*f);return mix(mix(r(i),r(i+vec2(1,0)),f.x),mix(r(i+vec2(0,1)),r(i+1.),f.x),f.y);}void main(){float f=pow(abs(dot(normalize(n),normalize(v))),2.4),u=p.y/h+.5,d=.6+.4*ns(vec2(atan(p.z,p.x)*6.,p.y*1.6-time*.7));gl_FragColor=vec4(c*f*d*k*pow(1.-u,1.4),1.);}'});
    const o=mesh(new THREE.CylinderGeometry(rt,rb,h,32,1,true),m,x,y+h/2,z);o.castShadow=o.receiveShadow=false;o.renderOrder=3;o.userData.noHit=true;ticks.push(t=>m.uniforms.time.value=t);return o};
  // A launch pad: step on it and fly. This is where trickshots start.
  const pad=(x,z,vy,vx=0,vz=0,y=0)=>{cyl(M.dark,x,y,z,1.05,1.15,.14,32);const r=tor(lit(GLOW,4),x,y+.16,z,.82,.05),r2=tor(lit(ORANGE,3),x,y+.17,z,.5,.035);beam(GLOW,x,y+.15,z,.85,.85,3.4,.35);motes(30,GLOW,.09,x,y+.2,z,1.4,3,1.4,.4);ticks.push(t=>{r.scale.setScalar(1+sin(t*5)*.06);r2.position.y=y+.2+(t*1.4%1)*.9});pads.push({x,z,y,r:1,vy,vx,vz})};
  // Steps you can run up.
  const stairs=(x,z,dx,dz,h,width=2,m=M.dark)=>{const n=Math.ceil(h/.3);for(let i=0;i<n;i++){const y=h*(i+1)/n,px=x+dx*i*.42,pz=z+dz*i*.42;block(m,px,0,pz,dz?width:.44,y,dx?width:.44,{r:.02,stair:true});deco(lit(GLOW,1.4),px-dx*.21,y-.02,pz-dz*.21,dz?width:.03,.025,dx?width:.03,.005)}};
  // A lookout: deck on four legs with a low wall, marked as a trickshot spot.
  const tower=(x,z,h,color,padDir)=>{for(const sx of[-1,1])for(const sz of[-1,1]){block(M.steel,x+sx*1.35,0,z+sz*1.35,.24,h,.24,{r:.05});tor(M.brass,x+sx*1.35,h*.55,z+sz*1.35,.18,.03)}
    block(M.dark,x,h,z,3.4,.28,3.4,{r:.08});deco(lit(color,3),x,h+.02,z,3.48,.06,3.48,.02);for(const[ox,oz,w,d]of[[0,-1.62,3.4,.14],[0,1.62,3.4,.14],[-1.62,0,.14,3.4],[1.62,0,.14,3.4]]){if(padDir&&((ox&&Math.sign(ox)===padDir[0])||(oz&&Math.sign(oz)===padDir[1])))continue;block(M.white,x+ox,h+.28,z+oz,w,.62,d,{r:.05})}
    beam(color,x,h+.3,z,.2,1.4,5,.14);const sg=sign(['Trick spot'],color,1.8,.42);sg.position.set(x,h-.28,z+(z>0?-1.75:1.75));sg.rotation.y=z>0?PI:0;group.add(sg);perches.push({x,y:h+.28,z});
    if(padDir)pad(x+padDir[0]*3.1,z+padDir[1]*3.1,Math.sqrt(2*22*(h+1.5)),-padDir[0]*3.4,-padDir[1]*3.4)};
  // Crystal trees: light soaks through them.
  const crystal=(x,z,h,color)=>{cyl(M.dark,x,0,z,.5,.6,.35,8);const m=sss(new THREE.MeshPhysicalMaterial({color,roughness:.08,clearcoat:1,flatShading:true,transmission:0}),color,.55);for(let i=0;i<5;i++){const hh=h*(i?.35+hash(i,x)*.4:1),a=i*1.7,o=mesh(new THREE.ConeGeometry(i?.16:.28,hh,5),m,x+(i?cos(a)*.28:0),.3+hh/2,z+(i?sin(a)*.28:0));o.rotation.set(i?sin(a)*.3:0,a,i?-cos(a)*.3:0)}solid(x,0,z,.7,h*.8,.7)};
  const barrier=(x,z,w,d,color)=>{block(M.white,x,0,z,w,1.05,d,{r:.14});deco(lit(color,2.6),x,.82,z,w+.02,.06,d+.02,.01);deco(M.dark,x,1.05,z,w*.94,.07,d*.8,.02);for(const s of[-1,1])deco(M.brass,x+(w>d?s*w*.42:0),.25,z+(w>d?0:s*d*.42),w>d?.14:w+.04,.4,w>d?d+.04:.14,.02)};
  const crate=(x,z,s=1.1,y=0,m=M.wood)=>{block(m,x,y,z,s,s,s,{r:.05});for(const h of[.16,.84])deco(M.brass,x,y+s*h-.035,z,s+.04,.07,s+.04,.01);deco(lit(GLOW,1.6),x,y+s*.5-.02,z,s+.012,.04,s*.4,.004)};
  // A hover transport, parked.
  const truck=(x,z,body,trim,len=7)=>{block(body,x,.5,z,len,2,2.6,{r:.55});block(M.dark,x,.25,z,len*.9,.3,2.2,{r:.1});deco(M.white,x,2.5,z,len*.72,.14,2.2,.06);for(const s of[-1,1]){deco(M.glass,x,1.5,z+s*1.31,len*.7,.6,.02,.01);deco(lit(trim,3),x,1.05,z+s*1.31,len*.94,.07,.02,.005);deco(lit(GLOW,3),x,.16,z+s*.9,len*.8,.05,.18,.02);
      for(const e of[-1,1]){const w=cyl(M.steel,x+e*len*.34,.18,z+s*1.18,.42,.42,.34,24);w.rotation.x=PI/2;w.position.set(x+e*len*.34,.5,z+s*1.2);tor(lit(trim,3),x+e*len*.34,.5,z+s*1.39,.28,.03,0)}}
    deco(lit('#fff2d0',4),x+len/2+.01,.95,z,.03,.16,1.6,.01);deco(lit('#ff3030',4),x-len/2-.01,.95,z,.03,.16,1.6,.01);motes(20,trim,.12,x,0,z,len,.5,2.6,.5)};
  const lamp=(x,z,color)=>{cyl(M.steel,x,0,z,.07,.11,4.4,12);tor(M.brass,x,.5,z,.13,.03);mesh(new THREE.SphereGeometry(.22,20,14),lit(color,5),x,4.55,z);tor(M.white,x,4.55,z,.34,.028,PI/2.3);beam(color,x,.05,z,.18,1.5,4.4,.16);solid(x,0,z,.25,4.4,.25)};

  // ----- the ground, and the edge of the world -----
  const floorTex=plating(key==='town'?[74,82,116]:key==='reactor'?[54,66,104]:[112,108,122],1.6,.8,8);
  const floorMat=new THREE.MeshPhysicalMaterial({...floorTex,metalness:.55,roughness:1,clearcoat:.45,clearcoatRoughness:.18,envMapIntensity:.9});floorMat.normalScale.set(.9,.9);
  const slab=(x0,x1,z0,z1)=>{const w=x1-x0,d=z1-z0,g=new THREE.BoxGeometry(w,.6,d),uv=g.attributes.uv,p=g.attributes.position;for(let i=0;i<uv.count;i++)uv.setXY(i,(p.getX(i)+(x0+x1)/2)/8,(p.getZ(i)+(z0+z1)/2+p.getY(i))/8);const o=mesh(g,floorMat,(x0+x1)/2,-.3,(z0+z1)/2);o.castShadow=false;
    deco(M.dark,(x0+x1)/2,-1.5,(z0+z1)/2,w*.96,.9,d*.94,.3);deco(lit(GLOW,2.4),(x0+x1)/2,-.72,(z0+z1)/2,w+.06,.08,d+.06,.02)};
  const X=def.x,Z=def.z;
  if(key==='skydock'){slab(-X,-3.5,-Z,Z);slab(3.5,X,-Z,Z);for(const z of[-12,0,12]){slab(-3.5,3.5,z-1.9,z+1.9);for(const s of[-1,1]){deco(lit(ORANGE,2.6),0,.005,z+s*1.82,7,.02,.08,.005)}}voids.push({x0:-3.5,x1:3.5,z0:-Z,z1:-13.9},{x0:-3.5,x1:3.5,z0:-10.1,z1:-1.9},{x0:-3.5,x1:3.5,z0:1.9,z1:10.1},{x0:-3.5,x1:3.5,z0:13.9,z1:Z})}
  else slab(-X,X,-Z,Z);
  // The force fence: you can see out, nothing gets in.
  {const m=new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,blending:THREE.AdditiveBlending,uniforms:{time:{value:0}},vertexShader:'varying vec3 w;varying vec2 u;void main(){u=uv;vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}',
      fragmentShader:'uniform float time;varying vec3 w;varying vec2 u;void main(){vec2 p=vec2(w.x+w.z,w.y)*1.7,r=vec2(1.,1.732),a=mod(p,r)-r*.5,b=mod(p-r*.5,r)-r*.5,g=abs(dot(a,a)<dot(b,b)?a:b);float line=smoothstep(.45,.5,max(dot(g,r*.5),g.x));float sweep=pow(fract((w.x+w.z)*.03-time*.12),8.);gl_FragColor=vec4(vec3(.15,.5,1.)*(line*.22+sweep*.3)*(1.-u.y),1.);}'});ticks.push(t=>m.uniforms.time.value=t);
    for(const[x,z,ry,len]of[[0,-Z,0,X*2],[0,Z,0,X*2],[-X,0,PI/2,Z*2],[X,0,PI/2,Z*2]]){const o=mesh(new THREE.PlaneGeometry(len,3.6),m,x,1.8,z);o.rotation.y=ry;o.castShadow=o.receiveShadow=false;o.userData.noHit=true;deco(M.dark,x,0,z,ry?.3:len,.22,ry?len:.3,.05);deco(lit(x<-1?BLUE:x>1?ORANGE:GLOW,2.6),x,.22,z,ry?.08:len,.05,ry?len:.08,.01)}
    for(let i=0;i<=8;i++)for(const s of[-1,1]){const x=-X+i*X/4,h=4.2+hash(i,s+3)*2;cyl(M.white,x,0,s*(Z+.25),.12,.3,h,6);mesh(new THREE.OctahedronGeometry(.3),lit(x<-1?BLUE:x>1?ORANGE:GLOW,4),x,h+.3,s*(Z+.25))}}
  // The city beyond: towers at every distance, each its own shape.
  for(let i=0;i<90;i++){const a=hash(i,71)*TAU,r=52+hash(i,72)*70,h=8+Math.pow(hash(i,73),2)*46,w=2+hash(i,74)*4,x=cos(a)*r*1.25,z=sin(a)*r,s=(hash(i,75)*3)|0,base=-22;
    const m=M['win'+(i%4)]||(M['win'+(i%4)]=(()=>{const c=document.createElement('canvas');c.width=c.height=128;const g=c.getContext('2d');g.fillStyle='#000';g.fillRect(0,0,128,128);for(let y=0;y<16;y++)for(let x=0;x<8;x++)if(hash(x+i,y)>.55){g.fillStyle=[GLOW,ORANGE,'#b79bff','#fff1d0'][i%4];g.globalAlpha=.4+hash(x,y+i)*.6;g.fillRect(x*16+3,y*8+2,10,3)}const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return new THREE.MeshStandardMaterial({color:'#232a4c',roughness:.25,metalness:.7,emissive:'#ffffff',emissiveMap:t,emissiveIntensity:1.6})})());
    const o=mesh(s===0?new THREE.CylinderGeometry(w*.4,w*.7,h+22,8):s===1?new THREE.BoxGeometry(w,h+22,w*.7):new THREE.CylinderGeometry(w*.6,w*.35,h+22,5),m,x,base+(h+22)/2,z);o.rotation.y=a*3;o.castShadow=false;
    if(i%3===0){const ring=tor(lit(i%2?ORANGE:GLOW,2.6),x,h*.8,z,w*.9,.16);ring.receiveShadow=false}}
  motes(260,'#9fd0ff',.08,0,.2,0,X*2,7,Z*2,.025);
  // Traffic overhead.
  {const cars=[...Array(16)].map((_,i)=>{const g=new THREE.Group();group.add(g);mesh(boxGeo(2.2,.5,1,.25),i%3?M.white:M.orange,0,0,0,g);mesh(boxGeo(.9,.4,.8,.18),M.glass,.2,.3,0,g);mesh(boxGeo(.1,.16,.8,.04),lit(i%2?GLOW:ORANGE,6),-1.15,0,0,g);return{g,r:40+hash(i,81)*26,y:9+hash(i,82)*14,v:(i%2?1:-1)*(.05+hash(i,83)*.08),a:hash(i,84)*TAU}});
    ticks.push(t=>{for(const c of cars){const a=c.a+t*c.v;c.g.position.set(cos(a)*c.r*1.3,c.y,sin(a)*c.r);c.g.rotation.y=-a-(c.v>0?PI/2:-PI/2)}})}

  const spawns=[[],[]];for(let i=0;i<6;i++){const z=(i-2.5)*(Z*1.5/6);spawns[0].push({x:-X+2.5,z,yaw:-PI/2});spawns[1].push({x:X-2.5,z:-z,yaw:PI/2})}
  for(const s of[0,1])for(const p of spawns[s]){cyl(M.dark,p.x,0,p.z,.75,.85,.05,6);tor(lit(s?ORANGE:BLUE,3),p.x,.07,p.z,.62,.03)}

  ({town(){
      // The street down the middle.
      deco(mat('leather','#1b1f36',{repeat:1,coat:.5}),0,.001,0,10,.012,Z*2-.4,.004);for(let z=-Z+2;z<Z-1;z+=3)deco(lit('#ffd21f',2),0,.014,z,.16,.006,1.4,.002);for(const s of[-1,1])deco(lit(GLOW,2.2),s*5,.012,0,.09,.008,Z*2-.6,.002);
      // Two homes. West is a rounded pod in blue; east is a slant-roofed studio in orange.
      for(const s of[-1,1]){const blue=s<0,c=blue?BLUE:ORANGE,body=blue?M.white:M.navy,accent=blue?M.blue:M.orange,cx=s*13.5,front=cx-s*4.2,back=cx+s*4.2,H=3.1;
        // front wall with a door and a wide window upstairs
        for(const z of[-3.6,3.6])block(body,front,0,z,.4,H,3.2,{r:.12});block(body,front,2.35,0,.4,.75,4,{r:.08});
        for(const z of[-4.9,4.9]){block(body,back,0,z,.4,H,.6,{r:.1})}block(body,back,0,0,.4,H,3,{r:.1});
        for(const z of[-5.2,5.2]){block(body,cx-s*2.5,0,z,3.4,H,.4,{r:.1});block(body,cx+s*3,0,z,2.4,H,.4,{r:.1});block(accent,cx,2.3,z,2.6,.8,.4,{r:.08})}
        // upper floor, its window to the street, and stairs up the back garden
        // a timber ceiling with beams and recessed lamps
        deco(M.wood,cx,H-.04,0,8.4,.04,10.4,.01);for(const z of[-3.4,0,3.4])deco(M.dark,cx,H-.2,z,8.4,.16,.24,.04);for(const z of[-1.7,1.7])for(const ox of[-2,2]){deco(M.brass,cx+ox,H-.07,z,.7,.04,.7,.02);deco(lit('#ffe6bc',2.2),cx+ox,H-.085,z,.5,.03,.5,.01)}
        block(M.dark,cx,H,0,8.8,.3,10.8,{r:.1});deco(lit(c,3),cx,H+.1,0,8.9,.07,10.9,.02);
        block(body,front,H+.3,-3.9,.35,1.9,3,{r:.1});block(body,front,H+.3,3.9,.35,1.9,3,{r:.1});block(accent,front,H+.3,0,.4,.75,4.8,{r:.08});block(body,front,H+2.2,0,.4,.4,10.8,{r:.08});
        for(const z of[-5.25,5.25])block(body,cx,H+.3,z,8.4,1.9,.3,{r:.1});block(body,back,H+.3,-3.6,.35,1.9,3.4,{r:.1});block(body,back,H+.3,2.5,.35,1.9,5.6,{r:.1});
        stairs(back+s*.65+s*.42*11,-1.1,-s,0,H+.3,1.6);
        // roof
        if(blue){const r=mesh(new THREE.CylinderGeometry(5.6,5.6,8.8,48,1,false,0,PI),M.white,cx,H+2.5,0);r.rotation.z=PI/2;r.rotation.y=0;r.scale.set(.3,1,1);solid(cx,H+2.5,0,8.8,.4,11,{roof:true});for(const z of[-3,0,3])tor(M.brass,cx,H+2.6,z,1.5,.05,0).rotation.y=PI/2}
        else{const r=mesh(boxGeo(9.4,.35,11.4,.14),M.orange,cx,H+2.95,0);r.rotation.z=.12;solid(cx,H+2.7,0,9,.4,11,{roof:true});for(let i=-2;i<=2;i++)deco(M.dark,cx,H+3.16,i*2.1,8.4,.1,.5,.03)}
        // furniture, and things in the windows
        block(blue?M.weaveB:M.weaveO,cx+s*1.4,0,-3.4,2.6,.6,1.1,{r:.28});deco(blue?M.weaveB:M.weaveO,cx+s*1.4,.5,-3.95,2.6,.75,.35,.16);block(M.wood,cx,0,3.2,1.8,.85,1,{r:.1});cyl(lit(GLOW,2),cx,.85,3.2,.14,.14,.4,16);crate(cx-s*1,0,.9,0,M.leather);
        const sg=sign([blue?"Director's Cut":'Final Take',blue?'Blue team':'Orange team'],c,4,1.2);sg.position.set(front-s*.23,2.72,0);sg.rotation.y=blue?PI/2:-PI/2;group.add(sg);
        // back garden: planters, fence and a launch pad to the roof
        for(const z of[-14,-9,9,14]){block(M.dark,s*26,0,z,1.4,.5,1,{r:.16});crystal(s*26,z,1.5+hash(z,s)*1.2,blue?'#4fd8ff':'#ff9b5c')}
        barrier(s*19,3.5,.5,3,c);barrier(s*8,-12,3.2,.6,c);barrier(s*8.5,11,.6,3,c);crate(s*7.5,6.8);crate(s*7.5,6.8,.8,1.1);
        pad(cx+s*.5,8.6,12.5,0,-3.2)}
      truck(-1.4,-6.5,M.blue,GLOW,7.5);truck(1.6,5.6,M.orange,'#ffd21f',6.4);crate(3,-6.6,1.2);crate(3,-8,1);crate(-2.6,5.6,1.2);crate(-2.6,7,.9);
      barrier(0,0,2.6,.7,GLOW);tower(-6,-14,3.6,BLUE,[1,0]);tower(6,14,3.6,ORANGE,[-1,0]);
      for(const[x,z]of[[-5.6,-9],[5.6,-2],[-5.6,9],[5.6,9],[-5.6,0],[5.6,-14]])lamp(x,z,x<0?GLOW:ORANGE);
      const big=sign(['STORYLINE','Now showing: you'],GLOW,9,3);big.position.set(0,7.5,-Z-1);group.add(big);cyl(M.steel,-3.6,0,-Z-1.1,.16,.24,6);cyl(M.steel,3.6,0,-Z-1.1,.16,.24,6);
    },
    reactor(){
      // The core: a raised ring to fight over, and a reactor nobody can see through.
      for(const[x,z,w,d]of[[0,-5,12,3],[0,5,12,3],[-5,0,2,7],[5,0,2,7]]){block(M.dark,x,0,z,w,1.2,d,{r:.06});deco(lit(GLOW,2.4),x,1.17,z,w+.02,.04,d+.02,.01)}
      stairs(-7.6,0,1,0,1.2,2.6);stairs(7.6,0,-1,0,1.2,2.6);stairs(0,-8.2,0,1,1.2,2.6);stairs(0,8.2,0,-1,1.2,2.6);
      cyl(M.dark,0,0,0,2,2.4,1,8);solid(0,0,0,3.4,7,3.4);const core=sss(new THREE.MeshPhysicalMaterial({color:'#bfe8ff',roughness:.04,emissive:'#2b8fff',emissiveIntensity:1.6,clearcoat:1}),'#7fd0ff',.9);
      const orb=mesh(new THREE.IcosahedronGeometry(1.15,2),core,0,3.6,0);const rings=[1.8,2.3,2.8].map((r,i)=>tor(i===1?M.brass:M.white,0,3.6,0,r,.12));rings.push(tor(lit(ORANGE,3),0,3.6,0,2.05,.04),tor(lit(GLOW,3),0,3.6,0,2.55,.04));
      for(let i=0;i<4;i++){const a=i*PI/2+PI/4;const o=cyl(M.white,cos(a)*1.9,0,sin(a)*1.9,.12,.3,6.4,8);o.rotation.set(sin(a)*.16,0,-cos(a)*.16)}beam(GLOW,0,1,0,3.6,1.6,14,.35);motes(90,GLOW,.12,0,1,0,3,7,3,.2);
      ticks.push(t=>{orb.rotation.set(t*.4,t*.7,0);orb.scale.setScalar(1+sin(t*3)*.05);rings.forEach((r,i)=>r.rotation.set(PI/2+sin(t*(.4+i*.13)+i)*1.1,t*(.2+i*.11),0))});
      // North lane: a tunnel of leaning ribs.
      for(let i=0;i<8;i++){const x=-14+i*4;for(const z of[-17.5,-12])block(i%2?M.white:M.steel,x,0,z,.5,3.4,.5,{r:.16});const a=mesh(new THREE.TorusGeometry(2.75,.16,10,48,PI),i%2?M.white:M.dark,x,3.4,-14.75);a.rotation.y=PI/2;a.scale.y=.62;tor(lit(i<4?BLUE:ORANGE,3),x,3.3,-14.75,.25,.04)}
      deco(M.glass,0,5.15,-14.75,28,.08,3.4);barrier(-8,-14.7,.7,2.2,BLUE);barrier(8,-14.7,.7,2.2,ORANGE);crate(0,-16,1.2);crate(0,-13.4,1);
      // South lane: the crystal field.
      [[4,13],[9,17],[13,12],[19,16],[2,18],[-4,13],[-9,17],[-13,12],[-19,16],[-2,18]].forEach(([x,z],i)=>crystal(x,z,2.4+hash(i,5)*2.4,['#3ecbff','#9b6bff','#ff6ac1'][i%3]));barrier(0,14.5,3,.8,GLOW);barrier(-16,14,2.6,.6,BLUE);barrier(16,14,2.6,.6,ORANGE);
      // Team ground.
      for(const s of[-1,1]){const c=s<0?BLUE:ORANGE,m=s<0?M.blue:M.orange;barrier(s*22,-5,.7,3.6,c);barrier(s*22,5,.7,3.6,c);block(M.white,s*17,0,0,1.1,2.6,3.2,{r:.5});deco(lit(c,3),s*17,1.6,0,1.14,.1,3.24,.02);crate(s*13,-7,1.2);crate(s*13,-7,.9,1.2);crate(s*11.6,7,1.2);truck(s*17,s*8,m,c,4.6);lamp(s*11,s*-3,c);lamp(s*24,s*10,c)}
      tower(-18,-12,3.4,BLUE,[1,0]);tower(18,12,3.4,ORANGE,[-1,0]);tower(21,-13,4.6,ORANGE,[0,1]);tower(-21,13,4.6,BLUE,[0,-1]);
    },
    skydock(){
      // Container stacks, each a different finish, with gaps to shoot through.
      const can=(x,z,w,d,m,y=0,c=GLOW)=>{block(m,x,y,z,w,2.2,d,{r:.12});for(let i=1;i<5;i++)deco(M.dark,x-(w>d?w/2-i*w/5:0),y+.12,z-(w>d?0:d/2-i*d/5),w>d?.1:w+.05,1.96,w>d?d+.05:.1,.02);deco(lit(c,2.6),x,y+2.12,z,w+.04,.07,d+.04,.01);deco(M.brass,x,y,z,w+.06,.12,d+.06,.02)};
      for(const s of[-1,1]){const c=s<0?BLUE:ORANGE,a=s<0?M.blue:M.orange,b=s<0?M.white:M.navy;
        can(s*11,s*-7,5,2.2,a,0,c);can(s*11,s*-7,2.4,2.2,b,2.2,c);can(s*12,s*7,2.2,5,b,0,c);can(s*22,0,2.2,6,a,0,c);can(s*19,s*-13,5,2.2,b,0,c);can(s*24,s*12,2.2,4,a,0,c);
        stairs(s*(11+2.5+.42*7),s*-7,-s,0,2.2,1.4);crate(s*7,s*2,1.2);crate(s*7,s*2,.8,1.2);barrier(s*16,s*3,.7,3,c);barrier(s*6,s*-15,3,.7,c);barrier(s*6,s*15,.7,3,c);lamp(s*5,s*-5,c);lamp(s*28,s*-8,c);
        pad(s*15,s*-3,12,-s*1.5,0);tower(s*27,s*12.5,5,c,[-s,0]);
        // A crane over each side.
        cyl(M.steel,s*30,0,s*-14,.5,.8,11,8);solid(s*30,0,s*-14,1.4,11,1.4);deco(a,s*24,11,s*-14,13,.5,.7,.15);deco(M.dark,s*31.5,11,s*-14,2.5,1,1.4,.2);cyl(M.dark,s*19,7.4,s*-14,.03,.03,3.6,6);const hung=deco(b,s*19,5.6,s*-14,2.4,1.8,1.6,.2);ticks.push(t=>hung.rotation.y=sin(t*.4+s)*.4)}
      truck(-8,0,M.pearl,GLOW,4.4);truck(8.4,.4,M.pearl,ORANGE,4.4);
      for(const z of[-12,0,12]){for(const s of[-1,1]){cyl(M.steel,s*3.6,0,z+1.9,.09,.12,1.5,10);cyl(M.steel,s*3.6,0,z-1.9,.09,.12,1.5,10);mesh(new THREE.SphereGeometry(.14,16,10),lit(ORANGE,5),s*3.6,1.6,z+1.9);mesh(new THREE.SphereGeometry(.14,16,10),lit(ORANGE,5),s*3.6,1.6,z-1.9)}}
      pad(-4.6,6,13.5,6,0);pad(4.6,-6,13.5,-6,0);
    }})[key]();

  const ground=(x,z)=>abs(x)<X&&abs(z)<Z&&!voids.some(v=>x>v.x0&&x<v.x1&&z>v.z0&&z<v.z1);
  return{key,def,group,env,boxes,pads,ticks,perches,spawns,X,Z,ground,
    dispose(){group.traverse(o=>o.geometry?.dispose());env.dispose();for(const t of Object.values(floorTex))t.dispose()}};
}
