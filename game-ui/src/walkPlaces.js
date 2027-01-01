// Every world outside the factory: the Backlot you roam, five levels and the boss.
// Each doubles as a film set, so nothing here relies on being played.
import * as THREE from 'three';
import {clouds,kit,meadow,piece,random,shared,sky,water} from './walkKit.js';
import {sign} from './walkWorld.js';
import breakfastView from './worlds/breakfast.webp';
import gardenView from './worlds/garden.webp';
import pillowsView from './worlds/pillows.webp';
import laundryView from './worlds/laundry.webp';
import neonView from './worlds/neon.webp';
import bossView from './worlds/boss.webp';
import backlotView from './worlds/backlot.webp';
import factoryView from './worlds/factory.webp';

export const VIEWS={breakfast:breakfastView,garden:gardenView,pillows:pillowsView,laundry:laundryView,neon:neonView,boss:bossView,backlot:backlotView,factory:factoryView};

// Measured from the jump itself: one sprinting jump clears about 6.5 m, a walking one 3.5 m, and rises 1.5 m.
export const LEVELS=[
  {key:'breakfast',title:'Breakfast Bay',say:'Cross the breakfast table without falling in the milk',color:'#ffb03a',par:60,xp:25},
  {key:'garden',title:'Big Garden',say:'You are the size of a snail. Mushrooms are bouncy',color:'#6fdc4c',par:65,xp:30},
  {key:'pillows',title:'Pillow Heights',say:'Climb the clouds before the bed drifts off',color:'#8fb8ff',par:65,xp:35},
  {key:'laundry',title:'Laundry Day',say:'Jump the spinning poles and stay out of the suds',color:'#37d6ff',par:70,xp:40},
  {key:'neon',title:'Night Shift',say:'Rooftops, lasers and a long way down',color:'#ff4d9d',par:75,xp:45},
  {key:'boss',title:'The Deadline',say:'The biggest alarm clock in the world is very cross',color:'#ff5a4d',par:80,xp:100,boss:true}
];

const GOLD='#ffc83d',INK='#241a4d',PAPER='#fff8ea',V=(x,y,z)=>new THREE.Vector3(x,y,z);
const glass=(color,opacity=.35)=>new THREE.MeshBasicMaterial({color,transparent:true,opacity,depthWrite:false,side:THREE.DoubleSide,toneMapped:false});

// What every world has: things to stand on, things to pick up, things to avoid.
function ground(key,title){
  const group=new THREE.Group(),k=kit(),boxes=[],movers=[],ticks=[],coins=[],pads=[],foes=[],hurts=[],checks=[],uses=[];
  const solid=(x,y,z,w,h,d,step=true,o={})=>{const b={x0:x-w/2,x1:x+w/2,z0:z-d/2,z1:z+d/2,y0:y,h:y+h,step,...o};boxes.push(b);return b};
  return{key,title,group,k,boxes,movers,ticks,coins,pads,foes,hurts,checks,uses,solid,spawn:{x:0,y:0,z:0,yaw:0},floor:()=>-Infinity,fallAt:-9,inside:()=>true,
    coin(x,y,z){coins.push({x,y,z,i:coins.length,got:false,pull:0})},
    // A bouncy thing: throws you up at `power` metres a second.
    pad(x,y,z,r,power,mesh){pads.push({x,y,z,r,power,mesh,t:0})},
    checkpoint(x,y,z,yaw){const g=piece(p=>{p.cyl(INK,.08,.08,2.6,0,1.3,0);p.ball(GOLD,.16,0,2.65,0);p.cyl('#4a3399',.5,.6,.2,0,.1,0)}),flag=new THREE.Mesh(new THREE.PlaneGeometry(1.1,.7,8,1),new THREE.MeshStandardMaterial({color:'#8d86b5',side:THREE.DoubleSide,roughness:.8}));flag.position.set(.58,2.1,0);flag.userData.rest=flag.geometry.attributes.position.array.slice();g.add(flag);g.position.set(x,y,z);group.add(g);checks.push({x,y,z,yaw,on:false,flag})},
    end(){
      k.finish(group);
      // Coins share one draw call.
      const geo=new THREE.CylinderGeometry(.34,.34,.09,22);geo.rotateX(Math.PI/2);const c=new THREE.InstancedMesh(geo,new THREE.MeshStandardMaterial({color:GOLD,metalness:.55,roughness:.25,emissive:'#a85a00',emissiveIntensity:.55}),Math.max(1,coins.length));c.frustumCulled=false;c.castShadow=true;c.count=coins.length;this.coinMesh=c;group.add(c);return this}
  };
}

// ---- glitches: what goes wrong in a studio, on legs ----
const GLITCH={walk:['#ff3d9a','#37d6ff'],fly:['#b085ff','#7cf29a'],spike:['#ff5a2e','#ffd21f']};
export function glitch(kind='walk'){
  const[a,b]=GLITCH[kind],g=new THREE.Group(),body=piece(p=>{p.with({rough:.35});p.box(a,.95,.85,.8,0,.62,0,0,.16);p.box(b,.3,.24,.3,-.45,1.02,.1,0,.05);p.box(b,.22,.3,.22,.5,.55,.25,0,.05);p.box(INK,.66,.34,.06,0,.7,.41,0,.04);for(const s of[-1,1]){p.flat('#eaffff',.14,.18,.03,s*.16,.7,.45,0,true);p.box(INK,.2,.24,.26,s*.24,.12,0,0,.06)}
    if(kind==='spike')for(const[x,z]of[[0,0],[-.28,-.2],[.28,-.2],[-.28,.22],[.28,.22]])p.cone('#fff1d6',.13,.42,x,1.24,z);if(kind==='fly')for(const s of[-1,1])p.box(b,.7,.07,.34,s*.78,.95,0,0,.03,s*.35)});g.add(body);g.userData.body=body;return g}
function foe(p,kind,x,y,z,range=2.4){const g=glitch(kind);g.position.set(x,y,z);p.group.add(g);p.foes.push({g,kind,x,y,z,hx:x,hy:y,hz:z,range,dead:0,stun:0,face:0,phase:x+z,r:.75})}

// A spinning pole. Jump it, or go under the high one.
function pole(p,x,y,z,len,speed,color='#ff5a4d'){const g=piece(q=>{q.with({rough:.4});q.cyl(INK,.5,.65,y?.9:.9,0,.45,0);q.cyl(color,.19,.19,len*2,0,.62,0,0,Math.PI/2);for(let i=-3;i<=3;i++)q.cyl(PAPER,.2,.2,len*.13,i*len*.28,.62,0,0,Math.PI/2);q.ball(GOLD,.34,0,.95,0)});g.position.set(x,y,z);p.group.add(g);p.hurts.push({kind:'pole',g,x,y,z,len,speed,a:0});p.solid(x,y,z,1,1,1,false)}
// Light that is on for a while, then off for a while.
function laser(p,x,y,z,w,yaw,on=1.3,off=1.5,shift=0){const g=new THREE.Group(),beams=[];for(let i=0;i<3;i++){const m=new THREE.Mesh(new THREE.CylinderGeometry(.05,.05,w,8),new THREE.MeshBasicMaterial({color:'#ff2e63',toneMapped:false}));m.rotation.z=Math.PI/2;m.position.y=.35+i*.55;g.add(m);beams.push(m)}
  g.add(piece(q=>{for(const s of[-1,1]){q.box(INK,.34,2,.34,s*(w/2+.1),1,0,0,.08);q.ball('#ff2e63',.16,s*(w/2+.1),2.12,0,1,1,1,true)}}));g.position.set(x,y,z);g.rotation.y=yaw;p.group.add(g);p.hurts.push({kind:'laser',g,beams,x,y,z,w,yaw,on,off,shift,lit:true})}

