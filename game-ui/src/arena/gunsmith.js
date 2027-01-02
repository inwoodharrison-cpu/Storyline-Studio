// Smack Ops 2's guns: real-world shapes (steel, polymer and wood) built in code, each under our own name.
// Every gun faces +x with the hand at the origin and the bore at y=.04, the same as the armoury's other models,
// so reloads, bolts, sights and camos work on them unchanged. Lengths are in metres.
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';

const PI=Math.PI;
let grain=null,wear=null;
const canvasTex=(w,h,draw,srgb)=>{const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);const t=new THREE.CanvasTexture(c);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=8;if(srgb)t.colorSpace=THREE.SRGBColorSpace;return t};
const rnd=i=>{const s=Math.sin(i*127.1+11.7)*43758.5453;return s-Math.floor(s)};
// Oiled wood: long figure along the gun.
export const woodGrain=()=>grain||=canvasTex(512,256,(g,W,H)=>{g.fillStyle='#b9b0a6';g.fillRect(0,0,W,H);for(let i=0;i<260;i++){const y=rnd(i)*H,l=.55+rnd(i+9)*.45;g.strokeStyle=`rgba(${rnd(i+3)>.5?'40,18,6':'255,236,208'},${.08+rnd(i+1)*.3})`;g.lineWidth=.5+rnd(i+2)*3;g.beginPath();g.moveTo(0,y);for(let x=0;x<=W;x+=32)g.lineTo(x,y+Math.sin(x*.015*l+i)*5*rnd(i+5));g.stroke()}},true);
// Handling wear: how rough each patch is, with fine scratches polished into it.
export const wearMap=()=>wear||=canvasTex(256,256,(g,W,H)=>{g.fillStyle='rgb(0,215,0)';g.fillRect(0,0,W,H);for(let i=0;i<900;i++){g.fillStyle=`rgba(0,${120+rnd(i)*135|0},0,.25)`;g.beginPath();g.arc(rnd(i+1)*W,rnd(i+2)*H,1+rnd(i+3)*9,0,7);g.fill()}for(let i=0;i<120;i++){g.strokeStyle='rgba(0,110,0,.5)';g.lineWidth=.6;const x=rnd(i+4)*W,y=rnd(i+5)*H,a=rnd(i+6)*.5-.25;g.beginPath();g.moveTo(x,y);g.lineTo(x+Math.cos(a)*30*rnd(i+7),y+Math.sin(a)*30);g.stroke()}});

