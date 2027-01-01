// The Storyline Circuit you can see: the deck with its lit edges, markings and rails, the steel that holds it up,
// and the big attractions you pass on the way round.
import * as THREE from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {piece,pool,shared,surface} from './walkKit.js';
import {jets} from './walkAir.js';
import {path,HALF} from './walkTrackPath.js';
import {createRail} from './walkRail.js';

const PINK='#ff4d9d',TEAL='#37d6ff',GOLD='#ffc83d',PLUM='#3a2a86',INK='#241a4d',CREAM='#fff1d6',STEEL='#c9ced8';
const LIFT=.1,glow=color=>new THREE.MeshBasicMaterial({color,toneMapped:false});
const frame=()=>({p:new THREE.Vector3(),t:new THREE.Vector3(),up:new THREE.Vector3(),side:new THREE.Vector3()});

// Unbroken stretches of deck: the jump is a gap.
function runs(){
  const S=path.S,N=path.N,start=S.findIndex((s,i)=>!s.air&&S[(i-1+N)%N].air),out=[];let cur=[];
  for(let n=0;n<=N;n++){const s=S[(Math.max(0,start)+n)%N];if(s.air){if(cur.length>1)out.push(cur);cur=[]}else cur.push(s)}
  if(cur.length>1)out.push(cur);return out;
}
// A flat band along a run, from one point across the deck to another (side, up).
function band(run,[a0,b0],[a1,b1]){
  const pos=new Float32Array(run.length*6),idx=[],v=new THREE.Vector3();
  run.forEach((s,i)=>{[[a0,b0],[a1,b1]].forEach(([a,b],j)=>{v.copy(s.p).addScaledVector(s.side,a).addScaledVector(s.up,b+LIFT);v.toArray(pos,(i*2+j)*3)})
    if(i)idx.push(2*i-2,2*i-1,2*i,2*i-1,2*i+1,2*i)});
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));g.setIndex(idx);g.computeVertexNormals();return g;
}
function mesh(p,geos,mat,shadow=true){const m=new THREE.Mesh(mergeGeometries(geos),mat);geos.forEach(g=>g.dispose());m.castShadow=m.receiveShadow=shadow;p.group.add(m);return m}

