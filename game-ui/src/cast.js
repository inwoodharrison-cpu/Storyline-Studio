// The five cast members and the Director, as toys who walk the factory floor.
// Built from their reference sheets (assets/cast): same shapes, same colours, same signature things.
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {fuse} from './fuse.js';

const V=(x,y,z)=>new THREE.Vector3(x,y,z),TAU=Math.PI*2;
function kit(){
  const mats=new Map(),M=(color,rough=.55,extra={})=>{const key=color+rough+(extra.map?extra.map.uuid:'')+(extra.metalness||0);let m=mats.get(key);if(!m){m=new THREE.MeshStandardMaterial({color,roughness:rough,metalness:0,...extra});mats.set(key,m)}return m};
  const add=(to,geo,mat,x=0,y=0,z=0,sx=1,sy=1,sz=1)=>{const o=new THREE.Mesh(geo,mat);o.position.set(x,y,z);o.scale.set(sx,sy,sz);o.castShadow=true;to.add(o);return o};
  const ball=(to,mat,r,x,y,z,sx,sy,sz)=>add(to,new THREE.SphereGeometry(r,24,18),mat,x,y,z,sx,sy,sz);
  const box=(to,mat,w,h,d,x,y,z,round=.04)=>add(to,new RoundedBoxGeometry(w,h,d,3,Math.min(round,w/2.01,h/2.01,d/2.01)),mat,x,y,z);
  const pill=(to,mat,r,len,x,y,z,sx,sy,sz)=>add(to,new THREE.CapsuleGeometry(r,len,8,18),mat,x,y,z,sx,sy,sz);
  const tube=(to,mat,top,bottom,h,x,y,z,sx,sy,sz)=>add(to,new THREE.CylinderGeometry(top,bottom,h,24),mat,x,y,z,sx,sy,sz);
  const ring=(to,mat,r,t,x,y,z,arc=TAU)=>add(to,new THREE.TorusGeometry(r,t,10,28,arc),mat,x,y,z);
  const hose=(to,mat,points,r)=>add(to,new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points.map(p=>V(...p))),40,r,10),mat);
  const group=(to,x=0,y=0,z=0)=>{const g=new THREE.Group();g.position.set(x,y,z);to.add(g);return g};
  return{M,add,ball,box,pill,tube,ring,hose,group};
}
// A picture painted once and wrapped round a body: crochet squares and rugby stripes.
function painted(draw){const c=document.createElement('canvas');c.width=c.height=256;draw(c.getContext('2d'));const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.wrapS=THREE.RepeatWrapping;t.anisotropy=4;return t}
const crochet=()=>painted(g=>{const s=64,ground=['#e65312','#f5a300'];for(let y=0;y<4;y++)for(let x=0;x<4;x++){g.fillStyle=ground[(x+y)%2];g.fillRect(x*s,y*s,s,s);const cx=x*s+32,cy=y*s+32;g.fillStyle=(x+y)%2?'#fff0b0':'#ffc414';for(let i=0;i<8;i++){g.beginPath();g.arc(cx+Math.cos(i*TAU/8)*17,cy+Math.sin(i*TAU/8)*17,9,0,TAU);g.fill()}g.fillStyle='#d9420b';g.beginPath();g.arc(cx,cy,9,0,TAU);g.fill()}});
const stripes=()=>painted(g=>{g.fillStyle='#f3ecdc';g.fillRect(0,0,256,256);g.fillStyle='#c4141f';for(let i=0;i<5;i++)g.fillRect(0,18+i*52,256,26)});

