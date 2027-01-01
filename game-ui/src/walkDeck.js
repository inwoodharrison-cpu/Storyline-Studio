// The heads-up display: a solid 3D instrument for each of the six, drawn over the game in its own pass.
// Left is the body (health, speed, stance, sprint). Right is the kit (the two powers and your coins).
// Everything shown is the live state of the game.
import * as THREE from 'three';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {MeshSurfaceSampler} from 'three/addons/math/MeshSurfaceSampler.js';

const{PI,sin,cos,min,max,floor,hypot,abs}=Math,TAU=PI*2;

// ---- surfaces: colour, bumps and shine, all made here ----
const hash=(x,y,s)=>{const h=sin(x*127.1+y*311.7+s*74.7)*43758.5453;return h-floor(h)};
function noise(x,y,p,s){const xi=floor(x),yi=floor(y),xf=x-xi,yf=y-yi,u=xf*xf*(3-2*xf),v=yf*yf*(3-2*yf),w=(a,b)=>hash((a%p+p)%p,(b%p+p)%p,s);
  return(w(xi,yi)*(1-u)+w(xi+1,yi)*u)*(1-v)+(w(xi,yi+1)*(1-u)+w(xi+1,yi+1)*u)*v}
const fbm=(x,y,p,s)=>noise(x*p,y*p,p,s)*.55+noise(x*p*2,y*p*2,p*2,s+1)*.3+noise(x*p*4,y*p*4,p*4,s+2)*.15;

// Each kind gives a height and a tint (-1..1 around the base colour) for a point on the tile.
const KINDS={
  paint:(x,y)=>{const n=fbm(x,y,8,1),peel=fbm(x,y,60,21),scratch=max(0,noise(x*5+y*90,y*5,96,5)-.8)*4,scuff=max(0,fbm(x,y,5,22)-.56)*3,chip=max(0,noise(x*38,y*38,38,23)-.83)*6;return{h:peel*.22-scratch*.5-chip*.6,t:(n-.5)*.22+scratch*.45-scuff*.16-chip*.5,r:.26+n*.1+scuff*.5+chip*.4-scratch*.12}},
  brushed:(x,y)=>{const n=noise(x*6,y*256,256,2)*.6+noise(x*24,y*512,512,3)*.4,mark=max(0,fbm(x,y,4,24)-.55)*2.6;return{h:n*.55,t:(n-.5)*.5-mark*.14,r:.2+n*.28+mark*.3}},
  knit:(x,y)=>{const u=x*30,v=y*30,fu=u%1,zig=fu<.5?fu:1-fu,row=(((v-zig*1.6)%1)+1)%1,h=Math.pow(max(0,sin(PI*((fu*2)%1))*sin(PI*row)),.5),fib=noise(x*300+y*90,y*300,300,25);return{h:h+fib*.3,t:(h-.55)*.55+(fib-.5)*.28+(fbm(x,y,10,4)-.5)*.18,r:.95}},
  weave:(x,y)=>{const u=x*64,v=y*64,over=(floor(u)+floor(v))%4<2,a=sin(PI*(u%1)),b=sin(PI*(v%1)),h=over?a*.9+b*.2:b*.6+a*.15,fib=noise(x*360,y*360,360,26),slub=noise(x*4,y*110,110,27);return{h:h+fib*.25,t:(h-.55)*.42+(fib-.5)*.25+(slub-.5)*.2,r:.86}},
  leather:(x,y)=>{const a=noise(x*42,y*42,42,28),b=noise(x*84,y*84,84,29),peb=Math.pow(1-Math.abs(a*.65+b*.35-.5)*2,3),crease=max(0,1-Math.abs(fbm(x,y,6,30)-.5)*26);return{h:-peb*.5+a*.4-crease*.5,t:(a-.5)*.2-peb*.16-crease*.18+(fbm(x,y,4,31)-.5)*.3,r:.42+peb*.25-a*.1}},
  skin:(x,y)=>{const pore=max(0,noise(x*90,y*90,90,32)-.66)*2.6,n=fbm(x,y,14,33);return{h:n*.25-pore*.5,t:(n-.5)*.22-pore*.12,r:.5+pore*.2}},
  biscuit:(x,y)=>{const n=fbm(x,y,10,6),pit=max(0,noise(x*46,y*46,46,7)-.72)*3.4,crumb=fbm(x,y,34,8);return{h:n*.6+crumb*.35-pit,t:(n-.5)*.55+(crumb-.5)*.22-pit*.3,r:.78}},
  wood:(x,y)=>{const w=fbm(x,y,4,9),g=sin((y*22+w*7)*TAU*.5),f=noise(x*8,y*190,190,10);return{h:g*.18+f*.2,t:g*.22+(f-.5)*.25,r:.38+f*.12}},
  scales:(x,y)=>{const u=(x+y)*7,v=(x-y)*7,a=sin(PI*(((u%1)+1)%1)),b=sin(PI*(((v%1)+1)%1)),h=Math.pow(max(0,a*b),.55);return{h,t:h*.5-.3+(fbm(x,y,16,11)-.5)*.3,r:.55}},
  quilt:(x,y)=>{const u=x*5,v=y*5,h=Math.pow(max(0,sin(PI*(u%1))*sin(PI*(v%1))),.35),n=fbm(x,y,40,12);return{h:h+n*.08,t:h*.22-.14+(n-.5)*.12,r:.5+n*.1}},
  brass:(x,y)=>{const n=fbm(x,y,9,13),tarnish=max(0,fbm(x,y,3,14)-.52)*2.4;return{h:n*.25,t:(n-.5)*.18-tarnish*.4,r:.22+tarnish*.4+n*.1}},
};
const cache=new Map;
function surface(kind,color,repeat=1){
  const key=kind+color+repeat;if(cache.has(key))return cache.get(key);
  const N=512,make=()=>{const c=document.createElement('canvas');c.width=c.height=N;return c},col=make(),nor=make(),rou=make(),H=new Float32Array(N*N),f=KINDS[kind],base=new THREE.Color(color).convertLinearToSRGB();
  const a=col.getContext('2d').createImageData(N,N),b=rou.getContext('2d').createImageData(N,N),cl=v=>max(0,min(255,v*255));
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){const s=f(x/N,y/N),i=y*N+x,k=i*4,t=1+s.t;H[i]=s.h;a.data[k]=cl(base.r*t);a.data[k+1]=cl(base.g*t);a.data[k+2]=cl(base.b*t);a.data[k+3]=255;b.data[k]=b.data[k+1]=b.data[k+2]=cl(s.r);b.data[k+3]=255}
  col.getContext('2d').putImageData(a,0,0);rou.getContext('2d').putImageData(b,0,0);
  const n=nor.getContext('2d').createImageData(N,N),at=(x,y)=>H[((y+N)%N)*N+(x+N)%N];
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){const dx=(at(x+1,y)-at(x-1,y))*5,dy=(at(x,y+1)-at(x,y-1))*5,l=hypot(dx,dy,1),k=(y*N+x)*4;n.data[k]=cl(-dx/l*.5+.5);n.data[k+1]=cl(dy/l*.5+.5);n.data[k+2]=cl(1/l*.5+.5);n.data[k+3]=255}
  nor.getContext('2d').putImageData(n,0,0);
  const tex=(c,srgb)=>{const t=new THREE.CanvasTexture(c);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(repeat,repeat);t.anisotropy=8;if(srgb)t.colorSpace=THREE.SRGBColorSpace;return t};
  const out={map:tex(col,true),normalMap:tex(nor),roughnessMap:tex(rou)};cache.set(key,out);return out
}
const CLOTH={knit:1,weave:1};
export function mat(kind,color,{metal=0,repeat=1,coat,bump=1,...more}={}){
  const soft=CLOTH[kind];
  const m=new THREE.MeshPhysicalMaterial({...surface(kind,color,repeat),metalness:metal,roughness:1,clearcoat:soft?0:coat??(kind==='leather'?.25:.4),clearcoatRoughness:.22,envMapIntensity:soft?.3:metal>.4?1:.55,specularIntensity:soft?.2:1,...more});
  m.normalScale.set(bump,bump);return m
}
const glow=(color,power=2.2)=>new THREE.MeshPhysicalMaterial({color,emissive:color,emissiveIntensity:power,roughness:.12,clearcoat:1,transmission:0});

