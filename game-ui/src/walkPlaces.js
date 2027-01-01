// Every world outside the factory: the Backlot you roam, five levels and the boss.
// Each doubles as a film set, so nothing here relies on being played.
import * as THREE from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {clouds,kit,meadow,piece,prepare,pool,random,shared,sky,water,wet} from './walkKit.js';
import {loadProps} from './walkAssets.js';
import {air,jets} from './walkAir.js';
import {cloth} from './walkCloth.js';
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

// The scanned models each world is dressed with.
const NEED={
  breakfast:['board','pancakes','donut','donut2','croissant','cake','carrotcake','teaset','jug','bananas','apple','lemon','kiwi','spoon','mug','orange'],
  garden:['pot','toadstool','mushroom','bolete','sunflower','dandelion','fern','gazania','gnome','boots','wateringcan','trowel','mossrocks','stump','butterfly','ladybird'],
  pillows:['pillow','pillow2','pillows','pouffe','books','bed','teddy','teddy2','lamp'],
  laundry:['washer','washer2','basket','basket2','cleaner','bleach','duck','bucket','broom'],
  neon:['vending','payphone','phonebox','aircon','bins','utility','streetlamp'],
  boss:['alarm','pocketwatch'],
  backlot:['treewood','shrub2','gazania','fern','dandelion','mossrocks','streetlamp','bench','picnic','crate','crate2','barrel','football','balloon','cinecam','projector','chalkboard','floodlights','sofa','treasure','megaphone','aircon','shutter','bins','phonebox','pot','toadstool','sunflower','washer2','pillow','bed','vending','alarm','croissant','pancakes','teaset']};
const AIR={backlot:['leaves','pollen'],breakfast:['steam'],garden:['pollen','leaves'],pillows:['feathers'],laundry:['bubbles'],neon:['rain'],boss:['embers']};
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
      const geo=coin();const c=new THREE.InstancedMesh(geo,cloth(new THREE.MeshStandardMaterial({color:GOLD,metalness:.9,roughness:.24,emissive:'#a85a00',emissiveIntensity:.22}),'metal'),Math.max(1,coins.length));c.frustumCulled=false;c.castShadow=true;c.count=coins.length;this.coinMesh=c;group.add(c);return this}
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
// A struck coin: a sunken face, a raised rim, and a star standing up on both sides.
function coin(){
  const disc=new THREE.CylinderGeometry(.32,.32,.07,32);disc.rotateX(Math.PI/2);const star=new THREE.Shape();for(let i=0;i<10;i++){const a=i*Math.PI/5+Math.PI/2,r=i%2?.075:.17;star[i?'lineTo':'moveTo'](Math.cos(a)*r,Math.sin(a)*r)}
  const parts=[disc];for(const side of[-1,1]){const rim=new THREE.TorusGeometry(.3,.04,10,32);rim.translate(0,0,side*.035);const s=new THREE.ExtrudeGeometry(star,{depth:.02,bevelEnabled:true,bevelThickness:.018,bevelSize:.016,bevelSegments:2});if(side<0)s.rotateY(Math.PI);s.translate(0,0,side*.035);parts.push(rim,s)}
  const out=mergeGeometries(parts.map(g=>g.index?g.toNonIndexed():g));parts.forEach(g=>g.dispose());return out;
}
function laser(p,x,y,z,w,yaw,on=1.3,off=1.5,shift=0){const g=new THREE.Group(),beams=[];for(let i=0;i<3;i++){const m=new THREE.Mesh(new THREE.CylinderGeometry(.05,.05,w,8),new THREE.MeshBasicMaterial({color:'#ff2e63',toneMapped:false}));m.rotation.z=Math.PI/2;m.position.y=.35+i*.55;g.add(m);beams.push(m)}
  g.add(piece(q=>{for(const s of[-1,1]){q.box(INK,.34,2,.34,s*(w/2+.1),1,0,0,.08);q.ball('#ff2e63',.16,s*(w/2+.1),2.12,0,1,1,1,true)}}));g.position.set(x,y,z);g.rotation.y=yaw;p.group.add(g);p.hurts.push({kind:'laser',g,beams,x,y,z,w,yaw,on,off,shift,lit:true})}