// One skeleton for everybody: two legs, two arms, a body and a head. o says how big each is.
function frame(k,o){
  const root=new THREE.Group(),body=k.group(root,0,o.hip,0),legs=[],arms=[];
  for(const side of[-1,1]){const leg=k.group(root,side*o.stance,o.hip,0);o.leg(leg,side);legs.push(leg)}
  o.torso(body);
  for(const side of[-1,1]){const arm=k.group(body,side*o.shoulder[0],o.shoulder[1],0);arm.userData.side=side;arm.rotation.z=side*(o.flare??.12);o.arm(arm,side);arms.push(arm)}
  const head=k.group(body,0,o.neck,0);o.head(head);
  return{root,body,head,legs,arms,hip:o.hip,step:o.step,height:o.height};
}
// The family face: two tiny glossy dots close together under one thick flat eyebrow, and no mouth.
function face(k,head,y,z,{brow=.2,skin}){
  const eye=k.M('#120b08',.08),hair=k.M('#3a2418',.8);
  for(const x of[-.038,.038])k.ball(head,eye,.027,x,y,z);
  for(const x of[-brow/4-.005,brow/4+.005])k.box(head,hair,brow/2,.045,.05,x,y+.072,z-.005,.014);
}
const ears=(k,head,skin,x,y,r,z=0)=>{for(const s of[-1,1]){k.ball(head,skin,r,s*x,y,z,.62,1,.5);k.ball(head,k.M('#e89a80',.6),r*.55,s*(x+r*.05),y,z+r*.42,.55,.85,.25)}};
const hand=(k,arm,skin,y)=>k.ball(arm,skin,.065,0,y,0,1,1.1,.85);
const frogEyes=(k,to,cloth,x,y,z)=>{for(const s of[-1,1]){k.ball(to,cloth,.085,s*x,y,z);k.ball(to,k.M('#fffdf4',.3),.058,s*x,y+.012,z+.045);k.ball(to,k.M('#120b08',.1),.032,s*x,y+.012,z+.095)}};
const laces=(k,foot,z)=>{for(let i=0;i<3;i++)k.box(foot,k.M('#ffffff',.7),.12,.014,.02,0,-.02+i*.03,z-i*.05,.006)};