// ---- solid shapes ----
function rounded(w,h,r){const s=new THREE.Shape,x=-w/2,y=-h/2;s.moveTo(x+r,y);s.lineTo(x+w-r,y);s.quadraticCurveTo(x+w,y,x+w,y+r);s.lineTo(x+w,y+h-r);s.quadraticCurveTo(x+w,y+h,x+w-r,y+h);s.lineTo(x+r,y+h);s.quadraticCurveTo(x,y+h,x,y+h-r);s.lineTo(x,y+r);s.quadraticCurveTo(x,y,x+r,y);return s}
const circle=(r,x=0,y=0,hole=false)=>{const s=hole?new THREE.Path:new THREE.Shape;s.absarc(x,y,r,0,TAU,hole);return s};
function slab(shape,depth,bevel=.025){
  const g=new THREE.ExtrudeGeometry(shape,{depth,bevelThickness:bevel,bevelSize:bevel,bevelSegments:4,curveSegments:40});g.translate(0,0,-depth/2);
  // Texture by position, so the grain is the same size on every part.
  const p=g.attributes.position,uv=g.attributes.uv;for(let i=0;i<uv.count;i++)uv.setXY(i,p.getX(i)*.9+p.getZ(i)*.4,p.getY(i)*.9+p.getZ(i)*.4);return g
}
const add=(to,geo,m,x=0,y=0,z=0,rx=0,ry=0,rz=0)=>{const o=new THREE.Mesh(geo,m);o.position.set(x,y,z);o.rotation.set(rx,ry,rz);to.add(o);return o};
const torus=(r,t,arc=TAU,seg=72)=>new THREE.TorusGeometry(r,t,16,seg,arc);
const disc=(r,d,seg=56)=>new THREE.CylinderGeometry(r,r,d,seg).rotateX(PI/2);
const ball=(r,sx=1,sy=1,sz=1)=>new THREE.SphereGeometry(r,24,18).scale(sx,sy,sz);
const dome=(r,sy=1)=>new THREE.SphereGeometry(r,48,24,0,TAU,0,PI/2).scale(1,sy,1);
const box=(w,h,d,r=.02)=>slab(rounded(w,h,min(r,w/2,h/2)),d,min(.012,r));

// ---- real threads, hairs and stitches: actual geometry, so nothing is a flat picture of cloth ----
const UP=new THREE.Vector3(0,1,0),M=new THREE.Matrix4,Q=new THREE.Quaternion,V=new THREE.Vector3,S1=new THREE.Vector3;
const fibreMat=new Map,threadGeo=new THREE.CapsuleGeometry(1,2.4,2,6),hairGeo=new THREE.ConeGeometry(1,1,3,1,true).translate(0,.5,0),coilGeo=new THREE.TorusGeometry(1,.34,5,10,PI*1.6);
const threadMat=(rough=.85,metal=0)=>{const k=rough+':'+metal;if(!fibreMat.has(k)){const m=new THREE.MeshStandardMaterial({color:'#ffffff',roughness:rough,metalness:metal,envMapIntensity:.35,side:THREE.DoubleSide});fibreMat.set(k,m)}return fibreMat.get(k)};
function strands(to,geo,list,rough,metal){const m=new THREE.InstancedMesh(geo,threadMat(rough,metal),list.length),c=new THREE.Color;
  list.forEach((s,i)=>{Q.setFromUnitVectors(UP,V.copy(s.d).normalize());M.compose(s.p,Q,S1.set(...s.s));m.setMatrixAt(i,M);c.set(s.c).multiplyScalar(.78+hash(i,4,2)*.42);m.setColorAt(i,c)});
  m.computeBoundingSphere();to.add(m);return m}
const P=(x,y,z)=>new THREE.Vector3(x,y,z);
// A ring knitted stitch by stitch: pairs of yarn loops making a V, row on row round the tube.
function knitRing(to,R,r,z,color,{col=.034,rows=11,yarn=.0105}={}){const list=[],cols=Math.round(TAU*R/col);
  for(let j=0;j<rows;j++){const v=-.12*PI+(j+.5)/rows*1.24*PI;for(let i=0;i<cols;i++){const u=(i+(j%2)*.5)/cols*TAU,rr=r+yarn*.5,tu=P(-sin(u),cos(u),0),tv=P(-sin(v)*cos(u),-sin(v)*sin(u),cos(v)),c=typeof color==='function'?color(cos(u)*(R+r*cos(v)),sin(u)*(R+r*cos(v)),i,j):color;
    for(const s of[-1,1])list.push({p:P((R+rr*cos(v))*cos(u),(R+rr*cos(v))*sin(u),z+rr*sin(v)).addScaledVector(tu,s*col*.2),d:tv.clone().multiplyScalar(.85).addScaledVector(tu,s*.55),s:[yarn,yarn*1.05,yarn*.8],c})}}
  return strands(to,threadGeo,list,.92)}
// A flat panel knitted the same way.
function knitPanel(to,w,h,z,color,{col=.036,yarn=.0108,round=.12}={}){const list=[],cols=Math.floor(w/col),rows=Math.floor(h/col);
  for(let j=0;j<rows;j++)for(let i=0;i<cols;i++){const x=(i+.5)*col-cols*col/2,y=(j+.5)*col-rows*col/2;
    if(hypot(max(0,abs(x)-w/2+round),max(0,abs(y)-h/2+round))>round)continue;
    const c=typeof color==='function'?color(x,y,i,j):color;for(const s of[-1,1])list.push({p:P(x+s*col*.22,y,z+hash(i,j,3)*.004),d:P(s*.55,.85,0),s:[yarn,yarn*1.05,yarn*.75],c})}
  return strands(to,threadGeo,list,.92)}
// Hair, fleece or fur grown out of the surface of a solid part. comb lays it over in one direction.
export function fur(mesh,n,len,thick,color,{comb=[0,0,0],lift=1,rough=.75,mess=.5}={}){
  let k=0;const sm=new MeshSurfaceSampler(mesh);sm.setRandomGenerator(()=>hash(++k,7,11));sm.build();
  const p=P(0,0,0),nm=P(0,0,0),cb=P(...comb),list=[];
  for(let i=0;i<n;i++){sm.sample(p,nm);const d=nm.clone().multiplyScalar(lift).add(cb).add(P(hash(i,1,5)-.5,hash(i,2,5)-.5,hash(i,3,5)-.5).multiplyScalar(mess));
    list.push({p:p.clone(),d,s:[thick,len*(.6+hash(i,4,5)*.8),thick],c:color})}
  return strands(mesh,hairGeo,list,rough)}
// Tight curls, for the afro.
function curls(mesh,n,size,color){let k=0;const sm=new MeshSurfaceSampler(mesh);sm.setRandomGenerator(()=>hash(++k,13,3));sm.build();const p=P(0,0,0),nm=P(0,0,0),list=[];
  for(let i=0;i<n;i++){sm.sample(p,nm);const q=size*(.7+hash(i,1,8)*.7);list.push({p:p.clone().addScaledVector(nm,q*.5),d:P(hash(i,2,8)-.5,hash(i,3,8)-.5,hash(i,4,8)-.5),s:[q,q,q],c:color})}
  return strands(mesh,coilGeo,list,.7)}