function gun(){
  const root=new THREE.Group(),mats={},part=n=>{const g=new THREE.Group();g.name=n;root.add(g);return g};
  const body=part('body'),mag=part('mag'),bolt=part('bolt'),fore=part('fore');
  const M=n=>mats[n]||=Object.assign(new THREE.MeshStandardMaterial({color:'#444',metalness:.8,roughness:.4,roughnessMap:wearMap()}),{name:n});
  const add=(to,geo,m,x,y,z=0,rz=0)=>{const o=new THREE.Mesh(geo,M(m));o.position.set(x,y,z);o.rotation.z=rz;to.add(o);return o};
  // A side profile, given as [x,y] corners, milled to a thickness with its edges broken.
  const plate=(m,pts,w,{to=body,z=0,b=.004}={})=>{const s=new THREE.Shape();pts.forEach(([x,y],i)=>i?s.lineTo(x,y):s.moveTo(x,y));const g=new THREE.ExtrudeGeometry(s,{depth:Math.max(.002,w-b*2),bevelThickness:b,bevelSize:b,bevelOffset:-b,bevelSegments:2,curveSegments:10});g.translate(0,0,-(w-b*2)/2);const u=g.attributes.uv;for(let i=0;i<u.count;i++)u.setXY(i,u.getX(i)*3,u.getY(i)*6);return add(to,g,m,0,0,z)};
  const box=(m,x,y,w,h,d,{to=body,z=0,rz=0,r=.004}={})=>add(to,new RoundedBoxGeometry(w,h,d,2,Math.min(r,w/2.1,h/2.1,d/2.1)),m,x,y,z,rz);
  const tube=(m,x0,x1,r,{y=.04,z=0,to=body,r2=r,seg=20}={})=>add(to,new THREE.CylinderGeometry(r2,r,x1-x0,seg),m,(x0+x1)/2,y,z,-PI/2);
  const pin=(m,x,y,r,w,to=body)=>{const o=add(to,new THREE.CylinderGeometry(r,r,w,12),m,x,y,0);o.rotation.x=PI/2;return o};
  const ring=(m,x,y,r,t,to=body)=>{const o=add(to,new THREE.TorusGeometry(r,t,8,24),m,x,y);o.rotation.y=PI/2;return o};
  // Picatinny rail: a base with its cross slots.
  const rail=(x0,x1,y,to=body)=>{box('dark',(x0+x1)/2,y,x1-x0,.008,.022,{to});for(let x=x0+.006;x<x1-.004;x+=.014)box('dark',x,y+.007,.008,.007,.026,{to,r:.001})};
  const grip=(m='grip',x=0,rake=.022)=>{plate(m,[[x-.012,.002],[x+.034,.002],[x+.012-rake*.3,-.105],[x-.012-rake,-.112],[x-.038-rake,-.1]],.032,{b:.007});for(let i=0;i<5;i++)box('dark',x-.008-rake*i*.18,-.03-i*.015,.026,.003,.034,{rz:.28,r:.001})};
  const trigger=(x=.06)=>{plate('steel',[[x+.002,.002],[x+.009,.002],[x+.006,-.022],[x-.003,-.032],[x-.002,-.02]],.008,{b:.0015});const g=new THREE.TorusGeometry(.03,.0035,6,24,PI);const o=add(body,g,'dark',x-.002,.001);o.rotation.z=PI;o.scale.y=1.25};
  // Magazines: straight, curved or drum, with pressed ribs.
  const magazine=(x,y,len,wide,curve=0,m='dark',d=.026)=>{const n=8,front=[],back=[];for(let i=0;i<=n;i++){const t=i/n,yy=y-len*t,off=curve*t*t;front.push([x+wide/2+off,yy]);back.push([x-wide/2+off*.92,yy-(curve*.18)*t])}plate(m,[...front,...back.reverse()],d,{to:mag,b:.004});for(const s of[-1,1])for(const k of[-.18,.18])for(let i=1;i<6;i++){const t=i/6.5;box(m,x+wide*k+curve*t*t,y-len*t-.008,.005,len/9,.004,{to:mag,z:s*d/2,rz:curve*t*3.2,r:.001})}box('steel',x+curve,y-len-curve*.09,wide+.008,.01,d+.006,{to:mag,rz:curve*2.6})};
  const drum=(x,y,r,d=.07)=>{const o=pin('dark',x,y-r,r,d,mag);o.material=M('dark');ring('steel',x,y-r,r*.6,.004,mag).rotation.y=0;for(const s of[-1,1]){const p=pin('steel',x,y-r,.014,.006,mag);p.position.z=s*(d/2+.002)}box('dark',x,y-.012,.05,.04,.03,{to:mag})};
  const ironFront=(x,base,top)=>{box('steel',x,(base+top)/2,.016,top-base,.012);for(const s of[-1,1])box('steel',x,top+.006,.012,.018,.004,{z:s*.011});box('dark',x,top+.004,.003,.014,.003,{r:.001})};
  const ironRear=(x,top)=>{box('steel',x,top-.006,.03,.012,.026);for(const s of[-1,1])box('steel',x,top+.004,.016,.012,.007,{z:s*.009})};
  const muzzleBrake=(x,r=.017,len=.05)=>{tube('steel',x,x+len,r);for(let i=0;i<3;i++)for(const s of[-1,1])box('dark',x+.01+i*.013,.04,.005,r*.9,.004,{z:s*r,r:.001})};
  // A telescopic sight: tube, bells, turrets, glass and rings.
  const scope=(x,y,len,r=.02)=>{tube('dark',x-len/2,x+len/2,r*.72,{y});tube('dark',x+len/2-.02,x+len/2+.07,r*.74,{y,r2:r*1.28});tube('dark',x+len/2+.07,x+len/2+.1,r*1.3,{y});tube('dark',x-len/2-.06,x-len/2+.01,r*1.08,{y,r2:r*.75});
    for(const[gx,gr,face]of[[x+len/2+.101,r*1.16,1],[x-len/2-.061,r*.95,-1]]){const o=new THREE.Mesh(new THREE.CircleGeometry(gr,28),Object.assign(new THREE.MeshStandardMaterial({color:'#1a2c4a',metalness:1,roughness:.04,envMapIntensity:2.2}),{name:'lens'}));o.position.set(gx,y,0);o.rotation.y=face*PI/2;body.add(o)}
    box('dark',x,y+r*.9,.028,.018,.028);pin('dark',x,y,r*.55,r*2.9);tube('steel',x-.01,x+.01,.009,{y:y+r*1.35});for(const s of[-1,1]){ring('steel',x+s*len*.28,y,r*.8,.005);box('steel',x+s*len*.28,y-r*1.05,.018,r*1.1,.016)}};
  const bipod=(x,y)=>{for(const s of[-1,1]){const o=add(body,new THREE.CylinderGeometry(.005,.006,.15,10),'steel',x-.055,y-.02,s*.022,PI/2-.16);o.rotation.x=0}box('steel',x+.02,y+.008,.024,.016,.05)};
  const vents=(x0,x1,y,half,n,h=.012)=>{for(let i=0;i<n;i++)for(const s of[-1,1])box('dark',x0+(i+.5)*(x1-x0)/n,y,(x1-x0)/n*.55,h,.003,{z:s*half,r:.001,to:fore})};
  const done=()=>{for(const[n,x,y]of[['muzzle',.7,.04],['sight',0,.12]]){const g=new THREE.Group();g.name=n;g.position.set(x,y,0);root.add(g)}return root};
  return{root,body,mag,bolt,fore,M,add,plate,box,tube,pin,ring,rail,grip,trigger,magazine,drum,ironFront,ironRear,muzzleBrake,scope,bipod,vents,done};
}

