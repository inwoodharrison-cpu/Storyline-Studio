// The special melee weapons: what they are, how each one swings and how it shows off when you hold inspect.
import splice from './knives/splice.glb?url';
import hookcut from './knives/hookcut.glb?url';
import clapstick from './knives/clapstick.glb?url';
import nightshoot from './knives/nightshoot.glb?url';
import afterglow from './knives/afterglow.glb?url';

import spliceArt from './knives/splice.webp';
import hookcutArt from './knives/hookcut.webp';
import clapstickArt from './knives/clapstick.webp';
import nightshootArt from './knives/nightshoot.webp';
import afterglowArt from './knives/afterglow.webp';

const{PI,sin,min,max}=Math;
export const KNIVES={
  splice:{name:'Splice',kind:'Butterfly knife',url:splice,art:spliceArt,length:.34,swing:.4,loop:3,say:'Quick stab. Flips open and shut'},
  hookcut:{name:'Hookcut',kind:'Claw knife',url:hookcut,art:hookcutArt,length:.3,swing:.42,loop:2.8,say:'Rising slash. Spins on its ring'},
  clapstick:{name:'Clapstick',kind:'Cleaver',url:clapstick,art:clapstickArt,length:.36,swing:.55,loop:3.2,say:'Heavy chop. Toss, catch and clap'},
  nightshoot:{name:'Night Shoot',kind:'Tanto',url:nightshoot,art:nightshootArt,length:.43,swing:.4,loop:3,say:'Flat slash. Rolls across the hand'},
  afterglow:{name:'Afterglow',kind:'Light blade',url:afterglow,art:afterglowArt,length:.42,swing:.46,loop:3.2,say:'Wide sweep. Switches off and back on'},
};
const ease=(k,a,b)=>{const x=max(0,min(1,(k-a)/(b-a)));return x*x*(3-2*x)};
const arc=(k,a,b)=>sin(ease(k,a,b)*PI);
// Turn a part about a point in the model's own space.
function pivot(o,a,x,y){if(!o)return;o.rotation.z=a;const c=Math.cos(a),s=Math.sin(a);o.position.set(x-(x*c-y*s),y-(x*s+y*c),0)}
function reset(k){for(const n in k.parts){const o=k.parts[n];o.position.copy(k.home[n]);o.rotation.set(0,0,0);o.scale.set(1,1,1)}k.model.rotation.set(0,0,0);k.model.position.set(0,0,0)}

// A pose is where the knife is on screen: [x, y, z, roll about the blade, turn, tilt up].
const SHOW=[.04,-.09,-.4,0,2.5,.4],READY=[.14,-.15,-.38,0,1.95,.7];

// Holding inspect: k goes round 0..1 for as long as you hold the button.
export function inspectPose(knife,k){
  reset(knife);const p=[...SHOW],key=knife.key,parts=knife.parts;
  p[3]=sin(k*PI*2)*.35;p[4]+=sin(k*PI*2)*.2;
  if(key==='splice'){
    pivot(parts.hA,-ease(k,.06,.24)*PI*2,-.004,.0125);pivot(parts.hB,ease(k,.28,.46)*PI*2,-.004,-.0125);
    p[5]+=ease(k,.5,.68)*PI*2;p[1]+=arc(k,.5,.68)*.035;
    pivot(parts.hA,parts.hA.rotation.z-arc(k,.72,.92)*2.6,-.004,.0125);
  }else if(key==='hookcut'){
    const a=-ease(k,.1,.62)*PI*6,x=-.138*knife.k,y=.002*knife.k,c=Math.cos(a),s=Math.sin(a);
    knife.model.rotation.z=a;knife.model.position.set(x-(x*c-y*s),y-(x*s+y*c),0);p[3]+=arc(k,.68,.96)*PI*.9;
  }else if(key==='clapstick'){
    p[1]+=arc(k,.06,.46)*.16;p[5]+=ease(k,.06,.46)*PI*2;p[3]+=arc(k,.06,.46)*.4;
    pivot(parts.clap,ease(k,.56,.7)*.75-ease(k,.76,.79)*.75,.016,.07);p[1]-=arc(k,.78,.86)*.012;
  }else if(key==='nightshoot'){
    p[3]+=ease(k,.08,.4)*PI*4;p[0]+=arc(k,.08,.4)*.08;p[5]+=ease(k,.5,.74)*PI*2;p[1]+=arc(k,.5,.74)*.05;p[3]+=arc(k,.8,.98)*1.4;
  }else{
    const on=1-ease(k,.12,.2)+ease(k,.6,.7),b=parts.beam;if(b){const s=max(.001,min(1,on));b.scale.x=s;b.position.x=.014*(1-s);b.visible=on>.02}
    p[5]+=ease(k,.24,.54)*PI*4;p[1]+=arc(k,.24,.54)*.05;
  }
  return p;
}

// The melee: k goes 0..1 once.
export function swingPose(knife,k){
  reset(knife);const key=knife.key,p=[...READY],h=sin(k*PI),hit=ease(k,.08,.5),back=ease(k,.62,1);
  const go=(to)=>{for(let i=0;i<6;i++)p[i]=READY[i]+(to[0][i]-READY[i])*ease(k,0,.14)*(1-back)+(to[1][i]-to[0][i])*hit*(1-back)};
  if(key==='splice')go([[.18,-.14,-.3,0,1.75,.15],[.02,-.09,-.6,1.2,2.05,.2]]);
  else if(key==='hookcut')go([[.22,-.27,-.4,.2,2.2,-.5],[-.08,.02,-.42,-1,2.3,1.5]]);
  else if(key==='clapstick')go([[.14,.06,-.4,0,2.1,2.1],[.02,-.13,-.47,0,2.2,-.25]]);
  else if(key==='nightshoot')go([[.24,-.05,-.42,1.4,.9,.2],[-.2,-.13,-.42,1.6,2.9,0]]);
  else go([[.26,.03,-.44,1.3,.8,.7],[-.26,-.2,-.44,1.7,3,-.4]]);
  p[2]-=h*.04;return p;
}
