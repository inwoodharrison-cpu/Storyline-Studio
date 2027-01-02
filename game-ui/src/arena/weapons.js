// The Arena armoury: six guns built in Blender, their numbers, and the camos you unlock with real kills.
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import sniper from './guns/sniper.glb?url';
import assault from './guns/assault.glb?url';
import smg from './guns/smg.glb?url';
import marksman from './guns/marksman.glb?url';
import pistol from './guns/pistol.glb?url';
import premiere from './guns/premiere.glb?url';
import shotgun from './guns/shotgun.glb?url';
import {KNIVES} from './knives.js';

// rpm, magazine, spare, damage near and far, head multiplier, spread hip and aimed (radians), seconds to aim, reload, kick, aimed zoom (field of view)
export const GUNS={
  shotgun:{name:'Cliffhanger',kind:'Shotgun',url:shotgun,rpm:72,mag:6,spare:36,dmg:[24,5],pellets:8,head:1.25,hip:.07,ads:.05,aim:.2,reload:2.4,kick:.055,fov:62,length:.86,auto:false,bolt:true,sound:'shotgun'},
  sniper:{name:'Longtake',kind:'Sniper rifle',url:sniper,rpm:46,mag:5,spare:30,dmg:[115,105],head:1.6,hip:.09,ads:0,aim:.26,reload:2.6,kick:.065,fov:18,length:1.15,auto:false,bolt:true,sound:'sniper'},
  assault:{name:'Final Cut',kind:'Assault rifle',url:assault,rpm:740,mag:30,spare:150,dmg:[34,26],head:1.5,hip:.04,ads:.006,aim:.22,reload:1.9,kick:.016,fov:52,length:.86,auto:true,sound:'rifle'},
  smg:{name:'Jumpcut',kind:'SMG',url:smg,rpm:930,mag:40,spare:200,dmg:[28,18],head:1.4,hip:.028,ads:.012,aim:.16,reload:1.6,kick:.011,fov:60,length:.7,auto:true,sound:'smg'},
  marksman:{name:'Focal',kind:'Marksman rifle',url:marksman,rpm:280,mag:12,spare:60,dmg:[70,55],head:1.7,hip:.06,ads:.0015,aim:.24,reload:2.2,kick:.034,fov:34,length:1.02,auto:false,sound:'marksman'},
  pistol:{name:'Clapper',kind:'Pistol',url:pistol,rpm:420,mag:14,spare:70,dmg:[42,28],head:1.6,hip:.025,ads:.008,aim:.12,reload:1.3,kick:.026,fov:62,length:.36,auto:false,sound:'pistol'},
  premiere:{name:'The Premiere',kind:'Streak reward',url:premiere,rpm:70,mag:4,spare:0,dmg:[140,140],head:1,hip:.012,ads:.004,aim:.3,reload:3,kick:.08,fov:50,length:.84,auto:false,blast:5.5,sound:'boom'},
};
// The classes you choose between. The Specialist carries the rare gun and is earned with XP.
export const SPECIALIST_LEVEL=10;
export const CLASSES=[{key:'assault',name:'Assault',say:'Steady at any range'},{key:'smg',name:'SMG',say:'Fast fire, close fights'},{key:'marksman',name:'Marksman',say:'One or two clean shots'},{key:'sniper',name:'Sniper',say:'One shot, quickscope ready'},{key:'premiere',name:'Specialist',say:'Every shot explodes',level:SPECIALIST_LEVEL}];
// Level n to n+1 takes 800 XP plus 200 for every level already reached.
export const levelOf=xp=>{let level=1,need=800;while(xp>=need&&level<55){xp-=need;level++;need+=200}return{level,into:xp,need}};
export const canPlay=(s,key)=>levelOf(s.xp).level>=(CLASSES.find(c=>c.key===key)?.level||1);

