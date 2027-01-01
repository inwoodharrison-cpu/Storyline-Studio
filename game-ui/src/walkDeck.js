// The heads-up display: a solid 3D instrument for each of the six, drawn over the game in its own pass.
// Left is the body (health, speed, stance, sprint). Right is the kit (the two powers and your coins).
// Everything shown is the live state of the game.
import * as THREE from 'three';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';

const{PI,sin,cos,min,max,floor,hypot}=Math,TAU=PI*2;

// ---- surfaces: colour, bumps and shine, all made here ----
const hash=(x,y,s)=>{const h=sin(x*127.1+y*311.7+s*74.7)*43758.5453;return h-floor(h)};
function noise(x,y,p,s){const xi=floor(x),yi=floor(y),xf=x-xi,yf=y-yi,u=xf*xf*(3-2*xf),v=yf*yf*(3-2*yf),w=(a,b)=>hash((a%p+p)%p,(b%p+p)%p,s);
  return(w(xi,yi)*(1-u)+w(xi+1,yi)*u)*(1-v)+(w(xi,yi+1)*(1-u)+w(xi+1,yi+1)*u)*v}
const fbm=(x,y,p,s)=>noise(x*p,y*p,p,s)*.55+noise(x*p*2,y*p*2,p*2,s+1)*.3+noise(x*p*4,y*p*4,p*4,s+2)*.15;

