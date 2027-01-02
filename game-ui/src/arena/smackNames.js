// Smack Ops 2 has its own names for everything: nothing film or studio themed carries over.
import {CAMOS,PERKS,ATTACH,LETHAL,TACTICAL,SECOND,CLASSES,GUNS} from './weapons.js';
import {KNIVES} from './knives.js';
import {EMBLEMS,CARDS} from './cards.js';
import {NAMES} from './bots.js';
const call=(list,names)=>{for(const[k,v]of Object.entries(names)){const it=Array.isArray(list)?list.find(x=>x.key===k):list[k];if(it)Object.assign(it,typeof v==='string'?{name:v}:v)}};
let done=false;
export function smackNames(){if(done)return;done=true;
  call(CAMOS,{stock:'Factory',nitrate:'Napalm Burn',gold:'Solid Gold',universe:'Black Ops Universe'});
  call(PERKS.flat(),{stunt:'Lightweight',screen:'Flak Jacket',tint:'Tactical Mask',quick:'Fast Hands',unit:'Scavenger',offcam:'Ghost',longtake:'Extreme Conditioning',steady:'Marksman'});
  call(ATTACH,{});call(LETHAL,{sticky:'Semtex',axe:'Throwing Axe'});call(TACTICAL,{smoke:'Smoke'});
  call(SECOND,{pistol:'M9 Sidearm',shotgun:'R-780'});call(CLASSES,{premiere:'Specialist'});call(GUNS,{premiere:'RPG-V'});
  call(KNIVES,{splice:'Balisong',hookcut:'Karambit',clapstick:{name:'Cleaver',say:'Heavy chop. Toss and catch'},nightshoot:'Tanto',afterglow:'Plasma Blade'});
  call(EMBLEMS,{reel:'Roundel',clapper:'Dog Tag',star:'Gold Star',lens:'Crosshair',bolt:'Lightning',mask:'Twin Skull',crown:'Crown',eye:'Recon'});
  call(CARDS,{strip:'Recruit',curtain:'Deployment',skyline:'Night City',brass:'Brass',sunset:'Dusk Raid',storm:'Storm Front',nova:'Nova',gold:'Commander'});
  NAMES.splice(0,NAMES.length,'Viper','Ghost','Reaper','Havoc','Nomad','Bishop','Ranger','Sable','Mako','Wraith','Breach','Talon');
}