// ---------------------------------------------------------------- the designs
const charging=(k,x,y)=>{k.box('steel',x,y,.05,.012,.012,{to:k.bolt,z:.022});k.box('steel',x-.015,y,.012,.012,.02,{to:k.bolt,z:.034})};
const ejection=(k,x,y,w=.08,half=.024)=>{k.box('steel',x,y,w,.022,.002,{z:half,r:.001,to:k.bolt})};
const carbineStock=(k,m)=>{k.tube('steel',-.2,-.045,.017,{y:.035});k.plate(m,[[-.31,.068],[-.15,.062],[-.14,.02],[-.2,.012],[-.25,-.048],[-.305,-.062],[-.315,-.04]],.04,{b:.008});k.box('dark',-.316,.005,.012,.13,.044)};

const DESIGNS={
  m4(k){ // the classic flat-top carbine
    k.plate('pearl',[[-.055,.012],[-.05,.072],[.23,.072],[.232,.018],[.19,.012]],.046);k.plate('steel',[[-.045,.014],[.2,.014],[.2,-.012],[.165,-.02],[.16,-.038],[.1,-.038],[.095,-.012],[.03,-.006],[-.04,-.004]],.038);
    k.rail(-.045,.225,.078);k.grip();k.trigger(.055);k.magazine(.132,-.02,.14,.056,.026,'dark');ejection(k,.09,.05);charging(k,-.045,.068);carbineStock(k,'orange');
    k.tube('orange',.235,.44,.032,{to:k.fore,seg:12});k.rail(.235,.43,.074,k.fore);k.vents(.25,.43,.045,.031,6);k.ring('steel',.235,.04,.032,.006);k.tube('steel',.44,.6,.011);k.ironFront(.475,.045,.095);k.muzzleBrake(.6,.015,.055);k.ironRear(-.01,.098);for(const x of[.0,.09,.16])k.pin('dark',x,.022,.005,.05)},
  ak(k){ // stamped receiver, wood furniture, the banana magazine
    k.plate('pearl',[[-.07,.01],[-.065,.062],[.23,.062],[.235,.004],[-.04,-.002]],.044);k.plate('steel',[[-.06,.062],[-.02,.086],[.17,.086],[.2,.062]],.036);for(let i=0;i<5;i++)k.box('dark',-.02+i*.04,.084,.006,.004,.038,{r:.001});
    k.grip('orange',-.005,.03);k.trigger(.052);k.magazine(.15,.002,.19,.062,.085,'steel',.028);ejection(k,.1,.046,.09,.023);charging(k,.12,.052);
    k.plate('orange',[[-.07,.06],[-.09,.056],[-.31,.028],[-.33,-.07],[-.29,-.078],[-.16,-.022],[-.06,.002]],.036,{b:.009});k.box('steel',-.325,-.024,.012,.105,.04,{rz:-.18});
    k.plate('orange',[[.235,.008],[.25,-.016],[.4,-.004],[.405,.036],[.235,.036]],.05,{to:k.fore,b:.01});k.plate('orange',[[.25,.052],[.39,.052],[.385,.082],[.26,.082]],.034,{to:k.fore,b:.009});k.vents(.27,.37,.068,.017,4,.008);
    k.tube('steel',.23,.62,.01);k.tube('steel',.25,.45,.009,{y:.072});k.box('steel',.46,.055,.026,.048,.022);k.ring('steel',.41,.04,.022,.006);k.ironFront(.575,.04,.105);k.ironRear(.215,.096);k.muzzleBrake(.62,.014,.045)},
  scar(k){ // the tall monolithic upper with a folding polymer stock
    k.plate('pearl',[[-.07,.018],[-.07,.08],[.4,.08],[.43,.066],[.43,.012],[.24,.012]],.05);k.plate('orange',[[-.06,.018],[.22,.018],[.2,-.014],[.17,-.02],[.165,-.04],[.095,-.04],[.09,-.008],[-.05,-.002]],.044);
    k.rail(-.06,.4,.086);k.grip('orange');k.trigger(.052);k.magazine(.13,-.03,.13,.066,.016);ejection(k,.1,.048,.09,.026);charging(k,.24,.058);k.vents(.25,.4,.04,.026,4,.02);
    k.plate('orange',[[-.07,.076],[-.31,.076],[-.33,.062],[-.33,-.066],[-.29,-.07],[-.25,-.012],[-.12,0],[-.07,.02]],.042,{b:.008});k.plate('dark',[[-.14,.052],[-.24,.052],[-.24,.012],[-.16,.016]],.046);
    k.tube('steel',.43,.58,.012);k.ironFront(.41,.082,.118);k.ironRear(-.035,.118);k.muzzleBrake(.58,.017,.06)},
  famas(k){ // bullpup with the long carrying handle
    k.plate('pearl',[[-.25,-.065],[-.25,.07],[.36,.07],[.4,.048],[.4,.012],[.14,.006],[.1,-.012],[-.03,-.014],[-.07,-.065]],.05,{b:.01});
    k.plate('steel',[[-.16,.09],[-.13,.15],[.25,.15],[.31,.075],[.28,.072],[.23,.128],[-.11,.128],[-.135,.075]],.022);
    k.grip('orange');k.trigger(.055);k.plate('dark',[[.07,0],[.13,-.09],[.11,-.096],[.05,-.01]],.014);k.magazine(-.14,-.06,.12,.05,.012,'steel');ejection(k,-.1,.04,.08,.026);charging(k,.08,.118);
    k.box('dark',-.255,.002,.014,.14,.054);k.vents(.15,.36,.04,.026,7,.018);k.tube('steel',.4,.52,.012);k.muzzleBrake(.52,.018,.07);k.ironFront(.29,.085,.115);k.bipod(.33,.02)},
  acr(k){ // smooth modern polymer rifle
    k.plate('pearl',[[-.065,.012],[-.065,.074],[.24,.074],[.25,.014]],.048,{b:.008});k.plate('orange',[[-.055,.014],[.215,.014],[.2,-.016],[.165,-.04],[.095,-.038],[.085,-.008],[-.045,-.004]],.044,{b:.007});
    k.rail(-.055,.43,.08);k.grip('grip');k.trigger(.055);k.magazine(.13,-.028,.135,.056,.022,'orange');ejection(k,.09,.046,.085,.025);charging(k,.16,.066);
    k.plate('orange',[[.25,.012],[.44,.022],[.45,.06],[.43,.072],[.25,.072]],.05,{to:k.fore,b:.01});k.vents(.27,.42,.048,.026,5,.01);
    k.plate('orange',[[-.065,.07],[-.3,.06],[-.325,-.068],[-.285,-.072],[-.23,-.008],[-.065,.016]],.036,{b:.008});k.box('dark',-.322,-.004,.012,.13,.042,{rz:-.1});k.tube('steel',.45,.57,.012);k.muzzleBrake(.57,.016,.05);k.ironFront(.41,.082,.11);k.ironRear(-.03,.11)},
  mp5(k){ // roller-delayed SMG with its ring front sight
    k.tube('pearl',-.06,.26,.028,{y:.052});k.plate('pearl',[[-.06,.052],[.2,.052],[.2,.008],[-.05,.002]],.04);k.grip('grip');k.trigger(.05);k.magazine(.15,.006,.17,.036,.05,'steel',.022);
    k.plate('orange',[[.17,.012],[.31,.016],[.315,.052],[.17,.058]],.052,{to:k.fore,b:.014});k.tube('steel',.06,.34,.012,{y:.085});k.box('steel',.24,.102,.02,.02,.008,{to:k.bolt});ejection(k,.07,.056,.06,.029);
    k.plate('orange',[[-.06,.072],[-.1,.07],[-.27,.038],[-.285,-.07],[-.25,-.074],[-.18,-.004],[-.06,.012]],.032,{b:.008});k.tube('steel',.26,.4,.011);k.ring('steel',.31,.098,.02,.005);k.box('steel',.31,.072,.012,.03,.012);k.box('dark',.31,.098,.003,.016,.003,{r:.001});k.pin('dark',-.02,.1,.018,.03);k.tube('steel',.4,.43,.015)},
  ump(k){ // boxy polymer .45
    k.plate('pearl',[[-.06,.014],[-.06,.078],[.25,.078],[.28,.06],[.28,.016]],.05,{b:.006});k.rail(-.05,.26,.084);k.grip('grip');k.trigger(.055);k.plate('orange',[[-.05,.016],[.2,.016],[.195,-.018],[.115,-.022],[.1,-.002],[-.04,-.002]],.046);
    k.magazine(.152,-.018,.15,.048,.008,'dark',.03);ejection(k,.07,.052,.07,.027);charging(k,.19,.064);k.plate('orange',[[-.06,.066],[-.3,.066],[-.315,-.07],[-.285,-.072],[-.255,.02],[-.12,.018],[-.06,.02]],.026,{b:.006});k.plate('dark',[[-.14,.05],[-.25,.05],[-.235,.028],[-.15,.03]],.03);
    k.vents(.2,.27,.04,.027,3,.022);k.tube('steel',.28,.36,.015);k.ironFront(.25,.085,.115);k.ironRear(-.02,.115)},
  p90(k){ // bullpup PDW with the magazine lying on top
    k.plate('pearl',[[-.22,-.05],[-.22,.07],[.22,.07],[.27,.04],[.25,-.03],[.19,-.05],[.16,-.012],[.11,-.012],[.08,-.085],[.04,-.085],[.04,-.006],[.0,-.004],[-.06,-.07],[-.12,-.05]],.054,{b:.014});
    k.box('blue',.01,.093,.27,.026,.036,{to:k.mag,r:.008});for(let i=0;i<12;i++)k.box('steel',-.11+i*.022,.093,.008,.027,.038,{to:k.mag,r:.002});k.rail(.14,.23,.118);for(const x of[.15,.22])k.box('steel',x,.092,.014,.048,.02);k.ring('steel',.185,.137,.016,.004);
    k.grip('grip',0,.005);k.trigger(.07);ejection(k,-.14,.01,.05,.028);charging(k,.12,.046);k.box('dark',-.226,.01,.012,.115,.056);k.tube('steel',.26,.36,.011);k.muzzleBrake(.36,.015,.035)},
  uzi(k){ // stamped box with the magazine in the grip
    k.box('pearl',.07,.048,.28,.068,.048,{r:.008});k.plate('steel',[[-.06,.082],[.2,.082],[.19,.094],[-.05,.094]],.036);k.grip('orange',0,.01);k.trigger(.055);k.magazine(-.006,-.1,.1,.034,0,'steel',.022);charging(k,.08,.1);
    k.plate('orange',[[.1,.014],[.2,.014],[.205,-.014],[.11,-.018]],.046,{to:k.fore});k.tube('steel',.21,.25,.019);k.tube('steel',.25,.31,.011);k.ironFront(.19,.09,.118);k.ironRear(-.045,.118);for(let i=0;i<7;i++)k.box('dark',-.01+i*.028,.048,.006,.05,.05,{r:.001});
    for(const s of[-1,1]){k.tube('steel',-.23,-.07,.005,{y:.066,z:s*.018});k.tube('steel',-.23,-.07,.005,{y:.02,z:s*.018})}k.box('steel',-.235,.04,.012,.08,.048)},
  rpd(k){ // belt-fed with a drum and a wooden stock
    k.plate('pearl',[[-.09,.006],[-.085,.072],[.24,.072],[.25,.004]],.05);k.plate('steel',[[-.06,.072],[-.02,.092],[.18,.092],[.2,.072]],.044);k.grip('orange',-.005,.028);k.trigger(.055);k.drum(.16,.004,.075,.075);charging(k,.08,.048);ejection(k,.07,.04,.07,.026);
    k.plate('orange',[[-.09,.066],[-.33,.046],[-.35,-.08],[-.3,-.084],[-.19,-.012],[-.09,.008]],.038,{b:.01});k.box('steel',-.345,-.018,.012,.125,.042,{rz:-.14});
    k.plate('orange',[[.25,.004],[.42,.01],[.42,.048],[.25,.05]],.056,{to:k.fore,b:.012});k.tube('steel',.25,.72,.013);k.tube('steel',.25,.56,.01,{y:.074});k.bipod(.6,.02);k.ironFront(.66,.04,.11);k.ironRear(.2,.108);k.muzzleBrake(.72,.017,.04)},
  m249(k){ // squad machine gun: box magazine, carry handle, heat shield
    k.plate('pearl',[[-.09,0],[-.09,.078],[.28,.078],[.29,.004]],.056,{b:.006});k.rail(-.08,.18,.084);k.grip('grip');k.trigger(.055);k.box('orange',.145,-.065,.11,.115,.085,{to:k.mag,r:.012});k.box('steel',.145,-.006,.09,.01,.06,{to:k.mag});charging(k,.09,.04);ejection(k,.04,.036,.07,.029);
    k.plate('orange',[[-.09,.072],[-.31,.068],[-.33,-.072],[-.29,-.076],[-.22,-.004],[-.09,.002]],.05,{b:.012});k.plate('orange',[[.25,.004],[.43,.012],[.43,.05],[.25,.052]],.06,{to:k.fore,b:.012});
    k.tube('steel',.29,.68,.016);k.box('steel',.4,.09,.2,.02,.036,{r:.006});k.vents(.31,.49,.09,.019,6,.008);k.plate('steel',[[.27,.09],[.29,.15],[.38,.15],[.4,.102],[.385,.102],[.37,.138],[.3,.138],[.286,.09]],.012);k.tube('steel',.28,.56,.011,{y:.008});k.bipod(.58,.012);k.ironFront(.63,.05,.115);k.muzzleBrake(.68,.019,.045)},
  pump(k){ // pump-action twelve gauge
    k.plate('pearl',[[-.07,.006],[-.06,.07],[.17,.07],[.19,.012],[.1,0]],.046,{b:.008});k.plate('orange',[[-.06,.064],[-.1,.05],[-.31,.022],[-.33,-.072],[-.29,-.08],[-.13,-.022],[-.07,-.07],[-.035,-.076],[0,.002],[-.06,.006]],.038,{b:.012});k.box('dark',-.325,-.028,.014,.108,.042,{rz:-.16});
    k.trigger(.045);k.tube('steel',.18,.64,.015,{y:.05});k.tube('steel',.18,.56,.012,{y:.018});k.tube('orange',.27,.42,.025,{y:.018,to:k.fore,seg:16});for(let i=0;i<7;i++)k.ring('dark',.285+i*.02,.018,.026,.0025,k.fore);
    ejection(k,.07,.044,.075,.024);k.box('steel',.6,.035,.016,.04,.02);k.box('steel',.63,.07,.008,.012,.006)},
  lever(k){ // lever-action with the loop you can spin it round
    k.plate('steel',[[-.06,.004],[-.06,.07],[.13,.07],[.14,.006]],.042,{b:.008});k.plate('orange',[[-.06,.062],[-.13,.04],[-.31,.022],[-.33,-.076],[-.28,-.084],[-.11,-.028],[-.055,-.008]],.036,{b:.012});k.box('steel',-.325,-.028,.012,.11,.038,{rz:-.14});
    const loop=new THREE.TorusGeometry(.04,.006,8,28);const o=k.add(k.bolt,loop,'steel',.012,-.038);o.scale.set(1.4,.9,1);k.box('steel',.07,-.004,.06,.01,.012,{to:k.bolt});k.trigger(.05);
    k.tube('steel',.14,.52,.016,{y:.052});k.tube('steel',.14,.5,.013,{y:.018});k.plate('orange',[[.14,.002],[.31,.008],[.31,.046],[.14,.048]],.05,{to:k.fore,b:.014});k.ring('steel',.46,.035,.022,.006);k.box('steel',.5,.075,.01,.014,.008);k.box('steel',.1,.078,.024,.012,.02)},
  drumshot(k){ // full-auto twelve gauge with a drum
    k.plate('pearl',[[-.09,.006],[-.09,.082],[.3,.082],[.31,.012]],.055,{b:.012});k.grip('grip');k.trigger(.052);k.drum(.155,.004,.082,.08);charging(k,.1,.09);k.plate('orange',[[-.09,.076],[-.3,.064],[-.32,-.07],[-.28,-.074],[-.2,-.006],[-.09,.008]],.046,{b:.012});
    k.plate('orange',[[.31,.012],[.44,.018],[.44,.07],[.31,.076]],.058,{to:k.fore,b:.012});k.vents(.32,.43,.046,.03,4,.026);k.tube('steel',.44,.58,.018);k.muzzleBrake(.58,.022,.05);k.ironFront(.38,.076,.125);k.ironRear(-.03,.118)},
  m9(k){ // service automatic
    k.plate('steel',[[-.04,.026],[-.035,.066],[.165,.066],[.17,.034],[.17,.026]],.028,{to:k.bolt});k.plate('pearl',[[-.04,.028],[.155,.028],[.15,.008],[.08,.004],[-.02,0]],.03);k.grip('grip',-.004,.018);k.trigger(.046);k.magazine(-.012,-.1,.02,.044,0,'steel',.028);
    for(let i=0;i<6;i++)k.box('dark',-.025+i*.009,.047,.004,.026,.031,{to:k.bolt,r:.001});k.box('dark',.16,.072,.008,.012,.006,{to:k.bolt});k.box('dark',-.028,.072,.012,.012,.02,{to:k.bolt});k.tube('steel',.17,.182,.008,{y:.048});k.box('dark',.07,.05,.05,.018,.002,{z:.015,to:k.bolt})},
  deagle(k){ // the big hand cannon
    k.plate('pearl',[[-.045,.028],[-.04,.08],[.2,.08],[.215,.062],[.215,.03]],.036,{to:k.bolt});k.plate('steel',[[-.04,.03],[.2,.03],[.19,.006],[.09,.002],[-.025,0]],.034);k.grip('grip',-.006,.022);k.trigger(.048);k.magazine(-.016,-.104,.022,.054,0,'steel',.032);k.rail(.06,.19,.086,k.bolt);
    for(let i=0;i<6;i++)k.box('dark',-.028+i*.01,.055,.005,.034,.039,{to:k.bolt,r:.001});k.box('dark',-.03,.09,.014,.014,.022,{to:k.bolt});k.box('dark',.205,.09,.008,.016,.007,{to:k.bolt});k.tube('dark',.214,.218,.012,{y:.056})},
  usp(k){ // polymer .45
    k.plate('steel',[[-.038,.028],[-.035,.07],[.17,.07],[.178,.028]],.03,{to:k.bolt,b:.006});k.plate('pearl',[[-.038,.03],[.172,.03],[.17,.01],[.08,.002],[-.02,0]],.032,{b:.006});k.grip('orange',-.004,.018);k.trigger(.046);k.magazine(-.012,-.1,.022,.048,0,'dark',.03);
    for(let i=0;i<5;i++)k.box('dark',-.024+i*.01,.05,.005,.03,.033,{to:k.bolt,rz:-.2,r:.001});k.box('dark',.16,.077,.01,.014,.007,{to:k.bolt});k.box('dark',-.026,.077,.014,.014,.022,{to:k.bolt})},
  bolt(k){ // chassis bolt rifle with a skeleton stock, big scope and bipod
    k.plate('pearl',[[-.07,.01],[-.07,.062],[.2,.062],[.2,.006]],.044,{b:.007});k.tube('steel',-.075,.2,.022,{y:.066});k.plate('orange',[[.2,.008],[.46,.018],[.46,.05],[.2,.056]],.048,{to:k.fore,b:.01});k.vents(.22,.44,.034,.025,7,.014);
    k.grip('grip',-.006,.02);k.trigger(.05);k.magazine(.125,.004,.085,.062,.004,'dark',.028);k.tube('steel',-.13,-.075,.009,{y:.066,to:k.bolt});k.box('steel',-.028,.052,.012,.012,.06,{to:k.bolt,z:.032});{const b=new THREE.SphereGeometry(.014,14,10);k.add(k.bolt,b,'dark',-.028,.04,.068)}
    k.plate('orange',[[-.07,.056],[-.14,.064],[-.33,.064],[-.35,.048],[-.35,-.07],[-.31,-.072],[-.27,-.036],[-.28,.012],[-.12,.01],[-.07,.012]],.038,{b:.009});k.box('orange',-.24,.08,.13,.03,.036,{r:.012});k.box('dark',-.352,-.008,.014,.125,.044);
    k.tube('steel',.2,.74,.014,{r2:.011});for(let i=0;i<6;i++)k.box('dark',.5+i*.035,.04,.022,.004,.029,{r:.001});k.muzzleBrake(.74,.02,.065);k.scope(.05,.125,.19,.022);k.bipod(.43,.022)},
  fifty(k){ // the .50: long receiver, fluted barrel, arrowhead brake
    k.plate('pearl',[[-.16,0],[-.16,.09],[.32,.09],[.36,.07],[.36,.012],[.18,0]],.06,{b:.008});k.rail(-.08,.3,.096);k.grip('grip',-.006,.02);k.trigger(.05);k.magazine(.14,.002,.11,.1,.006,'steel',.036);charging(k,.07,.056);ejection(k,.03,.05,.1,.031);
    k.plate('orange',[[-.16,.078],[-.34,.07],[-.36,-.07],[-.31,-.078],[-.22,-.01],[-.16,.004]],.048,{b:.012});k.box('dark',-.362,0,.018,.14,.054);k.vents(.2,.34,.045,.031,4,.04);
    k.tube('steel',.36,.76,.019);for(const s of[-1,1])for(const y of[.028,.052])k.box('dark',.55,y,.34,.005,.004,{z:s*.018,r:.001});k.plate('steel',[[.76,.012],[.83,.024],[.83,.056],[.76,.068]],.07,{b:.004});for(const x of[.775,.8])k.box('dark',x,.04,.01,.028,.074,{r:.001});k.scope(.06,.15,.2,.024);k.bipod(.44,.004)},
  mosin(k){ // long wooden bolt rifle
    k.plate('orange',[[-.33,-.07],[-.335,.03],[-.14,.05],[-.07,.044],[-.02,.046],[.5,.042],[.5,.014],[.2,.006],[.1,-.002],[.0,-.006],[-.06,-.05],[-.1,-.052],[-.14,-.026]],.042,{b:.014});k.box('steel',-.333,-.02,.01,.1,.044);
    k.tube('steel',-.07,.2,.019,{y:.058});k.plate('orange',[[.2,.052],[.46,.052],[.46,.07],[.2,.072]],.03,{to:k.fore,b:.009});k.tube('steel',.2,.74,.012,{r2:.009,y:.048});for(const x of[.3,.48])k.ring('steel',x,.04,.027,.005);
    k.trigger(.048);k.magazine(.1,.002,.035,.07,0,'steel',.024);k.tube('steel',-.11,-.07,.008,{y:.058,to:k.bolt});k.box('steel',-.04,.05,.01,.01,.055,{to:k.bolt,z:.03});k.add(k.bolt,new THREE.SphereGeometry(.012,14,10),'steel',-.04,.046,.062);k.scope(.04,.11,.16,.017);k.ironFront(.71,.052,.085)},
  rocket(k){ // shoulder launcher with the warhead on show
    k.tube('steel',-.22,.4,.032,{y:.05});k.tube('orange',-.08,.08,.04,{y:.05,to:k.fore});k.tube('orange',.16,.3,.04,{y:.05,to:k.fore});k.tube('steel',-.32,-.22,.07,{y:.05,r2:.032});k.ring('dark',-.32,.05,.07,.006);k.grip('grip',0,.016);k.trigger(.052);k.plate('orange',[[.17,.012],[.21,.012],[.19,-.085],[.155,-.08]],.03);
    k.tube('blue',.4,.47,.03,{y:.05,to:k.mag,r2:.062});k.tube('blue',.47,.58,.062,{y:.05,to:k.mag});k.tube('blue',.58,.7,.062,{y:.05,to:k.mag,r2:.008});k.ring('dark',.52,.05,.063,.004,k.mag);k.box('steel',.06,.11,.07,.04,.02);k.box('dark',.06,.14,.012,.03,.012);k.ironFront(.32,.08,.14)},
};

export const DESIGN_KEYS=Object.keys(DESIGNS);
export function buildGun(name){const k=gun();(DESIGNS[name]||DESIGNS.m4)(k);return k.done()}