// Camos work the Call of Duty way: three military camos earned on each gun, then the mastery camos in order, plus two special ones worn by every gun.
const KNIFE_NEED={stock:0,nitrate:5,neon:10,aurora:20,gold:35,supernova:50,blackhole:75,plasma:100,singularity:150,universe:200};
export const CAMOS=[
  {key:'stock',name:'Studio issue',knife:KNIFE_NEED.stock},
  {key:'nitrate',name:'Nitrate Burn',knife:KNIFE_NEED.nitrate,mode:1,a:'#ff6a00',b:'#ffd36b'},
  {key:'neon',name:'Neon Trace',knife:KNIFE_NEED.neon,mode:2,a:'#1e7bff',b:'#46f0ff'},
  {key:'aurora',name:'Aurora',knife:KNIFE_NEED.aurora,mode:3,a:'#35ffb0',b:'#8a5bff'},
  {key:'gold',name:'Gold Premiere',knife:KNIFE_NEED.gold,mode:4,a:'#ffc23c',b:'#fff0b0'},
  {key:'supernova',name:'Supernova Platinum',knife:KNIFE_NEED.supernova,mode:5,a:'#ff3d2e',b:'#ffd060',motes:24},
  {key:'blackhole',name:'Event Horizon',knife:KNIFE_NEED.blackhole,mode:6,a:'#7a2bff',b:'#ff9bff',motes:36},
  {key:'plasma',name:'Plasma Storm',knife:KNIFE_NEED.plasma,mode:7,a:'#00d0ff',b:'#ffffff',motes:48},
  {key:'singularity',name:'Prism Singularity',knife:KNIFE_NEED.singularity,mode:8,a:'#ff2bd0',b:'#2bffd5',motes:70},
  {key:'universe',name:"Director's Universe",knife:KNIFE_NEED.universe,mode:9,a:'#1e7bff',b:'#ff7a1a',motes:110},
];

const STORE='storyline-arena';
// Create a Class: the parts a class is made of.
export const PERKS=[
  [{key:'stunt',name:'Stunt Double',say:'Move 8% faster'},{key:'screen',name:'Blast Screen',say:'Blasts hurt far less'},{key:'tint',name:'Tinted Lens',say:'Flashes barely blind you'}],
  [{key:'quick',name:'Quick Cut',say:'Faster reloads and swaps'},{key:'unit',name:'Second Unit',say:'Kills give ammo and grenades'},{key:'offcam',name:'Off Camera',say:'Enemy UAV cannot see you'}],
  [{key:'longtake',name:'Extended Take',say:'Tactical sprint lasts twice as long'},{key:'steady',name:'Steadicam',say:'Steadier scope, quicker to fire from a sprint'},{key:'retake',name:'Retake',say:'Health comes back sooner'}]];
// Attachments: one per slot, five at most, each unlocked by that gun's level and each with a price to pay.
export const ATTACH=[
  {key:'reflex',slot:'Optic',name:'Reflex sight',level:2,pro:'Clear red dot to aim with',con:'Aim 5% slower'},
  {key:'grip',slot:'Underbarrel',name:'Foregrip',level:3,pro:'25% less kick',con:'Aim 5% slower'},
  {key:'suppressor',slot:'Muzzle',name:'Suppressor',level:4,pro:'Quiet, off enemy maps',con:'10% less damage far away'},
  {key:'laser',slot:'Laser',name:'Laser',level:5,pro:'35% tighter from the hip',con:'Aim 3% slower'},
  {key:'long',slot:'Barrel',name:'Long barrel',level:6,pro:'18% more damage far away',con:'Aim 10% slower'},
  {key:'extmag',slot:'Magazine',name:'Extended mag',level:7,pro:'40% more rounds',con:'Reload and aim slower'},
  {key:'quickmag',slot:'Magazine',name:'Quick mag',level:8,pro:'Reload 25% faster',con:'One magazine less spare'},
  {key:'heavystock',slot:'Stock',name:'Heavy stock',level:9,pro:'15% less kick',con:'Aim 8% slower'},
  {key:'tape',slot:'Rear grip',name:'Grip tape',level:10,pro:'Aim 12% faster',con:'12% looser from the hip'}];