// Each kind gives a height and a tint (-1..1 around the base colour) for a point on the tile.
const KINDS={
  paint:(x,y)=>{const n=fbm(x,y,8,1),scratch=max(0,noise(x*3+y*60,y*3,64,5)-.84)*5;return{h:n*.25-scratch*.4,t:(n-.5)*.14+scratch*.35,r:.34+n*.14-scratch*.15}},
  brushed:(x,y)=>{const n=noise(x*6,y*180,180,2)*.6+noise(x*24,y*360,360,3)*.4;return{h:n*.5,t:(n-.5)*.34,r:.24+n*.22}},
  knit:(x,y)=>{const u=x*26,v=y*26+(floor(u)%2)*.5,a=sin(PI*(u%1)),b=sin(PI*(v%1)),h=a*b;return{h,t:(h-.5)*.4+(fbm(x,y,12,4)-.5)*.2,r:.92}},
  biscuit:(x,y)=>{const n=fbm(x,y,10,6),pit=max(0,noise(x*46,y*46,46,7)-.72)*3.4,crumb=fbm(x,y,34,8);return{h:n*.6+crumb*.35-pit,t:(n-.5)*.55+(crumb-.5)*.22-pit*.3,r:.78}},
  wood:(x,y)=>{const w=fbm(x,y,4,9),g=sin((y*22+w*7)*TAU*.5),f=noise(x*8,y*190,190,10);return{h:g*.18+f*.2,t:g*.22+(f-.5)*.25,r:.38+f*.12}},
  scales:(x,y)=>{const u=(x+y)*7,v=(x-y)*7,a=sin(PI*(((u%1)+1)%1)),b=sin(PI*(((v%1)+1)%1)),h=Math.pow(max(0,a*b),.55);return{h,t:h*.5-.3+(fbm(x,y,16,11)-.5)*.3,r:.55}},
  quilt:(x,y)=>{const u=x*5,v=y*5,h=Math.pow(max(0,sin(PI*(u%1))*sin(PI*(v%1))),.35),n=fbm(x,y,40,12);return{h:h+n*.08,t:h*.22-.14+(n-.5)*.12,r:.5+n*.1}},
  brass:(x,y)=>{const n=fbm(x,y,9,13),tarnish=max(0,fbm(x,y,3,14)-.52)*2.4;return{h:n*.25,t:(n-.5)*.18-tarnish*.4,r:.22+tarnish*.4+n*.1}},
};
const cache=new Map;
function surface(kind,color,repeat=1){
  const key=kind+color+repeat;if(cache.has(key))return cache.get(key);
  const N=256,make=()=>{const c=document.createElement('canvas');c.width=c.height=N;return c},col=make(),nor=make(),rou=make(),H=new Float32Array(N*N),f=KINDS[kind],base=new THREE.Color(color).convertLinearToSRGB();
  const a=col.getContext('2d').createImageData(N,N),b=rou.getContext('2d').createImageData(N,N),cl=v=>max(0,min(255,v*255));
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){const s=f(x/N,y/N),i=y*N+x,k=i*4,t=1+s.t;H[i]=s.h;a.data[k]=cl(base.r*t);a.data[k+1]=cl(base.g*t);a.data[k+2]=cl(base.b*t);a.data[k+3]=255;b.data[k]=b.data[k+1]=b.data[k+2]=cl(s.r);b.data[k+3]=255}
  col.getContext('2d').putImageData(a,0,0);rou.getContext('2d').putImageData(b,0,0);
  const n=nor.getContext('2d').createImageData(N,N),at=(x,y)=>H[((y+N)%N)*N+(x+N)%N];
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){const dx=(at(x+1,y)-at(x-1,y))*2.2,dy=(at(x,y+1)-at(x,y-1))*2.2,l=hypot(dx,dy,1),k=(y*N+x)*4;n.data[k]=cl(-dx/l*.5+.5);n.data[k+1]=cl(dy/l*.5+.5);n.data[k+2]=cl(1/l*.5+.5);n.data[k+3]=255}
  nor.getContext('2d').putImageData(n,0,0);
  const tex=(c,srgb)=>{const t=new THREE.CanvasTexture(c);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(repeat,repeat);t.anisotropy=8;if(srgb)t.colorSpace=THREE.SRGBColorSpace;return t};
  const out={map:tex(col,true),normalMap:tex(nor),roughnessMap:tex(rou)};cache.set(key,out);return out
}
function mat(kind,color,{metal=0,repeat=1,coat=.4,bump=1,...more}={}){
  const m=new THREE.MeshPhysicalMaterial({...surface(kind,color,repeat),metalness:metal,roughness:1,clearcoat:coat,clearcoatRoughness:.18,envMapIntensity:.55,...more});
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
const box=(w,h,d,r=.02)=>slab(rounded(w,h,min(r,w/2,h/2)),d,min(.012,r));

// ---- screens that get written on ----
function screen(w,h,draw){
  const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d'),t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;let was='';
  return{map:t,write(data){const k=JSON.stringify(data);if(k===was)return;was=k;g.clearRect(0,0,w,h);draw(g,w,h,data);t.needsUpdate=true}}
}
const FONT='"Lilita One", "Trebuchet MS", sans-serif';
const word=(g,text,x,y,size,color,align='center',width)=>{g.font=`${size}px ${FONT}`;g.textAlign=align;g.textBaseline='middle';g.lineJoin='round';g.lineWidth=size*.18;g.strokeStyle='rgba(8,6,22,.85)';g.strokeText(text,x,y,width);g.fillStyle=color;g.fillText(text,x,y,width)};
const glass=(color,accent)=>(g,w,h)=>{const r=w/2,grd=g.createRadialGradient(r,r*.8,4,r,r,r);grd.addColorStop(0,color);grd.addColorStop(1,'#05040f');g.fillStyle=grd;g.beginPath();g.arc(r,r,r,0,TAU);g.fill();
  g.strokeStyle=accent;g.globalAlpha=.28;g.lineWidth=2;for(const q of[.52,.76,.94]){g.beginPath();g.arc(r,r,r*q,0,TAU);g.stroke()}for(let i=0;i<36;i++){const a=i/36*TAU,o=i%3?.9:.84;g.beginPath();g.moveTo(r+cos(a)*r*o,r+sin(a)*r*o);g.lineTo(r+cos(a)*r*.94,r+sin(a)*r*.94);g.stroke()}g.globalAlpha=1};

// ---- the six ----
// Each builds its own body dial (around radius .5) and its own kit plate (about 1.3 by .6).
const THEMES=[
{name:'reel',accent:'#46b4ff',screen:'#123a7a',
  dial(g,anim){const white=mat('paint','#f3f1ec',{repeat:2,coat:1}),blue=mat('brushed','#1e7bff',{metal:.85,repeat:2}),dark=mat('brushed','#2a2f3d',{metal:.9});
    const s=circle(.56);for(let i=0;i<6;i++){const a=i/6*TAU;s.holes.push(circle(.085,cos(a)*.455,sin(a)*.455,true))}s.holes.push(circle(.36,0,0,true));
    const reel=add(g,slab(s,.07),white,0,0,0);anim.push((d,dt)=>reel.rotation.z-=dt*(.25+d.speed*.35));
    add(g,torus(.565,.028),blue);add(g,torus(.37,.022),blue,0,0,.06);add(g,disc(.38,.05),dark,0,0,-.03);
    for(let i=0;i<6;i++){const a=i/6*TAU+PI/6;add(reel,disc(.022,.03,16),mat('brushed','#ff7a1a',{metal:.9}),cos(a)*.475,sin(a)*.475,.06)}},
  plate(g,anim){const white=mat('paint','#f3f1ec',{repeat:2,coat:1}),black=mat('paint','#15161d',{coat:.8});
    add(g,slab(rounded(1.34,.54,.08),.09),black,0,-.05,-.04);
    const stick=new THREE.Group;stick.position.set(-.66,.25,.02);g.add(stick);
    for(let i=0;i<7;i++)add(stick,box(.19,.11,.08),i%2?white:black,.095+i*.19,.055,0);
    for(let i=0;i<7;i++)add(g,box(.19,.09,.07),i%2?black:white,-.565+i*.19,.2,0);
    add(stick,disc(.04,.12),mat('brass','#d9a441',{metal:1}),.02,.03,0);
    anim.push((d,dt,t,s)=>{if(d.fired)s.clap=1;s.clap=max(0,(s.clap||0)-dt*2.6);stick.rotation.z=.06+(s.clap>.5?(1-s.clap)*1.2:s.clap*1.2)})}},
{name:'ears',accent:'#ffb04a',screen:'#6a2f12',
  dial(g,anim){const knit=mat('knit','#ff9a2e',{repeat:3,coat:0}),cream=mat('paint','#ffe9c4',{repeat:2}),chrome=mat('brushed','#d9dde6',{metal:1}),skin=mat('paint','#f2b193',{coat:.2,sheen:1,sheenColor:new THREE.Color('#ff9d7a')});
    add(g,torus(.47,.12),knit,0,0,-.02);add(g,torus(.37,.028),chrome,0,0,.07);add(g,disc(.38,.06),cream,0,0,-.05);
    const ears=[-1,1].map(s=>{const e=new THREE.Group;e.position.set(s*.47,.28,-.08);g.add(e);add(e,ball(.2,.75,1.15,.26),skin,s*.08,.07,0,0,0,-s*.55);add(e,ball(.12,.7,1.15,.2),mat('paint','#e4826b'),s*.085,.075,.045,0,0,-s*.55);return e});
    add(g,torus(.62,.028,PI*.62),chrome,0,0,-.1,0,0,PI*.19);
    anim.push((d,dt,t)=>ears.forEach((e,i)=>e.rotation.z=(i?-1:1)*sin(t*(d.air?22:2.2))*(d.air?.34:.06)))},
  plate(g,anim){const knit=mat('knit','#d9661c',{repeat:2,coat:0}),chrome=mat('brushed','#d9dde6',{metal:1});
    add(g,slab(rounded(1.34,.6,.28),.1),knit,0,0,-.05);const rim=add(g,torus(.29,.012,PI),chrome,-.38,0,.05,0,0,PI/2);
    for(let i=0;i<11;i++){const b=add(g,box(.026,.1,.04),glow('#ffb04a',1.4),.2+i*.042,-.2,.04);anim.push((d,dt,t)=>b.scale.y=.25+max(0,sin(t*9+i*.9))*min(1,d.speed/6)+noise(t*4+i,0,64,3)*.18)}}},
{name:'gingerbread',accent:'#ff6fb0',screen:'#5a1638',
  dial(g,anim){const bis=mat('biscuit','#b9692c',{repeat:2,coat:.05,bump:1.6}),ice=mat('paint','#fff6ee',{coat:1,repeat:3}),pink=mat('paint','#ff2f86',{coat:1});
    add(g,slab(circle(.55),.1,.06),bis,0,0,-.13);
    const wave=(r,a,n)=>new THREE.CatmullRomCurve3(Array.from({length:160},(_,i)=>{const k=i/160*TAU,q=r+sin(k*n)*a;return new THREE.Vector3(cos(k)*q,sin(k)*q,0)}),true);
    add(g,new THREE.TubeGeometry(wave(.49,.03,16),320,.022,10,true),ice,0,0,.07);add(g,torus(.375,.026),ice,0,0,.07);
    ['#ff2f86','#46d6ff','#7ee04a'].forEach((c,i)=>add(g,ball(.055,1,1,.6),mat('paint',c,{coat:1}),-.14+i*.14,-.52,.08));
    for(let i=0;i<14;i++){const a=i*2.39,r=.41+hash(i,1,2)*.04;add(g,box(.045,.013,.012,.006),[pink,ice][i%2],cos(a)*r,sin(a)*r,.065,0,0,a*3)}},
  plate(g,anim){const steel=mat('brushed','#aeb4c0',{metal:1,repeat:2}),ice=mat('paint','#ff8fbf',{coat:1,repeat:3});
    add(g,slab(rounded(1.34,.6,.1),.07),steel,0,0,-.06);
    const edge=[[-.62,.27],[-.4,.3],[-.1,.26],[.2,.31],[.45,.27],[.62,.28]];
    add(g,new THREE.TubeGeometry(new THREE.CatmullRomCurve3(edge.map(([x,y])=>new THREE.Vector3(x,y,0))),90,.035,10),ice,0,0,.02);
    for(const[x,l]of[[-.5,.1],[-.22,.16],[.12,.07],[.38,.13]]){add(g,new THREE.CapsuleGeometry(.028,l,8,14),ice,x,.27-l/2,.02)}}},
{name:'copter',accent:'#ffd21f',screen:'#5b1a14',
  dial(g,anim){const cream=mat('paint','#fff4ea',{repeat:2,coat:1}),red=mat('paint','#d8333f',{repeat:2,coat:1}),chrome=mat('brushed','#d9dde6',{metal:1});
    for(let i=0;i<8;i++)add(g,torus(.49,.08,TAU/8,18),i%2?red:cream,0,0,0,0,0,i*TAU/8);
    add(g,torus(.39,.02),chrome,0,0,.07);add(g,disc(.4,.05),cream,0,0,-.05);
    const prop=new THREE.Group;prop.position.set(0,.68,0);g.add(prop);add(g,new THREE.CylinderGeometry(.022,.022,.14,16),chrome,0,.61,0);
    for(const s of[-1,1])add(prop,ball(.17,1.15,.12,.42),mat('paint',s<0?'#ffd21f':'#2f6fff',{coat:1}),s*.17,0,0,s*.4,0,0);add(prop,ball(.045),red);
    anim.push((d,dt)=>prop.rotation.y+=dt*(3+d.speed*3+(d.air?18:0)))},
  plate(g,anim){const black=mat('paint','#14141b',{coat:1}),white=mat('paint','#fbf7ee',{coat:1,repeat:2}),red=mat('paint','#b8232f',{coat:1,repeat:2});
    add(g,slab(rounded(1.34,.62,.09),.1),red,0,0,-.07);
    const keys=Array.from({length:12},(_,i)=>add(g,box(.094,.16,.05),white,-.565+i*.103,-.19,.01));
    [0,1,3,4,5,7,8,10].forEach(i=>add(g,box(.056,.1,.05),black,-.513+i*.103,-.155,.06));
    anim.push((d,dt,t,s)=>{s.k=(s.k||0)+dt*d.speed*1.6;keys.forEach((k,i)=>k.position.z=.01-(d.speed>1&&floor(s.k)%12===i?.028:0))})}},
{name:'pineapple',accent:'#ffd21f',screen:'#1b3f16',
  dial(g,anim){const rind=mat('scales','#e0a322',{repeat:2,coat:.25,bump:2.2}),leaf=mat('paint','#2f9e44',{coat:.6,repeat:3,side:THREE.DoubleSide}),rim=mat('brass','#c98a1c',{metal:.8});
    add(g,torus(.47,.11),rind,0,0,-.02);add(g,torus(.375,.022),rim,0,0,.08);add(g,disc(.39,.05),mat('scales','#b87d14',{bump:2}),0,0,-.07);
    const blade=new THREE.Shape;blade.moveTo(0,0);blade.quadraticCurveTo(.1,.14,0,.38);blade.quadraticCurveTo(-.07,.14,0,0);
    const crown=[-1.05,-.55,0,.55,1.05].map((a,i)=>{const l=add(g,slab(blade,.018,.008),leaf,sin(a)*.5,cos(a)*.5,-.06-(i%2)*.04,0,0,-a*.75);l.userData.a=-a*.75;return l});
    anim.push((d,dt,t)=>crown.forEach((l,i)=>l.rotation.z=l.userData.a+sin(t*2.4+i)*.04*(1+d.speed*.35)))},
  plate(g,anim){const puff=mat('quilt','#2f6fff',{coat:.7,bump:2}),zip=mat('brushed','#ffd76a',{metal:1});
    add(g,slab(rounded(1.34,.62,.2),.12,.05),puff,0,0,-.08);for(let i=0;i<24;i++)add(g,box(.018,.03,.02,.004),zip,-.6+i*.052,.285,.03);const tab=add(g,box(.06,.14,.025),zip,-.6,.22,.05);
    anim.push((d,dt,t)=>tab.rotation.z=sin(t*3)*.12*min(1,d.speed/4))}},
{name:'pocketwatch',accent:'#9cf06a',screen:'#23401a',
  dial(g,anim){const brass=mat('brass','#d9a441',{metal:1,repeat:2}),ivory=mat('paint','#f2e8cd',{coat:.9,repeat:2}),steel=mat('brushed','#3a3f4a',{metal:1});
    add(g,torus(.47,.075),brass);add(g,torus(.385,.018),brass,0,0,.07);add(g,disc(.44,.07),brass,0,0,-.08);add(g,disc(.39,.04),ivory,0,0,-.04);
    for(let i=0;i<44;i++){const a=i/44*TAU;add(g,box(.016,.04,.05,.005),brass,cos(a)*.545,sin(a)*.545,0,0,0,a-PI/2)}
    add(g,new THREE.CylinderGeometry(.07,.07,.13,20),brass,0,.62,0);add(g,torus(.09,.022),brass,0,.75,0);
    for(let i=0;i<7;i++){const a=2.4+i*.13;add(g,torus(.036,.011,TAU,20),brass,cos(a)*(.62+i*.01),sin(a)*(.62+i*.01)-.02,-.03,0,i%2?.9:0,a)}
    const hand=(len,w)=>{const p=new THREE.Group;p.position.z=.075;g.add(p);add(p,box(w,len,.012,.004),steel,0,len/2,0);return p},sec=hand(.34,.008);
    anim.push((d,dt,t)=>sec.rotation.z=-floor(t)*TAU/60)},
  plate(g,anim){const wood=mat('wood','#8a5228',{coat:.9,repeat:2}),brass=mat('brass','#d9a441',{metal:1});
    add(g,slab(rounded(1.34,.6,.13),.1,.04),wood,0,0,-.07);
    for(const x of[-.59,.59])for(const y of[-.22,.22]){add(g,disc(.032,.04,20),brass,x,y,0);add(g,box(.046,.008,.012,.002),mat('paint','#3a2a12'),x,y,.025,0,0,x*3+y)}
    const cane=add(g,new THREE.CylinderGeometry(.022,.018,1.2,16),mat('wood','#4a2a12',{coat:1}),0,.34,0,0,0,PI/2);add(g,torus(.075,.022,PI*1.25),brass,.62,.4,0,0,0,-.4)}},
];

const STANCE={stand:'',walk:'Moving',sprint:'Sprint',tac:'Tac sprint',slide:'Slide',dive:'Dive',crouch:'Crouch',prone:'Prone',air:'In the air',mantle:'Climb',ride:'Riding'};

export function createDeck(renderer){
  const scene=new THREE.Scene,camera=new THREE.PerspectiveCamera(24,16/9,.1,60);camera.position.set(0,0,14);
  const pmrem=new THREE.PMREMGenerator(renderer);scene.environment=pmrem.fromScene(new RoomEnvironment(),.04).texture;pmrem.dispose();
  scene.add(new THREE.HemisphereLight('#dfe8ff','#241a3a',.35));
  const key=new THREE.DirectionalLight('#fff3e0',1.6);key.position.set(-3,5,6);scene.add(key);
  const rim=new THREE.DirectionalLight('#46b4ff',1.8);rim.position.set(6,-1,2);scene.add(rim);
  // Soft shade behind each instrument so it sits off the picture.
  const shade=(()=>{const c=document.createElement('canvas');c.width=c.height=128;const g=c.getContext('2d'),r=g.createRadialGradient(64,64,10,64,64,64);r.addColorStop(0,'rgba(4,2,16,.62)');r.addColorStop(.6,'rgba(4,2,16,.34)');r.addColorStop(1,'rgba(4,2,16,0)');g.fillStyle=r;g.fillRect(0,0,128,128);return new THREE.CanvasTexture(c)})();
  const shadow=(w,h)=>new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({map:shade,transparent:true,depthWrite:false,toneMapped:false}));
  const flat=map=>new THREE.MeshBasicMaterial({map,transparent:true,toneMapped:false,depthWrite:false});

  function build(w){
    const th=THEMES[w],anim=[],left=new THREE.Group,right=new THREE.Group,state={};
    const back=shadow(1.9,1.9);back.position.z=-.3;left.add(back);
    th.dial(left,anim);
    const face=screen(512,512,(g,W,H,d)=>{glass(th.screen,th.accent)(g,W,H);
      word(g,String(d.speed),256,228,150,'#fff');word(g,'km/h',256,322,44,th.accent);word(g,d.stance||'Ready',256,402,52,'#fff',undefined,330)});
    add(left,new THREE.CircleGeometry(.345,56),flat(face.map),0,0,.05);
    // Glass over the face: only its reflections show.
    add(left,new THREE.SphereGeometry(.7,40,20,0,TAU,0,.52).rotateX(PI/2).translate(0,0,-.545),new THREE.MeshPhysicalMaterial({color:'#000',roughness:.03,metalness:0,clearcoat:1,transparent:true,opacity:.22,blending:THREE.AdditiveBlending,depthWrite:false}),0,0,0);
    // Sprint meter: lamps round the lower rim.
    const lampOn=glow(th.accent,1.2),lampOff=new THREE.MeshPhysicalMaterial({color:'#1a1830',roughness:.25,clearcoat:1});
    const lamps=Array.from({length:14},(_,i)=>{const a=PI*1.18+i/13*PI*.64;return add(left,ball(.026),lampOff,cos(a)*.64,sin(a)*.64,.02)});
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
    const u={left,right,anim,state,face,lamps,lampOn,lampOff,gems,full,empty,pods,tags};scene.add(left,right);return u
  }

  const made=[];let now=null,aspect=1,lagX=0,lagY=0,hurt=0,wasHearts=null,wasReady=[0,0];
  function place(u){
    // Corners of the view at this distance, so it sits the same on any screen shape.
    const hh=Math.tan(camera.fov*PI/360)*14,hw=hh*aspect,k=min(1,aspect/1.5)*hh/3*1.3;
    u.left.scale.setScalar(k*1.04);u.left.userData.base.set(-hw+.82*k,-hh+.72*k,0);
    u.right.scale.setScalar(k*.98);u.right.userData.base.set(hw-1.32*k,-hh+.6*k,0)
  }
  return{
    resize(w,h){aspect=w/h;camera.aspect=aspect;camera.updateProjectionMatrix();if(now)place(now)},
    // Warm up the shaders for one of the six before it is first shown.
    ready(w){made[w]||=build(w);made[w].left.visible=made[w].right.visible=false},
    frame(dt,t,d){
      const u=made[d.who]||=build(d.who);
      if(u!==now){made.forEach(m=>{if(m)m.left.visible=m.right.visible=false});now=u;u.left.visible=u.right.visible=true;place(u);wasHearts=d.hearts}
      if(d.hearts<wasHearts)hurt=1;wasHearts=d.hearts;hurt=max(0,hurt-dt*2.2);
      // The instruments hang from you, so they trail a turn and jolt on a hit.
      const ease=1-Math.exp(-9*dt);lagX+=(max(-.14,min(.14,d.turn*.06))-lagX)*ease;lagY+=(max(-.12,min(.12,d.vy*.009))-lagY)*ease;
      const bob=d.air?0:sin(d.phase*2)*.012*min(1,d.speed/6);
      for(const[side,g]of[[-1,u.left],[1,u.right]]){const b=g.userData.base;g.position.set(b.x+lagX+sin(t*47)*hurt*.06,b.y-lagY+bob+cos(t*53)*hurt*.05,b.z);
        g.rotation.set(-.1+lagY*.6,-side*.3+lagX*.9+sin(t*.7+side)*.025,side*.02)}
      u.face.write({speed:Math.round(d.speed*3.6),stance:STANCE[d.stance]||''});
      const lit=Math.round(d.tac*u.lamps.length);u.lamps.forEach((l,i)=>l.material=i<lit?u.lampOn:u.lampOff);
      u.gems.forEach((g,i)=>{g.s.visible=i<d.full;const a=PI*.5+(i-(d.full-1)/2)*-.27;g.s.position.set(cos(a)*.74,sin(a)*.74+.06,0);g.j.material=i<d.hearts?u.full:u.empty;g.j.rotation.y=t*1.4+i*.6;
        const last=d.hearts<=1&&i<d.hearts;g.j.scale.setScalar(last?1+sin(t*9)*.18:1)});
      const fired=[0,1].some(i=>d.powers[i].ready>wasReady[i]+.5);
      u.pods.forEach((p,i)=>{const q=d.powers[i],wait=min(1,q.ready/q.cool);p.s.write({wait:Math.round(wait*40)/40,secs:Math.ceil(q.ready),key:d.pad?['RT','LT'][i]:['R','T'][i]});
        p.core.material.emissiveIntensity=wait>0?.02:.2+sin(t*3+i)*.06;if(q.ready>wasReady[i]+.5)p.p.userData.pop=1;const pop=p.p.userData.pop=max(0,(p.p.userData.pop||0)-dt*3);p.p.scale.setScalar(1+sin(pop*PI)*.22);wasReady[i]=q.ready});
      u.tags.write({a:d.powers[0].name,b:d.powers[1].name,coins:d.coins});
      const data={speed:d.speed,air:d.air,fired};for(const f of u.anim)f(data,dt,t,u.state);
    },
    // Drawn straight over the finished picture.
    render(){const clear=renderer.autoClear,tm=renderer.toneMapping,ex=renderer.toneMappingExposure;renderer.autoClear=false;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=.95;renderer.setRenderTarget(null);renderer.clearDepth();renderer.render(scene,camera);renderer.autoClear=clear;renderer.toneMapping=tm;renderer.toneMappingExposure=ex},
    dispose(){scene.traverse(o=>{o.geometry?.dispose?.();o.material?.dispose?.()});scene.environment.dispose();cache.forEach(s=>Object.values(s).forEach(t=>t.dispose()));cache.clear()}
  }
}
