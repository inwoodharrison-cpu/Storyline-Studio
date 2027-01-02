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
import {buildGun,woodGrain} from './gunsmith.js';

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
// Smack Ops' extra snipers: our own names and numbers, built from the sniper and marksman models in their own finishes.
const S_=(name,say,o,paint,fit=[])=>({...GUNS.sniper,name,say,base:'sniper',paint,fit,...o});
export const SNIPERS=['interception','barrage','dsx','ballistic','l69','mxr','m44'];
Object.assign(GUNS,{
  interception:S_('Interception','Slow bolt, huge reach',{rpm:42,mag:5,spare:35,dmg:[125,112],aim:.3,reload:2.8,kick:.07,fov:15,length:1.24},{pearl:['#8a7a58',.35,.55],fold:['#1c1c1a',.2,.7]},['long']),
  barrage:S_('Barrage .50','Semi-auto heavy hitter',{rpm:118,mag:6,spare:30,dmg:[105,92],aim:.34,reload:3,kick:.095,fov:17,length:1.26,bolt:false},{pearl:['#232526',.8,.45],orange:['#232526',.7,.5],steel:['#33363a',.95,.35]},['suppressor']),
  dsx:S_('DSX-50','Steady, hits hardest',{rpm:40,mag:5,spare:30,dmg:[140,125],aim:.32,reload:2.7,kick:.075,fov:16,length:1.12},{pearl:['#3d4a34',.2,.6],orange:['#2a3226',.2,.65]}),
  ballistic:S_('Ballistic','The fastest to aim',{rpm:52,mag:7,spare:42,dmg:[108,98],aim:.19,reload:2.2,kick:.055,fov:21,length:1.02},{pearl:['#5b3b20',.05,.42],orange:['#6a4524',.05,.4],fold:['#5b3b20',.05,.45]}),
  l69:S_('L69','Quick bolt, balanced',{rpm:55,mag:5,spare:40,dmg:[112,102],aim:.23,reload:2.4,kick:.058,fov:19,length:1.1},{pearl:['#4c5138',.15,.7],orange:['#4c5138',.15,.7]}),
  mxr:S_('MXR','Big magazine, long zoom',{rpm:50,mag:8,spare:40,dmg:[110,104],aim:.28,reload:2.5,kick:.06,fov:13,length:1.18},{pearl:['#a58f68',.3,.6],orange:['#8a744e',.3,.6],blue:['#6d5c40',.5,.5]},['long']),
  m44:S_('M44','Old wood and blued steel',{rpm:48,mag:5,spare:35,dmg:[118,108],aim:.24,reload:2.5,kick:.068,fov:20,length:1.08},{pearl:['#4a2c17',.02,.38],orange:['#4a2c17',.02,.38],fold:['#4a2c17',.02,.4],steel:['#24272b',1,.28]}),
});
// Smack Ops names and shapes: real-world classes, our own names.
const SMACK=document.body?.classList.contains('smackops')||location.pathname.startsWith('/smackops');
const WOOD=['#5b2f15',.03,.4,'wood'],POLY=['#1a1b1c',.15,.62],TAN=['#8a7552',.15,.6],OLIVE=['#454c33',.15,.65],BLK=['#232527',.85,.42],BLUED=['#25282c',1,.3],NICKEL=['#9a9da0',1,.26];
const look=(pearl,orange,steel=BLUED)=>({pearl,orange,steel,blue:['#3c452f',.35,.55],dark:['#121314',.6,.5],grip:POLY});
const N=(from,name,kind,design,length,o,paint,say='')=>({...GUNS[from],name,kind,base:from,design,length,say,paint,fit:[],...o});
export const EXTRAS={
  primary:['ak','scar','famas','acr','ump','p90','uzi','rpd','m249'],
  second:['shotgun','model1878','aa12','pistol','deagle','usp','launcher']};