// ---- the path builder ----
// Lays platforms one after another and remembers the route, so reach can be checked and a guide can follow it.
function trail(p,skin){
  let x=0,y=0,z=0,w=6,d=6,dir=0;const route=p.route=[];
  const T={
    get at(){return{x,y,z}},
    turn(a){dir=a;return T},
    go(gap,nw=4,nd=4,{up=0,side=0,move,pad,fall,thin,look}={}){
      const fx=Math.round(Math.sin(dir)),fz=-Math.round(Math.cos(dir)),along=Math.abs(fx)?w:d,nalong=Math.abs(fx)?nw:nd,step=along/2+gap+nalong/2;
      x+=fx*step-fz*side;z+=fz*step+fx*side;y+=up;w=nw;d=nd;
      const b=p.solid(x,y-(thin||1.2),z,w,thin||1.2,d);route.push({x,y,z,w,d,gap,up,move,pad});
      if(move||fall){const g=piece(q=>skin(q,0,0,0,w,d,route.length,look));g.position.set(x,y,z);p.group.add(g);p.movers.push({g,b,x,y,z,w,d,high:thin||1.2,move,fall,t:0,down:0,dx:0,dy:0,dz:0})}
      else skin(p.k,x,y,z,w,d,route.length,look);
      return T},
    coins(n=3,spread=1.1,h=1){const fx=Math.sin(dir),fz=-Math.cos(dir);for(let i=0;i<n;i++){const o=(i-(n-1)/2)*spread;p.coin(x+fx*o,y+h,z+fz*o)}return T},
    ring(n=6,r=1.4,h=1){for(let i=0;i<n;i++)p.coin(x+Math.cos(i/n*6.283)*r,y+h,z+Math.sin(i/n*6.283)*r);return T},
    // Coins that trace the jump ahead, so the arc shows you where to go.
    arc(gap,n=4,h=1.9){const fx=Math.round(Math.sin(dir)),fz=-Math.round(Math.cos(dir)),s=(Math.abs(fx)?w:d)/2;for(let i=1;i<=n;i++){const u=i/(n+1);p.coin(x+fx*(s+gap*u),y+.9+Math.sin(u*Math.PI)*h*.55,z+fz*(s+gap*u))}return T},
    foe(kind='walk',ox=0,oz=0,range=1.6){foe(p,kind,x+ox,y+(kind==='fly'?1.1:0),z+oz,range);return T},
    pole(len,speed,c){pole(p,x,y,z,len,speed,c);return T},
    laser(span,yaw=0,on,off,shift,oz=0){laser(p,x,y,z+oz,span,yaw,on,off,shift);return T},
    pad(power,mesh){const m=mesh?.();if(m){m.position.set(x,y,z);p.group.add(m)}p.pad(x,y,z,1.5,power,m);return T},
    check(){p.checkpoint(x+(Math.abs(Math.cos(dir))>.5?w/2-.6:0),y,z+(Math.abs(Math.sin(dir))>.5?d/2-.6:0),-dir);const c=p.checks.at(-1);c.rx=x;c.rz=z;return T},
    finish(){p.goal=finishLine(p,x,y,z,-dir);return T}
  };return T;
}
// The end of a level: a chequered tape between two standing film reels.
function finishLine(p,x,y,z,yaw){
  const g=piece(q=>{for(const s of[-1,1]){q.with({metal:.45,rough:.3}).ring('#ffc83d',1.05,.17,s*2.3,1.25,0,0);for(let i=0;i<5;i++){const a=i*1.257;q.ring('#ffc83d',.27,.1,s*2.3+Math.cos(a)*.6,1.25+Math.sin(a)*.6,0,0)}q.cyl('#ffc83d',.2,.2,.3,s*2.3,1.25,0,Math.PI/2);q.with({rough:.5}).cyl(INK,.11,.15,4.4,s*2.3,2.2,-.25);q.ball('#ff4d9d',.24,s*2.3,4.5,-.25)}
    for(let r=0;r<2;r++)for(let i=0;i<10;i++)q.box((i+r)%2?INK:'#fff',.47,.42,.12,-2.12+i*.47,3.5+r*.42,-.25,0,.02);for(let i=0;i<8;i++)for(let r=0;r<2;r++)q.box((i+r)%2?INK:'#fff',.5,.05,.5,-1.75+i*.5,.02,-.25+r*.5,0,.01)});
  const s=sign(3,.85,100);s.position.set(0,5,-.2);s.userData.write(['Finish'],GOLD);g.add(s);g.position.set(x,y,z);g.rotation.y=yaw;p.group.add(g);return{x,y,z,yaw}}
// Every way in is an object from the world behind it, and what you see through it is that world.
const round=(w,h,r)=>{const s=new THREE.Shape(),x=-w/2,y=-h/2;s.moveTo(x+r,y);s.lineTo(x+w-r,y);s.quadraticCurveTo(x+w,y,x+w,y+r);s.lineTo(x+w,y+h-r);s.quadraticCurveTo(x+w,y+h,x+w-r,y+h);s.lineTo(x+r,y+h);s.quadraticCurveTo(x,y+h,x,y+h-r);s.lineTo(x,y+r);s.quadraticCurveTo(x,y,x+r,y);return s};
const DOORS={
  // A studio loading bay with its shutter rolled up.
  backlot:{y:2.35,shape:()=>round(4,4.1,.1),label:6.1,make(q){q.with({rough:.45});for(const s of[-1,1]){q.box('#4a3399',.7,4.9,1,s*2.35,2.45,0,0,.1);for(let i=0;i<6;i++)q.box(i%2?INK:'#ffc83d',.72,.4,1.02,s*2.35,.5+i*.4,0,0,.03)}q.with({metal:.4,rough:.35});for(let i=0;i<5;i++)q.cyl(i%2?'#c9d3ea':'#aab4d4',.14,.14,4.2,0,4.3+i*.2,.2,0,Math.PI/2);q.cyl('#8f9bc0',.42,.42,4.5,0,5.1,-.1,0,Math.PI/2);q.with({rough:.4}).ball('#ff4d4d',.2,1.9,5.6,.3)}},
  factory:{y:2.35,shape:()=>round(4,4.1,.1),label:6.1,make(q){DOORS.backlot.make(q);q.with({metal:.4,rough:.3}).ring('#ffc83d',.85,.16,-3,1.1,.2,0);for(let i=0;i<8;i++){const a=i*.785;q.box('#ffc83d',.3,.34,.28,-3+Math.cos(a)*1.05,1.1+Math.sin(a)*1.05,.2,0,.04,a-Math.PI/2)}}},
  // A slice of toast standing up, butter still on it, crust all round.
  breakfast:{y:2.5,shape:()=>round(3.5,3.6,1),label:5.9,make(q){q.with({tex:'crumb',rough:.85});for(const s of[-1,1]){q.box('#b9743a',.75,4,1,s*2.1,2.35,0,0,.34);q.ball('#b9743a',.95,s*1.5,4.55,0,1.1,.85,.55)}q.box('#b9743a',4,.95,1,0,4.75,0,0,.4);q.box('#b9743a',4.9,.75,1,0,.38,0,0,.3);q.with({rough:.2}).box('#ffe27a',1.15,.26,1.15,1.5,5.42,0,.4,.1);q.ball('#ffe27a',.3,1.9,4.6,.5,.8,1.7,.5);q.ball('#ffe27a',.22,1.35,4.75,.52,.8,1.5,.5);q.with({metal:.7,rough:.25}).cyl('#dfe6f5',.09,.09,4.4,-3,2.2,.2,0,.12);q.ball('#dfe6f5',.55,-3.28,4.6,.2,.8,1.2,.3)}},
  // A flower big enough to walk into.
  garden:{y:3,shape:()=>new THREE.Shape().absarc(0,0,1.75,0,Math.PI*2),label:6.9,make(q){q.with({rough:.6});for(let i=0;i<12;i++){const a=i/12*6.283;q.ball(i%2?'#ff7ab8':'#ff9ecb',.85,Math.cos(a)*2.35,3+Math.sin(a)*2.35,-.15-(i%2)*.15,1.15,1.15,.4)}q.with({tex:'knit'}).ring('#ffc83d',1.85,.3,0,3,.05,0);q.with({rough:.6});for(const s of[-1,1])q.ball('#4fb04a',1.1,s*1.7,.35,.2,1.5,.3,.7)}},
  // A bed stood on end, with the covers pulled back.
  pillows:{y:2.6,shape:()=>round(3.1,3.9,.35),label:6.3,make(q){q.with({tex:'plank',rough:.5});for(const s of[-1,1]){q.box('#a06a45',.5,5,.9,s*2.05,2.5,0,0,.18);q.ball('#ffc83d',.34,s*2.05,5.2,0)}q.box('#a06a45',4.1,.9,.6,0,4.95,0,0,.35);q.with({tex:'knit',rough:.95});for(const s of[-1,1])q.box('#fff6fb',1.55,.75,.55,s*.8,4.5,.32,0,.25,s*.06);q.box('#7f8cff',4.3,1.15,1,0,.5,.25,0,.4);q.box('#ffe08a',4.32,.26,1.04,0,.98,.25,0,.12)}},
  // The washing machine. You go in through the drum.
  laundry:{y:2.5,shape:()=>new THREE.Shape().absarc(0,0,1.62,0,Math.PI*2),label:6.1,make(q){q.with({rough:.25});q.box('#f4f8ff',1.1,5.2,1.5,-2.15,2.6,0,0,.3);q.box('#f4f8ff',1.1,5.2,1.5,2.15,2.6,0,0,.3);q.box('#f4f8ff',5,1.25,1.5,0,4.65,0,0,.3);q.box('#f4f8ff',5,.95,1.5,0,.46,0,0,.3);q.with({metal:.6,rough:.25}).ring('#a9b9d2',1.82,.27,0,2.5,.72,0);q.ring('#dfe9f8',2.02,.3,0,2.5,.5,0);q.with({rough:.3}).box('#2d4f86',1.7,.55,.1,-1.05,4.7,.76,0,.08);q.cyl('#ff4d9d',.3,.34,.24,1.5,4.7,.82,Math.PI/2);q.cyl('#37d6ff',.16,.16,.2,.75,4.7,.8,Math.PI/2);for(const[x,y,r]of[[-1.3,.5,.34],[-.7,.3,.24],[1.2,.35,.3],[1.7,.7,.2]])q.ball('#ffffff',r,x,y,.95)}},
  // A drinks machine on a night street.
  neon:{y:2.45,shape:()=>round(2.9,3.3,.12),label:6.2,make(q){q.with({rough:.35,metal:.2});for(const s of[-1,1]){q.box('#33246e',.75,5.2,1.5,s*1.85,2.6,0,0,.14);q.flat('#ff4d9d',.09,4.5,.06,s*1.55,2.6,.77,0,true)}q.box('#33246e',4.4,1.05,1.5,0,4.68,0,0,.14);q.box('#33246e',4.4,.8,1.5,0,.4,0,0,.14);q.flat('#37d6ff',2.9,.09,.06,0,4.16,.77,0,true);q.flat('#37d6ff',2.9,.09,.06,0,.76,.77,0,true);for(let i=0;i<5;i++)q.cyl(['#ff4d9d','#ffd21f','#7cf29a','#37d6ff','#b085ff'][i],.17,.17,.5,-1.2+i*.6,4.7,.8,0,0,16,true);q.box('#120a2e',1.7,.3,.1,0,.38,.76,0,.06);q.box('#ffd21f',.28,.5,.1,1.85,2.3,.78,0,.05)}},
  // The boss's own alarm clock, bells and all.
  boss:{y:3.3,shape:()=>new THREE.Shape().absarc(0,0,2.1,0,Math.PI*2),label:8,make(q){q.with({rough:.3});q.cyl('#ff4d4d',2.75,2.75,.01,0,3.3,-.5,Math.PI/2,0,48);q.ring('#ff4d4d',2.5,.45,0,3.3,0,0);q.with({metal:.5,rough:.25}).ring('#ffc83d',2.18,.14,0,3.3,.38,0);for(const s of[-1,1]){q.ball('#ffc83d',.85,s*1.65,6,0,1,.8,1);q.cyl('#ffc83d',.12,.12,.8,s*1.35,5.5,0,0,s*.4);q.cyl(INK,.2,.32,1.1,s*1.55,.6,0,0,-s*.3)}q.cyl('#ffc83d',.1,.1,.9,0,6.15,0);q.ball('#ffc83d',.24,0,6.65,0)}}
};
const loader=new THREE.TextureLoader();
export function door(p,key,x,z,yaw,color,title){
  const D=DOORS[key],g=piece(q=>{D.make(q);q.with({tex:'tile',rough:.6}).box('#4a3399',5.4,.16,2.6,0,.06,.3,0,.07)}),map=loader.load(VIEWS[key]);map.colorSpace=THREE.SRGBColorSpace;map.anisotropy=8;
  const geo=new THREE.ShapeGeometry(D.shape(),36),b=new THREE.Box3().setFromBufferAttribute(geo.attributes.position),u=geo.attributes.uv,q=geo.attributes.position,side=Math.max(b.max.x-b.min.x,b.max.y-b.min.y);for(let i=0;i<u.count;i++)u.setXY(i,.5+q.getX(i)/side,.5+q.getY(i)/side);
  // The view shifts as you walk past, as a real window would, and ripples when you are about to step in.
  const mat=new THREE.ShaderMaterial({side:THREE.DoubleSide,uniforms:{map:{value:map},time:{value:0},near:{value:0},open:{value:1}},vertexShader:'varying vec2 u;varying vec3 v;void main(){u=uv;vec4 p=modelViewMatrix*vec4(position,1.);v=(inverse(modelViewMatrix)*vec4(0.,0.,0.,1.)).xyz-position;gl_Position=projectionMatrix*p;}',
    fragmentShader:'uniform sampler2D map;uniform float time,near,open;varying vec2 u;varying vec3 v;void main(){vec2 s=(u-.5)*.72-v.xy/max(abs(v.z),2.)*.1;float d=length(u-.5);s+=near*.012*vec2(sin(u.y*26.+time*5.),cos(u.x*24.+time*4.));vec3 c=texture2D(map,clamp(s+.5,.01,.99)).rgb;float g=dot(c,vec3(.3,.6,.1));c=mix(vec3(g)*vec3(.34,.3,.5),c,open);gl_FragColor=vec4(c*(1.-.35*smoothstep(.3,.56,d)),1.);}'});
  const view=new THREE.Mesh(geo,mat);view.position.set(0,D.y,0);g.add(view);
  const lock=piece(q=>{q.with({metal:.6,rough:.3}).ring('#c9d3ea',.5,.13,0,.6,0,0);q.with({rough:.35}).box('#ffc83d',1.5,1.2,.45,0,0,0,0,.18);q.cyl(INK,.16,.16,.1,0,.1,.22,Math.PI/2);q.box(INK,.14,.4,.1,0,-.16,.22,0,.03)});lock.position.set(0,D.y-.1,.55);g.add(lock);
  const s=sign(4.6,.95,100);s.position.set(0,D.label,.15);s.userData.write([title],color);g.add(s);const r=s.clone();r.rotation.y=Math.PI;r.position.z=-.15;g.add(r);g.position.set(x,0,z);g.rotation.y=yaw;p.group.add(g);
  p.ticks.push(t=>{mat.uniforms.time.value=t;const f=shared.feet.value;mat.uniforms.near.value+=((Math.hypot(f.x-x,f.z-z)<7?1:0)-mat.uniforms.near.value)*.08;if(lock.visible)lock.rotation.z=Math.sin(t*2)*.05});
  return{x,y:0,z,yaw,allow(on){mat.uniforms.open.value=on?1:0;lock.visible=!on}};
}
const bob=(p,g,amp=.3,speed=1,turn=0)=>{const y=g.position.y,o=g.position.x+g.position.z;p.ticks.push((t,dt)=>{g.position.y=y+Math.sin(t*speed+o)*amp;g.rotation.y+=turn*dt})};