// Topstitching: short lengths of thread along a path.
export function stitches(to,pts,color,{gap=.034,thick=.0055,closed=false,metal=0}={}){const curve=new THREE.CatmullRomCurve3(pts.map(p=>P(...p)),closed,'catmullrom',.05),n=Math.max(2,Math.round(curve.getLength()/gap)),list=[];
  for(let i=0;i<n;i++){const t=(i+.5)/n;list.push({p:curve.getPointAt(t),d:curve.getTangentAt(t),s:[thick,thick*1.7,thick],c:color})}
  return strands(to,threadGeo,list,.6,metal)}
const edge=(w,h,r,z)=>{const x=w/2,y=h/2;return[[-x+r,y,z],[0,y,z],[x-r,y,z],[x-r*.3,y-r*.3,z],[x,y-r,z],[x,-y+r,z],[x-r*.3,-y+r*.3,z],[x-r,-y,z],[0,-y,z],[-x+r,-y,z],[-x+r*.3,-y+r*.3,z],[-x,-y+r,z],[-x,y-r,z],[-x+r*.3,y-r*.3,z]]};
const hoop=(r,z,n=24)=>Array.from({length:n},(_,i)=>[cos(i/n*TAU)*r,sin(i/n*TAU)*r,z]);
const screws=(to,m,dark,pts)=>pts.forEach(([x,y,z],i)=>{add(to,disc(.022,.02,20),m,x,y,z);add(to,box(.03,.006,.006,.002),dark,x,y,z+.012,0,0,i*1.7)});

// ---- screens that get written on ----
function screen(w,h,draw){
  const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d'),t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;let was='';
  return{map:t,write(data){const k=JSON.stringify(data);if(k===was)return;was=k;g.clearRect(0,0,w,h);draw(g,w,h,data);t.needsUpdate=true}}
}
const FONT='"Lilita One", "Trebuchet MS", sans-serif';
const word=(g,text,x,y,size,color,align='center',width)=>{g.font=`${size}px ${FONT}`;g.textAlign=align;g.textBaseline='middle';g.lineJoin='round';g.lineWidth=size*.18;g.strokeStyle='rgba(8,6,22,.85)';g.strokeText(text,x,y,width);g.fillStyle=color;g.fillText(text,x,y,width)};
const glass=(color,accent,face)=>(g,w,h)=>{const r=w/2,grd=g.createRadialGradient(r,r*.8,4,r,r,r);grd.addColorStop(0,color);grd.addColorStop(1,'#05040f');g.fillStyle=grd;g.beginPath();g.arc(r,r,r,0,TAU);g.fill();
  g.strokeStyle=accent;g.globalAlpha=.28;g.lineWidth=2;for(const q of[.52,.76,.94]){g.beginPath();g.arc(r,r,r*q,0,TAU);g.stroke()}for(let i=0;i<36;i++){const a=i/36*TAU,o=i%3?.9:.84;g.beginPath();g.moveTo(r+cos(a)*r*o,r+sin(a)*r*o);g.lineTo(r+cos(a)*r*.94,r+sin(a)*r*.94);g.stroke()}g.globalAlpha=1;
  // The Director's own smiling face, behind the figures.
  if(face==='smile'){g.fillStyle=g.strokeStyle='#ff8a1f';g.shadowColor='#ff7412';g.shadowBlur=22;for(const s of[-1,1]){g.beginPath();g.ellipse(r+s*r*.42,r*.52,r*.075,r*.11,0,0,TAU);g.fill()}g.lineWidth=12;g.lineCap='round';g.beginPath();g.arc(r,r*1.06,r*.66,PI*.27,PI*.73);g.stroke();g.shadowBlur=0}};

