// Storyline Arena: a 5v5 ground on its own deck. Director's Cut holds the west, Final Take the east. Three lanes:
// the sprocket tunnel to the north, the reactor core through the middle and the crystal gulch to the south.
// Both halves play the same (each piece has a twin turned half way round) while the two bases look nothing alike.
import * as THREE from 'three';
import {piece} from './walkKit.js';
import {skin,lit,add,tube,sheet} from './walkArch.js';
import {reel,PEARL,BLUE,GLOW,BOLT} from './walkTheme.js';

const T=Math.PI*2,S=Math.sin,C=Math.cos,DARK='#2a2f52',STEEL='#aab1d0',V=(x,y,z)=>new THREE.Vector3(x,y,z),run=(f,n=40)=>Array.from({length:n+1},(_,i)=>f(i/n));
export const ARENA={x:34,z:23};

export function buildArena(p){
  const g=p.group,q=p.k,white=skin(PEARL,.18,.55,'paint'),dark=skin('#1b2050',.12,.9),steel=skin(STEEL,.22,.85);
  const solid=(x,z,w,h,d,y=0,step=false)=>p.solid(x,y,z,w,h,d,step);
  const both=f=>{f(1,'#2f8bff');f(-1,BOLT)};
  // ---- the core: a ring platform you can hold, under a twisting reactor ----
  q.with({tex:'metal',rough:.3,metal:.8}).cyl('#c9cee4',7,7.4,.5,0,.25,0,0,0,10);q.ring(GLOW,7.05,.08,0,.52,0,Math.PI/2,0,true);q.ring(BOLT,4.6,.06,0,.53,0,Math.PI/2,0,true);solid(0,0,11,.5,11,0,true);
  for(let i=0;i<5;i++){const a0=i*T/5;const blade=v=>{const a=a0+v*2.4,r=2.6-1.5*S(v*Math.PI*.9);return V(C(a)*r,.5+v*11,S(a)*r)};
    sheet(g,(u,v)=>blade(v).multiply(V(1+u*.28,1,1+u*.28)),2,30,i%2?white:dark,V(0,5,0));tube(g,run(blade),.13,white,50);tube(g,run(v=>blade(v).multiply(V(1.3,1,1.3))),.04,lit(i%2?BOLT:GLOW),60)}
  solid(0,0,3,6,3,.5);
  const orb=piece(k=>{k.ball('#bfe6ff',1,0,0,0,1,1,1,true)});orb.position.y=7;g.add(orb);
  const rings=[3,3.7,4.4].map((r,i)=>{const m=piece(k=>{k.with({tex:'metal',rough:.2,metal:.9}).ring(i===1?STEEL:PEARL,r,.16,0,0,0,0,0);k.ring(i===1?BOLT:GLOW,r,.05,0,0,.18,0,0,true)});m.position.y=7;g.add(m);return m});
  const crown=piece(k=>reel(k,0,0,0,2.4,.7));crown.position.y=14;g.add(crown);
  p.ticks.push(t=>{rings.forEach((m,i)=>m.rotation.set(t*(.3+i*.17),t*(.5-i*.2),i));orb.scale.setScalar(1+S(t*3)*.08);crown.rotation.y=t*.4});
  // four ramps of broken steps up on to it
  for(let i=0;i<4;i++){const a=i*Math.PI/2+Math.PI/4,x=C(a)*8.6,z=S(a)*8.6;q.with({tex:'metal',rough:.35,metal:.75}).box(DARK,2.2,.26,2.2,x,.13,z,-a,.08);q.flat(GLOW,2.24,.04,.08,x,.27,z,-a,true);solid(x,z,1.9,.26,1.9,0,true)}

  // ---- the two bases ----
  // West: three great claws closing over the spawn, a reel turning on top.
  {const X=-29,blue='#2f8bff';for(const[a,h]of[[Math.PI,9],[Math.PI*.62,6.8],[Math.PI*1.38,6.8]]){const foot=V(X+C(a)*6,0,S(a)*8),tip=V(X+2.5,h,S(a)*2);
      const spine=v=>foot.clone().lerp(tip,v).add(V(C(a)*3.4*S(v*Math.PI),2.6*S(v*Math.PI),S(a)*3.4*S(v*Math.PI))),side=V(-S(a),0,C(a));
      sheet(g,(u,v)=>spine(v).addScaledVector(side,(u-.5)*5.4*(1-v*.93)),10,24,white,V(X,0,0));for(const s of[-.5,.5])tube(g,run(v=>spine(v).addScaledVector(side,s*5.4*(1-v*.93))),.14,steel,40);tube(g,run(v=>spine(v).add(V(0,.16,0))),.06,lit(blue),40);solid(foot.x+C(a)*.6,foot.z+S(a)*.6,2.4,4,2.4)}
    const r=piece(k=>reel(k,0,0,0,2,.6));r.position.set(X+2.5,11,0);r.rotation.y=Math.PI/2;g.add(r);p.ticks.push(t=>r.rotation.x=t*.6)}
  // East: a breaking wave of plate with swept horns.
  {const X=29,wave=(u,v)=>{const z=(u-.5)*17,a=v*2.5;return V(X+4.5-S(a)*6.5-v*1.2,(1-C(a))*3.4+S(u*Math.PI)*1.6*v,z*(1-v*.18))};
    sheet(g,wave,40,22,skin('#d9dcee',.16,.6,'paint'),V(X-6,2,0));for(let i=0;i<=6;i++)tube(g,run(v=>wave(i/6,v)),i%3?.1:.2,i%2?steel:white,30);tube(g,run(u=>wave(u,1)),.14,lit(BOLT),60);tube(g,run(u=>wave(u,.55).add(V(-.15,.1,0))),.05,lit(BOLT),60);
    for(const s of[-1,1]){const horn=run(v=>V(X+3-v*v*6,v*10.5,s*(8.6+S(v*Math.PI)*2.4-v*2)),20);tube(g,horn,.34,skin(BOLT,.2,.7,'paint'),30);tube(g,horn.map(c=>c.clone().add(V(-.36,0,0))),.07,lit('#ffd23a'),30);solid(X+3,s*8.8,1.2,4,1.2)}
    for(let i=0;i<=8;i++){const c=wave(i/8,.08);solid(c.x+.4,c.z,1.4,3,2.2)}}
  // Spawn pads, five a side.
  both((s,c)=>{for(let i=0;i<5;i++){const x=-s*27.5,z=(i-2)*2.6;q.with({tex:'metal',rough:.3,metal:.8}).cyl(DARK,.95,1.05,.08,x,.05,z,0,0,6);q.ring(c,.8,.05,x,.11,z,Math.PI/2,0,true)}});

  // ---- north lane: the sprocket tunnel, a run of leaning ribs holding a strip of film over your head ----
  for(let i=0;i<9;i++){const x=-12+i*3,lean=S(i*.9)*1.3,h=4.6+S(i*1.7)*.9;tube(g,[V(x,0,-19.5),V(x+lean*.4,h*.75,-19),V(x+lean,h,-16),V(x+lean*.4,h*.8,-13),V(x,0,-12.5)],i%3?.14:.24,i%2?white:steel,30);tube(g,[V(x+.2,.4,-19.2),V(x+lean*.4+.2,h*.7,-18.6),V(x+lean+.2,h-.25,-16)],.045,lit(i<4?'#2f8bff':i>4?BOLT:PEARL),16);
    for(const z of[-19.5,-12.5])solid(x,z,.6,3,.6)}
  sheet(g,(u,v)=>V(-12.5+u*25,4.5+S(u*7.2)*.8+S(v*Math.PI)*.5,-17.6+v*3.2),60,6,dark,V(0,0,-16));
  for(let i=0;i<34;i++){const u=i/34,y=4.55+S(u*7.2)*.8;for(const z of[-17.3,-14.7])q.flat(GLOW,.3,.04,.22,-12.2+u*24.6,y+.22,z,0,true)}

  // ---- south lane: the crystal gulch ----
  const crystal=(x,z,h,r,c,lean,sides)=>{const m=add(g,new THREE.CylinderGeometry(r*(sides%3)*.12,r,h,sides,1),skin(c,.05,.55,'paint'));m.position.set(x,h/2-.2,z);m.rotation.set(lean*.4,x,lean);const e=new THREE.LineSegments(new THREE.EdgesGeometry(m.geometry),new THREE.LineBasicMaterial({color:'#bfe6ff',transparent:true,opacity:.5}));m.add(e);solid(x,z,r*1.5,Math.min(h*.7,3),r*1.5)};
  [[4,14,6,1.4,.18],[5.6,15.6,3.4,.9,-.4],[11,19,4.6,1.1,-.22],[13,13,2.6,1,.3],[18,17,7.5,1.5,-.14],[19.6,15.6,3,.8,.45]].forEach(([x,z,h,r,l],i)=>{crystal(x,z,h,r,['#3b7bd6','#2fb7c9','#4a63d8'][i%3],l,4+i%4);crystal(-x,z+(z<16?2:-2),h*(.72+i*.08),r*(1.15-i*.06),['#7a58d8','#b04fc4','#5b46c8'][i%3],-l*1.3,3+(i*2)%5)});

  // ---- cover: the spots mirror each other so the fight is fair, but no two pieces are the same design ----
  // Each is about the same size to hide behind; faces are turned to the middle.
  const lacq=c=>skin(c,.18,.55,'paint');
  const cover=(x,z,turn,w,draw)=>{const C_=C(turn),S_=S(turn),at=(u,y,f=0)=>V(x+C_*f-S_*u,y,z+S_*f+C_*u);draw(at,V(x-C_*4,1,z-S_*4));for(let i=0;i<5;i++){const c=at((i/4-.5)*w,0);solid(c.x,c.z,.66,1.35,.66)}};
  const face=(at,out,top,mat,bulge=0,base=()=>0,n=24)=>sheet(g,(u,v)=>at((u-.5)*3.4,base(u)+v*(top(u)-base(u)),S(u*Math.PI)*bulge),n,3,mat,out);
  const edge=(at,f,c,r=.08,n=24)=>tube(g,run(u=>f(u),n),r,c,n*2);
  const K=(at,y)=>(u)=>at((u-.5)*3.4,y(u),0);
  // West half
  cover(-17,-4,Math.PI,3.4,(at,o)=>{const h=u=>1.25+.6*S(u*Math.PI);face(at,o,h,white,.8);edge(at,u=>at((u-.5)*3.4,h(u),S(u*Math.PI)*.8),steel,.12);edge(at,u=>at((u-.5)*3.4,.8,S(u*Math.PI)*.8+.08),lit('#2f8bff'),.045)});                       // a wave shield
  cover(-14,8,Math.PI-.7,3.4,(at,o)=>{for(let i=0;i<3;i++){const u0=(i-1)*1.15;for(const s of[-.5,.5])tube(g,[at(u0+s,0),at(u0+s*.4,1.4,.35),at(u0,2-i%2*.4,.5)],.13,lacq(i%2?'#2f8bff':PEARL),10);sheet(g,(u,v)=>at(u0+(u-.5)*(1-v*.8),v*(1.9-i%2*.4),v*v*.5),4,6,i%2?lacq('#2f8bff'):white,o)}});  // three fins
  cover(-7,-11,Math.PI+1.2,3.4,(at,o)=>{for(const[u0,r]of[[-1.1,.75],[.15,1.05],[1.3,.55]]){const m=add(g,new THREE.IcosahedronGeometry(r,0),skin('#3b7bd6',.08,.7,'paint'));m.position.copy(at(u0,r*.8));m.rotation.set(u0,r*3,u0*2);tube(g,run(k=>at(u0+C(k*T)*r*1.1,.06,S(k*T)*r*1.1),20),.04,lit('#46b4ff'),28)}});   // cut stones
  cover(-22,6,Math.PI+.25,3.4,(at,o)=>{for(let i=0;i<6;i++){const u0=-1.4+i*.56,h=1.1+S(i*1.9)*.35+.4;tube(g,[at(u0,0),at(u0,h*.6,.2),at(u0+.18,h,-.05)],.2,i%2?steel:white,12);const c=at(u0+.18,h,-.05);q.ball('#2f8bff',.13,c.x,c.y+.12,c.z,1,1,1,true)}});  // an organ of pipes
  // East half
  cover(17,4,0,3.4,(at,o)=>{for(let i=0;i<3;i++){const y=.28+i*.5;tube(g,run(u=>at((u-.5)*(3.4-i*.7),y,S(u*Math.PI)*.7-i*.2),20),.24-i*.03,i===1?lacq(BOLT):white,30);tube(g,run(u=>at((u-.5)*(3.3-i*.7),y+.24,S(u*Math.PI)*.7-i*.2),20),.035,lit(BOLT),30)}});  // stacked coils
  cover(14,-8,-.7,3.4,(at,o)=>{const h=u=>1.2+Math.abs(((u*4)%1)-.5)*1.5;face(at,o,h,skin(DARK,.14,.9),.2,()=>0,32);edge(at,u=>at((u-.5)*3.4,h(u),S(u*Math.PI)*.2),lit(BOLT),.06,32);for(const s of[-1,1])tube(g,[at(s*1.75,0),at(s*1.9,1.2,.1),at(s*1.5,2.3,.4)],.14,lacq(BOLT),10)});  // a toothed wall
  cover(7,11,1.2,3.4,(at,o)=>{sheet(g,(u,v)=>{const a=u*T,r=1.5*(1-v*.35);return at(C(a)*r,.9+S(v*Math.PI)*.55*(1+.3*S(a*5)),S(a)*r*.45)},30,8,skin('#d9dcee',.12,.75,'paint'),at(0,.9));for(const s of[-1,0,1])tube(g,[at(s*1.1,0),at(s*.9,.9)],.12,steel,4);edge(at,u=>at(C(u*T)*1.52,.92,S(u*T)*.69),lit('#ffd23a'),.05,40)});  // a lobed saucer
  cover(22,-6,.25,3.4,(at,o)=>{for(let i=0;i<4;i++){const u0=-1.3+i*.86;sheet(g,(u,v)=>at(u0+(u-.5)*.8+v*.35,v*(1.15+i*.25),S(u*Math.PI)*.35-v*v*.3),6,8,i%2?lacq(BOLT):white,o);tube(g,run(v=>at(u0+v*.35,v*(1.15+i*.25),.38-v*v*.3),10),.04,lit(BOLT),14)}});  // swept blades
  // film stores: four different machines
  const store=(x,z,h,draw,top=false)=>{draw();solid(x,z,2,h,2,0,top)};
  store(-10,3,1.35,()=>{for(let i=0;i<3;i++){q.with({tex:'metal',rough:.22,metal:.85}).cyl(i%2?STEEL:PEARL,1.15,1.15,.42,-10+S(i*2)*.14,.22+i*.44,3,0,0,28);q.ring('#2f8bff',1.16,.035,-10+S(i*2)*.14,.22+i*.44,3,Math.PI/2,0,true)}},true);
  store(10,-3,1.4,()=>{const r=piece(k=>reel(k,0,0,0,1.1,.7));r.position.set(10,1.15,-3);r.rotation.y=.8;g.add(r);q.with({tex:'metal',rough:.3,metal:.8}).box(DARK,2.2,.24,1.1,10,.12,-3,-.8,.08);q.flat(BOLT,2.24,.05,.06,10,.26,-3,-.8,true)});
  store(-21,-13,1.8,()=>{q.with({tex:'metal',rough:.2,metal:.85}).ball(PEARL,.95,-21,1,-13);for(const[rx,ry]of[[Math.PI/2,0],[0,0],[0,Math.PI/2]])q.ring('#2f8bff',1.08,.07,-21,1,-13,rx,ry,true);q.cyl(DARK,.5,.9,.4,-21,.2,-13,0,0,6)});
  store(21,13,1.9,()=>{for(let i=0;i<6;i++){const y=.16+i*.3;q.with({tex:'metal',rough:.24,metal:.85}).box(i%2?PEARL:BOLT,1.9-i*.16,.28,1.9-i*.16,21,y,13,i*.35,.1)}q.ball('#ffd23a',.24,21,2.15,13,1,1,1,true)});
  // lookouts: a winged one for the west, a ringed mast for the east, their steps cut differently
  for(const[x,z,h]of[[-24,14,1.1],[-21.5,16,2.2],[-24,18,3.3]]){q.with({tex:'metal',rough:.3,metal:.8}).cyl(DARK,1.5,.9,.4,x,h-.2,z,0,0,8);q.ring('#2f8bff',1.5,.05,x,h,z,Math.PI/2,0,true);q.cyl(STEEL,.16,.4,h,x,h/2-.2,z,0,0,8);solid(x,z,2.4,.4,2.4,h-.4,true)}
  sheet(g,(u,v)=>V(-24+(u-.5)*4,3.3+v*(1+S(u*Math.PI)),19.6+S(u*Math.PI)*.7),16,3,white,V(-24,3,16));tube(g,run(u=>V(-24+(u-.5)*4,4.3+S(u*Math.PI),19.6+S(u*Math.PI)*.7),16),.08,lit('#2f8bff'),24);
  for(const[x,z,h]of[[24,-14,1.1],[21.5,-16,2.2],[24,-18,3.3]]){q.with({tex:'metal',rough:.28,metal:.85}).box(PEARL,2.5,.3,2.5,x,h-.15,z,h,.1);q.flat(BOLT,2.56,.05,2.56,x,h-.24,z,h,true);for(const s of[-1,1])q.box(STEEL,.14,h,.14,x+s*.7,h/2-.15,z,0,.03,s*.14);solid(x,z,2.4,.4,2.4,h-.4,true)}
  tube(g,[V(24,0,-20),V(24.3,4,-20.2),V(23.6,8,-19.6)],.22,white,20);for(let i=0;i<3;i++){const m=piece(k=>k.ring(BOLT,1.3-i*.3,.06,0,0,0,Math.PI/2,0,true));m.position.set(23.9,5+i*1.2,-19.9);g.add(m);p.ticks.push(t=>m.rotation.set(S(t+i)*.25,0,C(t*.8+i)*.25))}

  // ---- the edge: a force fence between unmatched pylons ----
  const fence=new THREE.MeshBasicMaterial({color:'#46b4ff',transparent:true,opacity:.09,depthWrite:false,side:THREE.DoubleSide,blending:THREE.AdditiveBlending});
  const ring=a=>V(C(a)*(ARENA.x+3),0,S(a)*(ARENA.z+3));
  sheet(g,(u,v)=>ring(u*T).setY(v*3.4),96,2,fence,V(0,1,0)).castShadow=false;tube(g,run(u=>ring(u*T).setY(3.4),96),.05,lit(GLOW),128);tube(g,run(u=>ring(u*T).setY(.1),96),.09,lit(BLUE),128);
  for(let i=0;i<18;i++){const a=i/18*T,at=ring(a),h=4.2+(i*7%5)*.9;q.with({tex:'metal',rough:.25,metal:.85}).cyl(PEARL,.14,.4,h,at.x,h/2,at.z,0,0,6);q.ring(C(a)<0?'#2f8bff':BOLT,.5,.06,at.x,h*.8,at.z,Math.PI/2,0,true);q.ball(C(a)<0?'#2f8bff':BOLT,.22,at.x,h+.2,at.z,1,1,1,true)}
  for(let i=0;i<72;i++){const at=ring(i/72*T);solid(at.x,at.z,2,3.4,2)}
  // lane lines
  for(const z of[-16,0,16])for(let x=-22;x<=22;x+=2.4)if(Math.hypot(x,z)>9)q.flat(x<-1?'#2f8bff':x>1?BOLT:PEARL,1.3,.02,.14,x,.04,z,0,true);
}