// ---- the levels ----
const MAKE={
  breakfast(){
    const p=ground('breakfast','Breakfast Bay');p.look={sky:['#58b7ff','#ffe0a8','#fff3d6'],sun:'#fff0c0',at:[.5,.5,-.7],fog:'#ffeccb',near:45,far:150,light:1.72,lamp:'#fff0d2',up:'#fff3dc',down:'#ffd9a0'};
    const T=trail(p,(q,x,y,z,w,d,n,look)=>{const r=Math.min(w,d)/2;
      if(look==='table'){q.with({tex:'plank',rough:.5}).box('#d98d4f',w,1.2,d,x,y-.6,z,0,.3);q.with({tex:'knit'}).box('#ff6f61',w-1,.06,d-1,x,y,z,0,.03);for(let i=-2;i<=2;i++)q.flat('#fff3e0',w-1,.02,.4,x,y+.03,z+i*d/6)}
      else if(look==='cake'){q.with({tex:'crumb',rough:.75});for(let i=0;i<3;i++)q.cyl(i%2?'#e9a552':'#f3bd6c',r*(1-.02*i),r*1.03,.42,x+Math.sin(i*2)*.1,y-.2-i*.4,z,0,0,44);q.with({rough:.2}).cyl('#a84f12',r*.72,r*.78,.07,x,y+.02,z,0,0,40);for(let i=0;i<6;i++){const a=i*1.05;q.ball('#a84f12',.3,x+Math.cos(a)*r*.95,y-.3,z+Math.sin(a)*r*.95,1,1.9,.6)}q.box('#ffe98a',1,.3,1,x+r*.35,y+.12,z-r*.3,.5,.1)}
      else if(look==='hoop'){q.with({tex:'crumb'}).cyl('#f2a63a',r*1.02,r,.8,x,y-.4,z,0,0,40);q.ring('#ffc567',r*.72,.34,x,y-.14,z);q.cyl('#e08a22',r*.42,r*.42,.04,x,y+.01,z)}
      else{q.with({tex:'crumb',rough:.85}).box('#f6cf8f',w-.25,1,d-.25,x,y-.5,z,0,.25);q.box('#b9743a',w,.86,d,x,y-.52,z,0,.3);if(n%2)q.with({rough:.25}).box('#ff4d6d',w-1,.1,d-1,x,y+.0,z,0,.05);else q.with({rough:.25}).box('#ffe27a',w-1.1,.1,d-1.1,x,y,z,.1,.05)}});
    T.go(0,9,9,{look:'table'}).go(2,4,4).coins().go(2.6,4,4,{side:1.5}).coins().go(3,4.4,4.4,{look:'hoop',up:.4}).foe('walk').go(3,4,4,{up:.3,side:-1.5}).arc(3.4).go(3.4,5,5,{look:'cake'}).ring(6,1.6).go(3,3.6,3.6,{up:.8}).go(2.8,3.6,3.6,{up:.8}).coins(2).go(3,7,7,{look:'cake',up:.5}).check().foe('walk',1.5,0).foe('walk',-1.6,-1)
     .go(3,3.4,3.4,{move:['x',2.6,1]}).coins(1).go(3,3.4,3.4,{move:['x',2.6,1.2]}).coins(1).go(3.2,4.6,4.6,{look:'hoop'}).ring(5,1.3).turn(Math.PI/2).go(3,4,4).arc(3.6).go(3.6,4,4,{up:.5}).foe('fly',0,0,1.5).go(3,4,4,{up:.5}).coins().go(3,8,8,{look:'table',up:.2}).check().pole(3.4,1.5)
     .turn(0).go(3,3.4,3.4,{fall:true}).coins(1).go(2.6,3.4,3.4,{fall:true}).coins(1).go(2.6,3.4,3.4,{fall:true}).coins(1).go(3,5,5,{look:'cake',up:.4}).foe('spike').go(3.2,4,4,{up:.6}).arc(3.2).go(3.2,8,8,{look:'table'}).finish();
    p.k.with({rough:.22});for(const[x,z,c]of[[-16,-20,'#ff6b8a'],[20,-10,'#37b6ff'],[-15,-62,'#7cf29a'],[52,-64,'#ffb03a']]){p.k.lathe(c,[[0,-8],[4.6,-8],[5,-7],[5.4,6],[5.1,6.2],[4.8,6],[4.5,4.4],[0,4.4]],x,0,z);p.k.cyl('#5b2f16',4.5,4.5,.1,x,4.5,z);p.k.ring(c,2.6,.6,x+6.1,-.4,z,0)}
    p.k.with({metal:.7,rough:.25});for(const[x,z,r]of[[-9,-36,.5],[36,-38,-.5]]){p.k.cyl('#dfe6f5',.35,.45,18,x,2,z,.35,r);p.k.ball('#dfe6f5',2.2,x-Math.sin(r)*9.4,2+Math.cos(r)*8.6,z-1.6,1,1.4,.35)}
    p.k.with({tex:'crumb'});const R=random(5);for(let i=0;i<46;i++){const a=R()*6.28,d=16+R()*48;p.k.ring(['#f2a63a','#ff6b8a','#7cf29a','#ffd84d'][i%4],.9,.34,12+Math.cos(a)*d,-4.2,-40+Math.sin(a)*d,Math.PI/2+(R()-.5)*.7)}
    p.water=water({y:-5,deep:'#e9dcc6',light:'#fffdf5',foam:'#ffffff',sky:'#fff6e4',high:.3});p.group.add(p.water);p.splash=['#ffffff','#fff6e2'];p.fallAt=-5;return p.end()},
  garden(){
    const p=ground('garden','Big Garden');p.look={sky:['#3fa9f5','#a5e3ff','#eaffd9'],sun:'#fffbd0',at:[-.5,.6,-.6],fog:'#d5f5d2',near:40,far:140,light:1.78,lamp:'#fff6d0',up:'#dff6ff',down:'#7fbf5a'};
    const caps=['#ff5a5f','#ff9a3d','#b06bff'];
    const T=trail(p,(q,x,y,z,w,d,n,look)=>{const r=Math.min(w,d)/2;
      if(look==='soil'){q.with({tex:'grass',rough:.9}).cyl('#5aa83f',r*1.12,r*1.05,.5,x,y-.25,z,0,0,40);q.with({tex:'crumb',rough:1}).cyl('#7a4a2b',r*1.04,r*.6,3.4,x,y-2.1,z,0,0,30)}
      else if(look==='pot'){q.with({tex:'brick',rough:.9}).lathe('#d9703f',[[0,-5],[r*.72,-5],[r,-.7],[r*1.1,-.7],[r*1.1,0],[r*.95,0],[r*.95,-.12],[0,-.12]],x,y,z);q.with({tex:'crumb',rough:1}).cyl('#5b3620',r*.95,r*.95,.14,x,y-.07,z,0,0,36)}
      else if(look==='petal'){q.with({rough:.6});for(let i=0;i<9;i++){const a=i/9*6.283;q.ball(n%2?'#ff7ab8':'#ffffff',r*.48,x+Math.cos(a)*r*.72,y-.22,z+Math.sin(a)*r*.72,1,.35,1)}q.with({tex:'knit'}).cyl('#ffc83d',r*.62,r*.66,.4,x,y-.2,z,0,0,32);q.with({wind:0}).cyl('#3f9a46',.3,.42,14,x,y-7.3,z)}
      else{q.with({rough:.55}).box(n%2?'#58b947':'#7fd155',w,.35,d,x,y-.18,z,0,.17);q.box('#c8f29a',Math.max(.12,w*.03),.06,d*.94,x,y+.0,z,0,.03);for(let i=-1;i<=1;i++)for(const s of[-1,1])q.box('#a9e07c',w*.42,.05,.08,x+s*w*.22,y,z+i*d*.28,s*.5,.02);q.cyl('#3f9a46',.14,.2,9,x,y-4.8,z)}});
    const cap=c=>()=>piece(q=>{q.with({rough:.4}).cyl('#fff1dc',.45,.65,1,0,.3,0);q.ball(c,1.6,0,.75,0,1,.55,1);for(let i=0;i<7;i++){const a=i*.9;q.ball('#fff',.24,Math.cos(a)*1.05,1.28-(i%2)*.18,Math.sin(a)*1.05,1,.4,1)}});
    T.go(0,10,10,{look:'soil'}).go(2.4,3.6,5).coins().go(2.8,3.6,5,{up:.5,side:1}).coins().go(3,5,5,{look:'petal',up:.3}).ring(6,1.3).go(3,5,5,{look:'pot'}).pad(13,cap(caps[0])).go(2.4,5,5,{look:'pot',up:4.2}).coins().foe('walk').go(3,3.4,6,{up:-.4}).arc(3.4).go(3.4,5.2,5.2,{look:'petal',up:-.5}).foe('fly').go(3,8,8,{look:'soil',up:-.3}).check().foe('walk',2,0).foe('spike',-2,-1)
     .turn(-Math.PI/2).go(3,5,3.4,{move:['y',1.1,1]}).coins(2).go(3,5,3.4,{move:['y',1.1,1.3]}).coins(2).go(3,5,5,{look:'pot',up:.4}).pad(14,cap(caps[2])).go(2.6,6,6,{look:'petal',up:4.8}).ring(8,1.8).turn(0).go(3,3.4,5).arc(3.8).go(3.8,3.4,5,{side:1.2}).foe('fly').go(3,8,8,{look:'soil',up:-.6}).check().pole(3.3,1.7,'#58b947')
     .go(3,3.2,4,{fall:true}).coins(1).go(2.8,3.2,4,{fall:true,side:-1}).coins(1).go(2.8,5,5,{look:'petal',up:.5}).foe('walk').go(3.4,5,5,{look:'pot',up:.5}).coins().go(3.2,9,9,{look:'soil'}).finish();
    const q=p.k;const R=random(21);q.with({tex:'grass',rough:1}).cyl('#47902f',150,150,.4,-15,-9.3,-50,0,0,40);
    for(let i=0;i<46;i++){const a=R()*6.28,d=20+R()*52,x=-12+Math.cos(a)*d,z=-46+Math.sin(a)*d;if(p.boxes.some(b=>x>b.x0-4&&x<b.x1+4&&z>b.z0-4&&z<b.z1+4))continue;const h=7+R()*15,c=['#ff7ab8','#ffd84d','#ffffff','#b085ff','#ff6b4a'][i%5];q.with({wind:.16,rough:.7}).cyl('#3f9a46',.2,.36,h+9,x,h/2-4.5,z);if(i%3){for(let j=0;j<8;j++){const b=j/8*6.283;q.ball(c,1.5,x+Math.cos(b)*1.7,h,z+Math.sin(b)*1.7,1,.32,1,false,12)}q.ball('#ffc02e',1.15,x,h+.1,z,1,.6,1,false,14)}else q.cone('#4fb04a',.9,h*.9,x,h*.6,z)}
    const pts=[];for(let i=0;i<1700;i++){const a=R()*6.28,d=Math.sqrt(R())*60;pts.push([-12+Math.cos(a)*d,-9.1,-46+Math.sin(a)*d])}p.group.add(meadow(pts,{tall:3.4,low:'#3f8a30',high:'#a4d95f'}));
    p.group.add(clouds(9,{low:26,spread:110}));p.fallAt=-8.6;p.splash=['#7a4a2b','#58b947'];return p.end()},
  pillows(){
    const p=ground('pillows','Pillow Heights');p.look={sky:['#2b3f9e','#8f8cf0','#ffc7dd'],sun:'#fff4d8',at:[-.35,.35,-.85],stars:.8,size:.994,fog:'#c8b6f2',near:45,far:150,light:1.39,lamp:'#ffe3ee',up:'#cfd6ff',down:'#ffb8d2'};
    const tone=['#ff9ec4','#9fc2ff','#ffe08a','#b6a2ff','#9df0d0'];
    const T=trail(p,(q,x,y,z,w,d,n,look)=>{const c=tone[n%5];
      if(look==='bed'){q.with({tex:'plank',rough:.5}).box('#8a5a3c',w+.5,.8,d+.5,x,y-1.1,z,0,.3);q.with({tex:'knit',rough:.95}).box('#fff6fb',w,1,d,x,y-.5,z,0,.35);q.box('#7f8cff',w+.1,.3,d*.62,x,y-.1,z+d*.17,0,.14);for(const s of[-1,1])q.box('#ffffff',w*.36,.3,1.3,x+s*w*.22,y-.02,z-d*.36,0,.15)}
      else if(look==='cloud'){q.with({tex:'plain',rough:1});for(let i=0;i<8;i++){const a=i/8*6.283;q.ball(i%2?'#ffffff':'#e6e9ff',w*.3,x+Math.cos(a)*w*.28,y-.13-w*.15,z+Math.sin(a)*d*.28,1,.5,1)}q.cyl('#ffffff',w*.46,w*.36,.3,x,y-.15,z,0,0,36)}
      else{q.with({tex:'knit',rough:.95}).box(c,w,1.15,d,x,y-.58,z,0,.55);q.ring('#ffffff',Math.min(w,d)*.16,.05,x,y-.02,z);for(const a of[-1,1])for(const b of[-1,1])q.ball('#fff',.2,x+a*w*.47,y-.58,z+b*d*.47)}});
    const spring=()=>piece(q=>{q.with({tex:'knit'}).cyl('#7cf29a',1.5,1.6,.3,0,.15,0,0,0,36);q.ring('#fff',1.1,.07,0,.31,0);q.ring('#fff',.6,.07,0,.31,0)});
    T.go(0,9,10,{look:'bed'}).go(2.4,4,4,{up:.6}).coins().go(2.6,4,4,{up:.8,side:1}).coins(2).go(2.8,4.6,4.6,{look:'cloud',up:.8}).ring(5,1.2).go(3,4,4,{up:1,side:-1}).foe('walk').go(3,4,4,{up:1}).pad(14,spring).go(2.8,6,6,{look:'cloud',up:5}).ring(8,2).check().turn(Math.PI/2)
     .go(3,3.6,3.6,{move:['z',2.4,1.1],look:'cloud'}).coins(1).go(3,3.6,3.6,{move:['z',2.4,1.4],look:'cloud'}).coins(1).go(3,4,4,{up:.6}).foe('fly').go(3,4,4,{up:1}).arc(3.4).go(3.4,5,5,{up:.4}).foe('walk',0,0,1.5).pad(13,spring).go(2.6,6,6,{look:'bed',up:4.4}).check().pole(2.7,1.8,'#ff9ec4').turn(0)
     .go(3,3.4,3.4,{move:['y',1.4,1]}).coins(1).go(3,3.4,3.4,{fall:true,up:.6}).coins(1).go(2.8,3.4,3.4,{fall:true,up:.7}).coins(1).go(2.8,3.4,3.4,{fall:true,up:.7}).coins(1).go(3,5,5,{look:'cloud',up:.6}).foe('spike').foe('fly',1,1).go(3.2,4,4,{up:.8}).coins().go(3,4,4,{up:.9}).arc(3).go(3,9,10,{look:'bed',up:.3}).finish();
    const moon=piece(q=>{q.with({rough:.9});q.ring('#ffe9a8',5,1.5,0,0,0,0);q.ball('#fff3c8',2.4,2,1.6,.6)});moon.position.set(-24,24,-34);p.group.add(moon);bob(p,moon,1,.5,.1);
    for(let i=0;i<22;i++){const s=piece(q=>{for(let j=0;j<5;j++){const a=j/5*6.283+Math.PI/2;q.with({rough:.3}).cone('#ffd84d',.42,1.1,Math.cos(a)*.6,Math.sin(a)*.6,0,0,a-Math.PI/2)}q.ball('#ffd84d',.5,0,0,0,1,1,.5)}),a=i*2.4,d=16+(i*7)%26;s.position.set(14+Math.cos(a)*d,4+(i*5)%26,-24+Math.sin(a)*d);p.group.add(s);bob(p,s,.6,.8,.8)}
    p.group.add(clouds(26,{low:-16,high:2,spread:95,color:'#ffffff',shade:'#dcd2ff'}));p.fallAt=-10;p.splash=['#ffffff','#e6e9ff'];return p.end()},
  laundry(){
    const p=ground('laundry','Laundry Day');p.look={sky:['#1fa7c9','#9be9f5','#f2fdff'],sun:'#ffffff',at:[.3,.7,-.5],fog:'#d4f5fb',near:40,far:130,light:1.65,lamp:'#ffffff',up:'#eafcff',down:'#9fd6ea'};
    const T=trail(p,(q,x,y,z,w,d,n,look)=>{
      if(look==='machine'){q.with({rough:.25,metal:.05}).box('#f4f8ff',w,6.4,d,x,y-3.2,z,0,.35);q.box('#cfe0f2',w-.5,.1,d-.5,x,y,z,0,.05);for(const s of[-1,1]){q.ring('#8ea6c4',1.5,.26,x,y-3.4,z+s*d/2,0);q.cyl('#2a5f8f',1.4,1.4,.12,x,y-3.4,z+s*d/2,Math.PI/2,0,36);q.ball('#ffffff',.5,x-.4,y-3,z+s*(d/2+.02),1,1,.2);q.box('#37d6ff',1.5,.4,.1,x-w*.2,y-.9,z+s*d/2,0,.05);q.cyl('#ff4d9d',.24,.24,.2,x+w*.25,y-.9,z+s*d/2,Math.PI/2)}}
      else if(look==='basket'){q.with({tex:'knit',rough:.9}).box('#e0b070',w,1.6,d,x,y-.9,z,0,.3);for(let i=0;i<6;i++)q.with({tex:'knit'}).ball(['#ff6b8a','#ffd84d','#7cf29a','#8fb8ff','#ffffff','#b085ff'][i],w*.24,x+Math.cos(i)*w*.24,y-.2,z+Math.sin(i)*d*.24,1,.32,1);q.box('#fff',w*.6,.1,d*.6,x,y-.04,z,.4,.05)}
      else{q.with({tex:'knit',rough:.95});const c=['#ff8f6b','#ffffff','#7fd6ff','#ffd84d'][n%4];q.box(c,w,.4,d,x,y-.2,z,0,.18);q.box('#ffffff',w+.02,.42,.5,x,y-.2,z-d*.32,0,.1);q.box('#ffffff',w+.02,.42,.5,x,y-.2,z+d*.32,0,.1);for(const s of[-1,1])q.cyl('#b9c7dc',.07,.07,8,x+s*w*.4,y-4.2,z)}});
    const bubble=()=>{const g=new THREE.Group(),m=new THREE.Mesh(new THREE.SphereGeometry(1.35,30,22),new THREE.MeshPhysicalMaterial({color:'#dff8ff',transparent:true,opacity:.42,roughness:.02,iridescence:1,iridescenceIOR:1.4,metalness:0}));m.position.y=.9;g.add(m);return g};
    T.go(0,9,9,{look:'machine'}).go(2.6,4,4).coins().go(2.8,4,4,{side:1.4}).coins().go(3,6.5,6.5,{look:'basket',up:.5}).pole(2.9,1.6,'#37d6ff').go(3,4,4,{up:.4}).arc(3.6).go(3.6,4,4,{up:.5}).foe('walk').go(3,7,7,{look:'machine',up:.6}).check().foe('walk',1.6,1).foe('fly',-1,-1)
     .go(3,3.4,3.4,{move:['x',3,1.2]}).coins(1).go(3,3.4,3.4,{move:['x',-3,1.2]}).coins(1).go(3,5,5,{look:'basket'}).pad(14,bubble).go(2.6,7,7,{look:'machine',up:5}).pole(3,-1.9,'#ff4d9d').ring(8,2.6).turn(-Math.PI/2).go(3,4,4).coins().go(3.2,4,4,{up:-.5}).foe('spike').go(3.2,4,4,{up:-.5}).arc(3.8).go(3.8,7,7,{look:'machine',up:-.2}).check()
     .laser(7,Math.PI/2,1.2,1.6,0,0).go(3,3.3,3.3,{fall:true}).coins(1).go(2.8,3.3,3.3,{fall:true}).coins(1).go(2.8,3.3,3.3,{move:['y',1.2,1.4]}).coins(1).go(2.8,7.5,7.5,{look:'basket'}).pole(3.3,2.1,'#ffd84d').foe('fly',2,0).go(3,4,4,{up:.6}).coins().go(3.2,8.5,8.5,{look:'machine',up:.5}).finish();
    const q=p.k;q.with({tex:'tile',rough:.3});for(const[x,z,h]of[[-22,-14,20],[24,-26,26],[20,-58,18],[-70,-30,24],[-52,-90,22],[-14,-86,28]]){q.box('#e9f6ff',9,h+14,9,x,h/2-7,z,0,.6);q.with({rough:.2});for(let i=0;i<Math.floor(h/7);i++){q.ring('#7f9bc0',2.6,.4,x,i*7+2,z+4.6,0);q.cyl('#1d4a77',2.4,2.4,.2,x,i*7+2,z+4.5,Math.PI/2,0,36);q.cyl('#1d4a77',2.4,2.4,.2,x+4.5,i*7+2,z,0,Math.PI/2,36);q.ring('#7f9bc0',2.6,.4,x+4.6,i*7+2,z,0,Math.PI/2)}q.with({tex:'tile',rough:.3})}
    // Washing lines with the whole week on them.
    for(const[x0,z0,x1,z1,y]of[[-22,-14,24,-26,13],[24,-26,-14,-86,15],[-70,-30,-14,-86,16]]){q.with({rough:.8}).cyl('#fff',.05,.05,Math.hypot(x1-x0,z1-z0),(x0+x1)/2,y,(z0+z1)/2,Math.PI/2,0,6);for(let i=1;i<9;i++){const u=i/9,x=x0+(x1-x0)*u,z=z0+(z1-z0)*u;q.with({tex:'knit',wind:.03}).box(['#ff6b8a','#ffd84d','#7cf29a','#8fb8ff','#ffffff'][i%5],1.9,2.4,.12,x,y-1.3,z,Math.atan2(x1-x0,z1-z0)+Math.PI/2,.06);q.box(['#ff6b8a','#ffd84d','#7cf29a','#8fb8ff','#ffffff'][i%5],3,.8,.12,x,y-.5,z,Math.atan2(x1-x0,z1-z0)+Math.PI/2,.06)}}
    const R=random(8);for(let i=0;i<16;i++){const b=bubble();b.scale.setScalar(.4+R()*1.1);b.position.set(-22+(R()-.5)*80,-4+R()*16,-45+(R()-.5)*90);p.group.add(b);bob(p,b,1.3,.5+R()*.5)}
    p.water=water({y:-7,deep:'#8fdcf2',light:'#f4feff',foam:'#ffffff',sky:'#eefcff',high:.6});p.group.add(p.water);p.splash=['#ffffff','#bff2ff'];p.fallAt=-7;return p.end()},
  neon(){
    const p=ground('neon','Night Shift');p.look={sky:['#070318','#1d0b4a','#7a1f7c'],sun:'#ffd9f2',at:[.3,.5,-.8],stars:1,size:.997,fog:'#3a1160',near:35,far:130,light:1.38,lamp:'#b9a7ff',up:'#7a6cff',down:'#ff4d9d'};
    const lit=['#ff4d9d','#37d6ff','#ffd21f','#7cf29a','#b085ff'];
    const T=trail(p,(q,x,y,z,w,d,n,look)=>{const c=lit[n%5];
      if(look==='roof'){q.with({tex:'brick',rough:.8}).box('#4b3a8c',w,22,d,x,y-11,z,0,.1);q.with({tex:'tile',rough:.5}).box('#6a55b8',w-.5,.12,d-.5,x,y-.03,z,0,.03);for(const s of[-1,1]){q.flat(c,w+.1,.14,.1,x,y-.3,z+s*(d/2+.02),0,true);q.flat(c,.1,.14,d+.1,x+s*(w/2+.02),y-.3,z,0,true)}for(let r=1;r<6;r++)for(let i=-1;i<=1;i++)for(const s of[-1,1])if((r*3+i+n)%4)q.flat((r+i)%2?'#ffd98a':'#8fe3ff',w*.18,1.2,.06,x+i*w*.28,y-1-r*2.6,z+s*(d/2+.01),0,true)}
      else{q.with({rough:.3,metal:.3}).box('#2b2160',w,.5,d,x,y-.25,z,0,.14);q.box('#43349a',w-.5,.05,d-.5,x,y,z,0,.02);for(const s of[-1,1]){q.flat(c,w*.86,.09,.07,x,y-.2,z+s*(d/2+.02),0,true);q.flat(c,.07,.09,d*.86,x+s*(w/2+.02),y-.2,z,0,true)}q.cyl(c,.5,.1,.5,x,y-.75,z,0,0,16,true)}});
    const fan=()=>piece(q=>{q.with({rough:.3,metal:.4}).cyl('#2b2160',1.6,1.7,.3,0,.15,0,0,0,32);q.ring('#37d6ff',1.3,.08,0,.34,0,Math.PI/2,0,true);q.ring('#ffffff',.8,.06,0,.34,0,Math.PI/2,0,true)});
    T.go(0,10,10,{look:'roof'}).go(2.8,4,4).coins().go(3.2,4,4,{up:.5,side:1.5}).coins().go(3.2,7,7,{look:'roof',up:.3}).laser(6.4,0,1.2,1.5).foe('walk',0,-2,2).go(3.6,3.6,3.6).coins(1).go(3.4,3.6,3.6,{move:['x',3,1.3]}).coins(1).go(3.4,3.6,3.6,{move:['x',-3,1.5]}).coins(1).go(3.2,7,7,{look:'roof',up:.5}).check().pad(15,fan).go(3,7,7,{look:'roof',up:5.6}).foe('fly',1,0).foe('spike',-1.5,-1).ring(8,2.5)
     .turn(Math.PI/2).go(3.4,3.4,3.4,{fall:true}).coins(1).go(3,3.4,3.4,{fall:true}).coins(1).go(3,3.4,3.4,{fall:true,up:.5}).coins(1).go(3.2,8,8,{look:'roof'}).pole(3.5,2.1,'#37d6ff').go(3.4,4,4,{up:.5}).arc(4).go(4,4,4,{up:.3}).foe('fly',0,0,1).go(3.4,8,8,{look:'roof',up:.2}).check().laser(7.2,Math.PI/2,1,1.3,0)
     .turn(0).go(3.4,3.4,3.4,{move:['y',1.6,1.5]}).coins(1).go(3.2,3.4,3.4,{move:['x',2.6,1.8]}).coins(1).go(3.4,6.5,6.5,{look:'roof',up:.6}).laser(5.8,0,.9,1.2,.5).foe('walk',0,-1.6,1.8).go(3.6,4,4,{up:.7}).arc(4.2).go(4.2,9,9,{look:'roof',up:.2}).finish();
    const q=p.k,R=random(41);for(let i=0;i<64;i++){const a=R()*6.28,d=24+R()*62,x=24+Math.cos(a)*d,z=-38+Math.sin(a)*d,w=6+R()*7,h=18+R()*40;if(p.boxes.some(b=>x+w/2+5>b.x0&&x-w/2-5<b.x1&&z+w/2+5>b.z0&&z-w/2-5<b.z1))continue;const top=h-32,c=lit[i%5];q.with({tex:'brick',rough:.85}).box(['#2a1f5e','#33246e','#241a52'][i%3],w,h,w,x,top-h/2,z,0,.1);for(const s of[-1,1])q.flat(c,w+.1,.22,.12,x,top-.6,z+s*(w/2+.02),0,true);for(let r=1;r<Math.min(9,h/3);r++)for(let j=-1;j<=1;j++)if(R()>.42){const g=R()>.5?'#ffd98a':'#7fdcff';q.flat(g,w*.17,1.1,.06,x+j*w*.27,top-1-r*2.7,z+w/2+.02,0,true);q.flat(g,.06,1.1,w*.17,x-w/2-.02,top-1-r*2.7,z+j*w*.27,0,true)}if(i%4===0){q.with({rough:.4}).cyl('#8f7bff',.07,.07,6,x,top+3,z);q.ball('#ff2e63',.28,x,top+6,z,1,1,1,true)}}
    for(let i=0;i<5;i++){const s=sign(7,2.2,70);s.userData.write([['Open all night','Hot noodles','Now filming','Big finish','No refunds'][i]],lit[i]);s.position.set([-14,13,8,58,30][i],[7,10,16,13,16][i],[-22,-40,-62,-56,-88][i]);s.rotation.y=[.5,-.4,.1,-.6,.1][i];p.group.add(s);bob(p,s,.25,.8)}
    p.fallAt=-16;p.splash=['#ff4d9d','#37d6ff'];return p.end()},
  boss(){
    const p=ground('boss','The Deadline');p.look={sky:['#1b0726','#7a1430','#ff8a3d'],sun:'#ffd27a',at:[0,.12,-1],size:.992,fog:'#7a2238',near:45,far:140,light:1.32,lamp:'#ffc99a',up:'#ffb3a0',down:'#5a1a3a'};
    const q=p.k,R=15;q.with({tex:'tile',rough:.45}).cyl('#5b3aa8',R,R*.96,1.2,0,-.6,0,0,0,64);q.cyl('#e0bd92',R-1.2,R-1.2,.06,0,.0,0,0,0,64);q.ring('#ffc83d',R-.6,.22,0,.06,0);for(let i=0;i<12;i++){const a=i/12*6.283;q.with({rough:.4}).box('#2a1a5e',i%3?.35:.6,.04,i%3?1:1.8,Math.sin(a)*(R-2.6),.04,-Math.cos(a)*(R-2.6),-a,.02)}q.cone('#3d2380',R*.9,16,0,-9.2,0,Math.PI);
    p.spawn={x:0,y:0,z:11,yaw:0};p.floor=(x,z)=>Math.hypot(x,z)<R?0:-Infinity;p.fallAt=-12;
    for(let i=0;i<12;i++){const a=i/12*6.283+.26,r=11.5;p.coin(Math.cos(a)*r,1,Math.sin(a)*r)}
    for(let i=0;i<26;i++){const g=piece(k=>{k.with({rough:.3,metal:.4});const s=1+(i%4)*.6;k.ring('#d9973a',s,.26,0,0,0,0);for(let j=0;j<10;j++){const a=j/10*6.283;k.box('#d9973a',.42,.5,.4,Math.cos(a)*(s+.3),Math.sin(a)*(s+.3),0,0,.05,a-Math.PI/2)}}),a=i*2.4,d=24+(i*11)%40;g.position.set(Math.cos(a)*d,-6+(i*7)%30,Math.sin(a)*d);g.rotation.y=i;p.group.add(g);p.ticks.push((t,dt)=>{g.rotation.z+=dt*(i%2?.4:-.3)})}
    // The clock. Front is +z.
    const clock=new THREE.Group(),body=piece(k=>{k.with({tex:'plain',rough:.3});k.cyl('#ff4d4d',3,3,1.9,0,0,0,Math.PI/2,0,56);k.ring('#ffc83d',3,.3,0,0,.95,0);k.cyl('#fff8ea',2.7,2.7,.1,0,0,1,Math.PI/2,0,56);for(let i=0;i<12;i++){const a=i/12*6.283;k.box(INK,.16,i%3?.3:.55,.06,Math.sin(a)*2.25,Math.cos(a)*2.25,1.08,0,.02,-a)}
      for(const s of[-1,1]){k.ball('#ffc83d',1.05,s*1.75,2.95,0,1,.8,1);k.cyl('#ffc83d',.16,.16,.9,s*1.4,2.35,0,0,s*.4);k.cyl(INK,.2,.3,1.7,s*1.5,-3.1,0,0,-s*.35)}k.cyl('#ffc83d',.14,.14,1.1,0,3.3,0);k.ball('#ff4d9d',.42,0,3.9,0)}),
      face=piece(k=>{k.with({rough:.5});for(const s of[-1,1]){k.ball('#ffffff',.5,s*.85,.75,1.05,1,1.15,.3);k.ball(INK,.22,s*.78,.68,1.2,1,1,.4);k.box(INK,1,.2,.1,s*.9,1.42,1.14,0,.04,-s*.42)}k.box(INK,1.7,.55,.06,0,-.85,1.1,0,.2);for(let i=-2;i<=2;i++)k.box('#fff',.26,.24,.06,i*.32,-.7,1.14,0,.03)});
    const hands=[piece(k=>k.with({rough:.3}).box('#2a1a5e',.2,1.9,.1,0,.8,1.25,0,.05)),piece(k=>k.with({rough:.3}).box('#2a1a5e',.14,2.4,.1,0,1,1.3,0,.05))];clock.add(body,face,...hands);clock.position.set(0,4,0);p.group.add(clock);
    const arms=piece(k=>{k.with({rough:.35}).cyl('#ffc83d',.24,.24,26,0,.65,0,0,Math.PI/2);for(let i=-4;i<=4;i++)k.cyl('#ff4d4d',.26,.26,1.2,i*3,.65,0,0,Math.PI/2)});arms.visible=false;p.group.add(arms);
    const waves=[...Array(4)].map(()=>{const m=new THREE.Mesh(new THREE.TorusGeometry(1,.05,10,64),new THREE.MeshBasicMaterial({color:'#ffd21f',toneMapped:false}));m.rotation.x=Math.PI/2;m.visible=false;p.group.add(m);return{m,r:0,on:false}});
    p.boss={clock,body,face,hands,arms,waves,hp:20,full:20,state:'wait',t:0,round:0,armA:0,flash:0,core:p.solid(0,0,0,3.4,7,3.4,false)};return p.end()}
};