export const MAX_ATTACH=5;
export const MAX_GUN_LEVEL=10;
export const gunLevel=(s,gun)=>Math.min(MAX_GUN_LEVEL,1+Math.floor((s.kills[gun]||0)/3));
export const fitted=(s,gun,att=[])=>att.filter(k=>{const a=ATTACH.find(x=>x.key===k);return a&&(gun==='premiere'?false:gunLevel(s,gun)>=a.level)&&!(k==='reflex'&&gun==='sniper')}).slice(0,MAX_ATTACH);
export const LETHAL=[{key:'frag',name:'Frag',say:'Cook it, bounce it'},{key:'sticky',name:'Splice Charge',say:'Sticks where it lands'},{key:'axe',name:'Cutting Axe',say:'One hit, bounces, pick it back up'},{key:'blade',name:'Trim Blade',say:'Fast throwing knife, one hit, pick it back up'},{key:'molotov',name:'Hot Lamp',say:'Leaves a pool of fire'},{key:'remote',name:'Remote Reel',say:'Press again to set it off'},{key:'mine',name:'Tripwire',say:'Bursts when an enemy walks up'}];
export const TACTICAL=[{key:'flash',name:'Flash',say:'Blinds whoever looks at it'},{key:'smoke',name:'Fog Machine',say:'A wall of smoke nobody sees through'},{key:'shock',name:'Static Charge',say:'Sticks, then shocks and slows'},{key:'stun',name:'Boom Mic',say:'Slows everyone it catches'},{key:'stim',name:'Second Wind',say:'Full health at once'},{key:'decoy',name:'Playback',say:'Fakes gunfire to pull bots away'},{key:'mark',name:'Your Mark',say:'Your next life starts here'}];
export const SECOND=[{key:'pistol',name:'Clapper pistol',say:'Quick to draw'},{key:'shotgun',name:'Cliffhanger shotgun',say:'One shot up close. Barrel rolls'}];
export const KIT=[{key:'none',name:'Nothing extra',say:'Just the pistol'},{key:'knife',name:'Tactical knife',say:'Faster stab, knife flips and catwalks'},{key:'akimbo',name:'Akimbo',say:'Two pistols. RT right, LT left'}];
const START=[['Assault','assault'],['SMG','smg'],['Marksman','marksman'],['Sniper','sniper'],['Specialist','premiere']];
export const newClasses=(camo={})=>START.map(([name,gun])=>({name,gun,camo:camo[gun]||'stock',pcamo:camo.pistol||'stock',att:[],second:'pistol',kit:'none',lethal:'frag',tac:'flash',perks:['stunt','quick','longtake'],scope:'full'}));
// The gun's numbers with its attachments bolted on.
export function specFor(key,att=[]){
  const s={...GUNS[key],dmg:[...GUNS[key].dmg]},has=k=>att.includes(k);
  if(has('suppressor')){s.quiet=true;s.dmg[1]*=.9}if(has('long')){s.dmg[1]*=1.18;s.aim*=1.1}if(has('extmag')){s.mag=Math.round(s.mag*1.4);s.reload*=1.1;s.aim*=1.06}
  if(has('quickmag')){s.reload*=.75;s.spare=Math.max(0,s.spare-s.mag)}if(has('akimbo')){s.mag*=2;s.akimbo=true;s.hip*=1.3}if(has('tknife'))s.tknife=true;
  if(has('grip')){s.kick*=.75;s.aim*=1.05}if(has('laser')){s.hip*=.65;s.aim*=1.03}if(has('reflex'))s.aim*=1.05;if(has('heavystock')){s.kick*=.85;s.aim*=1.08}if(has('tape')){s.aim*=.88;s.hip*=1.12}return s;
}
export const usable=(s,c)=>c.gun!=='premiere'||canPlay(s,'premiere');
// Make class i the one you carry.
export function applyClass(s,i){
  const c=s.classes[i];if(!c||!usable(s,c))return false;
  s.slot=i;s.primary=c.gun;s.camo[c.gun]=c.camo;s.camo[c.second||'pistol']=c.pcamo;s.scope=c.scope;return true;
}
// Each character keeps their own level, camo kills and classes.
const OWN=s=>({xp:0,kills:{},gp:{},tricks:0,camo:{},primary:'assault',scope:'full',slot:0,classes:newClasses(),knife:'splice',kcamo:{}});
const KEYS=['xp','kills','gp','tricks','camo','primary','scope','slot','classes','knife','kcamo'];
export function useChar(s,id){
  if(s.who===id)return;s.chars=s.chars||{};
  if(s.who!=null){const keep={};for(const k of KEYS)keep[k]=s[k];s.chars[s.who]=keep;Object.assign(s,OWN(),s.chars[id]||{})}
  s.who=id;
}
export const load=()=>{let s={};try{s=JSON.parse(localStorage.getItem(STORE))||{}}catch{}return{xp:0,kills:{},gp:{},tricks:0,camo:{},primary:'assault',scope:'full',map:'town',skill:'regular',wins:0,played:0,slot:0,knife:'splice',kcamo:{},...s,classes:s.classes||newClasses(s.camo)}};
export const save=s=>{try{localStorage.setItem(STORE,JSON.stringify(s))}catch{}};
// What one gun has done towards its camos.
export const STREAK=3;
export const GUN_KEYS=['assault','smg','marksman','sniper','shotgun','pistol'];
export const LONGSHOT={shotgun:12,pistol:16,smg:18,assault:24,marksman:30,sniper:30};
export const stats=(s,gun)=>((s.gp||(s.gp={}))[gun]||(s.gp[gun]={heads:0,longs:0,streaks:0,worn:{}}));
// Where a camo stands on a gun: whether it is open, and what is left to do.
export function progress(s,gun,key){
  const c=CAMOS.find(x=>x.key===key)||CAMOS[0],kills=s.kills[gun]||0,say=(have,need,what,also=true)=>({ok:also&&have>=need,text:what+' '+Math.min(have,need)+' / '+need});
  if(key==='stock')return{ok:true,text:''};
  if(!GUNS[gun])return say(kills,c.knife,'Kills');
  const p=stats(s,gun),first=(key,need)=>{const r=progress(s,gun,key);return r.ok?null:{ok:false,text:need}};
  const golds=()=>GUN_KEYS.filter(g=>progress(s,g,'gold').ok).length;
  switch(key){
    case'nitrate':return say(kills,10,'Kills');
    case'neon':return say(p.heads,10,'Headshot kills');
    case'aurora':return say(p.longs,10,'Longshot kills');
    case'gold':return first('nitrate','Finish Nitrate Burn, Neon Trace and Aurora')||first('neon','Finish Nitrate Burn, Neon Trace and Aurora')||first('aurora','Finish Nitrate Burn, Neon Trace and Aurora')||say(p.streaks,5,STREAK+' kills without dying, times');
    case'supernova':return first('gold','Get Gold on this gun')||(golds()<3?{ok:false,text:'Gold on 3 guns '+golds()+' / 3'}:say(p.worn.gold||0,25,'Kills wearing Gold'));
    case'blackhole':return first('supernova','Get Supernova Platinum first')||say(p.worn.supernova||0,50,'Kills wearing Supernova');
    case'plasma':return say(s.tricks||0,10,'Trick shots, any gun');
    case'singularity':return say(Object.values(s.gp||{}).reduce((n,g)=>n+g.heads,0),50,'Headshots, any gun');
    case'universe':return first('blackhole','Get Event Horizon first')||say(golds(),GUN_KEYS.length,'Gold on every gun');
  }
  return{ok:false,text:''};
}
export const unlocked=(s,gun,camo)=>progress(s,gun,camo).ok;