function deck(p){
  const R=runs(),H=HALF,all=(a,b)=>R.map(r=>band(r,a,b));
  mesh(p,all([-H+.16,0],[H-.16,0]),surface({tex:'asphalt',rough:.62,colour:new THREE.Color('#8d93b4')}));
  mesh(p,[...all([H,0],[H,-.34]),...all([-H,-.34],[-H,0]),...all([H,-.34],[-H,-.34])],surface({tex:'metal',rough:.35,metal:.75,colour:new THREE.Color('#6a5fa8')}));
  // Kerbs in brushed steel, with a strip of light inside each: pink on your left, blue on your right.
  mesh(p,[...all([-H,.07],[-H+.16,.07]),...all([H-.16,.07],[H,.07]),...all([-H,0],[-H,.07]),...all([H,.07],[H,0]),...all([-H+.16,.07],[-H+.16,0]),...all([H-.16,0],[H-.16,.07])],surface({tex:'metal',rough:.3,metal:.85,colour:new THREE.Color(STEEL)}));
  mesh(p,all([-H+.18,.012],[-H+.3,.012]),glow(PINK),false);mesh(p,all([H-.3,.012],[H-.18,.012]),glow(TEAL),false);
  // Underglow, seen from the ground.
  mesh(p,all([.25,-.36],[-.25,-.36]),glow('#8f7bff'),false);
  // Guard rails and their posts wherever the deck is high up.
  const tubes=[],posts=[],q=new THREE.Quaternion(),Y=new THREE.Vector3(0,1,0);
  for(const run of R)for(const side of[-1,1]){let cur=[];const flush=()=>{if(cur.length>3)tubes.push(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(cur),cur.length*2,.055,8));cur=[]};
    run.forEach((s,i)=>{if(s.p.y<1.6){flush();return}const at=h=>s.p.clone().addScaledVector(s.side,side*(H-.06)).addScaledVector(s.up,h+LIFT);
      if(i%4===0){cur.push(at(.62));const g=new THREE.CylinderGeometry(.035,.045,.6,8);g.applyQuaternion(q.setFromUnitVectors(Y,s.up));g.translate(...at(.34).toArray());posts.push(g)}});flush()}
  mesh(p,[...tubes,...posts],surface({tex:'metal',rough:.25,metal:.9,colour:new THREE.Color(GOLD)}));

  // Arrows of light with a pulse that runs the way you are meant to go, and lane dashes between them.
  const shape=new THREE.Shape([[0,.5],[.46,-.1],[.46,-.42],[0,.14],[-.46,-.42],[-.46,-.1]].map(([x,y])=>new THREE.Vector2(x,y))),arrow=new THREE.ShapeGeometry(shape);arrow.rotateX(Math.PI/2);
  const dash=new THREE.PlaneGeometry(.12,1.1);dash.rotateX(-Math.PI/2);
  const count=Math.floor(path.length/4.4),spot=frame(),M=new THREE.Matrix4(),left=new THREE.Vector3(),list=[],dashes=[];
  for(let i=0;i<count;i++)for(const[off,into]of[[0,list],[2.2,dashes]]){const d=i*4.4+off;path.frame(d,spot);if(spot.air)continue;left.crossVectors(spot.up,spot.t).normalize();
    into.push({d,m:M.clone().makeBasis(left,spot.up,spot.t).setPosition(spot.p.clone().addScaledVector(spot.up,LIFT+.016))})}
  const inst=(geo,mat,items)=>{const m=new THREE.InstancedMesh(geo,mat,items.length);items.forEach((it,i)=>m.setMatrixAt(i,it.m));m.frustumCulled=false;p.group.add(m);return m};
  inst(dash,new THREE.MeshBasicMaterial({color:'#e9e4ff',side:THREE.DoubleSide,toneMapped:false,transparent:true,opacity:.75,depthWrite:false}),dashes);
  const arrows=inst(arrow,new THREE.MeshBasicMaterial({side:THREE.DoubleSide,toneMapped:false,transparent:true,opacity:.9,depthWrite:false}),list);
  const dim=new THREE.Color('#2a6f9a'),lit=new THREE.Color('#bff8ff'),c=new THREE.Color();list.forEach((_,i)=>arrows.setColorAt(i,dim));
  p.ticks.push(t=>{list.forEach((s,i)=>arrows.setColorAt(i,c.copy(dim).lerp(lit,Math.max(0,Math.sin(s.d*.3-t*7))**4)));arrows.instanceColor.needsUpdate=true});
}

// Steel columns under the high parts, on concrete feet, never through a deck below or a roof.
function supports(p,clear){
  const S=path.S,q=p.k;
  for(let i=0;i<path.N;i+=16){const s=S[i];if(s.air||s.loop||s.p.y<2.6||s.up.y<.75)continue;
    const{x,z}=s.p,h=s.p.y-.3;if(!clear(x,z)||S.some(o=>!o.air&&o.p.y<s.p.y-1.6&&Math.hypot(o.p.x-x,o.p.z-z)<HALF+.5))continue;
    q.with({tex:'concrete',rough:.8}).cyl('#d8d2e8',.55,.68,.5,x,.25,z);q.with({tex:'metal',rough:.35,metal:.8}).cyl('#8d84c4',.2,.26,h,x,h/2,z);
    for(let y=1.4;y<h-.6;y+=2.2)q.ring(PINK,.27,.05,x,y,z);q.box(STEEL,1.5,.22,.5,x,h-.05,z,Math.atan2(s.t.x,s.t.z),.08);p.solid(x,0,z,.6,h,.6,false)}
}
// Lamps beside the ground-level stretches, and coins down the middle all the way round.
function trim(p,clear){
  const f=frame(),q=p.k,bulbs=[];
  for(let d=6,n=0;d<path.length;d+=13,n++){path.frame(d,f);if(f.p.y>.2||f.loop)continue;const s=n%2?1:-1,x=f.p.x+f.side.x*s*(HALF+.5),z=f.p.z+f.side.z*s*(HALF+.5);if(!clear(x,z)||path.near(x,z,-.1))continue;
    q.with({tex:'metal',rough:.3,metal:.8}).cyl('#3a3260',.06,.11,2.4,x,1.2,z);q.cyl(STEEL,.14,.14,.08,x,2.42,z);q.ring(n%2?TEAL:PINK,.17,.035,x,2.36,z,Math.PI/2,0,true);
    const g=new THREE.SphereGeometry(.15,14,10);g.translate(x,2.6,z);bulbs.push(g)}
  if(bulbs.length)mesh(p,bulbs,glow('#ffe9b8'),false);
  for(let d=20;d<path.length;d+=7){path.frame(d,f);p.coin(f.p.x+f.up.x*.95,f.p.y+f.up.y*.95+LIFT,f.p.z+f.up.z*.95)}
}