function bigEars(k){
  const skin=k.M('#f2b193',.5),knit=k.M('#f2b200',.9),card=k.M('#ffffff',.92,{map:crochet()}),rib=k.M('#c94d08',.9),cream=k.M('#e9dcc2',.85),clog=k.M('#ffc400',.35),dark=k.M('#6b3a1a',.5);
  return frame(k,{hip:.52,stance:.13,shoulder:[.3,.46],neck:.56,step:1.15,height:1.45,
    leg:(g)=>{k.tube(g,cream,.125,.15,.44,0,-.22,0);k.ball(g,clog,.15,0,-.45,.05,1,.55,1.35);for(let i=0;i<5;i++)k.ball(g,k.M('#8a6a00',.6),.015,(i-2)*.045,-.385,.14-Math.abs(i-2)*.015)},
    torso:(b)=>{k.tube(b,card,.22,.33,.54,0,.27,0,1,1,.8);k.ball(b,card,.23,0,.5,0,1,.55,.8);k.tube(b,rib,.335,.33,.07,0,.03,0,1,1,.8);k.box(b,rib,.06,.48,.02,0,.28,.235);for(let i=0;i<4;i++)k.ball(b,dark,.027,0,.43-i*.11,.245+i*.018)},
    arm:(a)=>{k.pill(a,card,.095,.26,0,-.18,0);k.tube(a,rib,.1,.09,.06,0,-.35,0);hand(k,a,skin,-.43)},
    head:(h)=>{k.ball(h,skin,.24,0,.18,0,1,.92,.94);ears(k,h,skin,.3,.17,.14);face(k,h,.15,.218,{brow:.2});k.ball(h,skin,.035,0,.08,.225);
      k.add(h,new THREE.SphereGeometry(.255,28,16,0,TAU,0,Math.PI*.48),knit,0,.27,-.005,1,1.05,1);k.tube(h,knit,.262,.262,.1,0,.3,-.005);for(let i=0;i<22;i++){const a=i/22*TAU;k.box(h,k.M('#d99a00',.95),.014,.095,.014,Math.sin(a)*.264,.3,Math.cos(a)*.264-.005,.005)}frogEyes(k,h,knit,.13,.53,.07)}});
}
function gingerMan(k){
  const skin=k.M('#f5ab88',.5),pink=k.M('#e8186b',.72),pinkD=k.M('#b90d52',.72),fluff=k.M('#ff6fae',1),hair=k.M('#d4620e',.6),gold=k.M('#e9b84a',.3,{metalness:.7});
  return frame(k,{hip:.78,stance:.12,shoulder:[.31,.62],neck:.7,step:1.35,height:2.3,flare:.05,
    leg:(g)=>{k.tube(g,pink,.11,.16,.72,0,-.36,0,1,1,.85);k.ball(g,fluff,.16,0,-.7,.06,1,.62,1.3);for(let i=0;i<60;i++){const a=i*2.4,r=.05+.09*((i*37%10)/10);k.ball(g,fluff,.028,Math.cos(a)*r,-.65+((i*13%7)/7)*.05,.07+Math.sin(a)*r*1.4)}},
    torso:(b)=>{k.box(b,pink,.5,.62,.28,0,.32,0,.07);k.box(b,pink,.68,.15,.29,0,.6,0,.04);k.box(b,k.M('#f7f2ea',.8),.13,.22,.02,0,.54,.145);for(const s of[-1,1]){const l=k.box(b,pinkD,.085,.36,.025,s*.085,.47,.152,.01);l.rotation.z=-s*.3;for(let i=0;i<3;i++)k.ball(b,gold,.022,s*.08,.3-i*.1,.158);k.box(b,pinkD,.15,.035,.02,s*.14,.13,.148,.008)}},
    arm:(a)=>{k.box(a,pink,.13,.62,.16,0,-.3,0,.05);hand(k,a,skin,-.65)},
    head:(h)=>{k.box(h,skin,.25,.74,.23,0,.34,0,.06);ears(k,h,skin,.16,.5,.075);face(k,h,.56,.117,{brow:.2});k.ball(h,skin,.115,0,.4,.16,1,1.06,1);
      k.add(h,new THREE.SphereGeometry(.15,24,14,0,TAU,0,Math.PI*.5),hair,0,.68,0,.95,.62,.88);k.box(h,hair,.258,.16,.05,0,.62,-.105,.02);k.hose(h,hair,[[0,.74,0],[.04,.86,0],[.1,.94,0],[.08,1.02,0],[0,1.02,0],[-.03,.96,0],[.01,.92,0]],.028)}});
}
function wideHead(k){
  const skin=k.M('#f0ad8c',.5),hair=k.M('#b94d12',.45),shirt=k.M('#ffffff',.85,{map:stripes()}),cream=k.M('#f3ecdc',.85),red=k.M('#c4141f',.5),black=k.M('#17161a',.7),white=k.M('#f7f6f2',.5);
  return frame(k,{hip:.46,stance:.11,shoulder:[.24,.42],neck:.49,step:1.05,height:1.4,flare:.1,
    leg:(g)=>{k.tube(g,black,.095,.1,.18,0,-.1,0);k.pill(g,skin,.055,.06,0,-.2,0);k.tube(g,white,.085,.08,.16,0,-.3,0);k.ball(g,white,.13,0,-.39,.055,.95,.62,1.4);k.box(g,k.M('#dddbd3',.6),.22,.04,.34,0,-.44,.055,.018);laces(k,g,.2)},
    torso:(b)=>{k.tube(b,shirt,.2,.28,.52,0,.22,0,1,1,.78);k.ball(b,shirt,.2,0,.45,0,1,.45,.78);for(const s of[-1,1]){const c=k.box(b,cream,.12,.045,.07,s*.065,.5,.14,.014);c.rotation.z=s*.35}const strap=k.box(b,black,.045,.6,.025,.02,.29,.215,.01);strap.rotation.z=-.72;const bag=k.box(b,red,.25,.13,.1,-.07,.19,.25,.055);bag.rotation.z=.48;const zip=k.box(b,black,.17,.012,.02,-.07,.215,.3,.004);zip.rotation.z=.48},
    arm:(a)=>{k.pill(a,red,.07,.2,0,-.15,0);k.tube(a,cream,.07,.07,.05,0,-.3,0);hand(k,a,skin,-.37)},
    head:(h)=>{const skull=new THREE.SphereGeometry(.26,36,24);k.add(h,skull,skin,0,.15,0,2.1,.62,.95);ears(k,h,skin,.56,.15,.08);face(k,h,.13,.248,{brow:.22});
      k.add(h,new THREE.SphereGeometry(.275,40,18,0,TAU,0,Math.PI*.44),hair,0,.22,0,2.12,.98,.98);for(let i=0;i<34;i++){const x=-.53+i*.032,s=Math.sqrt(Math.max(0,1-(x/.57)**2));k.box(h,hair,.03,.07,.03,x,.25,.252*s+.004,.01)}}});
}
function pineappleMan(k){
  const skin=k.M('#c9825c',.5),afro=k.M('#121114',.95),puff=k.M('#0b3fd6',.16,{metalness:.25}),jean=k.M('#93b4d6',.9),white=k.M('#f7f6f2',.6),blue=k.M('#1149e0',.3),silver=k.M('#d6dbe4',.2,{metalness:.9});
  return frame(k,{hip:.72,stance:.14,shoulder:[.33,.5],neck:.66,step:1.25,height:2.2,flare:.1,
    leg:(g)=>{k.tube(g,jean,.13,.185,.6,0,-.3,0);k.ball(g,jean,.19,0,-.57,0,1,.5,1);k.ball(g,blue,.16,0,-.65,.07,1,.6,1.4);k.box(g,white,.27,.045,.44,0,-.7,.07,.02);laces(k,g,.25)},
    torso:(b)=>{for(let i=0;i<4;i++)k.ball(b,puff,.31,0,.12+i*.135,0,1-Math.abs(i-1.5)*.05,.34,.82);k.tube(b,puff,.25,.25,.46,0,.31,0,1,1,.78);k.box(b,white,.11,.26,.03,0,.43,.245);for(const s of[-1,1]){k.ball(b,puff,.14,s*.15,.59,.08,1.15,.6,.8);const z=k.box(b,silver,.016,.44,.016,s*.07,.28,.265,.005);z.rotation.z=-s*.05}
      const fruit=k.M('#e59a17',.55);k.ball(b,fruit,.115,0,.2,.34,1,1.3,1);for(let i=0;i<22;i++){const a=i*2.4,y=.09+(i%6)*.045;k.ball(b,k.M('#a8650a',.7),.018,Math.sin(a)*.108,y,.34+Math.cos(a)*.108)}for(let i=0;i<9;i++){const a=i/9*TAU,leaf=k.add(b,new THREE.ConeGeometry(.028,.2,8),k.M('#3f7d25',.6),Math.sin(a)*.045,.42,.34+Math.cos(a)*.045);leaf.rotation.set(Math.cos(a)*.5,0,-Math.sin(a)*.5)}},
    arm:(a,s)=>{k.pill(a,puff,.115,.15,0,-.13,0);const low=k.group(a,0,-.28,0);low.rotation.set(-1.25,0,-s*.85);k.pill(low,puff,.105,.14,0,-.1,0);hand(k,low,skin,-.28);a.userData.hold=true},
    head:(h)=>{k.box(h,skin,.27,.37,.25,0,.16,0,.11);ears(k,h,skin,.16,.16,.065);face(k,h,.2,.128,{brow:.18});k.ball(h,skin,.055,0,.11,.135);
      k.ball(h,afro,.43,0,.58,-.07,1.04,1,.92);for(let i=0;i<340;i++){const y=1-2*(i+.5)/340,r=Math.sqrt(1-y*y),a=i*2.39996,z=Math.sin(a)*r;if(y<-.55&&z>-.2)continue;k.add(h,new THREE.IcosahedronGeometry(.055,0),afro,Math.cos(a)*r*.445,.58+y*.43,-.07+z*.397)}
      for(const s of[-1,1]){k.ball(h,k.M('#2f86ff',.05,{metalness:.9}),.09,s*.12,.73,.335,1,.8,.25);k.ring(h,silver,.09,.009,s*.12,.73,.343).scale.y=.8}k.box(h,silver,.07,.012,.012,0,.755,.35,.004)}});
}
function grandad(k){
  const skin=k.M('#f0ae90',.5),frog=k.M('#54b312',1),belly=k.M('#f1eaa0',1),pale=k.M('#c7e635',.6),white=k.M('#f7f5ee',.9),wood=k.M('#8a3a12',.35);
  const toy=frame(k,{hip:.3,stance:.105,shoulder:[.23,.27],neck:.36,step:.75,height:1.0,flare:.2,
    leg:(g)=>{k.pill(g,frog,.095,.1,0,-.12,0);k.ball(g,frog,.12,0,-.235,.05,1,.6,1.25);for(let i=-1;i<2;i++)k.ball(g,pale,.042,i*.072,-.26,.17)},
    torso:(b)=>{k.ball(b,frog,.25,0,.17,0,1,1.08,.9);k.ball(b,belly,.17,0,.14,.105,.95,1.1,.75);k.box(b,white,.012,.26,.012,0,.17,.238,.004)},
    arm:(a,s)=>{k.pill(a,frog,.075,.14,0,-.1,0);hand(k,a,skin,-.25);if(s>0){const stick=k.group(a,.02,-.25,.03);stick.userData.stick=true;k.hose(stick,wood,[[0,-.28,0],[.015,.1,0],[-.01,.42,0],[.01,.72,0],[.03,.92,0],[-.04,1.03,0],[-.15,1.0,0],[-.17,.9,0],[-.11,.85,0],[-.06,.9,0]],.035);a.userData.hold=true}},
    head:(h)=>{k.ball(h,frog,.285,0,.22,-.045,1.05,1,.92);k.ball(h,skin,.225,0,.19,.05,1,.95,.92);face(k,h,.17,.262,{brow:.17});k.ball(h,skin,.038,0,.1,.262);
      for(const s of[-1,1]){const b=k.pill(h,white,.055,.17,s*.14,.255,.24);b.rotation.z=s*1.2;const tip=k.pill(h,white,.032,.11,s*.25,.18,.2);tip.rotation.z=s*.5}frogEyes(k,h,frog,.14,.47,.07)}});
  return toy;
}
// The boss: taller and broader than all of them, black and gold, coat worn like a cape, megaphone in hand.
function director(k){
  const skin=k.M('#f3b18f',.5),black=k.M('#17151a',.75),coat=k.M('#211d22',.85),gold=k.M('#e8b13c',.25,{metalness:.85}),silk=k.M('#c8921f',.4,{metalness:.45}),hair=k.M('#131114',.2);
  return frame(k,{hip:.92,stance:.17,shoulder:[.43,.64],neck:.74,step:1.5,height:2.55,flare:.1,
    leg:(g)=>{k.tube(g,black,.15,.13,.76,0,-.38,0);k.ball(g,black,.17,0,-.8,.07,1,.78,1.4);k.ball(g,gold,.135,0,-.82,.2,1.02,.72,1);k.box(g,gold,.31,.035,.5,0,-.87,.08,.015);k.box(g,black,.32,.05,.51,0,-.905,.08,.02)},
    torso:(b)=>{k.tube(b,black,.38,.25,.62,0,.38,0,1,1,.66);k.ball(b,black,.38,0,.62,0,1.04,.46,.66);k.tube(b,black,.26,.27,.1,0,.05,0,1,1,.68);k.box(b,gold,.12,.085,.03,0,.07,.18,.012);k.tube(b,black,.14,.15,.12,0,.76,0);
      const chain=k.group(b,0,.62,.235);for(let i=0;i<=16;i++){const a=Math.PI*(1+i/16),o=k.ring(chain,gold,.032,.013,Math.cos(a)*.19,Math.sin(a)*.16+.11,(1-Math.abs(i-8)/8)*.035);o.rotation.y=i%2?.9:0}
      // The cape of a coat hangs from the shoulders, gold inside, open at the front.
      const back=(mat,r0,r1)=>{const m=mat.clone();m.side=THREE.DoubleSide;k.add(b,new THREE.CylinderGeometry(r0,r1,1.34,30,1,true,Math.PI*.42,Math.PI*1.16),m,0,.03,-.03,1,1,.72)};back(coat,.47,.64);back(silk,.455,.62);
      for(const s of[-1,1]){k.ball(b,coat,.2,s*.38,.66,-.02,1.1,.62,.95);const edge=k.hose(b,gold,[[s*.16,.8,.17],[s*.33,.55,.25],[s*.43,.1,.31],[s*.6,-.64,.15]],.022);edge.castShadow=false;for(let i=0;i<3;i++)k.ball(b,gold,.03,s*(.38+i*.035),.4-i*.17,.28+i*.012)}},
    arm:(a,s)=>{k.pill(a,black,.115,.3,0,-.2,0);const low=k.group(a,0,-.42,0);low.rotation.x=s>0?-.35:-.1;k.pill(low,black,.1,.2,0,-.13,0);hand(k,low,skin,-.34).scale.multiplyScalar(1.3);
      if(s>0){const horn=k.group(low,0,-.36,.08);horn.rotation.x=-.5;k.add(horn,new THREE.CylinderGeometry(.045,.17,.36,28,1,true),(()=>{const m=gold.clone();m.side=THREE.DoubleSide;return m})(),0,-.14,.06);k.ring(horn,gold,.17,.016,0,-.32,.06).rotation.x=Math.PI/2;k.tube(horn,gold,.05,.05,.06,0,.06,.06);a.userData.hold=true}},
    head:(h)=>{k.box(h,skin,.34,.48,.3,0,.26,0,.13);k.box(h,skin,.33,.18,.31,0,.1,.005,.07);ears(k,h,skin,.2,.27,.09);face(k,h,.33,.156,{brow:.25});
      k.ball(h,hair,.2,0,.46,-.025,.98,.72,.95);const quiff=k.ball(h,hair,.14,0,.53,.07,1.08,.72,1);quiff.rotation.x=-.35;for(let i=-2;i<3;i++)k.hose(h,hair,[[i*.055,.48,.17],[i*.06,.62,.06],[i*.055,.55,-.13],[i*.045,.4,-.17]],.028);for(const s of[-1,1])k.box(h,hair,.05,.2,.2,s*.168,.38,-.05,.02)}});
}
const MAKERS=[director,bigEars,gingerMan,wideHead,pineappleMan,grandad];
export const NAMES=['The Director','Big Ears','Ginger Man','Wide Head','Pineapple Man','Tiny Grandad'];