// ---- the path builder ----
// Lays platforms one after another and remembers the route, so reach can be checked and a guide can follow it.
function trail(p,skin){
  let x=0,y=0,z=0,w=6,d=6,dir=0;const route=p.route=[];
  let aim=null;
  const T={
    get at(){return{x,y,z}},
    turn(a){dir=a;return T},
    go(gap,nw=4,nd=4,{up=0,side=0,move,pad,fall,thin,look}={}){
      const fx=Math.round(Math.sin(dir)),fz=-Math.round(Math.cos(dir)),along=Math.abs(fx)?w:d,nalong=Math.abs(fx)?nw:nd,step=along/2+gap+nalong/2;
      x+=fx*step-fz*side;z+=fz*step+fx*side;y+=up;w=nw;d=nd;
      const b=p.solid(x,y-(thin||1.2),z,w,thin||1.2,d);route.push({x,y,z,w,d,gap,up,move,pad});
      if(aim){aim.to={x,y,z};aim=null} // a pad throws you at whatever comes after it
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
    pad(power,mesh){const m=mesh?.();if(m){m.position.set(x,y,z);p.group.add(m)}p.pad(x,y,z,1.5,power,m);aim=p.pads.at(-1);return T},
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
    const p=ground('breakfast','Breakfast Bay');p.look={photo:'breakfast',at:[.55,0,-.85],light:3.1,lamp:'#ffd9a8',haze:'#d8c2ae',near:55,far:175,env:1.15,fill:.25,down:'#e9d6bd'};
    const T=trail(p,(q,x,y,z,w,d,n,look)=>{const r=Math.min(w,d)/2;
      if(look==='table'){q.with({tex:'deck',rough:.55}).box('#7d4a24',w,1.1,d,x,y-.62,z,0,.1);q.with({tex:'gingham',rough:.95}).box('#c98b86',w+.14,.16,d+.14,x,y-.08,z,0,.06);for(const s of[-1,1]){q.box('#c98b86',w+.16,.9,.08,x,y-.5,z+s*(d/2+.06),0,.03);q.box('#c98b86',.08,.9,d+.16,x+s*(w/2+.06),y-.5,z,0,.03)}
        q.prop('teaset',x-w*.36,y,z-d*.34,{r:1.5,part:'cup_small_01',ry:n});q.prop('croissant',x+w*.36,y,z+d*.3,{r:1.9,ry:n*2})}
      else if(look==='cake')q.prop('pancakes',x,y+.16,z,{fit:[w*1.14,2.3,d*1.14],top:true,ry:n});
      else if(look==='hoop'){q.prop(n%2?'donut':'donut2',x,y+.16,z,{fit:[w*1.18,2,d*1.18],top:true});q.with({tex:'plain',rough:.18}).cyl('#a3122c',r*.55,r*.55,.1,x,y-.06,z,0,0,36)}
      else if(n%3===1)q.prop('carrotcake',x,y+.1,z,{fit:[w*1.12,2,d*1.12],top:true,ry:n});
      else{q.prop('board',x,y,z,{fit:[w,.62,d],top:true});if(n%3===0)q.prop(n%2?'kiwi':'lemon',x+w*.34,y,z-d*.34,{h:.8,rz:1.5,lift:.35})}});
    T.go(0,9,9,{look:'table'}).go(2,4,4).coins().go(2.6,4,4,{side:1.5}).coins().go(3,4.4,4.4,{look:'hoop',up:.4}).foe('walk').go(3,4,4,{up:.3,side:-1.5}).arc(3.4).go(3.4,5,5,{look:'cake'}).ring(6,1.6).go(3,3.6,3.6,{up:.8}).go(2.8,3.6,3.6,{up:.8}).coins(2).go(3,7,7,{look:'cake',up:.5}).check().foe('walk',1.5,0).foe('walk',-1.6,-1)
     .go(3,3.4,3.4,{move:['x',2.6,1]}).coins(1).go(3,3.4,3.4,{move:['x',2.6,1.2]}).coins(1).go(3.2,4.6,4.6,{look:'hoop'}).ring(5,1.3).turn(Math.PI/2).go(3,4,4).arc(3.6).go(3.6,4,4,{up:.5}).foe('fly',0,0,1.5).go(3,4,4,{up:.5}).coins().go(3,8,8,{look:'table',up:.2}).check().pole(3.4,1.5)
     .turn(0).go(3,3.4,3.4,{fall:true}).coins(1).go(2.6,3.4,3.4,{fall:true}).coins(1).go(2.6,3.4,3.4,{fall:true}).coins(1).go(3,5,5,{look:'cake',up:.4}).foe('spike').go(3.2,4,4,{up:.6}).arc(3.2).go(3.2,8,8,{look:'table'}).finish();
    const k=p.k,F=(n,x,z,h,o={})=>k.prop(n,x,-5.4-(o.sink??h*.18),z,{h,...o});
    F('jug',-19,-20,19,{ry:.6});F('mug',23,-12,15,{ry:-2.2});k.prop('teaset',-20,-7,-64,{h:16,part:['teapot_01'],ry:1});F('jug',56,-62,18,{ry:2.5});F('mug',-14,-96,14,{ry:.4});
    for(const[x,z,a]of[[-10,-40,.3],[37,-37,-.5],[28,-86,1.9]])k.prop('spoon',x,-4,z,{r:24,ry:a,rx:-.75,lift:3});
    const R=random(5),fruit=['apple','lemon','kiwi','orange','apple'];for(let i=0;i<34;i++){const a=R()*6.28,d=17+R()*50,x=12+Math.cos(a)*d,z=-40+Math.sin(a)*d;if(p.boxes.some(b=>x>b.x0-4&&x<b.x1+4&&z>b.z0-4&&z<b.z1+4))continue;const h=3+R()*3.4;if(i%5===4)k.prop(i%2?'donut':'donut2',x,-6,z,{r:5+R()*2,ry:R()*6,rx:(R()-.5)*.5});else if(i%7===3)k.prop('bananas',x,-6.4,z,{r:12,part:'bunch',ry:R()*6});else if(i%7===5)k.prop('croissant',x,-5.9,z,{r:8,ry:R()*6});else F(fruit[i%5],x,z,h,{ry:R()*6,rz:(R()-.5)*.8,sink:h*.35})}
    p.water=water({y:-5,deep:'#e6d9c6',light:'#fffaf0',foam:'#ffffff',milk:1,high:.28});p.group.add(p.water);p.splash=['#ffffff','#fff6e2'];p.fallAt=-5;return p.end()},
  garden(){
    const p=ground('garden','Big Garden');p.look={photo:'garden',at:[-.6,0,-.8],light:3.4,clouds:.3,lamp:'#fff0d2',near:45,far:165,env:.9,fill:.15,down:'#5f7a35'};
    const moss=(q,x,y,z,r,n)=>{for(let i=0;i<5;i++){const a=i*1.257+n;q.prop('mossrocks',x+Math.cos(a)*r*.96,y-.75,z+Math.sin(a)*r*.96,{r:r*.5,part:(i+n)%6,ry:a})}};
    const T=trail(p,(q,x,y,z,w,d,n,look)=>{const r=Math.min(w,d)/2;
      if(look==='soil'){q.with({tex:'grass',rough:.95}).cyl('#58702c',r*1.1,r*1.06,.5,x,y-.25,z,0,0,48);q.with({tex:'soil',rough:1}).lathe('#4b3722',[[0,-4.6],[r*.35,-4.4],[r*.8,-2.6],[r*1.02,-1],[r*1.05,-.45],[0,-.45]],x,y,z);moss(q,x,y,z,r,n);q.prop('fern',x-r*.8,y-.04,z+r*.5,{r:2.3,part:n%4,ry:n});q.prop('gazania',x+r*.8,y-.04,z-r*.45,{r:1.3,part:n%8,ry:n})}
      else if(look==='pot'){q.prop('pot',x,y,z,{fit:[r*2.5,r*2.1,r*2.5],top:true,ry:n});q.with({tex:'soil',rough:1}).cyl('#4b3722',r*1.08,r*1.04,.3,x,y-.15,z,0,0,40)}
      else if(look==='petal'){q.with({tex:'bark',rough:1}).cyl('#5a4a36',r*1.08,r*1.16,2.6,x,y-1.36,z,0,0,44);q.with({tex:'deck',rough:.8}).cyl('#a5794a',r*1.01,r*1.03,.12,x,y-.06,z,0,0,44);q.prop('mushroom',x+r*.95,y-1.5,z+r*.4,{h:1.5,rz:-.35});q.prop('mushroom',x+r*1.06,y-2.2,z,{h:1.1,rz:-.5})}
      else{q.with({tex:'rock',rough:.9}).box('#7c7263',w,1.1,d,x,y-.6,z,0,.42);q.with({tex:'grass',rough:1}).box('#566e2c',w*.94,.16,d*.94,x,y-.08,z,0,.07)}});
    const cap=()=>()=>piece(q=>{q.prop('toadstool',0,-.3,0,{fit:[3.6,2.1,3.6]})});
    T.go(0,10,10,{look:'soil'}).go(2.4,3.6,5).coins().go(2.8,3.6,5,{up:.5,side:1}).coins().go(3,5,5,{look:'petal',up:.3}).ring(6,1.3).go(3,5,5,{look:'pot'}).pad(13,cap()).go(2.4,5,5,{look:'pot',up:4.2}).coins().foe('walk').go(3,3.4,6,{up:-.4}).arc(3.4).go(3.4,5.2,5.2,{look:'petal',up:-.5}).foe('fly').go(3,8,8,{look:'soil',up:-.3}).check().foe('walk',2,0).foe('spike',-2,-1)
     .turn(-Math.PI/2).go(3,5,3.4,{move:['y',1.1,1]}).coins(2).go(3,5,3.4,{move:['y',1.1,1.3]}).coins(2).go(3,5,5,{look:'pot',up:.4}).pad(14,cap()).go(2.6,6,6,{look:'petal',up:4.8}).ring(8,1.8).turn(0).go(3,3.4,5).arc(3.8).go(3.8,3.4,5,{side:1.2}).foe('fly').go(3,8,8,{look:'soil',up:-.6}).check().pole(3.3,1.7,'#58b947')
     .go(3,3.2,4,{fall:true}).coins(1).go(2.8,3.2,4,{fall:true,side:-1}).coins(1).go(2.8,5,5,{look:'petal',up:.5}).foe('walk').go(3.4,5,5,{look:'pot',up:.5}).coins().go(3.2,9,9,{look:'soil'}).finish();
    const q=p.k,R=random(21),G=-9.1,clear=(x,z,m=4)=>!p.boxes.some(b=>x>b.x0-m&&x<b.x1+m&&z>b.z0-m&&z<b.z1+m);q.with({tex:'grass',rough:1}).cyl('#4e6627',170,170,.4,-15,G-.2,-50,0,0,48);
    q.prop('gnome',16,G,-18,{h:17,ry:-.9});q.prop('wateringcan',-26,G,-22,{h:13,ry:.8});q.prop('boots',20,G,-62,{h:15,part:'boots_l',ry:-.6});q.prop('boots',28,G,-60,{h:15,part:'boots_r',ry:-.4});q.prop('trowel',-44,G+7,-66,{r:22,rx:-1.25,ry:.5});q.prop('pot',-52,G,-28,{h:12});q.prop('pot',7,G,-92,{h:11});q.prop('gnome',-46,G,-96,{h:15,ry:.7});q.prop('stump',34,G,-36,{r:26});
    for(let i=0;i<70;i++){const a=R()*6.28,d=17+R()*60,x=-12+Math.cos(a)*d,z=-46+Math.sin(a)*d,t=i%7;if(!clear(x,z,3.4))continue;
      if(t<2)q.prop('sunflower',x,G,z,{h:13+R()*12,ry:R()*6});else if(t===2)q.prop('toadstool',x,G,z,{h:5+R()*7,ry:R()*6,rz:(R()-.5)*.2});else if(t===3)q.prop(i%2?'mushroom':'bolete',x,G,z,{h:4+R()*6,ry:R()*6});else if(t===4)q.prop('dandelion',x,G,z,{r:9+R()*6,part:i%5,ry:R()*6});else if(t===5)q.prop('fern',x,G,z,{r:11+R()*7,part:i%4,ry:R()*6});else q.prop('gazania',x,G,z,{r:7+R()*4,part:i%8,ry:R()*6})}
    for(let i=0;i<16;i++){const a=R()*6.28,d=16+R()*50;q.prop('mossrocks',-12+Math.cos(a)*d,G-.6,-46+Math.sin(a)*d,{r:4+R()*6,part:i%6,ry:R()*6})}
    for(let i=0;i<9;i++){const g=piece(k=>k.prop('butterfly',0,0,0,{r:1.7,rx:-1.35})),o=i*2.2;p.group.add(g);p.ticks.push(t=>{const u=t*.35+o;g.position.set(-10+Math.sin(u)*14+Math.cos(u*.37+i)*12,1.5+i*.5+Math.sin(u*2.3)*1.4,-40+Math.cos(u*.8)*16+i*3-10);g.rotation.y=u+1.5;g.scale.set(.25+.75*Math.abs(Math.sin(t*11+i)),1,1)})}
    for(const[x,z,a]of[[-1,-12,.6],[2,-52,2]]){const g=piece(k=>k.prop('ladybird',0,0,0,{r:5}));g.position.set(x+9,G,z);g.rotation.y=a;p.group.add(g)}
    const pts=[];for(let i=0;i<5200;i++){const a=R()*6.28,d=Math.sqrt(R())*62;pts.push([-12+Math.cos(a)*d,G,-46+Math.sin(a)*d])}p.group.add(meadow(pts,{tall:3,wide:4,low:'#3d5a22',high:'#8fae4a'}));
    p.fallAt=-8.6;p.splash=['#7a4a2b','#58b947'];return p.end()},
  pillows(){
    const p=ground('pillows','Pillow Heights');p.look={photo:'pillows',at:[-.3,0,-1],light:2.3,lamp:'#ffd0c0',haze:'#a08aa6',near:60,far:175,env:1.15,fill:.25,down:'#b9a3c9'};
    const tone=['#c96f86','#5f7fb0','#d9b46a','#8a76b8','#6fa893'];
    const T=trail(p,(q,x,y,z,w,d,n,look)=>{const c=tone[n%5];
      if(look==='bed'){q.with({tex:'plank',rough:.5}).box('#4a2414',w+.5,.8,d+.5,x,y-1.25,z,0,.12);q.with({tex:'knit',rough:1}).box('#e9e2d8',w,1,d,x,y-.52,z,0,.3);q.with({tex:'velvet',rough:.95}).box('#3c4f8f',w+.16,.34,d*.66,x,y-.14,z+d*.17,0,.15);q.box('#d9c9a4',w+.2,.36,.9,x,y-.13,z-d*.16,0,.14);for(const s of[-1,1])q.prop('pillow',x+s*w*.24,y-.1,z-d*.36,{r:w*.42,ry:s*.1})}
      else if(look==='cloud')q.prop('pouffe',x,y+.06,z,{fit:[w*1.04,w*.72,d*1.04],top:true,ry:n*1.571});
      else if(n%3===2){q.prop('books',x,y,z-d/4,{fit:[w*1.02,1.5,d/2],top:true});q.prop('books',x,y,z+d/4,{fit:[w*1.02,1.5,d/2],top:true,ry:Math.PI});}
      else{q.with({tex:'velvet',rough:.95}).box(c,w,1.15,d,x,y-.58,z,0,.5);q.ring('#f0e3c4',Math.min(w,d)*.05,.05,x,y-.01,z);q.with({tex:'knit'});for(const a of[-1,1])for(const b of[-1,1])for(let i=0;i<4;i++)q.cyl('#f0e3c4',.03,.05,.5,x+a*(w*.47+i*.03),y-.95,z+b*(d*.47+.03*i),(i-1.5)*.15,(i-1.5)*.15,6)}});
    const spring=()=>piece(q=>{q.with({tex:'knit'}).cyl('#7cf29a',1.5,1.6,.3,0,.15,0,0,0,36);q.ring('#fff',1.1,.07,0,.31,0);q.ring('#fff',.6,.07,0,.31,0)});
    T.go(0,9,10,{look:'bed'}).go(2.4,4,4,{up:.6}).coins().go(2.6,4,4,{up:.8,side:1}).coins(2).go(2.8,4.6,4.6,{look:'cloud',up:.8}).ring(5,1.2).go(3,4,4,{up:1,side:-1}).foe('walk').go(3,4,4,{up:1}).pad(14,spring).go(2.8,6,6,{look:'cloud',up:5}).ring(8,2).check().turn(Math.PI/2)
     .go(3,3.6,3.6,{move:['z',2.4,1.1],look:'cloud'}).coins(1).go(3,3.6,3.6,{move:['z',2.4,1.4],look:'cloud'}).coins(1).go(3,4,4,{up:.6}).foe('fly').go(3,4,4,{up:1}).arc(3.4).go(3.4,5,5,{up:.4}).foe('walk',0,0,1.5).pad(13,spring).go(2.6,6,6,{look:'bed',up:4.4}).check().pole(2.7,1.8,'#ff9ec4').turn(0)
     .go(3,3.4,3.4,{move:['y',1.4,1]}).coins(1).go(3,3.4,3.4,{fall:true,up:.6}).coins(1).go(2.8,3.4,3.4,{fall:true,up:.7}).coins(1).go(2.8,3.4,3.4,{fall:true,up:.7}).coins(1).go(3,5,5,{look:'cloud',up:.6}).foe('spike').foe('fly',1,1).go(3.2,4,4,{up:.8}).coins().go(3,4,4,{up:.9}).arc(3).go(3,9,10,{look:'bed',up:.3}).finish();
    const moon=piece(q=>{q.with({rough:.9});q.ring('#ffe9a8',5,1.5,0,0,0,0);q.ball('#fff3c8',2.4,2,1.6,.6)});moon.position.set(-24,24,-34);p.group.add(moon);bob(p,moon,1,.5,.1);
    p.k.prop('teddy',-25,-9,-22,{h:24,ry:.9});p.k.prop('teddy2',38,-4,-26,{h:22,ry:-.8});p.k.prop('bed',-30,-10,-66,{h:22,ry:.7});p.k.prop('bed',52,2,-62,{h:20,ry:-1});p.k.prop('lamp',20,-10,-6,{h:30,ry:2.6});p.k.prop('pillows',-18,-7,-44,{h:10,part:0,ry:.5});p.k.prop('pillow2',30,0,-84,{h:12,part:0,ry:-.5});
    for(let i=0;i<6;i++)p.k.prop('books',[-22,-21,44,45,10,11][i],[-9,-5.4,0,3.6,-9,-5.4][i],[-6,-6.5,-42,-42.6,-100,-100.4][i],{h:3.6,ry:i*.5+.3});
    for(let i=0;i<22;i++){const s=piece(q=>{for(let j=0;j<5;j++){const a=j/5*6.283+Math.PI/2;q.with({rough:.3}).cone('#ffd84d',.42,1.1,Math.cos(a)*.6,Math.sin(a)*.6,0,0,a-Math.PI/2)}q.ball('#ffd84d',.5,0,0,0,1,1,.5)}),a=i*2.4,d=16+(i*7)%26;s.position.set(14+Math.cos(a)*d,4+(i*5)%26,-24+Math.sin(a)*d);p.group.add(s);bob(p,s,.6,.8,.8)}
    p.group.add(clouds(26,{low:-16,high:2,spread:95,color:'#ffffff',shade:'#dcd2ff'}));p.fallAt=-10;p.splash=['#ffffff','#e6e9ff'];return p.end()},
  laundry(){
    const p=ground('laundry','Laundry Day');p.look={photo:'laundry',at:[.45,0,-.9],light:3,lamp:'#fff6e8',haze:'#bccad6',near:50,far:165,env:1.1,fill:.25,down:'#bcd7e6'};
    const T=trail(p,(q,x,y,z,w,d,n,look)=>{
      if(look==='machine'){q.prop('washer2',x,y+.02,z,{fit:[w,w*1.25,d],top:true,ry:n%2?0:Math.PI/2});q.with({tex:'towel',rough:1}).box(['#2f5f94','#a8434f'][n%2],w*.42,.12,d*.3,x+w*.2,y+.03,z+d*.28,.2,.05)}
      else if(look==='basket'){q.prop('basket',x,y+.35,z,{fit:[w*1.1,2.3,d*1.1],top:true});q.with({tex:'towel',rough:1});for(let i=0;i<5;i++)q.box(['#b04a55','#d9b56a','#5d9a86','#4f74ab','#ece6da'][i],w*.9-i*.02,.26,d*.2,x,y-.14-(i%2)*.06,z+(i-2)*d*.185,(i%2)*.03,.12)}
      else{q.with({tex:n%3?'towel':'denim',rough:1});const c=n%3?['#b9555a','#ebe4d6','#4f86ab','#d9ac55'][n%4]:'#5b7f9c';for(let i=0;i<3;i++)q.box(c,w-i*.06,.27,d-i*.05,x+(i%2)*.04,y-.13-i*.26,z,0,.12);q.with({metal:.6,rough:.35});for(const s of[-1,1])q.cyl('#b8c0cc',.06,.06,8,x+s*w*.4,y-4.6,z)}});
    const bubble=()=>{const g=new THREE.Group(),m=new THREE.Mesh(new THREE.SphereGeometry(1.35,30,22),new THREE.MeshPhysicalMaterial({color:'#dff8ff',transparent:true,opacity:.42,roughness:.02,iridescence:1,iridescenceIOR:1.4,metalness:0}));m.position.y=.9;g.add(m);return g};
    T.go(0,9,9,{look:'machine'}).go(2.6,4,4).coins().go(2.8,4,4,{side:1.4}).coins().go(3,6.5,6.5,{look:'basket',up:.5}).pole(2.9,1.6,'#37d6ff').go(3,4,4,{up:.4}).arc(3.6).go(3.6,4,4,{up:.5}).foe('walk').go(3,7,7,{look:'machine',up:.6}).check().foe('walk',1.6,1).foe('fly',-1,-1)
     .go(3,3.4,3.4,{move:['x',3,1.2]}).coins(1).go(3,3.4,3.4,{move:['x',-3,1.2]}).coins(1).go(3,5,5,{look:'basket'}).pad(14,bubble).go(2.6,7,7,{look:'machine',up:5}).pole(3,-1.9,'#ff4d9d').ring(8,2.6).turn(-Math.PI/2).go(3,4,4).coins().go(3.2,4,4,{up:-.5}).foe('spike').go(3.2,4,4,{up:-.5}).arc(3.8).go(3.8,7,7,{look:'machine',up:-.2}).check()
     .laser(7,Math.PI/2,1.2,1.6,0,0).go(3,3.3,3.3,{fall:true}).coins(1).go(2.8,3.3,3.3,{fall:true}).coins(1).go(2.8,3.3,3.3,{move:['y',1.2,1.4]}).coins(1).go(2.8,7.5,7.5,{look:'basket'}).pole(3.3,2.1,'#ffd84d').foe('fly',2,0).go(3,4,4,{up:.6}).coins().go(3.2,8.5,8.5,{look:'machine',up:.5}).finish();
    const q=p.k;for(const[x,z,n,a]of[[-22,-14,3,.5],[24,-26,4,-.5],[20,-58,3,-.9],[-70,-30,4,1.2],[-52,-90,3,.5],[-14,-88,4,0]])for(let i=0;i<n;i++)q.prop(i%2?'washer':'washer2',x+(i%2)*.5,-9+i*10.4,z,{h:10.4,ry:a+(i%3-1)*.12});
    q.prop('cleaner',14,-9,-8,{h:20,ry:-.4});q.prop('bleach',-14,-9,-36,{h:20,ry:.5});q.prop('cleaner',-40,-9,-22,{h:21,ry:1});q.prop('bleach',-66,-9,-64,{h:22,ry:.9});q.prop('basket2',10,-9,-76,{h:11,part:0});q.prop('bucket',-34,-9,-70,{h:13});q.prop('broom',34,-10,-40,{h:44,rz:.25,ry:1});
    for(let i=0;i<7;i++){const g=piece(k=>k.prop('duck',0,0,0,{h:[6,4,9,5,7,4,6][i]}));g.position.set([-13,13,-32,6,-48,-20,30][i],-7.9,[-22,-20,-58,-40,-46,-76,-8][i]);g.rotation.y=i*2;p.group.add(g);bob(p,g,.35,.9,.05)}
    // Washing lines with the whole week on them.
    for(const[x0,z0,x1,z1,y]of[[-22,-14,24,-26,13],[24,-26,-14,-86,15],[-70,-30,-14,-86,16]]){q.with({rough:.8}).cyl('#fff',.05,.05,Math.hypot(x1-x0,z1-z0),(x0+x1)/2,y,(z0+z1)/2,Math.PI/2,0,6);for(let i=1;i<9;i++){const u=i/9,x=x0+(x1-x0)*u,z=z0+(z1-z0)*u;q.with({tex:i%3?'towel':'denim',rough:1,wind:.03}).box(['#b9505c','#d8ab4f','#5d9a86','#4f74ab','#ece6da'][i%5],1.9,2.4,.12,x,y-1.3,z,Math.atan2(x1-x0,z1-z0)+Math.PI/2,.06);q.box(['#b9505c','#d8ab4f','#5d9a86','#4f74ab','#ece6da'][i%5],3,.8,.12,x,y-.5,z,Math.atan2(x1-x0,z1-z0)+Math.PI/2,.06)}}
    const R=random(8);for(let i=0;i<16;i++){const b=bubble();b.scale.setScalar(.4+R()*1.1);b.position.set(-22+(R()-.5)*80,-4+R()*16,-45+(R()-.5)*90);p.group.add(b);bob(p,b,1.3,.5+R()*.5)}
    p.water=water({y:-7,deep:'#256f95',light:'#a9dfee',shallow:'#c9f7f4',high:.5});p.group.add(p.water);p.splash=['#ffffff','#bff2ff'];p.fallAt=-7;return p.end()},
  neon(){
    const p=ground('neon','Night Shift');p.look={photo:'neon',at:[.3,0,-1],light:.9,lamp:'#a9c4ff',haze:'#241a45',near:40,far:150,env:.42,fill:.55,down:'#ff4d9d',rays:0,dim:.38};
    const lit=['#ff4d9d','#37d6ff','#ffd21f','#7cf29a','#b085ff'];
    const T=trail(p,(q,x,y,z,w,d,n,look)=>{const c=lit[n%5];
      if(look==='roof'){q.with({tex:'brick',rough:.85}).box('#4a3b3f',w,22,d,x,y-11.1,z,0,.06);q.with({tex:'asphalt',rough:.14,metal:.25}).box('#26262e',w-.5,.14,d-.5,x,y-.05,z,0,.03);q.with({tex:'concrete',rough:.8});for(const s of[-1,1]){q.box('#5c5a60',w+.3,.34,.34,x,y-.12,z+s*(d/2),0,.05);q.box('#5c5a60',.34,.34,d+.3,x+s*(w/2),y-.12,z,0,.05);q.flat(c,w+.1,.09,.07,x,y-.42,z+s*(d/2+.14),0,true);q.flat(c,.07,.09,d+.1,x+s*(w/2+.14),y-.42,z,0,true)}for(let r=1;r<6;r++)for(let i=-1;i<=1;i++)for(const s of[-1,1]){q.with({tex:'concrete'}).box('#6a666c',w*.22,1.6,.14,x+i*w*.28,y-1.1-r*2.6,z+s*(d/2+.02),0,.03);if((r*3+i+n)%4)q.flat((r+i)%2?'#ffc98a':'#9fdcff',w*.17,1.3,.06,x+i*w*.28,y-1.1-r*2.6,z+s*(d/2+.1),0,true)}
        if(n>1&&n<20){const e=w/2-.75;q.prop(['aircon','utility','bins','aircon'][n%4],x+e,y+.02,z-e,{h:[1.1,1.7,1.3,1.1][n%4],part:n%4===2?['trash_can_rust']:n%4===1?undefined:n%2,ry:-Math.PI/2})}}
      else{q.with({tex:'metal',metal:.75,rough:.5}).box('#6b6f7c',w,.42,d,x,y-.21,z,0,.06);q.with({rough:.4,metal:.5});for(const s of[-1,1]){q.flat(c,w*.9,.08,.06,x,y-.2,z+s*(d/2+.02),0,true);q.flat(c,.06,.08,d*.9,x+s*(w/2+.02),y-.2,z,0,true)}q.cyl(c,.5,.1,.5,x,y-.7,z,0,0,16,true)}});
    const fan=()=>piece(q=>{q.with({rough:.3,metal:.4}).cyl('#2b2160',1.6,1.7,.3,0,.15,0,0,0,32);q.ring('#37d6ff',1.3,.08,0,.34,0,Math.PI/2,0,true);q.ring('#ffffff',.8,.06,0,.34,0,Math.PI/2,0,true)});
    T.go(0,10,10,{look:'roof'}).go(2.8,4,4).coins().go(3.2,4,4,{up:.5,side:1.5}).coins().go(3.2,7,7,{look:'roof',up:.3}).laser(6.4,0,1.2,1.5).foe('walk',0,-2,2).go(3.6,3.6,3.6).coins(1).go(3.4,3.6,3.6,{move:['x',3,1.3]}).coins(1).go(3.4,3.6,3.6,{move:['x',-3,1.5]}).coins(1).go(3.2,7,7,{look:'roof',up:.5}).check().pad(15,fan).go(3,7,7,{look:'roof',up:5.6}).foe('fly',1,0).foe('spike',-1.5,-1).ring(8,2.5)
     .turn(Math.PI/2).go(3.4,3.4,3.4,{fall:true}).coins(1).go(3,3.4,3.4,{fall:true}).coins(1).go(3,3.4,3.4,{fall:true,up:.5}).coins(1).go(3.2,8,8,{look:'roof'}).pole(3.5,2.1,'#37d6ff').go(3.4,4,4,{up:.5}).arc(4).go(4,4,4,{up:.3}).foe('fly',0,0,1).go(3.4,8,8,{look:'roof',up:.2}).check().laser(7.2,Math.PI/2,1,1.3,0)
     .turn(0).go(3.4,3.4,3.4,{move:['y',1.6,1.5]}).coins(1).go(3.2,3.4,3.4,{move:['x',2.6,1.8]}).coins(1).go(3.4,6.5,6.5,{look:'roof',up:.6}).laser(5.8,0,.9,1.2,.5).foe('walk',0,-1.6,1.8).go(3.6,4,4,{up:.7}).arc(4.2).go(4.2,9,9,{look:'roof',up:.2}).finish();
    const q=p.k,R=random(41);for(let i=0;i<64;i++){const a=R()*6.28,d=24+R()*62,x=24+Math.cos(a)*d,z=-38+Math.sin(a)*d,w=6+R()*7,h=18+R()*40;if(p.boxes.some(b=>x+w/2+5>b.x0&&x-w/2-5<b.x1&&z+w/2+5>b.z0&&z-w/2-5<b.z1))continue;const top=h-32,c=lit[i%5];q.with({tex:i%2?'brick':'concrete',rough:.85}).box(['#3a3038','#33333d','#40343a'][i%3],w,h,w,x,top-h/2,z,0,.1);for(const s of[-1,1])q.flat(c,w+.1,.22,.12,x,top-.6,z+s*(w/2+.02),0,true);for(let r=1;r<Math.min(9,h/3);r++)for(let j=-1;j<=1;j++)if(R()>.42){const g=R()>.5?'#ffd98a':'#7fdcff';q.flat(g,w*.17,1.1,.06,x+j*w*.27,top-1-r*2.7,z+w/2+.02,0,true);q.flat(g,.06,1.1,w*.17,x-w/2-.02,top-1-r*2.7,z+j*w*.27,0,true)}if(i%4===0){q.with({rough:.4}).cyl('#8f7bff',.07,.07,6,x,top+3,z);q.ball('#ff2e63',.28,x,top+6,z,1,1,1,true)}}
    {const a=p.route[0],b=p.route[9]||a;q.prop('vending',a.x-3.9,a.y,a.z-3.6,{h:3,ry:.7});q.prop('phonebox',a.x+3.7,a.y-.1,a.z-3.4,{h:3.6,ry:-.5});q.prop('streetlamp',a.x-4.3,a.y,a.z+4,{h:4.6});p.solid(a.x-3.9,a.y,a.z-3.6,1.9,3,1.9,false);p.solid(a.x+3.7,a.y,a.z-3.4,2,3.5,2,false);q.prop('payphone',b.x+b.w/2-.9,b.y,b.z+b.d/2-.9,{h:1.9,ry:-2.4})}
    for(let i=0;i<5;i++){const s=sign(7,2.2,70);s.userData.write([['Open all night','Hot noodles','Now filming','Big finish','No refunds'][i]],lit[i]);s.position.set([-14,13,8,58,30][i],[7,10,16,13,16][i],[-22,-40,-62,-56,-88][i]);s.rotation.y=[.5,-.4,.1,-.6,.1][i];p.group.add(s);bob(p,s,.25,.8)}
    p.fallAt=-16;p.splash=['#ff4d9d','#37d6ff'];return p.end()},
  boss(){
    const p=ground('boss','The Deadline');p.look={photo:'boss',at:[.35,0,-1],light:2.6,lamp:'#ffb27a',haze:'#8d6a62',near:55,far:170,env:.95,fill:.2,down:'#7a4a3a'};
    const q=p.k,R=15;q.with({tex:'metal',metal:.6,rough:.45}).cyl('#6a5636',R,R*.96,1.2,0,-.6,0,0,0,64);q.with({tex:'paint',rough:.5}).cyl('#8f795a',R-1.2,R-1.2,.06,0,.0,0,0,0,64);q.ring('#ffc83d',R-.6,.22,0,.06,0);for(let i=0;i<12;i++){const a=i/12*6.283;q.with({rough:.4}).box('#2a1a5e',i%3?.35:.6,.04,i%3?1:1.8,Math.sin(a)*(R-2.6),.04,-Math.cos(a)*(R-2.6),-a,.02)}q.with({tex:'rock',rough:.95}).cone('#5f4a3d',R*.9,16,0,-9.2,0,Math.PI);
    p.spawn={x:0,y:0,z:11,yaw:0};p.floor=(x,z)=>Math.hypot(x,z)<R?0:-Infinity;p.fallAt=-12;
    for(let i=0;i<12;i++){const a=i/12*6.283+.26,r=11.5;p.coin(Math.cos(a)*r,1,Math.sin(a)*r)}
    for(let i=0;i<26;i++){const g=piece(k=>{k.with({rough:.3,metal:.4});const s=1+(i%4)*.6;k.ring('#d9973a',s,.26,0,0,0,0);for(let j=0;j<10;j++){const a=j/10*6.283;k.box('#d9973a',.42,.5,.4,Math.cos(a)*(s+.3),Math.sin(a)*(s+.3),0,0,.05,a-Math.PI/2)}}),a=i*2.4,d=24+(i*11)%40;g.position.set(Math.cos(a)*d,-6+(i*7)%30,Math.sin(a)*d);g.rotation.y=i;p.group.add(g);p.ticks.push((t,dt)=>{g.rotation.z+=dt*(i%2?.4:-.3)})}
    // The clock. Front is +z.
    const clock=new THREE.Group(),body=piece(k=>{k.prop('alarm',0,-3.55,0,{h:8.4})}),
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
  p.look={photo:'backlot',at:[.7,0,-.7],light:2.7,clouds:.34,lamp:'#ffeccb',near:75,far:185,env:.78,fill:.06,down:'#7a8a4a'};
  p.spawn={x:0,y:0,z:30,yaw:0};p.floor=(x,z)=>Math.hypot(x,z)<TOWN_R?0:-Infinity;p.fallAt=-3.4;
  q.with({tex:'grass',rough:.95}).isle('#567a33','#85603f',TOWN_R,0,0,0,20);
  q.with({tex:'crumb',rough:1}).cyl('#ffe3a6',TOWN_R+5,TOWN_R+9,2,0,-2.2,0,0,0,64);
  const pave=(w,d,x,z,ry=0,c='#d9b98c')=>q.with({tex:'brick',rough:.8}).box(c,w,.1,d,x,.01,z,ry,.04);
  q.with({tex:'brick',rough:.8}).cyl('#dcc096',13.5,13.5,.1,0,.02,4,0,0,56);q.ring('#e2a45f',13.5,.22,0,.06,4);pave(6,24,0,27);pave(26,5,24,22);pave(26,5,-24,22);
  const arrive=(x,z)=>LEVELS.some((l,i)=>{const a=(i-2.5)*.5,g=Math.sin(a),c=Math.cos(a),gx=g*29,gz=5-c*29;return[3,6,9].some(d=>Math.hypot(gx-g*d-x,gz+c*d-z)<6)});
  const tree=(x,z,s=1)=>{if(arrive(x,z))return;q.tree(x,z,7.2*s,x+z);p.solid(x,0,z,.9*s,2.6*s,.9*s,false)};
  const lamp=(x,z)=>{q.prop('streetlamp',x,0,z,{h:4.4,ry:Math.atan2(-x,0)});p.solid(x,0,z,.4,3.8,.4,false)};
  for(const[x,z]of[[-4.6,20],[4.6,20],[-4.6,34],[4.6,34],[-12,15],[12,15],[-15,0],[15,0]])lamp(x,z);
  // The clapperboard fountain.
  q.with({tex:'tile',rough:.4}).cyl('#eadcff',4.6,4.9,.9,0,.45,4,0,0,48);p.solid(0,0,4,8.4,.9,8.4);const basin=pool(4.12),spray=jets();basin.position.set(0,.92,4);spray.position.set(0,.95,4);p.group.add(basin,spray);q.with({rough:.4}).box('#241a4d',4.4,2.9,.5,0,2.9,4,0,.14);for(let i=0;i<4;i++)q.box(i%2?'#241a4d':'#fff',1.1,.7,.52,-1.65+i*1.1,4.75,4,0,.04);p.solid(0,0,4,4.4,5.1,.6,false);
  const face=sign(4,2.3,110);face.position.set(0,2.85,4.27);face.userData.write(['The Backlot','Pick a world'],GOLD);p.group.add(face);const rear=face.clone();rear.position.z=3.73;rear.rotation.y=Math.PI;p.group.add(rear);
  const clap=piece(k=>{k.with({rough:.4});for(let i=0;i<4;i++)k.box(i%2?'#fff':'#241a4d',1.1,.6,.52,.55+i*1.1,0,0,0,.04)});clap.position.set(-2.2,5.3,4);p.group.add(clap);p.ticks.push(t=>{const u=t%3.2;clap.rotation.z=u<.25?.55*(1-u/.25):u<2.4?0:Math.min(.55,(u-2.4)*.7)});
  // A gate to every level, in an arc.
  p.gates=LEVELS.map((l,i)=>{const a=(i-2.5)*.5,x=Math.sin(a)*29,z=5-Math.cos(a)*29,g=door(p,l.key,x,z,-a,l.color,l.title);const mx=Math.sin(a)*20.5,mz=5-Math.cos(a)*20.5;pave(4.6,11,mx,mz,-a);q.with({rough:.3});for(const s of[-1,1]){const gx=x+Math.cos(a)*s*3.6,gz=z+Math.sin(a)*s*3.6;q.cyl('#4a3399',.35,.45,1.5,gx,.75,gz);q.ball(l.color,.42,gx,1.8,gz,1,1,1,true);p.solid(gx,0,gz,.8,1.9,.8,false)}
    return{...g,level:i,key:l.key,title:l.title,color:l.color,r:2.4}});
  // The set street behind them: fronts only, held up by planks, as on a real lot.
  const paint=['#b9675a','#c9a15c','#5f9a8e','#8479b0','#bd7890','#6a90b8','#c08555'];
  for(let i=0;i<11;i++){const a=(i-5)*.3,r=44,x=Math.sin(a)*r,z=6-Math.cos(a)*r*1.02,h=7+((i*5)%4)*1.5,w=9.6,c=paint[i%7];q.at(x,0,z,-a);q.with({tex:'brick',rough:.85}).box(c,w,h,.8,0,h/2,0,0,.12);q.with({rough:.5});
    // Five sorts of roofline, so the street reads as separate shops built on different days.
    const roof=i%5;if(roof===0){q.box('#fff8ea',w+.5,.5,1.1,0,h,.05,0,.12);q.with({tex:'plank',rough:.8});q.cyl('#b9875a',1.15,1.15,1.9,2.4,h+1.9,-.6);q.cone('#5b3aa8',1.4,1,2.4,h+3.35,-.6);for(const s of[-1,1])q.cyl('#3a2a86',.08,.08,1,2.4+s*.8,h+.5,-.6)}
    else if(roof===1){q.with({tex:'brick',rough:.85});for(let u=0;u<5;u++)q.box(c,w-u*1.9,.75,.8,0,h+.35+u*.7,0,0,.1);q.with({rough:.5}).cyl('#fff8ea',.75,.75,.2,0,h+1.5,.45,Math.PI/2);q.box(INK,.08,.5,.06,0,h+1.68,.58);q.box(INK,.36,.08,.06,.14,h+1.5,.58)}
    else if(roof===2){for(let u=-2;u<=2;u++){q.box('#fff8ea',1.35,.95,1,u*2,h+.3,.05,0,.3)}q.cyl('#3a2a86',.05,.05,3.4,-3,h+2,0);q.box('#ff4d9d',1.7,.95,.05,-2.15,h+3.2,0,0,.02)}
    else if(roof===3){q.with({tex:'crumb',rough:.9});for(let u=0;u<4;u++)q.box(u%2?'#7a3f8f':'#8f4fa3',w+.7-u*.5,.5,1.5-u*.26,0,h+.1+u*.44,-.1,0,.12);q.with({tex:'brick'}).box('#c96f4a',.9,2,.9,-2.8,h+1.9,-.3,0,.08);q.box('#fff8ea',1.1,.24,1.1,-2.8,h+2.95,-.3)}
    else{q.box('#fff8ea',w+.5,.5,1.1,0,h,.05,0,.12);q.with({rough:.4});q.ball('#37b6ff',1.9,0,h+.2,-.3,1,.95,.5);q.cyl('#ffc83d',.06,.1,1.2,0,h+2.4,-.3);q.ball('#ffc83d',.2,0,h+3.05,-.3)}
    q.with({rough:.5});
    for(let y=2.9;y<h-1.2;y+=2.4)for(const s of[-1,0,1]){if(i%3===1){q.cyl('#fff8ea',1,1,.2,s*2.9,y+.5,.42,Math.PI/2);q.cyl((i+s+y*3|0)%3?'#8fe0ff':'#ffe9a0',.8,.8,.06,s*2.9,y+.5,.54,Math.PI/2,0,28,true);continue}if(i%3===2&&!s)continue;q.box('#fff8ea',1.9,1.8,.2,s*2.9,y+.5,.42,0,.08);q.flat((i+s+y*3|0)%3?'#8fe0ff':'#ffe9a0',1.5,1.4,.06,s*2.9,y+.5,.54,0,true);q.box('#fff8ea',.1,1.4,.1,s*2.9,y+.5,.56,0,.02);q.box('#3a2a86',1.95,.24,.55,s*2.9,y-.5,.6,0,.08);for(const u of[-.5,0,.5])q.ball(['#ff6b8a','#ffd84d','#fff'][(i+s+1)%3],.2,s*2.9+u,y-.28,.7,1,1,1,false,8)}
    q.with({tex:'plank',rough:.5}).box('#5a3a2a',1.8,2.3,.3,0,1.15,.4,0,.1);q.ball(GOLD,.1,.6,1.1,.6);for(let u=0;u<5;u++)q.box(u%2?'#fff':c,1.9,.16,1.5,-3.8+u*1.9,2.55,1,0,.05,0,.35);q.with({tex:'plank'});for(const s of[-1,1])q.box('#b9875a',.3,h*1.05,.3,s*3,h*.42,-1.9,0,.05,0,.5);q.home();
    const ca=Math.cos(a),sa=Math.sin(a),put=(n,u,y,f,o)=>q.prop(n,x+ca*u+sa*f,y,z+sa*u-ca*f*-1,{ry:-a,...o});
    if(i%2===0)put('aircon',3.6,3.2,.6,{h:.9,part:i%4?1:0});if(i%3===0)put('crate',-4,0,1.4,{h:1.1});if(i%3===1)put('bins',3.9,0,1.5,{h:1.4,part:['trash_can_rust']});if(i%3===2)put('pot',-3.9,0,1.4,{h:1});
    for(let u=-4;u<=4;u+=1)p.solid(x+ca*u,0,z+sa*u,1.5,h,1.7,false)}
  // Football: a pitch, a goal and a ball that rolls.
  q.with({tex:'grass',rough:.95}).box('#5d8a3a',20,.08,13,36,.03,22,0,.03);for(const s of[-1,1]){q.flat('#fff',19,.04,.16,36,.08,22+s*6);q.flat('#fff',.16,.04,12,36+s*9.5,.08,22)}q.ring('#fff',1.9,.07,36,.06,22);
  q.with({rough:.3});for(const s of[-1,1])q.cyl('#fff',.11,.11,2.8,46,1.4,22+s*2.7);q.cyl('#fff',.11,.11,5.4,46,2.8,22,Math.PI/2);for(let i=-5;i<=5;i++)q.cyl('#ffffff',.02,.02,2.8,47,1.4,22+i*.5,0,0,5);for(let i=0;i<6;i++)q.cyl('#ffffff',.02,.02,5.2,47,.25+i*.5,22,Math.PI/2,0,5);for(const s of[-1,1])p.solid(46,0,22+s*2.7,.3,2.8,.3,false);p.solid(47.2,0,22,.3,2.8,5.6,false);
  const ball=piece(k=>{k.with({rough:.4}).ball('#ffffff',.55,0,0,0);for(const[a,b]of[[0,0],[1.2,.6],[2.5,-.5],[3.8,.5],[5,-.6],[0,1.4],[0,-1.4]])k.ball(INK,.2,Math.cos(a)*Math.cos(b)*.43,Math.sin(b)*.43,Math.sin(a)*Math.cos(b)*.43,1,1,1,false,10)});p.group.add(ball);p.ball={g:ball,x:36,y:.6,z:22,vx:0,vy:0,vz:0,home:[36,22],goal:{x:46,z0:19.5,z1:24.5,h:2.7}};
  // The climb: stacked film cans up to a lookout.
  const cans=[[-30,20,1.2,3],[-33.5,22.5,2.4,2.4],[-37,20.5,3.6,2.4],[-38.5,16.5,4.8,2.3],[-35.5,13.5,6,2.3],[-31.5,13.5,7.2,2.3],[-29,17,8.4,2.5]];
  cans.forEach(([x,z,h,r],i)=>{q.with({tex:'metal',rough:.4,metal:.7}).cyl(['#a8b0bd','#c2a25a','#a9737f','#6f95a6'][i%4],r,r,h,x,h/2,z,0,0,36);q.cyl('#3a2a86',r*.8,r*.8,.06,x,h+.01,z,0,0,30);for(let j=0;j<5;j++){const a=j*1.257;q.cyl('#c9d3ea',r*.18,r*.18,.08,x+Math.cos(a)*r*.48,h+.02,z+Math.sin(a)*r*.48,0,0,16)}for(let y=1.2;y<h;y+=1.2)q.ring('#3a2a86',r+.01,.05,x,y,z);p.solid(x,0,z,r*1.75,h,r*1.75);p.coin(x,h+1,z)});
  // Trampolines.
  for(const[x,z,c]of[[-46,8,'#ff4d9d'],[-41,3,'#37d6ff'],[44,2,'#ffd21f'],[24,33,'#7cf29a']]){const m=piece(k=>{k.with({rough:.4}).ring('#3a2a86',1.7,.2,0,.5,0);k.with({tex:'denim'}).cyl(c,1.6,1.6,.1,0,.5,0,0,0,36);for(let i=0;i<6;i++)k.cyl('#3a2a86',.07,.07,.5,Math.cos(i*1.05)*1.6,.25,Math.sin(i*1.05)*1.6)});m.position.set(x,0,z);p.group.add(m);p.pad(x,.5,z,1.7,15,m);p.solid(x,0,z,2.8,.5,2.8);for(let i=0;i<4;i++)p.coin(x,3+i*1.5,z)}
  // Floating islands, reached from the trampolines and the lookout.
  for(const[x,y,z,r]of[[-50,7,-4,3.4],[-43,9,-12,2.8],[-36,11,-17,3],[48,7,-5,3.4],[41,9.4,-13,2.8],[-24,10.4,22,2.6],[-17,12,26,3.2]]){q.with({tex:'grass',rough:.95}).isle('#587d36','#8d6a48',r,x,y,z,r*1.5);p.solid(x,y-.7,z,r*1.7,.7,r*1.7);for(let i=0;i<4;i++)p.coin(x+Math.cos(i*1.57)*r*.5,y+1,z+Math.sin(i*1.57)*r*.5)}
  // The ring race: fly through them in order.
  p.race=[[10,1.6,38],[26,1.6,40],[42,1.6,32],[52,1.6,12],[50,1.6,-8],[20,1.6,12],[0,1.6,18],[-20,1.6,12],[-26,1.6,4],[-39,1.6,9],[-49,1.6,15],[-44,1.6,32],[-26,1.6,41],[-8,1.6,38]].map(([x,y,z],i,all)=>{const n=all[(i+1)%all.length],g=new THREE.Mesh(new THREE.TorusGeometry(1.7,.13,12,44),new THREE.MeshBasicMaterial({color:'#ffd21f',toneMapped:false,transparent:true,opacity:.25}));g.position.set(x,y+.3,z);g.rotation.y=Math.atan2(n[0]-x,n[2]-z);p.group.add(g);return{x,y,z,g}});
  const stand=(x,z,ry,c,label)=>{q.at(x,0,z,ry);q.with({rough:.5}).box(c,3.8,1.1,1.5,0,.55,0,0,.15);q.box('#fff8ea',4.1,.16,1.8,0,1.15,0,0,.06);for(const s of[-1,1])q.cyl('#3a2a86',.08,.08,3.2,s*1.8,1.6,-.4);for(let u=0;u<6;u++)q.box(u%2?'#fff':c,.72,.16,2.5,-1.8+u*.72,3.2,.1,0,.06,0,.22);q.home();p.solid(x,0,z,3.9,1.2,2.2,false);const s=sign(3.4,.8,110);s.position.set(x+Math.sin(ry)*1.25,2.45,z+Math.cos(ry)*1.25);s.rotation.y=ry;s.userData.write([label],c);p.group.add(s)};
  stand(-9.5,27,.9,'#ff4d9d','Shop');p.uses.push({kind:'shop',x:-7.6,z:25.6,r:2.9,say:'Open the shop',color:'#ff4d9d'});
  stand(9.5,29,-.9,'#ffd21f','Ring race');p.uses.push({kind:'race',x:7.8,z:30.5,r:2.9,say:'Start the ring race',color:'#ffd21f'});
  // Set dressing: the things left about on a working lot, all scanned.
  {const put=(n,x,z,h,ry=0,o={})=>{q.prop(n,x,o.y||0,z,{h,ry,...o});if(!o.soft)p.solid(x,o.y||0,z,o.wide||h*.9,h,o.wide||h*.9,false)};
    put('cinecam',-8,13,2,2.4);put('floodlights',9,13,3.4,-2.5,{part:0,wide:1.2});put('chalkboard',6.5,33,1.5,-.6);put('projector',-6.6,33.5,1.6,.9);put('megaphone',-8.2,29.4,.5,1,{y:1.23,soft:true});
    for(const[x,z,ry]of[[-9,4,1.57],[9,4,-1.57],[0,-9.5,0],[-19,24,0],[19,20,0]])put('bench',x,z,1,ry,{wide:1.8});
    put('picnic',-17,31,1.1,.4,{wide:2.6});put('picnic',-23,35,1.1,-.7,{wide:2.6});put('sofa',-11,36,1.1,2.9,{wide:2.2});put('treasure',15,11,1.1,-.8);
    for(const[x,z,a]of[[-22,8,0],[22,8,.5],[-34,28,1],[33,-14,.2],[-33,-12,.8]]){put('crate',x,z,1.4,a);put('crate2',x+1.5,z+.3,1.1,a+.4);put('barrel',x-.2,z+1.6,1.5,a);put('crate2',x,z,1.1,a+.9,{y:1.4,soft:true})}
    put('phonebox',-27,30,3.2,.9);put('vending',27,36,2.6,-2.5);put('balloon',14,27,1.5,0,{soft:true});put('phonebox',34,-22,3.2,-.9);
    // Planting, in clumps at the foot of the lamps and round the edge.
    const R2=random(29),green=['fern','gazania','shrub2','dandelion','fern'];const few=matchMedia('(pointer:coarse)').matches;for(let i=0;i<(few?40:105);i++){const a=R2()*6.28,d=19+R2()*(TOWN_R-21),x=Math.cos(a)*d,z=Math.sin(a)*d,n=green[i%5];if(Math.abs(x)<5||(x>23&&x<49&&z>12&&z<33)||p.boxes.some(b=>x>b.x0-1.5&&x<b.x1+1.5&&z>b.z0-1.5&&z<b.z1+1.5)||p.gates.some(g=>Math.hypot(g.x-x,g.z-z)<5))continue;q.prop(n,x,0,z,{r:n==='shrub2'?2.2:n==='gazania'?1.1:1.4,ry:R2()*6})}
    for(const[x,z,rr]of[[-56,-8,3],[55,16,3.6],[-24,48,2.6],[30,46,3],[52,-26,2.8]])put('mossrocks',x,z,rr*.6,x,{part:1,wide:rr})}
  // The way back to the factory, and the film studio.
  p.home=door(p,'factory',0,42,Math.PI,'#8f7bff','The factory');p.home.allow(true);
  for(let i=0;i<54;i++){const a=R()*6.28,d=31+R()*24,x=Math.cos(a)*d,z=Math.sin(a)*d;if(z<6&&Math.abs(x)<46||p.boxes.some(b=>x>b.x0-3&&x<b.x1+3&&z>b.z0-3&&z<b.z1+3)||(x>23&&x<49&&z>12&&z<33)||p.race.some(r=>Math.hypot(r.x-x,r.z-z)<5)||Math.abs(x)<7||(x>12&&x<34&&z>30))continue;tree(x,z,.8+R()*.7,['#4fb848','#3fa855','#6cc24a'][i%3])}
  for(const[x,z,s]of[[-15,40,1.1],[16,42,1.2],[-21,6,.85],[21,7,.9],[-35,-1,1.1],[36,-2,1],[-13,-13,.8],[13,-14,.85]])tree(x,z,s);
  const pts=[];for(let i=0;i<12000;i++){const a=R()*6.28,d=Math.sqrt(R())*(TOWN_R-1),x=Math.cos(a)*d,z=Math.sin(a)*d;if(Math.hypot(x,z-4)<14.3||(Math.abs(x)<3.6&&z>14)||(x>25.6&&x<46.5&&z>15&&z<29)||(Math.abs(Math.abs(x)-24)<13.2&&Math.abs(z-22)<2.8)||p.boxes.some(b=>x>b.x0-.3&&x<b.x1+.3&&z>b.z0-.3&&z<b.z1+.3)||p.gates.some(g=>Math.hypot(g.x-x,g.z-z)<4||Math.hypot(g.x*.72-x,(5+(g.z-5)*.71)-z)<4.6))continue;pts.push([x,0,z])}p.group.add(meadow(pts,{tall:.3,wide:.65,low:'#36561f',high:'#759440'}));
  for(let i=0;i<(matchMedia('(pointer:coarse)').matches?12:36);i++){const[x,,z]=pts[(i*131)%pts.length];q.prop(i%2?'gazania':'dandelion',x,0,z,{r:.9,part:i%(i%2?8:5),ry:i})}
  // Overhead: clouds, two balloons and an airship.
  p.group.add(clouds(16,{low:24,high:44,spread:130}));
  for(const[x,y,z,c]of[[-30,20,-4,'#ff6b8a'],[32,24,-24,'#ffb03a'],[10,28,44,'#8f7bff']]){const b=piece(k=>{k.with({rough:.5});for(let i=0;i<10;i++)k.ball(i%2?c:'#fff8ea',3.1,Math.cos(i*.628)*.34,0,Math.sin(i*.628)*.34,.95,1.12,.95,false,18);k.with({tex:'knit'}).box('#b9875a',1.4,1,1.4,0,-5.3,0,0,.15);for(const a of[-1,1])for(const d of[-1,1])k.cyl('#5b3a22',.03,.03,2.6,a*.7,-3.7,d*.7,0,0,5)});b.position.set(x,y,z);p.group.add(b);bob(p,b,1.1,.5,.08)}
  p.water=water({y:-3.1,shore:TOWN_R+6.5});p.group.add(p.water);p.splash=['#4fd0f5','#ffffff'];return p.end();
}

// Built the first time you go there, then kept.
export function createPlaces(scene){
  const made={};
  const load=key=>loadProps(NEED[key]||[],prepare);
  return{load,loadAll:()=>Promise.all(Object.keys(NEED).map(load)),get(key){if(made[key])return made[key];const p=key==='backlot'?backlot():MAKE[key]();const l=p.look;p.sky=sky(l.photo,{at:l.at,bright:l.dim??1});p.group.add(p.sky);for(const a of AIR[key]||[])p.group.add(air(a));if(p.water)wet(p.group,p.water);p.group.visible=false;scene.add(p.group);
      if(p.route){const r=p.route[0];p.spawn={x:r.x,y:r.y,z:r.z+2,yaw:0}}return made[key]=p},
    made,dispose(){for(const p of Object.values(made))scene.remove(p.group)}};
}