if(SMACK){
  const dress=(k,name,design,length,paint,o={})=>Object.assign(GUNS[k],{name,design,length,paint},o);
  dress('assault','M4 Vanguard','m4',.86,look(BLK,POLY));dress('smg','MP-X5','mp5',.66,look(BLK,POLY));dress('marksman','MK-41','scar',.98,look(TAN,TAN),{kind:'Marksman rifle'});
  dress('sniper','AW Magnum','bolt',1.14,look(OLIVE,OLIVE));dress('shotgun','R-780','pump',.9,look(BLK,WOOD));dress('pistol','M9 Sidearm','m9',.3,look(BLK,POLY));dress('premiere','RPG-V','rocket',.96,look(BLK,WOOD),{kind:'Launcher'});
  Object.assign(GUNS,{
    ak:N('assault','KV-47','Assault rifle','ak',.9,{rpm:600,dmg:[40,30],kick:.022},look(BLK,WOOD),'Hits hard, kicks hard'),
    scar:N('assault','SCR-H','Battle rifle','scar',.9,{rpm:560,mag:20,spare:120,dmg:[45,34],kick:.02},look(TAN,TAN),'Heavy rounds, small magazine'),
    famas:N('assault','FAMAZ','Assault rifle','famas',.76,{rpm:900,mag:30,dmg:[30,23],kick:.018},look(BLK,OLIVE),'Bullpup, very fast'),
    acr:N('assault','ACX-R','Assault rifle','acr',.9,{rpm:680,dmg:[33,27],kick:.012},look(TAN,TAN),'The steadiest rifle'),
    ump:N('smg','UMR .45','SMG','ump',.7,{rpm:600,mag:32,spare:160,dmg:[36,24]},look(POLY,POLY),'Slow and heavy for an SMG'),
    p90:N('smg','PDW-90','SMG','p90',.56,{rpm:900,mag:50,spare:200,dmg:[25,17]},look(OLIVE,OLIVE),'Fifty rounds on top'),
    uzi:N('smg','UZO 9','SMG','uzi',.52,{rpm:950,mag:32,spare:192,dmg:[27,16],hip:.024},look(BLK,POLY),'Best from the hip'),
    rpd:N('assault','RPK-D','Light machine gun','rpd',1.05,{rpm:600,mag:100,spare:200,dmg:[38,32],reload:4.6,aim:.36,hip:.065},look(BLK,WOOD),'A hundred rounds of suppression'),
    m249:N('assault','M294 SAW','Light machine gun','m249',1.04,{rpm:780,mag:120,spare:240,dmg:[33,28],reload:5,aim:.38,hip:.07},look(BLK,OLIVE),'The biggest belt'),
    model1878:N('shotgun','Model 1878','Shotgun','lever',.84,{rpm:64,mag:7,spare:35},look(BLK,WOOD,NICKEL),'Lever action. Spin it'),
    aa12:N('shotgun','AA-XII','Shotgun','drumshot',.88,{rpm:300,mag:20,spare:40,dmg:[15,4],auto:true,bolt:false,reload:3.4},look(BLK,POLY),'Full auto twelve gauge'),
    deagle:N('pistol','Desert Hawk','Pistol','deagle',.34,{rpm:260,mag:7,spare:42,dmg:[70,45],kick:.06},look(NICKEL,POLY,NICKEL),'Seven big rounds'),
    usp:N('pistol','USQ .45','Pistol','usp',.31,{rpm:400,mag:12,spare:60,dmg:[45,30]},look(POLY,POLY),'Quiet and accurate'),
    launcher:{...GUNS.premiere,name:'Stinger Tube',kind:'Launcher',base:'shotgun',design:'rocket',pellets:1,mag:1,spare:3,dmg:[140,140],say:'One rocket at a time',sound:'boom'},
  });
  const sn=(k,design,length,paint)=>Object.assign(GUNS[k],{design,length,paint,fit:[]});
  sn('interception','bolt',1.22,look(TAN,POLY));sn('barrage','fifty',1.28,look(BLK,POLY));sn('dsx','fifty',1.14,look(OLIVE,OLIVE));sn('ballistic','mosin',1.04,look(WOOD,WOOD));sn('l69','bolt',1.12,look(OLIVE,OLIVE));sn('mxr','bolt',1.18,look(TAN,TAN));sn('m44','mosin',1.12,look(WOOD,WOOD));
}