const loader=new GLTFLoader();loader.setMeshoptDecoder(MeshoptDecoder);
const cache={};
export const weapon=k=>GUNS[k]||KNIVES[k];
export const loadGuns=()=>Promise.all(Object.entries({...GUNS,...KNIVES}).map(async([k,g])=>{if(!cache[k])cache[k]=(await loader.loadAsync(g.url)).scene}));

// Animated finishes, drawn in the gun's own space so they stay put as it moves.
const CAMO_GLSL=`
uniform float cTime,cHeat,cMode;uniform vec3 cA,cB;varying vec3 vCamo;
float cH(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}
float cN(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(cH(i),cH(i+vec3(1,0,0)),f.x),mix(cH(i+vec3(0,1,0)),cH(i+vec3(1,1,0)),f.x),f.y),mix(mix(cH(i+vec3(0,0,1)),cH(i+vec3(1,0,1)),f.x),mix(cH(i+vec3(0,1,1)),cH(i+vec3(1,1,1)),f.x),f.y),f.z);}
float cF(vec3 p){return cN(p)*.55+cN(p*2.03)*.3+cN(p*4.1)*.15;}
vec3 cRain(float t){return .55+.45*cos(6.2832*(t+vec3(0.,.33,.67)));}
// returns base colour in rgb; glow is written to e
vec3 camo(vec3 p,out vec3 e){
  float t=cTime,h=cHeat;vec3 b=vec3(.02),q=p*9.;e=vec3(0.);
  if(cMode<1.5){float n=cF(q+vec3(-t*.5,0,0));float burn=smoothstep(.5,.52,n);b=mix(vec3(.09,.05,.03),vec3(.5,.3,.14),smoothstep(.3,.5,n));e=cA*(smoothstep(.46,.5,n)-burn)*(3.+h*5.)+cB*burn*.25;}
  else if(cMode<2.5){vec3 g=abs(fract(p*14.)-.5);float l=step(.46,max(g.x,g.y))*step(.45,cN(floor(p*14.)+.5));float pulse=pow(fract(p.x*1.6-t*.8),6.);b=vec3(.015,.02,.045);e=mix(cA,cB,pulse)*l*(1.4+pulse*6.+h*5.);}
  else if(cMode<3.5){float n=cF(q*.7+vec3(t*.25,cF(q+t*.2),0));vec3 c=mix(cA,cB,smoothstep(.35,.65,n));b=c*.25;e=c*pow(sin(p.y*30.+n*9.+t*2.)*.5+.5,3.)*(1.1+h*3.);}
  else if(cMode<4.5){float n=cF(q*2.);b=cA*(.7+.45*n);float sweep=pow(max(0.,1.-abs(fract(p.x*.8-t*.35)-.5)*7.),2.);e=cB*(sweep*1.6+step(.985,cH(floor(p*90.)+floor(t*6.)))*3.)+cA*h*1.6;}
  else if(cMode<5.5){float r=length(p.yz*vec2(1.,1.6));float w=pow(sin(p.x*14.-t*5.+cF(q)*5.)*.5+.5,5.);float n=cF(q*1.4-t);b=vec3(.1,.01,.01);e=mix(cA,cB,n)*(w*3.+smoothstep(.55,.8,n)*2.)*(1.+h*2.5);}
  else if(cMode<6.5){vec2 d=p.xy*7.-vec2(1.,0.);float r=length(d),a=atan(d.y,d.x);float s=pow(sin(a*3.+log(r+.1)*9.-t*3.5)*.5+.5,4.);float star=step(.975,cH(floor(p*70.)))*(.5+.5*sin(t*5.+cH(floor(p*70.))*40.));b=vec3(.004,0.,.012);e=mix(cA,cB,s)*s*(1.8+h*4.)*smoothstep(.05,.6,r)+vec3(star*3.);}
  else if(cMode<7.5){float n=cF(q*1.5+vec3(0,t*1.4,-t)),m=cF(q*2.4-vec3(t*1.8,0,0));float arc=pow(1.-abs(n-m),18.);b=vec3(0.,.02,.05);e=cA*arc*(3.+h*8.)+cB*pow(arc,4.)*6.+cA*.1*n;}
  else if(cMode<8.5){vec3 c=floor(q*1.8+cF(q)*1.5);float k=cH(c);vec3 col=cRain(k+t*.22+p.x);b=col*.15;float edge=step(.43,max(abs(fract(q.x*1.8+cF(q)*1.5)-.5),abs(fract(q.y*1.8+cF(q)*1.5)-.5)));e=col*(.5+edge*3.)*(1.+.6*sin(t*3.+k*20.))*(1.+h*2.5);}
  else{float n=cF(q*.8+vec3(t*.12,-t*.08,0)),m=cF(q*1.9-t*.2);vec3 neb=cA*smoothstep(.4,.75,n)*2.+cB*smoothstep(.5,.8,m)*2.4;float star=step(.965,cH(floor(p*60.+vec3(t*2.,0,0))));float ring=pow(sin(length(p.xy*vec2(1.,2.))*26.-t*4.)*.5+.5,14.);b=vec3(.003,.006,.02);e=neb*(1.+h*2.)+vec3(star*4.)+cRain(t*.3+p.x)*ring*(1.5+h*5.);}
  return b;
}`;
// A camo is a factory finish, not a wrap: each part of the gun takes it its own way.
// 1 the body shell (deep lacquer with the pattern inlaid along engraved veins), 2 energy cells (full reaction),
// 3 metalwork (anodised). Grips and dark furniture stay exactly as built; the lights take the camo's colour.
const ROLE={pearl:1,orange:1,blue:2,film:2,steel:3,gold:3,fold:2,nightfold:2,edge:3},LAMP=/^(glow|ember)$/;