// ---- the Backlot: the open world between the levels ----
const TOWN_R=58;
function backlot(){
  const p=ground('backlot','The Backlot'),q=p.k,R=random(13);
  p.look={sky:['#2f8bf2','#8fd6ff','#eafaff'],sun:'#fff6cf',at:[.55,.6,-.55],fog:'#cfeeff',near:60,far:165,light:1.78,lamp:'#fff2d4',up:'#dff1ff',down:'#a9cf7c'};
  p.spawn={x:0,y:0,z:30,yaw:0};p.floor=(x,z)=>Math.hypot(x,z)<TOWN_R?0:-Infinity;p.fallAt=-3.4;
  q.with({tex:'grass',rough:.95}).isle('#5aa83f','#9a6a43',TOWN_R,0,0,0,20);
  q.with({tex:'crumb',rough:1}).cyl('#ffe3a6',TOWN_R+5,TOWN_R+9,2,0,-2.2,0,0,0,64);
  const pave=(w,d,x,z,ry=0,c='#d9b98c')=>q.with({tex:'brick',rough:.8}).box(c,w,.1,d,x,.01,z,ry,.04);
  q.with({tex:'brick',rough:.8}).cyl('#dcc096',13.5,13.5,.1,0,.02,4,0,0,56);q.ring('#e2a45f',13.5,.22,0,.06,4);pave(6,24,0,27);pave(26,5,24,22);pave(26,5,-24,22);
  const tree=(x,z,s=1,c='#4fb848')=>{q.with({tex:'plank',rough:.9,wind:.02}).cyl('#8a5a34',.28*s,.42*s,2.6*s,x,1.3*s,z);q.with({rough:.95,wind:.1,tex:'grass'});for(const[dx,dy,dz,r]of[[0,3.6,0,1.55],[-.95,2.95,.3,1.1],[.95,3.05,-.2,1.15],[.1,3,-.95,1],[.15,3.1,.95,1.05]])q.ball(dy>3.5?'#7fd85a':c,r*s,x+dx*s,dy*s,z+dz*s,1,.92,1,false,16);p.solid(x,0,z,.9*s,2.6*s,.9*s,false)};
  const lamp=(x,z)=>{q.with({rough:.4,metal:.3}).cyl('#3a2a86',.09,.14,3.6,x,1.8,z);q.ball('#fff3c4',.34,x,3.8,z,1,1,1,true);q.cyl('#3a2a86',.4,.1,.16,x,4.15,z);p.solid(x,0,z,.4,3.8,.4,false)};
  for(const[x,z]of[[-4.6,20],[4.6,20],[-4.6,34],[4.6,34],[-12,15],[12,15],[-15,0],[15,0]])lamp(x,z);
  // The clapperboard fountain.
  q.with({tex:'tile',rough:.4}).cyl('#eadcff',4.6,4.9,.9,0,.45,4,0,0,48);p.solid(0,0,4,8.4,.9,8.4);q.with({rough:.1}).cyl('#4fd0f5',4.1,4.1,.06,0,.89,4,0,0,48);q.with({rough:.4}).box('#241a4d',4.4,2.9,.5,0,2.9,4,0,.14);for(let i=0;i<4;i++)q.box(i%2?'#241a4d':'#fff',1.1,.7,.52,-1.65+i*1.1,4.75,4,0,.04);p.solid(0,0,4,4.4,5.1,.6,false);
  const face=sign(4,2.3,110);face.position.set(0,2.85,4.27);face.userData.write(['The Backlot','Pick a world'],GOLD);p.group.add(face);const rear=face.clone();rear.position.z=3.73;rear.rotation.y=Math.PI;p.group.add(rear);
  const clap=piece(k=>{k.with({rough:.4});for(let i=0;i<4;i++)k.box(i%2?'#fff':'#241a4d',1.1,.6,.52,.55+i*1.1,0,0,0,.04)});clap.position.set(-2.2,5.3,4);p.group.add(clap);p.ticks.push(t=>{const u=t%3.2;clap.rotation.z=u<.25?.55*(1-u/.25):u<2.4?0:Math.min(.55,(u-2.4)*.7)});
  // A gate to every level, in an arc.
  p.gates=LEVELS.map((l,i)=>{const a=(i-2.5)*.5,x=Math.sin(a)*29,z=5-Math.cos(a)*29,g=door(p,l.key,x,z,-a,l.color,l.title);const mx=Math.sin(a)*20.5,mz=5-Math.cos(a)*20.5;pave(4.6,11,mx,mz,-a);q.with({rough:.3});for(const s of[-1,1]){const gx=x+Math.cos(a)*s*3.6,gz=z+Math.sin(a)*s*3.6;q.cyl('#4a3399',.35,.45,1.5,gx,.75,gz);q.ball(l.color,.42,gx,1.8,gz,1,1,1,true);p.solid(gx,0,gz,.8,1.9,.8,false)}
    return{...g,level:i,key:l.key,title:l.title,color:l.color,r:2.4}});
  // The set street behind them: fronts only, held up by planks, as on a real lot.
  const paint=['#ff8f7a','#ffd166','#7cd6c4','#a99cff','#ff9ec4','#8fc7ff','#f6b26b'];
  for(let i=0;i<11;i++){const a=(i-5)*.3,r=44,x=Math.sin(a)*r,z=6-Math.cos(a)*r*1.02,h=7+((i*5)%4)*1.5,w=9.6,c=paint[i%7];q.at(x,0,z,-a);q.with({tex:'brick',rough:.85}).box(c,w,h,.8,0,h/2,0,0,.12);q.with({rough:.5});
    // Five sorts of roofline, so the street reads as separate shops built on different days.
    const roof=i%5;if(roof===0){q.box('#fff8ea',w+.5,.5,1.1,0,h,.05,0,.12);q.with({tex:'plank',rough:.8});q.cyl('#b9875a',1.15,1.15,1.9,2.4,h+1.9,-.6);q.cone('#5b3aa8',1.4,1,2.4,h+3.35,-.6);for(const s of[-1,1])q.cyl('#3a2a86',.08,.08,1,2.4+s*.8,h+.5,-.6)}
    else if(roof===1){q.with({tex:'brick',rough:.85});for(let u=0;u<5;u++)q.box(c,w-u*1.9,.75,.8,0,h+.35+u*.7,0,0,.1);q.with({rough:.5}).cyl('#fff8ea',.75,.75,.2,0,h+1.5,.45,Math.PI/2);q.box(INK,.08,.5,.06,0,h+1.68,.58);q.box(INK,.36,.08,.06,.14,h+1.5,.58)}
    else if(roof===2){for(let u=-2;u<=2;u++){q.box('#fff8ea',1.35,.95,1,u*2,h+.3,.05,0,.3)}q.cyl('#3a2a86',.05,.05,3.4,-3,h+2,0);q.box('#ff4d9d',1.7,.95,.05,-2.15,h+3.2,0,0,.02)}
    else if(roof===3){q.with({tex:'crumb',rough:.9});for(let u=0;u<4;u++)q.box(u%2?'#7a3f8f':'#8f4fa3',w+.7-u*.5,.5,1.5-u*.26,0,h+.1+u*.44,-.1,0,.12);q.with({tex:'brick'}).box('#c96f4a',.9,2,.9,-2.8,h+1.9,-.3,0,.08);q.box('#fff8ea',1.1,.24,1.1,-2.8,h+2.95,-.3)}
    else{q.box('#fff8ea',w+.5,.5,1.1,0,h,.05,0,.12);q.with({rough:.4});q.ball('#37b6ff',1.9,0,h+.2,-.3,1,.95,.5);q.cyl('#ffc83d',.06,.1,1.2,0,h+2.4,-.3);q.ball('#ffc83d',.2,0,h+3.05,-.3)}
    q.with({rough:.5});
    for(let y=2.9;y<h-1.2;y+=2.4)for(const s of[-1,0,1]){if(i%3===1){q.cyl('#fff8ea',1,1,.2,s*2.9,y+.5,.42,Math.PI/2);q.cyl((i+s+y*3|0)%3?'#8fe0ff':'#ffe9a0',.8,.8,.06,s*2.9,y+.5,.54,Math.PI/2,0,28,true);continue}if(i%3===2&&!s)continue;q.box('#fff8ea',1.9,1.8,.2,s*2.9,y+.5,.42,0,.08);q.flat((i+s+y*3|0)%3?'#8fe0ff':'#ffe9a0',1.5,1.4,.06,s*2.9,y+.5,.54,0,true);q.box('#fff8ea',.1,1.4,.1,s*2.9,y+.5,.56,0,.02);q.box('#3a2a86',1.95,.24,.55,s*2.9,y-.5,.6,0,.08);for(const u of[-.5,0,.5])q.ball(['#ff6b8a','#ffd84d','#fff'][(i+s+1)%3],.2,s*2.9+u,y-.28,.7,1,1,1,false,8)}
    q.box('#5b3aa8',1.8,2.3,.3,0,1.15,.4,0,.1);q.ball(GOLD,.1,.6,1.1,.6);for(let u=0;u<5;u++)q.box(u%2?'#fff':c,1.9,.16,1.5,-3.8+u*1.9,2.55,1,0,.05,0,.35);q.with({tex:'plank'});for(const s of[-1,1])q.box('#b9875a',.3,h*1.05,.3,s*3,h*.42,-1.9,0,.05,0,.5);q.home();
    const ca=Math.cos(a),sa=Math.sin(a);for(let u=-4;u<=4;u+=1)p.solid(x+ca*u,0,z+sa*u,1.5,h,1.7,false)}
  // Football: a pitch, a goal and a ball that rolls.
  q.with({tex:'grass',rough:.95}).box('#72b84c',20,.08,13,36,.03,22,0,.03);for(const s of[-1,1]){q.flat('#fff',19,.04,.16,36,.08,22+s*6);q.flat('#fff',.16,.04,12,36+s*9.5,.08,22)}q.ring('#fff',1.9,.07,36,.06,22);
  q.with({rough:.3});for(const s of[-1,1])q.cyl('#fff',.11,.11,2.8,46,1.4,22+s*2.7);q.cyl('#fff',.11,.11,5.4,46,2.8,22,Math.PI/2);for(let i=-5;i<=5;i++)q.cyl('#ffffff',.02,.02,2.8,47,1.4,22+i*.5,0,0,5);for(let i=0;i<6;i++)q.cyl('#ffffff',.02,.02,5.2,47,.25+i*.5,22,Math.PI/2,0,5);for(const s of[-1,1])p.solid(46,0,22+s*2.7,.3,2.8,.3,false);p.solid(47.2,0,22,.3,2.8,5.6,false);
  const ball=piece(k=>{k.with({rough:.4}).ball('#ffffff',.55,0,0,0);for(const[a,b]of[[0,0],[1.2,.6],[2.5,-.5],[3.8,.5],[5,-.6],[0,1.4],[0,-1.4]])k.ball(INK,.2,Math.cos(a)*Math.cos(b)*.43,Math.sin(b)*.43,Math.sin(a)*Math.cos(b)*.43,1,1,1,false,10)});p.group.add(ball);p.ball={g:ball,x:36,y:.6,z:22,vx:0,vy:0,vz:0,home:[36,22],goal:{x:46,z0:19.5,z1:24.5,h:2.7}};
  // The climb: stacked film cans up to a lookout.
  const cans=[[-30,20,1.2,3],[-33.5,22.5,2.4,2.4],[-37,20.5,3.6,2.4],[-38.5,16.5,4.8,2.3],[-35.5,13.5,6,2.3],[-31.5,13.5,7.2,2.3],[-29,17,8.4,2.5]];
  cans.forEach(([x,z,h,r],i)=>{q.with({rough:.3,metal:.5}).cyl(['#c9d3ea','#ffc83d','#ff8fb8','#8fe0ff'][i%4],r,r,h,x,h/2,z,0,0,36);q.cyl('#3a2a86',r*.8,r*.8,.06,x,h+.01,z,0,0,30);for(let j=0;j<5;j++){const a=j*1.257;q.cyl('#c9d3ea',r*.18,r*.18,.08,x+Math.cos(a)*r*.48,h+.02,z+Math.sin(a)*r*.48,0,0,16)}for(let y=1.2;y<h;y+=1.2)q.ring('#3a2a86',r+.01,.05,x,y,z);p.solid(x,0,z,r*1.75,h,r*1.75);p.coin(x,h+1,z)});
  // Trampolines.
  for(const[x,z,c]of[[-46,8,'#ff4d9d'],[-41,3,'#37d6ff'],[44,2,'#ffd21f'],[24,33,'#7cf29a']]){const m=piece(k=>{k.with({rough:.4}).ring('#3a2a86',1.7,.2,0,.5,0);k.with({tex:'knit'}).cyl(c,1.6,1.6,.1,0,.5,0,0,0,36);for(let i=0;i<6;i++)k.cyl('#3a2a86',.07,.07,.5,Math.cos(i*1.05)*1.6,.25,Math.sin(i*1.05)*1.6)});m.position.set(x,0,z);p.group.add(m);p.pad(x,.5,z,1.7,15,m);p.solid(x,0,z,2.8,.5,2.8);for(let i=0;i<4;i++)p.coin(x,3+i*1.5,z)}
  // Floating islands, reached from the trampolines and the lookout.
  for(const[x,y,z,r]of[[-50,7,-4,3.4],[-43,9,-12,2.8],[-36,11,-17,3],[48,7,-5,3.4],[41,9.4,-13,2.8],[-24,10.4,22,2.6],[-17,12,26,3.2]]){q.with({tex:'grass',rough:.95}).isle('#6db64a','#a8774c',r,x,y,z,r*1.5);p.solid(x,y-.7,z,r*1.7,.7,r*1.7);for(let i=0;i<4;i++)p.coin(x+Math.cos(i*1.57)*r*.5,y+1,z+Math.sin(i*1.57)*r*.5)}
  // The ring race: fly through them in order.
  p.race=[[10,1.6,38],[26,1.6,40],[42,1.6,32],[52,1.6,12],[50,1.6,-8],[20,1.6,12],[0,1.6,18],[-20,1.6,12],[-26,1.6,4],[-39,1.6,9],[-49,1.6,15],[-44,1.6,32],[-26,1.6,41],[-8,1.6,38]].map(([x,y,z],i,all)=>{const n=all[(i+1)%all.length],g=new THREE.Mesh(new THREE.TorusGeometry(1.7,.13,12,44),new THREE.MeshBasicMaterial({color:'#ffd21f',toneMapped:false,transparent:true,opacity:.25}));g.position.set(x,y+.3,z);g.rotation.y=Math.atan2(n[0]-x,n[2]-z);p.group.add(g);return{x,y,z,g}});
  const stand=(x,z,ry,c,label)=>{q.at(x,0,z,ry);q.with({rough:.5}).box(c,3.8,1.1,1.5,0,.55,0,0,.15);q.box('#fff8ea',4.1,.16,1.8,0,1.15,0,0,.06);for(const s of[-1,1])q.cyl('#3a2a86',.08,.08,3.2,s*1.8,1.6,-.4);for(let u=0;u<6;u++)q.box(u%2?'#fff':c,.72,.16,2.5,-1.8+u*.72,3.2,.1,0,.06,0,.22);q.home();p.solid(x,0,z,3.9,1.2,2.2,false);const s=sign(3.4,.8,110);s.position.set(x+Math.sin(ry)*1.25,2.45,z+Math.cos(ry)*1.25);s.rotation.y=ry;s.userData.write([label],c);p.group.add(s)};
  stand(-9.5,27,.9,'#ff4d9d','Shop');p.uses.push({kind:'shop',x:-7.6,z:25.6,r:2.9,say:'Open the shop',color:'#ff4d9d'});
  stand(9.5,29,-.9,'#ffd21f','Ring race');p.uses.push({kind:'race',x:7.8,z:30.5,r:2.9,say:'Start the ring race',color:'#ffd21f'});
  // The way back to the factory, and the film studio.
  p.home=door(p,'factory',0,42,Math.PI,'#8f7bff','The factory');p.home.allow(true);
  for(let i=0;i<54;i++){const a=R()*6.28,d=31+R()*24,x=Math.cos(a)*d,z=Math.sin(a)*d;if(z<6&&Math.abs(x)<46||p.boxes.some(b=>x>b.x0-3&&x<b.x1+3&&z>b.z0-3&&z<b.z1+3)||(x>23&&x<49&&z>12&&z<33)||p.race.some(r=>Math.hypot(r.x-x,r.z-z)<5)||Math.abs(x)<7||(x>12&&x<34&&z>30))continue;tree(x,z,.8+R()*.7,['#4fb848','#3fa855','#6cc24a'][i%3])}
  const pts=[];for(let i=0;i<7000;i++){const a=R()*6.28,d=Math.sqrt(R())*(TOWN_R-1),x=Math.cos(a)*d,z=Math.sin(a)*d;if(Math.hypot(x,z-4)<14.3||(Math.abs(x)<3.6&&z>14)||(x>25.6&&x<46.5&&z>15&&z<29)||(Math.abs(Math.abs(x)-24)<13.2&&Math.abs(z-22)<2.8)||p.boxes.some(b=>x>b.x0-.3&&x<b.x1+.3&&z>b.z0-.3&&z<b.z1+.3)||p.gates.some(g=>Math.hypot(g.x-x,g.z-z)<4||Math.hypot(g.x*.72-x,(5+(g.z-5)*.71)-z)<4.6))continue;pts.push([x,0,z])}p.group.add(meadow(pts,{tall:.42}));
  for(let i=0;i<90;i++){const[x,,z]=pts[(i*53)%pts.length];q.with({wind:.3,rough:.6}).cyl('#3f9a46',.03,.03,.6,x,.3,z,0,0,5);q.ball(['#ff6b8a','#ffd84d','#ffffff','#b085ff'][i%4],.15,x,.65,z,1,.6,1,false,8)}
  // Overhead: clouds, two balloons and an airship.
  p.group.add(clouds(16,{low:24,high:44,spread:130}));
  for(const[x,y,z,c]of[[-30,20,-4,'#ff6b8a'],[32,24,-24,'#ffb03a'],[10,28,44,'#8f7bff']]){const b=piece(k=>{k.with({rough:.5});for(let i=0;i<10;i++)k.ball(i%2?c:'#fff8ea',3.1,Math.cos(i*.628)*.34,0,Math.sin(i*.628)*.34,.95,1.12,.95,false,18);k.with({tex:'knit'}).box('#b9875a',1.4,1,1.4,0,-5.3,0,0,.15);for(const a of[-1,1])for(const d of[-1,1])k.cyl('#5b3a22',.03,.03,2.6,a*.7,-3.7,d*.7,0,0,5)});b.position.set(x,y,z);p.group.add(b);bob(p,b,1.1,.5,.08)}
  p.water=water({y:-3.1,shore:TOWN_R+6.5});p.group.add(p.water);p.splash=['#4fd0f5','#ffffff'];return p.end();
}

// Built the first time you go there, then kept.
export function createPlaces(scene){
  const made={};
  return{get(key){if(made[key])return made[key];const p=key==='backlot'?backlot():MAKE[key]();const l=p.look;p.sky=sky(l.sky,l);p.group.add(p.sky);p.group.visible=false;scene.add(p.group);
      if(p.route){const r=p.route[0];p.spawn={x:r.x,y:r.y,z:r.z+2,yaw:0}}return made[key]=p},
    made,dispose(){for(const p of Object.values(made))scene.remove(p.group)}};
}