// Builds one of them on its own, standing still, with its moving parts kept apart.
export function buildToy(i){
  const toy=MAKERS[i](kit());fuse(toy.root);
  toy.root.traverse(o=>{o.layers.set(1)});
  return toy;
}
// Legs swing, body bobs, free arms swing against the legs. p is how far along the walk it is.
export function pose(toy,p,moving,t){
  const s=Math.sin(p)*moving;
  toy.legs.forEach((leg,i)=>{leg.rotation.x=(i?-s:s)*.5;leg.position.y=toy.hip+Math.max(0,(i?-1:1)*Math.cos(p))*.07*moving});
  toy.arms.forEach((arm,i)=>{arm.rotation.x=arm.userData.hold?0:(i?s:-s)*.5});
  toy.body.position.y=toy.hip+Math.abs(Math.cos(p))*.035*moving+Math.sin(t*2)*.004;
  toy.body.rotation.z=Math.sin(p)*.035*moving;
  toy.head.rotation.y=(1-moving)*Math.sin(t*.7+toy.height*5)*.35;
}
// The Director leads the five round a loop in front of the belt, near whichever station you are looking at.
export function createCast(scene){
  const toys=MAKERS.map((_,i)=>buildToy(i));
  const soft=document.createElement('canvas');soft.width=soft.height=64;{const g=soft.getContext('2d'),d=g.createRadialGradient(32,32,4,32,32,31);d.addColorStop(0,'#000c');d.addColorStop(.55,'#0006');d.addColorStop(1,'#0000');g.fillStyle=d;g.fillRect(0,0,64,64)}
  const shade=new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(soft),transparent:true,depthWrite:false,opacity:.75}),blob=new THREE.PlaneGeometry(1.15,.85);
  for(const toy of toys){const s=new THREE.Mesh(blob,shade);s.rotation.x=-Math.PI/2;s.position.y=.064;s.layers.set(1);toy.root.add(s);toy.root.scale.setScalar(.72);scene.add(toy.root)}
  let lap=0,centre=null,p=0;
  return{toys,
    update({t,dt,x,narrow,here=true}){
      toys.forEach(toy=>{toy.root.visible=here});if(!here)return;
      centre=centre==null?x:centre+(x-centre)*Math.min(1,dt*1.1);
      // On a phone only a little of the floor shows, so the loop is tighter and deeper.
      const a=narrow?1.75:3.4,b=narrow?.85:.6,mid=2.45,round=Math.PI*(3*(a+b)-Math.sqrt((3*a+b)*(a+3*b))),speed=dt?.55:0;
      lap+=speed*dt/round*TAU;p+=speed*dt*6.2;
      toys.forEach((toy,i)=>{const at=lap-i/toys.length*TAU+Math.PI/2,px=centre+Math.cos(at)*a,pz=mid+Math.sin(at)*b;
        toy.root.position.set(px,0,pz);toy.root.rotation.y=Math.atan2(-Math.sin(at)*a,Math.cos(at)*b);
        pose(toy,p/toy.step+i,speed?1:0,t)});
    },
    dispose(){toys.forEach(toy=>{scene.remove(toy.root);toy.root.traverse(o=>{o.geometry?.dispose()})});blob.dispose();shade.map.dispose();shade.dispose()}};
}