// One gun, ready to hold: the model, its moving parts by name, and a camo that can be swapped.
export function makeGun(key){
  const g=weapon(key),root=new THREE.Group(),model=cache[key].clone(true);root.add(model);
  const box=new THREE.Box3().setFromObject(model),len=box.max.x-box.min.x,k=g.length/len;model.scale.setScalar(k);
  const parts={};model.traverse(o=>{if(o.name&&!parts[o.name.replace(/_?\d+$/,'')])parts[o.name.replace(/_?\d+$/,'')]=o});
  // Knives move their parts about, so each part gets a clean holder that starts at zero.
  if(KNIVES[key])for(const n in parts){const o=parts[n],hold=new THREE.Group();o.parent.add(hold);hold.add(o);parts[n]=hold}
  const u={cTime:{value:0},cHeat:{value:0},cMode:{value:0},cA:{value:new THREE.Color()},cB:{value:new THREE.Color()},cInv:{value:new THREE.Matrix4()}},painted=[],lamps=[],pinned=[];
  model.traverse(o=>{if(!o.isMesh)return;o.castShadow=true;o.receiveShadow=true;const src=o.material;
    if(!ROLE[src.name]){o.material=src.clone();if(LAMP.test(src.name))lamps.push({m:o.material,color:o.material.emissive.clone()});return}
    const m=src.clone(),role={value:ROLE[src.name]},rest=KNIVES[key]?{value:new THREE.Matrix4()}:null;if(rest)pinned.push([o,rest]);painted.push(m);o.material=m;m.userData.base={metalness:m.metalness,roughness:m.roughness};m.envMapIntensity=1.35;m.userData.env=1.35;
    m.onBeforeCompile=s=>{Object.assign(s.uniforms,u,{cRole:role},rest&&{cRest:rest});
      s.vertexShader='varying vec3 vCamo;\nuniform mat4 cInv;\nuniform mat4 cRest;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvCamo=('+(rest?'cRest':'cInv*modelMatrix')+'*vec4(transformed,1.)).xyz;');
      s.fragmentShader=CAMO_GLSL+'uniform float cRole;\n'+s.fragmentShader.replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\nif(cMode>.5){vec3 ce;vec3 cb=camo(vCamo*.8,ce);float lum=dot(diffuseColor.rgb,vec3(.33));\nif(cRole<1.5){vec3 p=vCamo*.8;float f=cF(p*13.),d=abs(f-.5),w=fwidth(f)+.006;float vein=1.-smoothstep(w,w*2.2,d),lip=smoothstep(w*2.2,w*3.2,d)*(1.-smoothstep(w*3.2,w*5.,d));\nvec3 shell=cMode>3.5&&cMode<4.5?cA*(.8+.25*cN(p*90.)):mix(vec3(.03),cA,.2)+cb*.22;diffuseColor.rgb=mix(shell*(lum*.7+.55),cb,vein)+lip*.16;totalEmissiveRadiance+=(ce*.55+mix(cA,cB,cN(p*5.+cTime*.6))*.8)*vein+ce*.035;}\nelse if(cRole<2.5){diffuseColor.rgb=cb*.8;totalEmissiveRadiance+=ce*.45+cA*(.18+.14*sin(cTime*3.-vCamo.x*14.));}\nelse{diffuseColor.rgb=mix(diffuseColor.rgb,cA*(lum+.35),.45);totalEmissiveRadiance+=ce*.03;}}')};
    m.customProgramCacheKey=()=>rest?'camo-knife':'camo'});
  if(pinned.length){root.updateMatrixWorld(true);for(const[o,rest]of pinned)rest.value.copy(o.matrixWorld)}
  // Orbiting sparks for the top camos.
  const pts=new Float32Array(120*3),geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(pts,3));
  const dust=new THREE.Points(geo,new THREE.PointsMaterial({size:.011,transparent:true,blending:THREE.AdditiveBlending,depthWrite:false}));dust.frustumCulled=false;root.add(dust);dust.visible=false;
  const mid=box.getCenter(new THREE.Vector3()).multiplyScalar(k),home={};for(const n in parts)home[n]=parts[n].position.clone();
  let camo=CAMOS[0];const sightY=box.max.y*k,rear=box.min.x*k;
  const api={root,model,parts,home,k,spec:g,key,muzzle:new THREE.Vector3(box.max.x*k,mid.y,mid.z),sight:new THREE.Vector3(mid.x*.3,box.max.y*k,mid.z),
    camo(name){camo=CAMOS.find(c=>c.key===name)||CAMOS[0];u.cMode.value=camo.mode||0;if(camo.a){u.cA.value.set(camo.a);u.cB.value.set(camo.b);dust.material.color.set(camo.b)}dust.visible=!!camo.motes;geo.setDrawRange(0,camo.motes||0);
      for(const l of lamps)l.m.emissive.copy(camo.mode?u.cB.value:l.color);
      for(const m of painted){m.metalness=camo.mode?.75:m.userData.base.metalness;m.roughness=camo.mode?.3:m.userData.base.roughness;m.envMapIntensity=camo.mode?.6:m.userData.env}},
    attach(list=[]){
      for(const o of api.bits||[]){o.parent?.remove(o);o.geometry?.dispose()}api.bits=[];
      const dark=new THREE.MeshStandardMaterial({color:'#20232c',metalness:.85,roughness:.38}),brass=new THREE.MeshStandardMaterial({color:'#d7a854',metalness:1,roughness:.28}),m=api.muzzle,L=g.length;
      const put=(geo,mat,x,y,z,rz=0)=>{const o=new THREE.Mesh(geo,mat);o.position.set(x,y,z);o.rotation.z=rz;o.castShadow=true;root.add(o);api.bits.push(o);return o};
      const tube=(r,len,mat,x,y,z=m.z)=>put(new THREE.CylinderGeometry(r,r,len,24),mat,x,y,z,Math.PI/2);
      const r=key==='pistol'?.017:.024;let tip=m.x;
      if(list.includes('long')){tube(r*.6,L*.16,dark,tip+L*.07,m.y);tube(r*.75,.014,brass,tip+L*.15,m.y);tip+=L*.15}
      if(list.includes('suppressor')){tube(r*1.35,L*.2,dark,tip+L*.09,m.y);for(const k of[.02,.16])tube(r*1.4,.008,brass,tip+L*k,m.y)}
      if(list.includes('grip'))put(new THREE.CapsuleGeometry(.018,.07,4,12),dark,m.x*.55,m.y-.085,m.z,-.18);
      if(list.includes('laser')){put(new THREE.BoxGeometry(.075,.03,.028),dark,m.x*.62,m.y-.012,m.z+.045);put(new THREE.SphereGeometry(.006,10,8),new THREE.MeshBasicMaterial({color:new THREE.Color('#ff3b30').multiplyScalar(4)}),m.x*.62+.04,m.y-.012,m.z+.045)}
      if(list.includes('tknife')){put(new THREE.ConeGeometry(.016,.17,4),new THREE.MeshStandardMaterial({color:'#dfe6f2',metalness:1,roughness:.16}),m.x+.04,m.y-.055,m.z,-Math.PI/2);put(new THREE.BoxGeometry(.012,.06,.04),brass,m.x-.045,m.y-.055,m.z);put(new THREE.CylinderGeometry(.013,.013,.09,10),dark,m.x-.095,m.y-.055,m.z,Math.PI/2)}
      // The red dot sits on top of the gun and the eye lines up through it.
      api.sight.y=sightY;
      if(list.includes('reflex')&&key!=='sniper'){const top=sightY,x=api.sight.x,ring=put(new THREE.TorusGeometry(.024,.005,10,28),dark,x,top+.03,m.z);ring.rotation.y=Math.PI/2;put(new THREE.BoxGeometry(.06,.012,.036),dark,x,top+.002,m.z);put(new THREE.SphereGeometry(.0024,8,6),new THREE.MeshBasicMaterial({color:new THREE.Color('#ff3b30').multiplyScalar(5)}),x+.002,top+.03,m.z);api.sight.y=top+.03}
      if(list.includes('heavystock')){put(new THREE.BoxGeometry(.09,.075,.034),dark,rear-.03,mid.y-.012,m.z);put(new THREE.BoxGeometry(.016,.1,.042),brass,rear-.08,mid.y-.016,m.z)}
      if(list.includes('tape'))for(const d of[0,.022,.044])put(new THREE.BoxGeometry(.012,.05,.046),new THREE.MeshStandardMaterial({color:'#ff7a1a',roughness:.85}),mid.x-L*.16+d,mid.y-.06,m.z,-.25);
      const mag=parts.mag;if(mag){mag.scale.y=list.includes('extmag')?1.35:1}
      if(list.includes('quickmag'))put(new THREE.BoxGeometry(.05,.012,.05),new THREE.MeshStandardMaterial({color:'#ff7a1a',emissive:'#ff7a1a',emissiveIntensity:1.6,roughness:.4}),mid.x+L*.05,mid.y-.07,m.z);
    },
    heat(v){u.cHeat.value=Math.min(1.6,u.cHeat.value+v)},
    tick(t,dt){root.updateWorldMatrix(true,false);u.cInv.value.copy(root.matrixWorld).invert();u.cTime.value=t;u.cHeat.value*=Math.exp(-dt*3);if(dust.visible){for(let i=0;i<(camo.motes||0);i++){const a=t*(1+i%5*.35)+i*2.4,x=((i*.37+t*(camo.mode>=8?.22:.1))%1-.5)*g.length+mid.x,r=.055+.03*Math.sin(i+t*2)+u.cHeat.value*.04;pts[i*3]=x;pts[i*3+1]=mid.y+Math.sin(a)*r;pts[i*3+2]=mid.z+Math.cos(a)*r}geo.attributes.position.needsUpdate=true}
      if(parts.spin)parts.spin.rotation.x+=dt*(2+u.cHeat.value*18)}};
  return api;
}