// ---- the six ----
// Each instrument is made out of its character: the same face, clothes and colours you see walking about,
// and it changes when they change outfit. dial() builds the round body (radius about .55), plate() the kit board.
const tube=(pts,r,seg=80)=>new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p=>new THREE.Vector3(...p))),seg,r,12);
const skinMat=c=>mat('skin',c,{coat:.15,bump:.9,repeat:2,sheen:.22,sheenColor:new THREE.Color('#ff7a5a'),sheenRoughness:.6,emissive:new THREE.Color('#7a1d10'),emissiveIntensity:.16});
const eyes=(g,x,y,z,r,lid)=>{for(const s of[-1,1]){add(g,ball(r*1.25,1,1,.8),lid,s*x,y,z-.02);add(g,ball(r),mat('paint','#fbf8ee',{coat:1}),s*x,y+r*.15,z+r*.55);add(g,ball(r*.48),mat('paint','#0b0b10',{coat:1}),s*x,y+r*.15,z+r*1.4);add(g,ball(r*.14),glow('#ffffff',1.2),s*x+r*.18,y+r*.38,z+r*1.82)}};
const pick=(look,name,own)=>look?.parts?.[name]?.[0]||own;
const THEMES=[
// The Director: his round projector head, blue rims, orange lamps, and the film strip he wears.
{accent:'#46b4ff',screen:'#101a3a',face:'smile',
  dial(g,anim,look){const pearl=mat('paint',pick(look,'pearl','#e4e0d8'),{repeat:2,coat:.7,metal:.25,bump:1.1}),blue=mat('brushed',pick(look,'blue','#1565ee'),{metal:.7,repeat:2,coat:1}),orange=mat('paint',pick(look,'orange','#ff7412'),{coat:1,metal:.3}),dark=mat('brushed','#242a40',{metal:.8});
    const s=circle(.58);s.holes.push(circle(.39,0,0,true));add(g,slab(s,.1,.055),pearl,0,0,-.03);
    add(g,torus(.405,.032),blue,0,0,.07);add(g,torus(.6,.03),blue,0,0,-.02);add(g,disc(.41,.04),dark,0,0,-.04);
    screws(g,mat('brushed','#b9c0cc',{metal:1}),dark,Array.from({length:9},(_,i)=>{const a=-.1+i/8*(PI+.2);return[cos(a)*.515,sin(a)*.515,.082]}));
    for(let i=0;i<40;i++){const a=i/40*TAU;add(g,box(.012,.045,.03,.003),dark,cos(a)*.632,sin(a)*.632,-.02,0,0,a+PI/2)}
    for(const x of[-1,1]){add(g,disc(.17,.13),blue,x*.61,0,-.08);add(g,disc(.1,.07),orange,x*.65,0,.01);add(g,torus(.12,.017),pearl,x*.65,0,.045)}
    const reel=new THREE.Group;reel.position.set(-.39,.55,-.05);g.add(reel);const r=circle(.21);for(let i=0;i<5;i++){const a=i/5*TAU;r.holes.push(circle(.055,cos(a)*.115,sin(a)*.115,true))}
    add(reel,slab(r,.05,.014),pearl);add(reel,torus(.215,.016),blue);add(reel,disc(.04,.07),orange);anim.push((d,dt)=>reel.rotation.z-=dt*(.6+d.speed*.9));
    const cells=['#ff4d9d','#37d6ff','#ffc83d','#5fd47a','#b085ff','#ff7a1a'];
    for(let i=0;i<13;i++){const a=PI*1.22+i/12*PI*.56,x=cos(a)*.515,y=sin(a)*.515;add(g,box(.07,.105,.02),dark,x,y,.07,0,0,a+PI/2);add(g,box(.046,.056,.012),glow(cells[i%6],.55),x,y,.092,0,0,a+PI/2)}},
  plate(g,anim){const white=mat('paint','#f3f1ec',{repeat:2,coat:1}),black=mat('paint','#15161d',{coat:.9,repeat:2}),brass=mat('brass','#d9a441',{metal:1});
    add(g,slab(rounded(1.34,.54,.08),.09),mat('leather','#17171c',{repeat:2,bump:1.4}),0,-.05,-.04);stitches(g,edge(1.28,.48,.06,.022).map(([x,y,z])=>[x,y-.05,z]),'#e8e4da',{closed:true});
    const stick=new THREE.Group;stick.position.set(-.66,.25,.02);g.add(stick);
    for(let i=0;i<7;i++)add(stick,box(.19,.11,.08),i%2?white:black,.095+i*.19,.055,0);
    for(let i=0;i<7;i++)add(g,box(.19,.09,.07),i%2?black:white,-.565+i*.19,.2,0);
    add(stick,disc(.045,.13),brass,.02,.03,0);
    for(const x of[-.62,.62])for(const y of[-.27,.1])add(g,disc(.018,.03,16),brass,x,y,.025);
    const cells=['#ff4d9d','#37d6ff','#ffc83d','#5fd47a','#b085ff','#ff7a1a'];for(let i=0;i<18;i++)add(g,box(.045,.035,.014),glow(cells[i%6],.4),-.51+i*.06,-.255,.03);
    anim.push((d,dt,t,s)=>{if(d.fired)s.clap=1;s.clap=max(0,(s.clap||0)-dt*2.6);stick.rotation.z=.06+(s.clap>.5?(1-s.clap)*1.2:s.clap*1.2)})}},
// Big Ears: granny-square crochet, the frog hat, the ears and the clogs.
{accent:'#ffb04a',screen:'#6a2f12',
  dial(g,anim,look){const body=pick(look,'cardigan','#e8620d'),alt=pick(look,'knit_orange','#c4300a'),hatC=pick(look,'knit_yellow','#f5a400'),wool=(c,r=4)=>mat('knit',c,{repeat:r,coat:0,bump:2,sheen:.22,sheenColor:new THREE.Color('#ffd9a0')});
    add(g,torus(.485,.092),wool(body,6),0,0,-.05);knitRing(g,.485,.094,-.05,body);add(g,torus(.39,.032),wool(hatC),0,0,.05);add(g,disc(.41,.05),wool(alt),0,0,-.05);
    const a1=wool(alt,2),a2=wool(hatC,2),a3=wool('#fff0d0',2);
    for(let i=0;i<12;i++){const a=i/12*TAU+.13,q=new THREE.Group;q.position.set(cos(a)*.495,sin(a)*.495,.055);q.rotation.z=a;g.add(q);add(q,box(.17,.17,.035,.035),i%2?a1:a2);add(q,torus(.047,.017,TAU,20),a3,0,0,.027);add(q,ball(.022),i%2?a2:a1,0,0,.032)}
    const hat=new THREE.Group;hat.position.set(0,.55,-.02);g.add(hat);fur(add(hat,dome(.3,.75),wool(hatC,3)),2600,.03,.0045,hatC,{mess:1.2});add(hat,torus(.3,.04),wool(alt),0,.01,0,PI/2);eyes(hat,.14,.22,.14,.062,wool(hatC));
    const skin=skinMat('#e89a7c');
    const ears=[-1,1].map(s=>{const e=new THREE.Group;e.position.set(s*.57,.08,-.1);g.add(e);add(e,ball(.2,.72,1.12,.28),skin,s*.09,0,0,0,0,-s*.25);add(e,torus(.095,.027,TAU*.75,30),skinMat('#c8644c'),s*.095,0,.05,0,0,s<0?PI*.25:PI*1.25);return e});
    anim.push((d,dt,t)=>{ears.forEach((e,i)=>e.rotation.z=(i?-1:1)*sin(t*(d.air?22:2.2))*(d.air?.34:.07));hat.rotation.z=sin(t*1.7)*.04})},
  plate(g,anim,look){const body=pick(look,'cardigan','#e8620d'),hatC=pick(look,'knit_yellow','#f5a400'),clog=pick(look,'clog','#f7b000'),wool=(c,r=3)=>mat('knit',c,{repeat:r,coat:0,bump:2,sheen:.22,sheenColor:new THREE.Color('#ffd9a0')});
    add(g,slab(rounded(1.34,.6,.2),.1,.045),wool(body),0,0,-.08);knitPanel(g,1.32,.58,.02,body,{round:.2});
    add(g,box(.09,.6,.05,.03),wool(hatC,2),0,0,.002);knitPanel(g,.1,.58,.033,hatC,{col:.03,yarn:.009,round:.02});const btn=mat('wood','#3a1c0c',{coat:1});for(const y of[-.17,0,.17]){add(g,disc(.044,.045,24),btn,0,y,.055);add(g,torus(.033,.007,TAU,24),btn,0,y,.078);for(const x of[-.012,.012])add(g,ball(.007),wool('#1a0c04'),x,y,.08)}
    const shoe=mat('leather',clog,{coat:.5,repeat:3,bump:1.2});for(const s of[-1,1]){const c=new THREE.Group;c.position.set(s*.6,-.25,.04);c.rotation.z=s*.35;g.add(c);add(c,ball(.13,1.25,.72,.8),shoe);for(let i=0;i<5;i++)add(c,ball(.015,1,1,.4),wool('#5a2a00'),-.07+i*.035,.012+(i%2)*.028,.1);anim.push((d,dt,t)=>c.position.y=-.25+(d.speed>1?max(0,sin(d.phase*2+s*PI/2))*.04:0))}}},
// Ginger Man: the pink suit with gold buttons, white shirt, the curl and the fluffy slippers.
{accent:'#ff6fb0',screen:'#5a1638',
  dial(g,anim,look){const suit=mat('weave',pick(look,'suit','#c30a48'),{repeat:4,bump:1.4,sheen:.22,sheenColor:new THREE.Color('#ff9ac0')}),dark=mat('weave',pick(look,'suit_dark','#8a0630'),{repeat:4,bump:1.4}),gold=mat('brass','#e8b53a',{metal:1}),shirt=mat('weave','#f1ece0',{repeat:5,bump:.9}),ginger=mat('brushed','#a83c08',{coat:.3,repeat:3,metal:.1,bump:2});
    add(g,torus(.48,.095),suit,0,0,-.04);add(g,torus(.388,.02),gold,0,0,.065);add(g,disc(.41,.05),dark,0,0,-.05);
    const v=new THREE.Shape;v.moveTo(-.17,0);v.lineTo(.17,0);v.lineTo(0,-.2);v.closePath();add(g,slab(v,.03,.008),shirt,0,-.4,.07);
    for(const s of[-1,1]){const l=new THREE.Shape;l.moveTo(0,0);l.lineTo(s*.2,.03);l.lineTo(s*.13,-.07);l.lineTo(s*.2,-.09);l.lineTo(s*.015,-.24);l.closePath();add(g,slab(l,.035,.01),dark,s*.14,-.385,.095)}
    for(const y of[-.52,-.59])add(g,disc(.027,.04,24),gold,0,y,.11);
    const curl=new THREE.Group;curl.position.set(0,.53,0);g.add(curl);
    fur(add(curl,tube([[0,-.02,0],[.02,.14,0],[.15,.22,0],[.17,.34,0],[.07,.42,0],[-.06,.37,0],[-.05,.27,0]],.045),ginger),2600,.034,.0036,'#e8661a',{lift:.3,comb:[.3,.9,0],mess:.3,rough:.4});fur(add(curl,ball(.05),ginger,-.05,.27,0),200,.04,.004,'#e8661a');fur(add(curl,ball(.19,1.35,.45,.55),ginger,0,-.02,0),1600,.06,.004,'#e8661a',{lift:.4,comb:[.7,.3,0]});
    stitches(g,hoop(.545,.045),'#ffd9e6',{closed:true});
    anim.push((d,dt,t)=>curl.rotation.z=sin(t*2.6)*.06-d.lean*1.4)},
  plate(g,anim,look){const suit=mat('weave',pick(look,'suit','#c30a48'),{repeat:2,bump:1.4,sheen:.22,sheenColor:new THREE.Color('#ff9ac0')}),dark=mat('weave',pick(look,'suit_dark','#8a0630'),{repeat:2,bump:1.4}),gold=mat('brass','#e8b53a',{metal:1}),fluff=mat('knit',pick(look,'fluff','#ff4d9d'),{repeat:2,coat:0,bump:3,sheen:.22,sheenColor:new THREE.Color('#ffd0e4')});
    add(g,slab(rounded(1.34,.6,.11),.09,.035),suit,0,0,-.08);stitches(g,edge(1.28,.54,.09,.012),'#ffd9e6',{closed:true});for(const k of[-1,1])stitches(g,[[k*.13,.28,.032],[k*.085,.15,.032],[k*.125,.12,.032],[k*.008,-.2,.032]],'#ffd9e6');
    for(const s of[-1,1]){const l=new THREE.Shape;l.moveTo(0,.3);l.lineTo(s*.14,.3);l.lineTo(s*.09,.15);l.lineTo(s*.14,.12);l.lineTo(0,-.24);l.closePath();add(g,slab(l,.035,.01),dark,0,0,-.005)}
    for(const y of[-.06,-.17])add(g,disc(.026,.04,24),gold,.0,y,.03);
    for(const x of[-.56,.56])for(let i=0;i<3;i++)add(g,disc(.022,.035,20),gold,x,.16-i*.14,.0);
    const puffs=[];for(let i=0;i<19;i++){const p=add(g,new THREE.IcosahedronGeometry(.042+hash(i,2,3)*.018,2),fluff,-.63+i*.07,-.3+hash(i,5,1)*.025,.01);fur(p,260,.055,.0038,pick(look,'fluff','#ff4d9d'),{mess:1});puffs.push(p)}
    anim.push((d,dt,t)=>puffs.forEach((p,i)=>p.scale.setScalar(1+sin(d.phase*2+i*.8)*.09*min(1,d.speed/5))))}},
// Wide Head: that very wide ginger hair, the rugby stripes and the red bag across him.
{accent:'#ffd21f',screen:'#4a1214',
  dial(g,anim,look){const a=pick(look,'cream','#f6edd6'),b=pick(look,'red','#b80f18'),ca=mat('knit',a,{repeat:6,bump:.8,sheen:.6}),cb=mat('knit',b,{repeat:6,bump:.8,sheen:.15,sheenColor:new THREE.Color('#ff8a80')}),hair=mat('brushed','#c2440c',{metal:.25,repeat:2,coat:1,bump:1.6}),skin=skinMat('#efa98a');
    // Horizontal rugby stripes round the ring, like the shirt.
    const cuts=9;for(let i=0;i<cuts;i++){const top=PI/2-i/cuts*PI,bot=PI/2-(i+1)/cuts*PI,m=i%2?ca:cb;for(const s of[0,1]){const t=add(g,torus(.48,.095,top-bot+.004,10),m,0,0,-.04,0,0,bot);if(s)t.rotation.set(0,PI,bot)}}
    knitRing(g,.48,.096,-.04,(x,y)=>Math.floor((PI/2-Math.asin(Math.max(-1,Math.min(1,y/Math.hypot(x,y)))))/PI*cuts)%2?a:b);
    add(g,torus(.388,.022),mat('brushed','#d9dde6',{metal:1}),0,0,.065);add(g,disc(.41,.05),ca,0,0,-.05);
    const head=new THREE.Group;head.position.set(0,.47,-.02);g.add(head);fur(add(head,dome(.7,.46),hair),7000,.085,.0048,'#d0520f',{lift:.25,comb:[0,-.75,.2],mess:.35,rough:.45});add(head,torus(.678,.032),mat('brushed','#8a2a06',{coat:1}),0,.012,0,PI/2);
    for(const s of[-1,1])add(g,ball(.1,.7,1,.6),skin,s*.55,.3,-.05);
    anim.push((d,dt,t)=>{head.rotation.z=sin(t*2.1)*.025-d.lean*.6;head.position.y=.47+(d.speed>1?abs(sin(d.phase*2))*.025:0)})},
  plate(g,anim,look){const a=pick(look,'cream','#f6edd6'),b=pick(look,'red','#b80f18'),ca=mat('knit',a,{repeat:3,bump:.9}),cb=mat('knit',b,{repeat:3,bump:.9}),bag=mat('leather','#a80f1a',{repeat:3,bump:1.5,coat:.45}),chrome=mat('brushed','#d9dde6',{metal:1});
    for(let i=0;i<5;i++)add(g,box(1.34,.125,.09,.03),i%2?ca:cb,0,.25-i*.125,-.08);knitPanel(g,1.32,.6,-.026,(x,y)=>Math.floor((.31-y)/.125)%2?a:b,{round:.04});
    const strap=new THREE.Group;g.add(strap);add(strap,box(1.44,.085,.035,.02),bag,0,0,0,0,0,-.38);const sg=new THREE.Group;sg.rotation.z=-.38;strap.add(sg);for(const k of[-.028,.028])stitches(sg,[[-.7,k,.027],[.7,k,.027]],'#f3e6c8');add(strap,box(.12,.12,.04,.02),chrome,-.52,.2,.012,0,0,-.38);
    const pouch=new THREE.Group;pouch.position.set(.76,-.3,.04);g.add(pouch);add(pouch,slab(rounded(.3,.25,.08),.12,.035),bag);add(pouch,slab(rounded(.31,.11,.04),.03,.012),bag,0,.075,.085);add(pouch,disc(.022,.04,16),chrome,0,.035,.11);stitches(pouch,edge(.26,.21,.06,.1),'#f3e6c8',{closed:true,gap:.026,thick:.0045});
    anim.push((d,dt,t)=>pouch.rotation.z=sin(d.phase*2)*.14*min(1,d.speed/5)+sin(t*2)*.02)}},
// Pineapple Man: the afro, the round blue glasses, the puffer and the pineapple he never puts down.
{accent:'#46c8ff',screen:'#10245c',
  dial(g,anim,look){const puff=pick(look,'puffer','#0d33d0'),quilt=mat('quilt',puff,{repeat:3,bump:3,coat:.5}),hair=mat('knit','#121016',{repeat:2,bump:2}),chrome=mat('brushed','#c3ccda',{metal:1}),zip=mat('brass','#e8c253',{metal:1});
    add(g,torus(.48,.105),quilt,0,0,-.05);add(g,torus(.388,.02),zip,0,0,.065);add(g,disc(.41,.05),quilt,0,0,-.05);
    stitches(g,hoop(.555,.014),'#9fb6ff',{closed:true});stitches(g,hoop(.425,.014),'#9fb6ff',{closed:true});for(let i=0;i<12;i++){const a=i/12*TAU;stitches(g,[[cos(a)*.4,sin(a)*.4,.02],[cos(a)*.48,sin(a)*.48,.062],[cos(a)*.57,sin(a)*.57,.01]],'#0a1660',{gap:.02})}
    const afro=new THREE.Group;afro.position.set(0,.62,-.08);g.add(afro);curls(add(afro,ball(.28,1.15,1,.7),hair),900,.02,'#241c28');
    for(let i=0;i<70;i++){const k=(i+.5)/70,th=Math.acos(1-2*k),ph=i*2.39996;curls(add(afro,ball(.045+hash(i,1,1)*.016),hair,sin(th)*cos(ph)*.31,cos(th)*.26,sin(th)*sin(ph)*.19),24,.018,'#2a2030')}
    const specs=new THREE.Group;specs.position.set(0,.405,.17);g.add(specs);const lens=new THREE.MeshPhysicalMaterial({color:'#1878ff',roughness:.03,metalness:.5,clearcoat:1,transparent:true,opacity:.72});
    for(const s of[-1,1]){add(specs,torus(.098,.015,TAU,40),chrome,s*.125,0,0);add(specs,new THREE.CircleGeometry(.094,40),lens,s*.125,0,.002)}add(specs,torus(.035,.009,PI,16),chrome,0,.01,0);
    anim.push((d,dt,t)=>{afro.scale.set(1+sin(d.phase*2)*.035*min(1,d.speed/5),1-sin(d.phase*2)*.035*min(1,d.speed/5),1)})},
  plate(g,anim,look){const quilt=mat('quilt',pick(look,'puffer','#0d33d0'),{repeat:1,coat:.9,bump:2.4}),zip=mat('brass','#e8c253',{metal:1}),rind=mat('scales','#f0a81c',{repeat:3,bump:2.6,coat:.4}),leaf=mat('paint','#23903a',{coat:.6,repeat:3,side:THREE.DoubleSide});
    add(g,slab(rounded(1.34,.62,.2),.12,.06),quilt,0,0,-.1);for(let i=0;i<48;i++)add(g,box(.012,.03,.022,.004),zip,-.6+i*.0255,.29+(i%2)*.012,.02);for(const y of[-.2,0,.2])stitches(g,[[-.62,y,.022],[0,y-.012,.026],[.62,y,.022]],'#9fb6ff');const tab=add(g,box(.06,.14,.025),zip,-.6,.22,.05);
    const p=new THREE.Group;p.position.set(.66,-.14,.06);g.add(p);add(p,ball(.15,.85,1.18,.85),rind);const blade=new THREE.Shape;blade.moveTo(0,0);blade.quadraticCurveTo(.05,.07,0,.18);blade.quadraticCurveTo(-.04,.07,0,0);for(let i=0;i<7;i++)add(p,slab(blade,.012,.005),leaf,(i-3)*.014,.15,(i%2)*.03,0,0,-(i-3)*.28);
    anim.push((d,dt,t)=>{tab.rotation.z=sin(t*3)*.12*min(1,d.speed/4);p.rotation.z=-.2+sin(d.phase*2)*.12*min(1,d.speed/5)})}},
// Tiny Grandad: the frog onesie with its hood eyes, the white whiskers and the twisty stick.
{accent:'#9cf06a',screen:'#1d3a12',
  dial(g,anim,look){const own=look?.hue!=null?'#'+new THREE.Color().setHSL(look.hue/360,.72,.4).getHexString():'#58b317',fleece=mat('knit',own,{repeat:7,coat:0,bump:2.2,sheen:.22,sheenColor:new THREE.Color('#e6ffc8')}),cream=mat('knit','#f6ecce',{repeat:5,coat:0,bump:1.6,sheen:.2}),white=mat('brushed','#f3f2ee',{repeat:2,metal:0,coat:.2,bump:2}),zip=mat('brass','#e8c253',{metal:1});
    fur(add(g,torus(.485,.096),fleece,0,0,-.05),9000,.03,.0042,own,{mess:1.3});add(g,torus(.388,.022),cream,0,0,.06);add(g,disc(.41,.05),fleece,0,0,-.05);
    const hood=new THREE.Group;hood.position.set(0,.54,-.04);g.add(hood);fur(add(hood,dome(.32,.62),fleece),2200,.028,.0042,own,{mess:1.3});eyes(hood,.19,.2,.08,.082,fleece);
    fur(add(g,ball(.24,1.25,.62,.3),cream,0,-.52,.02),1600,.026,.004,'#fff4d6',{mess:1.3});
    // A proper handlebar moustache: two tapering locks, each made of combed hairs.
    const whisk=new THREE.Group;whisk.position.set(0,-.39,.13);g.add(whisk);for(const s of[-1,1]){
      const pts=[[s*.01,.005,0],[s*.1,-.012,.015],[s*.2,-.075,.005],[s*.29,-.075,0],[s*.33,-.02,0]],curve=new THREE.CatmullRomCurve3(pts.map(p=>new THREE.Vector3(...p)));
      for(let i=0;i<9;i++){const k=i/8,p=curve.getPointAt(k),t=curve.getTangentAt(k),h=add(whisk,ball(.036*(1-k*.75),1.3,.9,.8),white,p.x,p.y,p.z);fur(h,110,.055*(1-k*.4),.0022,'#f6f4ee',{lift:.08,comb:[t.x,t.y,t.z],mess:.18,rough:.5})}}
    anim.push((d,dt,t)=>{hood.rotation.z=sin(t*1.5)*.04;whisk.scale.x=1+sin(t*2.2)*.025})},
  plate(g,anim,look){const own=look?.hue!=null?'#'+new THREE.Color().setHSL(look.hue/360,.72,.4).getHexString():'#58b317',fleece=mat('knit',own,{repeat:3,coat:0,bump:2.2,sheen:.22,sheenColor:new THREE.Color('#e6ffc8')}),cream=mat('knit','#f6ecce',{repeat:3,bump:1.6}),wood=mat('wood','#8a4218',{coat:1,repeat:2,bump:1.4}),zip=mat('brass','#e8c253',{metal:1});
    fur(add(g,slab(rounded(1.34,.6,.26),.11,.055),fleece,0,0,-.09),11000,.03,.0042,own,{mess:1.3});fur(add(g,ball(.5,1.1,.46,.14),cream,0,-.06,-.04),3000,.026,.004,'#fff4d6',{mess:1.3});
    for(let i=0;i<9;i++)add(g,box(.022,.035,.02,.004),zip,0,-.1-i*.022,.04);
    const stick=new THREE.Group;stick.position.set(0,.33,.02);g.add(stick);add(stick,tube([[-.66,-.03,0],[-.3,.012,0],[0,-.012,0],[.32,.014,0],[.55,0,0],[.66,.06,0],[.65,.17,0],[.56,.2,0],[.5,.14,0],[.545,.095,0],[.59,.125,0]],.03,140),wood);
    for(const x of[-.45,-.1,.25])add(stick,ball(.038,1,.8,.8),wood,x,.005,0);
    anim.push((d,dt,t)=>stick.rotation.z=sin(d.phase*2)*.03*min(1,d.speed/5))}},
];