// Which gun a gun behaves as: every sniper handles like the sniper.
export const base=k=>GUNS[k]?.base||k;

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
  // Military finishes: paint, not lights.
  // Reactive finishes: always moving, and they build up as the kills come.
  {key:'wraith',name:'Ember Wraith',knife:0,mode:1,a:'#ff5a14',b:'#ffd27a',motes:40,reactive:true},
  {key:'voidmatter',name:'Void Matter',knife:15,mode:6,a:'#6a1bff',b:'#d46bff',motes:60,reactive:true},
  {key:'glacier',name:'Glacier Core',knife:30,mode:7,a:'#37b8ff',b:'#e8fbff',motes:50,reactive:true},
  {key:'toxin',name:'Toxin Bloom',knife:45,mode:3,a:'#9dff1a',b:'#0f8f4a',motes:45,reactive:true},
  {key:'bloodmoon',name:'Blood Moon',knife:75,mode:5,a:'#d4001c',b:'#ff6a3a',motes:60,reactive:true},
  {key:'woodland',name:'Woodland',knife:3,mode:10,a:'#78874a',b:'#9a7142',c:'#2a2c1c'},
  {key:'desert',name:'Desert',knife:6,mode:10,a:'#b59a68',b:'#8a6a45',c:'#d8c597'},
  {key:'arctic',name:'Arctic',knife:12,mode:10,a:'#e4e7ea',b:'#9aa4ad',c:'#4c5862'},
  {key:'digital',name:'Digital',knife:18,mode:11,a:'#a9b0a0',b:'#6f776a',c:'#3a3f35'},
  {key:'redtiger',name:'Red Tiger',knife:25,mode:12,a:'#c8311f',b:'#e8862a',c:'#0d0a09'},
  {key:'bluetiger',name:'Blue Tiger',knife:40,mode:12,a:'#1f5fb8',b:'#4aa7d8',c:'#080b10'},
  {key:'carbon',name:'Carbon',knife:60,mode:13,a:'#5a6068',b:'#22262b',c:'#9aa1a9'},
  {key:'diamond',name:'Diamond',knife:125,mode:14,a:'#cfe8f5',b:'#7fb2d0',c:'#ffffff',motes:30},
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
  {key:'tape',slot:'Rear grip',name:'Grip tape',level:10,pro:'Aim 12% faster',con:'12% looser from the hip'},
  {key:'fmj',slot:'Ammo',name:'Full metal jacket',level:2,pro:'Punches through much thicker cover',con:'5% less damage'},
  {key:'hollow',slot:'Ammo',name:'Hollow point',level:3,pro:'15% more damage',con:'Barely gets through cover'},
  {key:'fire',slot:'Ammo',name:'Incendiary',level:5,pro:'Hits keep burning',con:'Reload 10% slower'},
  {key:'subsonic',slot:'Ammo',name:'Subsonic',level:6,pro:'Quiet, off enemy maps',con:'8% less damage far away'},
  {key:'bandolier',slot:'Pouch',name:'Bandolier',level:2,pro:'60% more spare rounds',con:'Aim 3% slower'}];