// ---- the sights ----
const put=(p,g,x,y,z,ry=0)=>{g.position.set(x,y,z);g.rotation.y=ry;p.group.add(g);return g};
const spin=(p,fn)=>p.ticks.push(fn);

// A clapperboard arch over the start: it claps now and then.
function startArch(p){
  const x=-38,z=-54,g=piece(k=>{k.with({tex:'metal',rough:.35,metal:.6});for(const s of[-1,1]){k.box(INK,.6,5.2,.6,0,2.6,s*3,0,.14);k.box(GOLD,.9,.3,.9,0,.15,s*3,0,.08);for(let y=.8;y<4.6;y+=.9)k.ball(y%1.8<.9?PINK:TEAL,.09,.34,y,s*3,1,1,1,true)}
    k.with({rough:.35}).box(INK,.5,1.4,6.6,0,5.6,0,0,.1);for(let i=0;i<7;i++)k.box(i%2?'#fff':INK,.56,.42,.86,0,6.48,-2.7+i*.9,0,.04,0,.5)});put(p,g,x,0,z);
  for(const s of[-1,1])p.solid(x,0,z+s*3,.6,5,.6,false);
  const stick=piece(k=>{k.with({rough:.35});for(let i=0;i<7;i++)k.box(i%2?INK:'#fff',.5,.45,.92,0,0,.45+i*.92,0,.05)});put(p,stick,x,6.95,z-3.2);
  spin(p,t=>{const u=t%4;stick.rotation.x=-(u<.2?.5*(1-u/.2):u<3.2?0:Math.min(.5,(u-3.2)*1.4))});
}
// A big wheel with lit spokes and swinging cabins.
function wheel(p,x,z,ry){
  const R=11,hub=R+2.6,base=new THREE.Group();put(p,base,x,0,z,ry);
  base.add(piece(k=>{k.with({tex:'metal',rough:.35,metal:.8});for(const s of[-1,1])for(const u of[-1,1]){const dx=u*5,len=Math.hypot(dx,hub);k.cyl('#e9e4ff',.22,.32,len,dx/2,hub/2,s*1.5,0,Math.atan2(dx,hub))}
    k.cyl(GOLD,.55,.55,3.8,0,hub,0,Math.PI/2);k.with({tex:'concrete',rough:.8}).box('#d8d2e8',13,.5,5,0,.25,0,0,.15)}));
  const rim=new THREE.Group();rim.position.y=hub;base.add(rim);
  rim.add(piece(k=>{k.with({tex:'metal',rough:.3,metal:.85});for(const s of[-1,1]){k.ring('#b9a9ff',R,.2,0,0,s*.8,0);k.ring('#b9a9ff',R*.62,.1,0,0,s*.8,0);
      for(let i=0;i<12;i++){const a=i/12*6.2832;k.box(STEEL,R,.12,.12,Math.cos(a)*R/2,Math.sin(a)*R/2,s*.8,0,.03,a)}}
    for(let i=0;i<48;i++){const a=i/48*6.2832;for(const s of[-1,1])k.ball([PINK,GOLD,TEAL][i%3],.16,Math.cos(a)*(R+.22),Math.sin(a)*(R+.22),s*.8,1,1,1,true,8)}}));
  const cabins=Array.from({length:12},(_,i)=>{const c=piece(k=>{const col=[PINK,TEAL,GOLD,'#5fd47a','#8f7bff','#ff7a1a'][i%6];k.with({rough:.2,metal:.35}).box(col,1.5,.75,1.2,0,-1.35,0,0,.3);k.cyl(col,.25,.95,.4,0,-.2,0);k.with({tex:'metal',metal:.85,rough:.3});for(const s of[-1,1])for(const u of[-1,1])k.cyl(STEEL,.035,.035,1,s*.62,-.7,u*.48);k.cyl(STEEL,.05,.05,1.7,0,0,0,Math.PI/2)});rim.add(c);return c});
  spin(p,t=>{rim.rotation.z=t*.12;cabins.forEach((c,i)=>{const a=i/12*6.2832;c.position.set(Math.cos(a)*R,Math.sin(a)*R,0);c.rotation.z=-rim.rotation.z})});
  p.solid(x,0,z,Math.abs(Math.cos(ry))*13+Math.abs(Math.sin(ry))*5,.5,Math.abs(Math.sin(ry))*13+Math.abs(Math.cos(ry))*5,true);
}
// A carousel of hoverboards under a striped canopy.
function carousel(p,x,z){
  const g=new THREE.Group();put(p,g,x,0,z);
  g.add(piece(k=>{k.with({tex:'plank',rough:.4}).cyl('#b9875a',5,5.2,.4,0,.2,0,0,0,40);k.with({tex:'metal',rough:.25,metal:.9}).cyl(GOLD,.4,.4,4.6,0,2.6,0);for(let i=0;i<12;i++){const a=i/12*6.2832;k.ball([PINK,TEAL][i%2],.12,Math.cos(a)*5.05,.35,Math.sin(a)*5.05,1,1,1,true,8)}}));
  const turn=new THREE.Group();g.add(turn);
  turn.add(piece(k=>{k.with({tex:'knit',rough:.9});for(let i=0;i<16;i++){const a=i/16*6.2832;k.arc(i%2?'#fff1d6':'#ff4d9d',4.2,5.6,.12,0,4.75,0,a,a+6.2832/16)}
    k.cone('#c22a55',4.4,1.9,0,5.75,0,0,0,32);k.with({tex:'metal',metal:.9,rough:.25}).ball(GOLD,.35,0,6.9,0);for(let i=0;i<32;i++){const a=i/32*6.2832;k.ball([GOLD,'#fff2cf'][i%2],.1,Math.cos(a)*5.55,4.62,Math.sin(a)*5.55,1,1,1,true,8)}}));
  const seats=Array.from({length:6},(_,i)=>{const s=piece(k=>{const col=[TEAL,GOLD,'#5fd47a','#8f7bff','#ff7a1a',PINK][i];k.with({tex:'metal',rough:.25,metal:.9}).cyl(STEEL,.05,.05,4.2,0,2.6,0);k.with({rough:.2,metal:.4}).box(col,.55,.16,1.7,0,1.15,0,0,.08);k.box('#fff',.5,.04,1.4,0,1.25,0,0,.02);for(const u of[-1,1])k.ball(col,.27,0,1.2,u*.85,1,.3,1)});
    const a=i/6*6.2832;s.position.set(Math.cos(a)*3.6,0,Math.sin(a)*3.6);s.rotation.y=-a;turn.add(s);return s});
  spin(p,t=>{turn.rotation.y=t*.45;seats.forEach((s,i)=>s.position.y=Math.sin(t*2.1+i*1.9)*.35)});
  p.solid(x,0,z,7.4,.4,7.4,true);p.solid(x,0,z,1,4,1,false);
}
// The jump's reward: a splash pool under you and rings of fire to fly through.
function stunt(p){
  const x=47.5,z=44,water=pool(4.6,6);put(p,water,x,.55,z);const spray=jets();put(p,spray,x,.6,z);
  put(p,piece(k=>{k.with({tex:'tile',rough:.25});k.arc('#e9dcff',4.6,5.3,.65,0,.33,0,0,6.2832,48);k.with({tex:'metal',metal:.8,rough:.3}).ring(GOLD,5.3,.08,0,.68,0)}),x,0,z);
  // Put each ring where the rider actually is, a third and two thirds of the way over.
  const f=frame(),air=path.S.filter(s=>s.air),hoops=[.22,.5,.78].map(u=>{const s=air[Math.floor(u*(air.length-1))],g=new THREE.Group();g.position.copy(s.p).addScaledVector(s.up,1.1);g.lookAt(g.position.clone().add(s.t));
    const ring=(r,t,c)=>new THREE.Mesh(new THREE.TorusGeometry(r,t,12,48),glow(c));g.add(ring(2.5,.13,'#ff7a1a'),ring(2.78,.07,GOLD));
    const flames=new THREE.InstancedMesh(new THREE.ConeGeometry(.16,.7,7),new THREE.MeshBasicMaterial({color:'#ffb12e',transparent:true,opacity:.85,blending:THREE.AdditiveBlending,depthWrite:false,toneMapped:false}),36);g.add(flames);p.group.add(g);return flames});
  const o=new THREE.Object3D();spin(p,t=>hoops.forEach((fl,h)=>{for(let i=0;i<36;i++){const a=i/36*6.2832,k=.6+.5*Math.abs(Math.sin(t*9+i*2.3+h))+.3*Math.sin(t*15+i);o.position.set(Math.cos(a)*(2.62+k*.2),Math.sin(a)*(2.62+k*.2),0);o.rotation.z=a-Math.PI/2;o.scale.set(1,k,1);o.updateMatrix();fl.setMatrixAt(i,o.matrix)}fl.instanceMatrix.needsUpdate=true}));
}
// A giant camera-headed robot that waves as you go by.
function robot(p,x,z,ry){
  const g=new THREE.Group();put(p,g,x,0,z,ry);
  g.add(piece(k=>{k.with({tex:'metal',rough:.35,metal:.75});for(const s of[-1,1]){k.box('#5b4fa0',1.5,.7,2.4,s*1.4,.35,.2,0,.25);k.cyl(STEEL,.42,.5,3,s*1.4,2.1,0);k.ball(GOLD,.6,s*1.4,3.6,0);k.cyl('#8f7bff',.55,.45,2.2,s*1.4,4.8,0)}
    k.box('#4a3d92',4.6,3.6,2.6,0,7.6,0,0,.7);k.box(CREAM,3,2,.2,0,7.7,1.35,0,.15);for(let i=0;i<5;i++)k.ball([PINK,GOLD,TEAL,'#5fd47a','#b085ff'][i],.2,-1+i*.5,7.1,1.48,1,1,1,true);k.box(GOLD,3.4,.7,1.8,0,5.6,0,0,.25);k.cyl(STEEL,.5,.7,.8,0,9.7,0)}));
  const head=new THREE.Group();head.position.y=11.2;g.add(head);
  head.add(piece(k=>{k.with({tex:'metal',rough:.3,metal:.6}).box('#2b2f3a',3.6,2.4,2.8,0,0,0,0,.35);for(const s of[-1,1]){k.cyl('#c9ced8',1.05,1.05,.6,s*.95,2,-.2,Math.PI/2);k.cyl(INK,.3,.3,.65,s*.95,2,-.2,Math.PI/2)}
    k.cyl(STEEL,1,.85,1.2,0,.1,1.9,Math.PI/2);k.with({rough:.05,metal:.9}).ball('#14306e',.82,0,.1,2.45,1,1,.35);k.ball('#bff8ff',.18,-.28,.4,2.74,1,1,.4,true);k.ball('#ff4d4d',.16,1.4,.9,1.42,1,1,1,true);
    k.with({rough:.4}).box(INK,2.2,.5,.2,0,-.85,1.42,0,.08);for(let i=0;i<6;i++)k.box('#fff',.28,.24,.1,-.85+i*.34,-.75,1.55,0,.03)}));
  const arms=[-1,1].map(s=>{const a=new THREE.Group();a.position.set(s*2.8,8.8,0);g.add(a);a.add(piece(k=>{k.with({tex:'metal',rough:.35,metal:.75}).ball(GOLD,.7,0,0,0);k.cyl('#8f7bff',.4,.35,2.6,s*.2,-1.5,0,0,s*.12);k.ball(STEEL,.45,s*.4,-2.8,0);k.cyl('#5b4fa0',.38,.5,2.4,s*.5,-4.1,0,0,s*.08);k.box(CREAM,1,1,.6,s*.6,-5.6,0,0,.3)}));return a});
  spin(p,t=>{head.rotation.y=Math.sin(t*.5)*.6;arms[1].rotation.z=2.5+Math.sin(t*3)*.35;arms[0].rotation.z=-.08+Math.sin(t*1.3)*.05});
  p.solid(x,0,z,5,9,3,false);
}
// An original flying dragon made of ribbon and bright scales, circling the island.
function dragon(p){
  const parts=Array.from({length:26},(_,i)=>{const s=1-i/34,g=piece(k=>{k.with({tex:'knit',rough:.75}).ball(i%2?'#ff4d9d':'#8f4fd0',1.05*s,0,0,0,.85,.85,1.15);k.with({rough:.3,metal:.5}).cone(GOLD,.28*s,.9*s,0,1*s,0);
      if(i===0){k.with({tex:'knit',rough:.75}).box('#ff4d9d',1.5,.9,1.6,0,-.05,1.2,0,.4);for(const u of[-1,1]){k.with({rough:.2}).ball('#fff',.34,u*.5,.65,1.25);k.ball(INK,.17,u*.52,.68,1.54);k.with({rough:.4}).cone('#fff1d6',.18,1.2,u*.55,1.1,.35,-.7)}for(let t=0;t<6;t++)k.cone('#fff',.1,.3,-.5+t*.2,-.55,1.9,Math.PI)}});
    p.group.add(g);return g});
  const wings=[-1,1].map(s=>{const w=piece(k=>{k.with({tex:'knit',rough:.8});for(let i=0;i<5;i++)k.box(i%2?'#37d6ff':'#8f7bff',3.6-i*.4,.08,.75,s*(1.9-i*.2),0,.9-i*.62,0,.04)});parts[4].add(w);return w});
  const at=(a,v)=>v.set(Math.cos(a)*74,27+Math.sin(a*3)*5,Math.sin(a)*74),n=new THREE.Vector3();
  spin(p,t=>{parts.forEach((g,i)=>{const a=t*.13-i*.019;at(a,g.position);g.position.y+=Math.sin(t*3-i*.55)*.7;at(a+.01,n);n.y+=g.position.y-at(a,new THREE.Vector3()).y;g.lookAt(n)});wings.forEach((w,i)=>w.rotation.z=(i?-1:1)*Math.sin(t*3)*.55)});
}
// A floating rock that pours a waterfall into a pool.
function falls(p,x,z){
  const top=13;put(p,piece(k=>{k.with({tex:'metal',rough:.35,metal:.85}).isle('#d9dcee','#232849',4.6,0,top,0,6);k.ring('#46b4ff',4.62,.1,0,top-.35,0,Math.PI/2,0,true);k.ring('#ff7a1a',2.3,.09,0,top-5.4,0,Math.PI/2,0,true);
    // a reactor: a caged core with fins and vents
    k.cyl('#8b93b5',1.5,2,.8,0,top+.4,0,0,0,8);k.ball('#7fd0ff',1.15,0,top+2.1,0,1,1.1,1,true);k.ring('#f3f1ec',1.7,.14,0,top+2.1,0,0,0);k.ring('#f3f1ec',1.7,.14,0,top+2.1,0,0,1.5708);k.ring('#f3f1ec',1.75,.12,0,top+2.1,0);
    for(let i=0;i<6;i++){const a=i*1.0472,x2=Math.cos(a)*3.5,z2=Math.sin(a)*3.5;k.box('#aab1d0',.35,3.6-i%3*.8,1.3,x2,top+1.8-i%3*.4,z2,-a,.1);k.flat('#46b4ff',.12,2.6-i%3*.8,.12,x2*1.1,top+1.8-i%3*.4,z2*1.1,-a,true)}}),x,0,z);
  const sheet=new THREE.ShaderMaterial({uniforms:{time:shared.time},transparent:true,depthWrite:false,side:THREE.DoubleSide,vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:`uniform float time;varying vec2 u;float h(vec2 p){return fract(sin(dot(p,vec2(41.3,289.1)))*43758.5453);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
      void main(){float s=n(vec2(u.x*24.,u.y*5.+time*5.))*.6+n(vec2(u.x*55.,u.y*11.+time*9.))*.4,foam=smoothstep(.22,0.,u.y);vec3 c=mix(vec3(.08,.3,1.),vec3(.8,.95,1.),smoothstep(.45,.85,s)+foam)*1.5;gl_FragColor=vec4(c,(.55+s*.45)*smoothstep(0.,.12,u.x)*smoothstep(1.,.88,u.x));}`});
  const fall=new THREE.Mesh(new THREE.PlaneGeometry(2.8,top-.5,8,24),sheet),P=fall.geometry.attributes.position;for(let i=0;i<P.count;i++){const k=.5-P.getY(i)/(top-.5);P.setZ(i,Math.sqrt(Math.max(0,k))*1.3)}fall.position.set(x,(top+.5)/2,z+4.3);p.group.add(fall);
  const water=pool(3.6,1);put(p,water,x,.5,z+5.6);put(p,piece(k=>{k.with({tex:'metal',rough:.3,metal:.85});for(let i=0;i<20;i++){const a=i/20*6.2832;k.box(i%5?'#c9cee4':'#ff7a1a',.95,.7+(i%2)*.18,.9,Math.cos(a)*3.9,.35,Math.sin(a)*3.9,-a,.14)}k.ring('#46b4ff',4.4,.09,0,.1,0,Math.PI/2,0,true)}),x,0,z+5.6);
  p.solid(x,0,z+5.6,8,.6,8,true);
}
// A signal beacon on its own hovering dock, sweeping two beams.
function lighthouse(p,x,z){
  put(p,piece(k=>{k.with({tex:'metal',rough:.35,metal:.85}).isle('#d9dcee','#232849',5,0,.4,0,7);k.ring('#46b4ff',5.02,.1,0,.05,0,Math.PI/2,0,true);
    for(let i=0;i<6;i++){const r=2.1-i*.17,y=1.6+i*2.4;k.cyl(i%2?'#8b93b5':'#f3f1ec',r-.3,r,2.15,0,y,0,0,0,8);k.ring(i%3===2?'#ff7a1a':'#46b4ff',r-.22,.08,0,y+1.18,0,Math.PI/2,0,true);
      if(i<5)for(let f=0;f<3;f++){const a=f*2.0944+i*.7;k.box('#5b628a',1.3,.16,.5,Math.cos(a)*(r+.35),y+.4,Math.sin(a)*(r+.35),-a,.05);k.flat('#46b4ff',.18,.18,.18,Math.cos(a)*(r+1),y+.4,Math.sin(a)*(r+1),-a,true)}}
    k.cyl('#242945',1.9,1.5,.35,0,15.1,0,0,0,8);k.ring('#ff7a1a',1.9,.08,0,15.9,0,Math.PI/2,0,true);k.ball('#bfe6ff',.75,0,16.1,0,1,1,1,true);k.ring('#f3f1ec',1.25,.1,0,16.1,0,0,0);k.ring('#f3f1ec',1.25,.1,0,16.1,0,0,1.5708);k.cyl('#8b93b5',.04,.2,4,0,18.4,0,0,0,6);k.ball('#ff7a1a',.22,0,20.5,0,1,1,1,true)}),x,0,z);
  const beam=new THREE.Group();beam.position.set(x,16.1,z);p.group.add(beam);
  for(const s of[-1,1]){const g=new THREE.ConeGeometry(2.6,26,24,1,true);g.translate(0,-13,0);g.rotateZ(s*Math.PI/2);beam.add(new THREE.Mesh(g,new THREE.MeshBasicMaterial({color:'#7fd0ff',transparent:true,opacity:.09,blending:THREE.AdditiveBlending,depthWrite:false,side:THREE.DoubleSide,toneMapped:false})))}
  spin(p,t=>beam.rotation.y=t*.8);
}

export function buildTrack(p,clear){
  deck(p);supports(p,clear);trim(p,clear);
  startArch(p);wheel(p,-77,16,Math.PI/2);carousel(p,-21,33);stunt(p);robot(p,30,75,Math.PI);dragon(p);falls(p,77,30);lighthouse(p,-82,58);
  p.rail=createRail(path);
}