const STANCE={stand:'',walk:'Moving',sprint:'Sprint',tac:'Tac sprint',slide:'Slide',dive:'Dive',crouch:'Crouch',prone:'Prone',air:'In the air',mantle:'Climb',ride:'Riding'};

export function createDeck(renderer){
  const scene=new THREE.Scene,camera=new THREE.PerspectiveCamera(24,16/9,.1,60);camera.position.set(0,0,14);
  const pmrem=new THREE.PMREMGenerator(renderer);scene.environment=pmrem.fromScene(new RoomEnvironment(),.04).texture;pmrem.dispose();
  scene.add(new THREE.HemisphereLight('#dfe8ff','#241a3a',.22));
  const key=new THREE.DirectionalLight('#fff0da',3);key.position.set(-6,5,4);scene.add(key);
  // Soft shadows: every part throws one on whatever is behind it.
  key.castShadow=true;key.shadow.mapSize.set(2048,2048);key.shadow.radius=5;key.shadow.bias=-.0006;key.shadow.normalBias=.02;
  Object.assign(key.shadow.camera,{left:-11,right:11,top:7,bottom:-7,near:1,far:25});
  const rim=new THREE.DirectionalLight('#46b4ff',1.8);rim.position.set(6,-1,2);scene.add(rim);
  // Soft shade behind each instrument so it sits off the picture.
  const shade=(()=>{const c=document.createElement('canvas');c.width=c.height=128;const g=c.getContext('2d'),r=g.createRadialGradient(64,64,10,64,64,64);r.addColorStop(0,'rgba(4,2,16,.62)');r.addColorStop(.6,'rgba(4,2,16,.34)');r.addColorStop(1,'rgba(4,2,16,0)');g.fillStyle=r;g.fillRect(0,0,128,128);return new THREE.CanvasTexture(c)})();
  const shadow=(w,h)=>new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({map:shade,transparent:true,depthWrite:false,toneMapped:false}));
  const flat=map=>new THREE.MeshBasicMaterial({map,transparent:true,toneMapped:false,depthWrite:false});

  // A soft point of light for motes, a fan of rays, and the shade that gathers in a corner.
  const paintTex=(size,draw)=>{const c=document.createElement('canvas');c.width=c.height=size;draw(c.getContext('2d'),size);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t};
  const dot=paintTex(64,(g,n)=>{const r=g.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,'#fff');r.addColorStop(.35,'rgba(255,255,255,.55)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,n,n)});
  const rays=paintTex(256,(g)=>{for(let i=0;i<22;i++){const a=i/22*TAU,w=.035+hash(i,3,4)*.06,r=g.createRadialGradient(128,128,40,128,128,128);r.addColorStop(0,'rgba(255,255,255,.5)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.beginPath();g.moveTo(128,128);g.arc(128,128,128,a-w,a+w);g.fill()}});
  const crease=paintTex(256,(g)=>{const r=g.createRadialGradient(128,128,88,128,128,128);r.addColorStop(0,'rgba(0,0,0,0)');r.addColorStop(.55,'rgba(0,0,0,.05)');r.addColorStop(.82,'rgba(0,0,0,.6)');r.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=r;g.fillRect(0,0,256,256)});
  const glowPlane=(map,size,color,opacity)=>new THREE.Mesh(new THREE.PlaneGeometry(size,size),new THREE.MeshBasicMaterial({map,color,transparent:true,opacity,blending:THREE.AdditiveBlending,depthWrite:false,toneMapped:false}));

  function build(w,look){
    const th=THEMES[w],anim=[],left=new THREE.Group,right=new THREE.Group,state={};
    const back=shadow(1.9,1.9);back.position.z=-.3;left.add(back);
    th.dial(left,anim,look);
    // Volumetric light: slow rays behind the instrument.
    const beam=glowPlane(rays,2.15,th.accent,.16);beam.position.z=-.28;beam.userData.noMirror=true;left.add(beam);
    // Particles: motes drifting round it, thrown wider the faster you go.
    const motes=new THREE.Points(new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute(new Float32Array(46*3),3)),new THREE.PointsMaterial({map:dot,color:th.accent,size:9,sizeAttenuation:false,transparent:true,opacity:.75,blending:THREE.AdditiveBlending,depthWrite:false}));motes.userData.noMirror=true;motes.frustumCulled=false;left.add(motes);
    const face=screen(512,512,(g,W,H,d)=>{glass(th.screen,th.accent,th.face)(g,W,H);
      word(g,String(d.speed),256,228,150,'#fff');word(g,'mph',256,322,44,th.accent);word(g,d.stance||'Ready',256,402,52,'#fff',undefined,330)});
    add(left,new THREE.CircleGeometry(.372,64),flat(face.map),0,0,.05);
    // Contact shade where the glass sits down into its ring.
    const dim=new THREE.Mesh(new THREE.PlaneGeometry(.76,.76),new THREE.MeshBasicMaterial({map:crease,transparent:true,depthWrite:false,toneMapped:false}));dim.position.z=.056;left.add(dim);
    // Speed needle, smeared behind itself when it swings (motion blur).
    const needles=Array.from({length:7},(_,i)=>{const p=new THREE.Group;p.position.z=.075+i*.0004;p.userData.noMirror=true;left.add(p);const m=new THREE.Mesh(new THREE.PlaneGeometry(.024,.09),new THREE.MeshBasicMaterial({color:th.accent,transparent:true,opacity:i?.34*(1-i/7):1,blending:THREE.AdditiveBlending,depthWrite:false,toneMapped:false}));m.position.y=.325;p.add(m);return p});
    // Glass over the face: only its reflections show.
    add(left,new THREE.SphereGeometry(.75,40,20,0,TAU,0,.52).rotateX(PI/2).translate(0,0,-.59),new THREE.MeshPhysicalMaterial({color:'#000',roughness:.03,metalness:0,clearcoat:1,transparent:true,opacity:.22,blending:THREE.AdditiveBlending,depthWrite:false}),0,0,0);
    // Sprint meter: lamps round the lower rim.
    const lampOn=glow(th.accent,1.2),lampOff=new THREE.MeshPhysicalMaterial({color:'#1a1830',roughness:.25,clearcoat:1});
    const lamps=Array.from({length:14},(_,i)=>{const a=PI*1.18+i/13*PI*.64;return add(left,ball(.026),lampOff,cos(a)*.69,sin(a)*.69,.02)});
    // Health: one jewel a heart, in a row of brass-set sockets above.
    const full=glow('#e0103f',.75),empty=new THREE.MeshPhysicalMaterial({color:'#3a1220',roughness:.2,clearcoat:1,metalness:.3}),socket=mat('brushed','#cfd4de',{metal:1});
    const gem=new THREE.OctahedronGeometry(.072,1),gems=Array.from({length:6},(_,i)=>{const s=new THREE.Group;left.add(s);add(s,torus(.08,.017,TAU,28),socket);const j=add(s,gem,empty,0,0,.01);return{s,j}});

    const back2=shadow(2.2,1.2);back2.position.z=-.35;right.add(back2);
    th.plate(right,anim);
    const pods=[0,1].map(i=>{const x=-.3+i*.6,y=-.015,p=new THREE.Group;p.position.set(x,y,.07);right.add(p);
      add(p,torus(.17,.03),socket);const core=add(p,disc(.15,.05),new THREE.MeshPhysicalMaterial({color:'#15122b',emissive:th.accent,emissiveIntensity:.22,roughness:.15,clearcoat:1,envMapIntensity:.4}),0,0,-.01);
      const s=screen(256,256,(g,W,H,d)=>{g.fillStyle='rgba(6,4,20,.78)';g.beginPath();g.moveTo(128,128);g.arc(128,128,124,-PI/2,-PI/2+TAU*d.wait);g.closePath();g.fill();
        word(g,d.wait>0?String(d.secs):d.key,128,132,d.wait>0?108:92,'#fff')});
      add(p,new THREE.CircleGeometry(.15,48),flat(s.map),0,0,.04);return{p,core,s}});
    const tags=screen(1024,240,(g,W,H,d)=>{word(g,d.a,282,66,82,'#fff',undefined,380);word(g,d.b,742,66,82,'#fff',undefined,380);word(g,d.coins+' coins',512,172,82,th.accent)});
    add(right,new THREE.PlaneGeometry(1.3,.305),flat(tags.map),0,-.4,.12);
    left.userData.base=new THREE.Vector3;right.userData.base=new THREE.Vector3;
    scene.add(left,right);
    // Planar reflection: a second copy upside down under each one, as if it sat on black glass.
    const ghosts=new Map,ghost=m=>{let g=ghosts.get(m);if(!g){g=m.clone();g.onBeforeCompile=m.onBeforeCompile;g.customProgramCacheKey=m.customProgramCacheKey;g.transparent=true;g.opacity=(m.transparent?m.opacity:1)*.17;g.depthWrite=false;g.side=THREE.DoubleSide;ghosts.set(m,g)}return g},pairs=[];
    const mirrors=[[left,-.8],[right,-.5]].map(([src,floor_])=>{src.traverse(o=>{if(o.isMesh){o.castShadow=!o.material.transparent;o.receiveShadow=o.material.isMeshStandardMaterial}});
      const copy=(o)=>{if(o.userData.noMirror)return null;let c;if(o.isInstancedMesh){c=o.clone(false);c.material=ghost(o.material);c.castShadow=c.receiveShadow=false}else c=o.isMesh?new THREE.Mesh(o.geometry,ghost(o.material)):new THREE.Group;pairs.push([o,c]);for(const k of o.children){const kk=copy(k);if(kk)c.add(kk)}return c};
      const g=copy(src),holder=new THREE.Group;holder.add(g);scene.add(holder);return{src,g,holder,floor:floor_}});
    const u={left,right,anim,state,face,lamps,lampOn,lampOff,gems,full,empty,pods,tags,mirrors,pairs,ghost,needles,motes,beam,shown:0};return u
  }

  const made=new Map;let now=null,aspect=1,lagX=0,lagY=0,hurt=0,wasHearts=null,wasReady=[0,0];
  function place(u){
    // Corners of the view at this distance, so it sits the same on any screen shape.
    const hh=Math.tan(camera.fov*PI/360)*14,hw=hh*aspect,k=min(1,aspect/1.5)*hh/3*1.3;
    u.left.scale.setScalar(k*.98);u.left.userData.base.set(-hw+.96*k,-hh+1.02*k,0);
    u.right.scale.setScalar(k*.98);u.right.userData.base.set(hw-1.36*k,-hh+.78*k,0)
  }
  return{
    resize(w,h){aspect=w/h;camera.aspect=aspect;camera.updateProjectionMatrix();if(now)place(now)},
    // Warm up the shaders for one of the six before it is first shown.
    
    frame(dt,t,d){
      // The reflections and shine come from the same sky as the world.
      if(d.env&&scene.environment!==d.env){scene.environment=d.env;scene.environmentIntensity=.35}
      const key_=d.who+':'+(d.look?.name||'');let u=made.get(key_);if(!u){u=build(d.who,d.look);made.set(key_,u)}
      if(u!==now){made.forEach(m=>{m.left.visible=m.right.visible=false;m.mirrors.forEach(r=>r.holder.visible=false)});now=u;u.left.visible=u.right.visible=true;u.mirrors.forEach(r=>r.holder.visible=true);place(u);wasHearts=d.hearts}
      if(d.hearts<wasHearts)hurt=1;wasHearts=d.hearts;hurt=max(0,hurt-dt*2.2);
      // The instruments hang from you, so they trail a turn and jolt on a hit.
      const ease=1-Math.exp(-9*dt);lagX+=(max(-.14,min(.14,d.turn*.06))-lagX)*ease;lagY+=(max(-.12,min(.12,d.vy*.009))-lagY)*ease;
      const bob=d.air?0:sin(d.phase*2)*.012*min(1,d.speed/6);
      for(const[side,g]of[[-1,u.left],[1,u.right]]){const b=g.userData.base;g.position.set(b.x+lagX+sin(t*47)*hurt*.06,b.y-lagY+bob+cos(t*53)*hurt*.05,b.z);
        g.rotation.set(-.1+lagY*.6,-side*.3+lagX*.9+sin(t*.7+side)*.025,side*.02)}
      u.face.write({speed:Math.round(d.speed*2.23694),stance:STANCE[d.stance]||''});
      const aim=2.35-min(1,d.speed/11)*4.7;u.shown+=(aim-u.shown)*(1-Math.exp(-7*dt));const swing=aim-u.shown;u.needles.forEach((n,i)=>n.rotation.z=u.shown-swing*i*.09-(d.speed>1?i*.012:0));
      u.beam.rotation.z=t*.12;u.beam.material.opacity=.13+min(1,d.speed/9)*.16+hurt*.2;
      {const p=u.motes.geometry.attributes.position,k=min(1,d.speed/8);for(let i=0;i<p.count;i++){const a=i*2.39996+t*(.18+hash(i,1,7)*.4),r=.66+hash(i,2,7)*.24+k*.18*hash(i,3,7);p.setXYZ(i,cos(a)*r,sin(a)*r+sin(t*1.3+i)*.03,-.1+hash(i,4,7)*.3)}p.needsUpdate=true}
      const lit=Math.round(d.tac*u.lamps.length);u.lamps.forEach((l,i)=>l.material=i<lit?u.lampOn:u.lampOff);
      u.gems.forEach((g,i)=>{g.s.visible=i<d.full;const a=-.42+i*.235;g.s.position.set(cos(a)*.84,sin(a)*.84,.02);g.j.material=i<d.hearts?u.full:u.empty;g.j.rotation.y=t*1.4+i*.6;
        const last=d.hearts<=1&&i<d.hearts;g.j.scale.setScalar(last?1+sin(t*9)*.18:1)});
      const fired=[0,1].some(i=>d.powers[i].ready>wasReady[i]+.5);
      u.pods.forEach((p,i)=>{const q=d.powers[i],wait=min(1,q.ready/q.cool);p.s.write({wait:Math.round(wait*40)/40,secs:Math.ceil(q.ready),key:d.pad?['RT','LT'][i]:['R','T'][i]});
        p.core.material.emissiveIntensity=wait>0?.02:.2+sin(t*3+i)*.06;if(q.ready>wasReady[i]+.5)p.p.userData.pop=1;const pop=p.p.userData.pop=max(0,(p.p.userData.pop||0)-dt*3);p.p.scale.setScalar(1+sin(pop*PI)*.22);wasReady[i]=q.ready});
      u.tags.write({a:d.powers[0].name,b:d.powers[1].name,coins:d.coins});
      const data={speed:d.speed,air:d.air,fired,phase:d.phase,lean:lagX};for(const f of u.anim)f(data,dt,t,u.state);
      // The reflection copies the real thing, flipped about its own floor line.
      for(const[o,c]of u.pairs){c.position.copy(o.position);c.quaternion.copy(o.quaternion);c.scale.copy(o.scale);c.visible=o.visible;if(c.isMesh&&o.material!==c.userData.of){c.userData.of=o.material;c.material=u.ghost(o.material)}}
      for(const r of u.mirrors){const k=r.src.scale.x,y=r.src.position.y+r.floor*k;r.holder.position.y=2*y;r.holder.scale.y=-1}
    },
    // Drawn straight over the finished picture.
    render(){const clear=renderer.autoClear,tm=renderer.toneMapping,ex=renderer.toneMappingExposure;renderer.autoClear=false;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=.9;renderer.setRenderTarget(null);renderer.clearDepth();renderer.render(scene,camera);renderer.autoClear=clear;renderer.toneMapping=tm;renderer.toneMappingExposure=ex},
    dispose(){scene.traverse(o=>{o.geometry?.dispose?.();o.material?.dispose?.()});dot.dispose();threadGeo.dispose();hairGeo.dispose();coilGeo.dispose();rays.dispose();crease.dispose();scene.environment.dispose();cache.forEach(s=>Object.values(s).forEach(t=>t.dispose()));cache.clear()}
  }
}