export const MAX_ATTACH=5;
export const MAX_GUN_LEVEL=10;
export const gunLevel=(s,gun)=>Math.min(MAX_GUN_LEVEL,1+Math.floor((s.kills[gun]||0)/3));
export const fitted=(s,gun,att=[])=>att.filter(k=>{const a=ATTACH.find(x=>x.key===k);return a&&(gun==='premiere'?false:gunLevel(s,gun)>=a.level)&&!(k==='reflex'&&base(gun)==='sniper')}).slice(0,MAX_ATTACH);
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
  if(has('fmj')){s.pierce=2.6;s.dmg=s.dmg.map(d=>d*.95)}if(has('hollow')){s.pierce=.3;s.dmg=s.dmg.map(d=>d*1.15)}if(has('fire')){s.burn=true;s.reload*=1.1}if(has('subsonic')){s.quiet=true;s.dmg[1]*=.92}if(has('bandolier')){s.spare=Math.round(s.spare*1.6);s.aim*=1.03}
  if(has('grip')){s.kick*=.75;s.aim*=1.05}if(has('laser')){s.hip*=.65;s.aim*=1.03}if(has('reflex'))s.aim*=1.05;if(has('heavystock')){s.kick*=.85;s.aim*=1.08}if(has('tape')){s.aim*=.88;s.hip*=1.12}
  if(SMACK){const b=base(key),t={pistol:.2,smg:.22,shotgun:.26,assault:.28,marksman:.32,sniper:.42}[b]||.3;s.aim=t*(s.aim/GUNS[key].aim)*(/^(rpd|m249)$/.test(key)?1.5:1)}
 return s;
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
export const ALL_GUNS=()=>Object.keys(GUNS).filter(k=>k!=='premiere');
export const LONGSHOT={...Object.fromEntries(SNIPERS.map(k=>[k,30])),shotgun:12,pistol:16,smg:18,assault:24,marksman:30,sniper:30};
export const stats=(s,gun)=>((s.gp||(s.gp={}))[gun]||(s.gp[gun]={heads:0,longs:0,streaks:0,worn:{}}));
// Where a camo stands on a gun: whether it is open, and what is left to do.
export function progress(s,gun,key){
  const c=CAMOS.find(x=>x.key===key)||CAMOS[0],kills=s.kills[gun]||0,say=(have,need,what,also=true)=>({ok:also&&have>=need,text:what+' '+Math.min(have,need)+' / '+need});
  if(key==='stock')return{ok:true,text:''};
  if(c.reactive)return c.knife?say(kills,c.knife,'Kills'):{ok:true,text:''};
  if(!GUNS[gun])return say(kills,c.knife,'Kills');
  const p=stats(s,gun),first=(key,need)=>{const r=progress(s,gun,key);return r.ok?null:{ok:false,text:need}};
  const golds=()=>GUN_KEYS.filter(g=>progress(s,g,'gold').ok).length;
  switch(key){
    case'woodland':return say(kills,3,'Kills');
    case'desert':return say(kills,6,'Kills');
    case'arctic':return say(kills,12,'Kills');
    case'digital':return say(p.heads,5,'Headshot kills');
    case'redtiger':return say(p.longs,5,'Longshot kills');
    case'bluetiger':return say(kills,30,'Kills');
    case'carbon':return say(p.streaks,2,STREAK+' kills without dying, times');
    case'diamond':return first('gold','Get Gold on this gun')||say(kills,60,'Kills');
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
const files={};
export const loadGuns=()=>Promise.all(Object.entries({...GUNS,...KNIVES}).filter(([,g])=>!g.design).map(async([k,g])=>{if(!cache[k])cache[k]=(await(files[g.url]||=loader.loadAsync(g.url).catch(e=>{delete files[g.url];throw e}))).scene}));

// Animated finishes, drawn in the gun's own space so they stay put as it moves.
const CAMO_GLSL=`
uniform float cTime,cHeat,cMode;uniform vec3 cA,cB,cC;varying vec3 vCamo;
float cH(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}
float cN(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(cH(i),cH(i+vec3(1,0,0)),f.x),mix(cH(i+vec3(0,1,0)),cH(i+vec3(1,1,0)),f.x),f.y),mix(mix(cH(i+vec3(0,0,1)),cH(i+vec3(1,0,1)),f.x),mix(cH(i+vec3(0,1,1)),cH(i+vec3(1,1,1)),f.x),f.y),f.z);}
float cF(vec3 p){return cN(p)*.55+cN(p*2.03)*.3+cN(p*4.1)*.15;}
vec3 cRain(float t){return .55+.45*cos(6.2832*(t+vec3(0.,.33,.67)));}
// Painted patterns: blotches, digital squares, tiger stripes, carbon weave, cut stones.
vec3 paint(vec3 p){
  if(cMode<10.5){float n=cF(p*11.),m=cF(p*15.+7.3);vec3 c=mix(cA,cB,smoothstep(.5,.52,n));return mix(c,cC,smoothstep(.56,.58,m));}
  if(cMode<11.5){vec3 q=floor(p*70.)/70.;float n=cF(q*11.),m=cF(q*17.+3.1);vec3 c=mix(cA,cB,step(.5,n));return mix(c,cC,step(.57,m));}
  if(cMode<12.5){float w=cF(p*7.)*5.;float s=sin(p.x*48.+p.y*22.+w);vec3 c=mix(cA,cB,smoothstep(.35,.65,cF(p*6.)));return mix(c,cC,smoothstep(.45,.6,s));}
  if(cMode<13.5){vec2 q=floor(vec2(p.x+p.z,p.y+p.z)*150.);float w=mod(q.x+floor(q.y/2.),2.);return mix(cB,cA,w)+cC*step(.75,fract((p.x+p.y)*150.))*w*.35;}
  vec3 i=floor(p*38.+cF(p*20.)*2.);float k=cH(i);return mix(cB,cA,k)+cC*step(.9,fract(k*7.+p.x*2.))*.8;
}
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

const FIELD={pearl:['#3a3c3b',.85,.42],orange:['#5a3a22',.05,.5],blue:['#2b2e30',.9,.34],film:['#151514',.2,.62],steel:['#55585a',.95,.3],gold:['#6b5a33',1,.36],fold:['#4a4636',.1,.85],nightfold:['#23241f',.1,.85],edge:['#8d9092',1,.22],lamp:['#1a1a18',.4,.6]};
// One gun, ready to hold: the model, its moving parts by name, and a camo that can be swapped.
export function makeGun(key){
  const g=weapon(key),root=new THREE.Group(),model=g.design?buildGun(g.design):cache[key].clone(true);root.add(model);
  const box=new THREE.Box3().setFromObject(model),len=box.max.x-box.min.x,k=g.length/len;model.scale.setScalar(k);
  const parts={};model.traverse(o=>{if(o.name&&!parts[o.name.replace(/_?\d+$/,'')])parts[o.name.replace(/_?\d+$/,'')]=o});
  // Knives move their parts about, so each part gets a clean holder that starts at zero.
  if(KNIVES[key])for(const n in parts){const o=parts[n],hold=new THREE.Group();o.parent.add(hold);hold.add(o);parts[n]=hold}
  const u={cTime:{value:0},cHeat:{value:0},cMode:{value:0},cA:{value:new THREE.Color()},cB:{value:new THREE.Color()},cC:{value:new THREE.Color()},cInv:{value:new THREE.Matrix4()}},painted=[],lamps=[],pinned=[];
  model.traverse(o=>{if(!o.isMesh)return;o.castShadow=true;o.receiveShadow=true;const src=o.material;
    if(!ROLE[src.name]){o.material=src.clone();if(LAMP.test(src.name))lamps.push({m:o.material,color:o.material.emissive.clone()});return}
    const m=src.clone(),role={value:ROLE[src.name]},rest=KNIVES[key]?{value:new THREE.Matrix4()}:null;if(rest)pinned.push([o,rest]);painted.push(m);o.material=m;m.userData.base={metalness:m.metalness,roughness:m.roughness};m.envMapIntensity=1.35;m.userData.env=1.35;
    m.onBeforeCompile=s=>{Object.assign(s.uniforms,u,{cRole:role},rest&&{cRest:rest});
      s.vertexShader='varying vec3 vCamo;\nuniform mat4 cInv;\nuniform mat4 cRest;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvCamo=('+(rest?'cRest':'cInv*modelMatrix')+'*vec4(transformed,1.)).xyz;');
      s.fragmentShader=CAMO_GLSL+'uniform float cRole;\n'+s.fragmentShader.replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\nif(cMode>9.5){diffuseColor.rgb=pow(paint(vCamo*.8),vec3(2.2));}else if(cMode>.5){vec3 ce;vec3 cb=camo(vCamo*.8,ce);float lum=dot(diffuseColor.rgb,vec3(.33));\nif(cRole<1.5){vec3 p=vCamo*.8;float f=cF(p*13.),d=abs(f-.5),w=fwidth(f)+.006;float vein=1.-smoothstep(w,w*2.2,d),lip=smoothstep(w*2.2,w*3.2,d)*(1.-smoothstep(w*3.2,w*5.,d));\nvec3 shell=cMode>3.5&&cMode<4.5?cA*(.8+.25*cN(p*90.)):mix(vec3(.03),cA,.2)+cb*.22;diffuseColor.rgb=mix(shell*(lum*.7+.55),cb,vein)+lip*.16;totalEmissiveRadiance+=(ce*.55+mix(cA,cB,cN(p*5.+cTime*.6))*.8)*vein+ce*.035;}\nelse if(cRole<2.5){diffuseColor.rgb=cb*.8;totalEmissiveRadiance+=ce*.45+cA*(.18+.14*sin(cTime*3.-vCamo.x*14.));}\nelse{diffuseColor.rgb=mix(diffuseColor.rgb,cA*(lum+.35),.45);totalEmissiveRadiance+=ce*.03;}}')};
    m.customProgramCacheKey=()=>rest?'camo-knife':'camo'});
  if(pinned.length){root.updateMatrixWorld(true);for(const[o,rest]of pinned)rest.value.copy(o.matrixWorld)}
  // Orbiting sparks for the top camos.
  const pts=new Float32Array(120*3),geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(pts,3));
  const dust=new THREE.Points(geo,new THREE.PointsMaterial({size:.011,transparent:true,blending:THREE.AdditiveBlending,depthWrite:false}));dust.frustumCulled=false;root.add(dust);dust.visible=false;
  const mid=box.getCenter(new THREE.Vector3()).multiplyScalar(k),home={};for(const n in parts)home[n]=parts[n].position.clone();
  let camo=CAMOS[0];const sightY=box.max.y*k,rear=box.min.x*k;
  const api={root,model,parts,home,k,spec:g,key,muzzle:new THREE.Vector3(box.max.x*k,mid.y,mid.z),sight:new THREE.Vector3(mid.x*.3,box.max.y*k,mid.z),
    camo(name){camo=CAMOS.find(c=>c.key===name)||CAMOS[0];u.cMode.value=camo.mode||0;const flat=camo.mode>9;if(camo.a){u.cA.value.set(camo.a);u.cB.value.set(camo.b);u.cC.value.set(camo.c||'#000000');dust.material.color.set(camo.b)}dust.visible=!!camo.motes;geo.setDrawRange(0,camo.motes||0);
      for(const l of lamps)l.m.emissive.copy(flat?new THREE.Color(0):camo.mode?u.cB.value:l.color);
      for(const m of painted){m.metalness=flat?(camo.mode>13?.9:.25):camo.mode?.75:m.userData.base.metalness;m.roughness=flat?(camo.mode>13?.12:.55):camo.mode?.3:m.userData.base.roughness;m.envMapIntensity=flat?1:camo.mode?.6:m.userData.env}
      // In Smack Ops a stock gun is a real one: blued steel, black polymer and oiled wood, with no lights on it.
      if(document.body.classList.contains('smackops')){model.traverse(o=>{if(!o.isMesh||camo.mode&&painted.includes(o.material))return;const m=o.material,f=g.paint?.[m.name]||FIELD[m.name]||(LAMP.test(m.name)?FIELD.lamp:null);if(!f)return;m.color.set(f[0]);m.metalness=f[1];m.roughness=f[2];m.map=f[3]==='wood'?woodGrain():null;m.emissive?.set('#000000');m.envMapIntensity=.9;m.needsUpdate=true})}},
    attach(list=[]){
      list=[...new Set([...(g.fit||[]),...list])];
      for(const o of api.bits||[]){o.parent?.remove(o);o.geometry?.dispose()}api.bits=[];
      const dark=new THREE.MeshStandardMaterial({color:'#20232c',metalness:.85,roughness:.38}),brass=new THREE.MeshStandardMaterial({color:'#d7a854',metalness:1,roughness:.28}),m=api.muzzle,L=g.length;
      const put=(geo,mat,x,y,z,rz=0)=>{const o=new THREE.Mesh(geo,mat);o.position.set(x,y,z);o.rotation.z=rz;o.castShadow=true;root.add(o);api.bits.push(o);return o};
      const tube=(r,len,mat,x,y,z=m.z)=>put(new THREE.CylinderGeometry(r,r,len,24),mat,x,y,z,Math.PI/2);
      const r=base(key)==='pistol'?.017:.024;let tip=m.x;
      if(list.includes('long')){tube(r*.6,L*.16,dark,tip+L*.07,m.y);tube(r*.75,.014,brass,tip+L*.15,m.y);tip+=L*.15}
      if(list.includes('suppressor')){tube(r*1.35,L*.2,dark,tip+L*.09,m.y);for(const k of[.02,.16])tube(r*1.4,.008,brass,tip+L*k,m.y)}
      if(list.includes('grip'))put(new THREE.CapsuleGeometry(.018,.07,4,12),dark,m.x*.55,m.y-.085,m.z,-.18);
      if(list.includes('laser')){put(new THREE.BoxGeometry(.075,.03,.028),dark,m.x*.62,m.y-.012,m.z+.045);put(new THREE.SphereGeometry(.006,10,8),new THREE.MeshBasicMaterial({color:new THREE.Color('#ff3b30').multiplyScalar(4)}),m.x*.62+.04,m.y-.012,m.z+.045)}
      if(list.includes('tknife')){put(new THREE.ConeGeometry(.016,.17,4),new THREE.MeshStandardMaterial({color:'#dfe6f2',metalness:1,roughness:.16}),m.x+.04,m.y-.055,m.z,-Math.PI/2);put(new THREE.BoxGeometry(.012,.06,.04),brass,m.x-.045,m.y-.055,m.z);put(new THREE.CylinderGeometry(.013,.013,.09,10),dark,m.x-.095,m.y-.055,m.z,Math.PI/2)}
      // The red dot sits on top of the gun and the eye lines up through it.
      api.sight.y=sightY;api.eye=false;
      // Smack Ops: every gun but a scoped rifle has real sights you look through, set just above the highest part of the gun.
      if(SMACK&&base(key)!=='sniper'&&key!=='premiere'&&!KNIVES[key]){
        const x=api.sight.x,dot=(r,at,y)=>put(new THREE.SphereGeometry(r,10,8),new THREE.MeshBasicMaterial({color:new THREE.Color('#ff2a1a').multiplyScalar(6)}),at,y,m.z);
        const irons=base(key)==='pistol'||(g.design==='pump'||g.design==='lever');
        if(irons){const y=sightY+.014;for(const d of[-.0105,.0105])put(new THREE.BoxGeometry(.012,.028,.008),dark,x-.035,y-.014,m.z+d);put(new THREE.BoxGeometry(.012,.014,.03),dark,x-.035,y-.032,m.z);
          const tip=Math.max(x+.09,m.x-.03);put(new THREE.BoxGeometry(.008,.04,.0045),dark,tip,y-.02,m.z);dot(.0022,tip-.005,y-.001);api.sight.y=y}
        else{const y=sightY+.04,round=(w,h,r,to)=>{const s=to||new THREE.Shape(),a=-w/2,b=-h/2;s.moveTo(a+r,b);s.lineTo(-a-r,b);s.quadraticCurveTo(-a,b,-a,b+r);s.lineTo(-a,-b-r);s.quadraticCurveTo(-a,-b,-a-r,-b);s.lineTo(a+r,-b);s.quadraticCurveTo(a,-b,a,-b-r);s.lineTo(a,b+r);s.quadraticCurveTo(a,b,a+r,b);return s};
          const frame=round(.056,.046,.012);frame.holes.push(round(.046,.036,.008,new THREE.Path()));
          const hood=put(new THREE.ExtrudeGeometry(frame,{depth:.02,bevelEnabled:true,bevelThickness:.0015,bevelSize:.0012,bevelSegments:2,curveSegments:8}),dark,x-.01,y,m.z);hood.rotation.y=Math.PI/2;
          const glass=put(new THREE.PlaneGeometry(.046,.036),new THREE.MeshBasicMaterial({color:'#7fb8ff',transparent:true,opacity:.07,depthWrite:false,side:THREE.DoubleSide}),x+.006,y,m.z);glass.rotation.y=Math.PI/2;glass.castShadow=false;
          put(new THREE.BoxGeometry(.07,.012,.04),dark,x,y-.029,m.z);put(new THREE.BoxGeometry(.04,.016,.024),dark,x,y-.041,m.z);
          dot(.0017,x+.004,y);api.sight.y=y}
        api.sight.z=m.z;api.eye=true}
      if(!api.eye&&list.includes('reflex')&&base(key)!=='sniper'){const top=sightY,x=api.sight.x,ring=put(new THREE.TorusGeometry(.024,.005,10,28),dark,x,top+.03,m.z);ring.rotation.y=Math.PI/2;put(new THREE.BoxGeometry(.06,.012,.036),dark,x,top+.002,m.z);put(new THREE.SphereGeometry(.0024,8,6),new THREE.MeshBasicMaterial({color:new THREE.Color('#ff3b30').multiplyScalar(5)}),x+.002,top+.03,m.z);api.sight.y=top+.03}
      if(list.includes('heavystock')){put(new THREE.BoxGeometry(.09,.075,.034),dark,rear-.03,mid.y-.012,m.z);put(new THREE.BoxGeometry(.016,.1,.042),brass,rear-.08,mid.y-.016,m.z)}
      if(list.includes('tape'))for(const d of[0,.022,.044])put(new THREE.BoxGeometry(.012,.05,.046),new THREE.MeshStandardMaterial({color:'#ff7a1a',roughness:.85}),mid.x-L*.16+d,mid.y-.06,m.z,-.25);
      const mag=parts.mag;if(mag){mag.scale.y=list.includes('extmag')?1.35:1}
      if(list.includes('quickmag'))put(new THREE.BoxGeometry(.05,.012,.05),new THREE.MeshStandardMaterial({color:'#ff7a1a',emissive:'#ff7a1a',emissiveIntensity:1.6,roughness:.4}),mid.x+L*.05,mid.y-.07,m.z);
    },
    heat(v){u.cHeat.value=Math.min(1.6,u.cHeat.value+v)},
    // A reactive finish stays charged while a streak lasts.
    level(n){api.charge=camo.reactive?Math.min(1,n*.2):0},
    tick(t,dt){root.updateWorldMatrix(true,false);u.cInv.value.copy(root.matrixWorld).invert();u.cTime.value=t;u.cHeat.value=Math.max(api.charge||0,u.cHeat.value*Math.exp(-dt*(camo.reactive?1.1:3)));if(dust.visible){for(let i=0;i<(camo.motes||0);i++){const a=t*(1+i%5*.35)+i*2.4,x=((i*.37+t*(camo.mode>=8?.22:.1))%1-.5)*g.length+mid.x,r=.055+.03*Math.sin(i+t*2)+u.cHeat.value*.04;pts[i*3]=x;pts[i*3+1]=mid.y+Math.sin(a)*r;pts[i*3+2]=mid.z+Math.cos(a)*r}geo.attributes.position.needsUpdate=true}
      if(parts.spin)parts.spin.rotation.x+=dt*(2+u.cHeat.value*18)}};
  return api;
}
