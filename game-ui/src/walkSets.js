// The sets on the sound stage, and everything a script can put on them.
// A set is built around 0,0,0: the floor is y=0, the camera looks from +z towards the back wall.
import * as THREE from 'three';
import {kit,piece} from './walkKit.js';

// The shape calls hand the kit back, so pieces can be listed one after another.
const chain=k=>{for(const n of['box','flat','cyl','ball','ring','cone']){const f=k[n];k[n]=(...a)=>{f(...a);return k}}return k};
const INK='#241a4d',GOLD='#ffc83d',PAPER='#fff3dc';
export const SET_PROPS=['bananas','basket','mug','cake','duck','balloon','football','broom','pillow','teddy','alarm','vending','bed','lamp','pot','fern','shrub2','gazania','streetlamp','bench','bins','washer','washer2','jug','apple','lemon','croissant','books','sofa','crate','crate2','chalkboard','cinecam','floodlights','treewood','dandelion','sunflower','pouffe','teaset'];

const pane=(k,x,y,z,w=2,h=1.5,sky='#bfe6ff')=>{
  k.with({tex:'plank',rough:.5}).box(PAPER,w+.24,h+.24,.14,x,y,z,0,.03);
  k.flat(sky,w,h,.04,x,y,z+.08,0,true);
  k.with({rough:.4}).box(PAPER,.07,h,.06,x,y,z+.12,0,.01).box(PAPER,w,.07,.06,x,y,z+.12,0,.01);
};
export const car=(k,x,z,body,ry=0)=>{
  k.at(x,0,z,ry);
  k.with({tex:'paint',rough:.22,metal:.35}).box(body,2.6,.6,1.3,0,.62,0,0,.24).box(body,1.5,.55,1.22,-.15,1.1,0,0,.22);
  k.with({rough:.08,metal:.6}).box('#203047',1.36,.38,1.25,-.15,1.14,0,0,.14);
  for(const sx of[-.85,.85])for(const sz of[-.64,.64]){k.with({rough:.9}).cyl('#161320',.31,.31,.22,sx,.31,sz,Math.PI/2,0,32);k.with({tex:'metal',rough:.3,metal:.8}).cyl('#c9ccd6',.16,.16,.24,sx,.31,sz,Math.PI/2,0,24)}
  k.flat('#fff3b0',.04,.14,.28,1.31,.68,.4,0,true).flat('#fff3b0',.04,.14,.28,1.31,.68,-.4,0,true).flat('#ff4a3d',.04,.12,.26,-1.31,.68,.4,0,true).flat('#ff4a3d',.04,.12,.26,-1.31,.68,-.4,0,true);
  k.home();
};

// ---- the pieces a place is made of. Each is its own object, so it can spring up or be swept away ----
const counter=k=>{for(let i=-1;i<=1;i++){k.with({tex:'paint',rough:.35}).box('#3f8f86',.86,.86,.8,i*.9,.43,0,0,.04).box('#4aa197',.74,.62,.06,i*.9,.44,.42,0,.03);k.with({metal:.8,rough:.25}).cyl(GOLD,.025,.025,.3,i*.9,.72,.47,0,Math.PI/2,12)}
  k.with({tex:'deck',rough:.3}).box('#b98455',2.86,.1,.92,0,.9,0,0,.02)};
const window_=k=>{for(const x of[-.9,.9])k.with({tex:'plank',rough:.5}).box('#8a5a34',.1,3,.1,x,1.5,0,0,.02);pane(k,0,2.5,0,1.9,1.4)};
const shelves=k=>{k.with({tex:'plank',rough:.5}).box('#56361f',2.6,2.8,.4,0,1.4,-.1,0,.04);const tones=['#d8574a','#4f86c6','#f2b544','#5aa574','#a56bc0','#e8e0d0'];
  for(let r=0;r<3;r++){k.with({tex:'deck',rough:.4}).box('#9b6236',2.5,.08,.5,0,.5+r*.85,.12,0,.02);for(let i=0;i<7;i++){const c=tones[(i*5+r*2)%6],h=.3+((i+r)%3)*.1;k.with({rough:.35}).cyl(c,.13,.13,h,-1.02+i*.34,.54+h/2+r*.85,.14,0,0,20).cyl(PAPER,.07,.07,.05,-1.02+i*.34,.57+h+r*.85,.14,0,0,16)}}};
const till=k=>{k.with({tex:'paint',rough:.3}).box('#c2403c',2,1.05,.9,0,.52,0,0,.08);k.with({tex:'deck',rough:.35}).box('#7d4a24',2.16,.12,1.05,0,1.1,0,0,.03);k.with({tex:'metal',rough:.35,metal:.7}).box('#b9bfc9',.6,.3,.46,.5,1.31,0,0,.05);k.flat('#8dffc1',.34,.18,.03,.5,1.62,-.02,0,true)};
const house=c=>k=>{k.with({tex:'brick',rough:.9}).box(c,2.6,3.6,1,0,1.8,0,0,.05);k.with({tex:'roof',rough:.8}).box('#4a3b45',2.9,.3,1.3,0,3.75,0,0,.08).box('#4a3b45',2.2,.5,1,0,4.1,0,0,.2);
  k.with({tex:'plank',rough:.45}).box('#2f5d8a',.75,1.6,.12,-.65,.8,.54,0,.04);k.with({metal:.9,rough:.2}).ball(GOLD,.05,-.4,.8,.64);pane(k,.55,1.2,.5,.8,.8,'#ffe6a8');pane(k,-.6,2.75,.5,.7,.8);pane(k,.6,2.75,.5,.7,.8)};
const fence=k=>{for(let i=-2;i<=2;i++){k.with({tex:'plank',rough:.8}).box('#9a6b43',.14,1,.14,i*.8,.5,0,0,.03);if(i<2){k.box('#a8774b',.8,.12,.08,i*.8+.4,.78,0,0,.02);k.box('#a8774b',.8,.12,.08,i*.8+.4,.44,0,0,.02)}}};
const pine=k=>{k.with({tex:'bark',rough:1}).cyl('#7a5233',.14,.2,.9,0,.45,0);k.with({tex:'grass',rough:1,wind:.4}).ball('#5d9a3c',.9,0,1.7,0,1,1.1,1).ball('#6aad45',.6,.4,2.4,.1).ball('#52893a',.55,-.5,2.1,-.1)};
const parked=c=>k=>car(k,0,0,c,Math.PI/2);
const sign=(c,text)=>k=>{for(const x of[-1,1])k.with({tex:'metal',metal:.7,rough:.35}).cyl('#8b93a5',.05,.05,2.6,x,1.3,0);k.with({tex:'paint',rough:.35}).box('#23264a',2.4,.9,.14,0,2.6,0,0,.06);
  for(let r=0;r<3;r++){k.flat(c,1.3,.1,.02,-.3,2.86-r*.25,.08,0,true);k.flat(r?'#7cff9b':'#ff5a5f',.35,.1,.02,.8,2.86-r*.25,.08,0,true)}};
const seats=k=>{for(let i=-1;i<=1;i++){k.with({tex:'velvet',rough:.95}).box('#3d57a8',.72,.2,.7,i*.8,.55,0,0,.08).box('#3d57a8',.72,1,.2,i*.8,1.1,-.32,0,.09);k.with({metal:.8,rough:.3}).box('#8b93a5',.6,.46,.4,i*.8,.23,0,0,.04)}};
const wardrobe=k=>{k.with({tex:'plank',rough:.4}).box('#7a4a2a',1.6,2.7,.7,0,1.35,0,0,.08);k.box('#5c351c',.04,2.5,.06,0,1.35,.36,0,0);for(const s of[-.13,.13])k.with({metal:.9,rough:.2}).ball(GOLD,.05,s,1.35,.4)};
const line=k=>{for(const x of[-1.7,1.7])k.with({tex:'plank',rough:.6}).box('#9a6b43',.1,2.5,.1,x,1.25,0,0,.02);k.with({metal:.6,rough:.3}).cyl('#c3c9d4',.015,.015,3.4,0,2.4,0,0,Math.PI/2);
  ['#e8574a','#f2c94c','#4f86c6','#f5f0e6'].forEach((c,i)=>k.with({tex:'towel',rough:1}).box(c,.6,.85,.05,-1.15+i*.76,1.95,0,0,.02,(i%2?1:-1)*.05))};
const console_=k=>{k.with({tex:'metal',metal:.4,rough:.5}).box('#2a2e3a',3,.9,.8,0,.45,0,0,.18);for(let i=0;i<12;i++){const x=-1.25+(i%6)*.5,y=.94,z=-.14+Math.floor(i/6)*.3;k.with({metal:.6,rough:.3}).cyl('#c9ccd6',.11,.11,.06,x,y,z,0,0,20);k.flat(['#7cff9b','#ffd21f','#63d7ff'][i%3],.11,.02,.03,x,y+.04,z,(i%5)*.5,true)}};
const plane=k=>{k.with({tex:'paint',rough:.2,metal:.4}).cyl('#f2f4f8',.65,.65,4.6,0,1.5,0,0,Math.PI/2,36).ball('#f2f4f8',.65,2.3,1.5,0,1.6,1,1).cone('#f2f4f8',.65,1.6,-3.1,1.5,0,0,Math.PI/2,36);
  k.box('#d8453c',1.1,1.4,.12,-2.9,2.5,0,0,.04,-.35).box('#dfe4ec',1.2,.12,4,.3,1.3,0,0,.05);for(let i=0;i<6;i++)k.flat('#3a78c9',.22,.26,.02,-1.3+i*.55,1.65,.65);for(const x of[-.8,1.6])k.with({rough:.9}).cyl('#161320',.28,.28,.2,x,.28,.4,Math.PI/2,0,28)};
const belt=k=>{k.with({tex:'metal',metal:.6,rough:.35}).box('#8b93a5',4,.55,1.1,0,.28,0,0,.26);k.with({tex:'paint',rough:.8}).box('#23232e',3.8,.05,.92,0,.58,0,0,.02);['#d8453c','#3a78c9','#5aa574'].forEach((c,i)=>k.with({tex:'paint',rough:.35}).box(c,.75,.5,.36,-1.2+i*1.2,.86,0,.2,.12))};

// Each place: the two colours of the studio backdrop, the floor that unrolls, and the pieces that stand on it.
// A piece is [builder or model name, x, z, turn, height].
export const PLACES={
  kitchen:{sky:['#fbe7c2','#f4cf9a'],floor:['tile','#e9dcc8'],bits:[[counter,.6,-2.8],['teaset',.2,-2.8,0,.34,.96],['jug',1.4,-2.8,0,.4,.96],[window_,-2.3,-3.2],['pot',3,-2,0,.6]]},
  street:{sky:['#8fd3f4','#cfeaf6'],floor:['pave','#c9b8a6'],bits:[[house('#b4553f'),-2.9,-3.8,.15],[house('#6f8a7a'),0,-4.4],[house('#c98b4a'),2.9,-3.8,-.15],['streetlamp',-2.3,-1.6,0,3.2],['bins',2.9,-2,-.4,1]]},
  shop:{sky:['#c8dcf5','#9fbbe6'],floor:['plank','#b57a48'],bits:[[shelves,-2.2,-3,.2],[shelves,.7,-3.3],[till,2.6,-1.8,-.4],['crate',-3,-1.2,.3,.7],['basket',-2.4,-.4,0,.45]]},
  bedroom:{sky:['#33407f','#5b62a8'],floor:['knit','#a98ac0'],bits:[['bed',-2,-2.6,.25,1],['lamp',0,-3,0,1.5],[wardrobe,2.4,-3.1,-.25],['books',2.6,-1.4,0,.5]]},
  field:{sky:['#79c8f5','#d9f2ff'],floor:['grass','#7cbc4c'],bits:[[pine,-2.8,-3.4],[fence,-.6,-3.6],[fence,2.9,-3.4,-.25],[pine,3.4,-2,0],['sunflower',-2.4,-2,0,1.4],['gazania',2.2,-2.4,0,.5],['fern',1,-3,0,.6]]},
  parking:{sky:['#a9cfe8','#e3eef5'],floor:['asphalt','#6a6972'],bits:[[parked('#d8453c'),-3,-3],[parked('#3a78c9'),.2,-3.4],[parked('#f0b63a'),3.2,-3],['streetlamp',-1.4,-2.6,0,3.4]]},
  station:{sky:['#8a6fd0','#c3aef0'],floor:['parquet','#c98f5e'],bits:[[sign('#ffd21f'),-2.2,-3.2,.2],[seats,1.4,-2.8],['pot',3.3,-2.4,0,.7],['crate',-3,-1.2,.3,.7]]},
  portrait:{sky:['#f4f2ee','#dcd8d2'],floor:['parquet','#c9a074'],bits:[['pot',-2.6,-2.6,0,.6]]},
  laundry:{sky:['#bfe8e0','#e6f7f3'],floor:['tile','#cfe3ee'],bits:[['washer2',-2.4,-2.8,.2,1.4],['washer',-.9,-3,0,1.4],[line,1.9,-3,-.2],['basket',3,-1.4,0,.55],['broom',-3.4,-2,0,1.7]]},
  aircraft_cabin:{sky:['#dfe7f3','#b9c8e2'],floor:['velvet','#3a4a80'],bits:[[seats,-2,-2.4,.3],[seats,1.6,-3],[window_,-.2,-3.8]]},
  cockpit:{sky:['#5aaee8','#bfe4ff'],floor:['metal','#545b6e'],bits:[[console_,-1.6,-2.4,.3],[console_,1.7,-2.8,-.3]]},
  runway:{sky:['#7cc4f2','#e4f4ff'],floor:['asphalt','#5f5e68'],bits:[[plane,0,-4.2,-.12],['crate',-3,-1.6,.3,.7]]},
  terminal:{sky:['#d6e2f2','#b4c6e4'],floor:['tile','#d7dbe2'],bits:[[sign('#ffd21f'),-2.2,-3.2,.2],[seats,1.6,-3],['pot',-3.2,-1.6,0,.7]]},
  baggage_claim:{sky:['#c3cde0','#e8ecf4'],floor:['tile','#c9ced8'],bits:[[belt,-1,-3],[sign('#ffd21f'),2.8,-2.6,-.35]]},
};
export const FLOOR={w:9.6,d:8.4};

export function buildPlace(name){
  const def=PLACES[name]||PLACES.station;
  const bits=def.bits.map(([what,x,z,turn=0,h,y=0])=>{const g=new THREE.Group(),k=chain(kit());if(typeof what==='string')k.prop(what,0,0,0,{h});else what(k);k.finish(g);g.position.set(x,y,z);g.rotation.y=turn;return{g,x,y,z,turn}});
  return{bits,sky:def.sky,floor:def.floor};
}

// ---- things a script can put in someone's hands or on a table ----
// Built around 0,0,0 sitting on y=0, about `s` metres big.
const P={
  blanket:k=>{k.with({tex:'knit',rough:1}).box('#d8574a',1.5,.34,1.3,0,.17,0,0,.16);k.box('#f5f0e6',1.5,.1,.26,0,.36,-.52,0,.05)},
  cloud_rain:k=>{for(const[x,y,r]of[[0,0,.4],[.42,-.05,.3],[-.42,-.07,.3],[.14,.18,.32],[-.2,.14,.28]])k.with({tex:'boucle',rough:1}).ball('#7b819c',r,x,y+.4,0)},
  coin:k=>{k.with({tex:'metal',metal:.95,rough:.2}).cyl(GOLD,.11,.11,.03,0,0,0,Math.PI/2,0,24)},
  note:k=>{k.with({tex:'paint',rough:.85}).box('#6fae7a',.3,.15,.01,0,0,0,0,.004);k.flat(PAPER,.08,.08,.002,0,0,.007)},
  bit:k=>{k.with({tex:'paint',rough:.5}).box('#ff8a3d',.14,.14,.14,0,0,0,0,.03)},
  drop:k=>{k.with({rough:.1,metal:.2}).ball('#4fb6ff',.05,0,0,0,.7,1.4,.7,false,10)},
  star:k=>{k.with({metal:.6,rough:.25}).cyl(GOLD,.12,.12,.04,0,0,0,Math.PI/2,0,5)},
  puff:k=>{k.with({tex:'boucle',rough:1}).ball('#ffffff',.14,0,0,0,1,1,1,false,12)},
  stand:k=>{k.with({tex:'deck',rough:.4}).cyl('#9b6236',.42,.42,.08,0,.62,0,0,0,40);k.with({tex:'plank',rough:.5}).cyl('#6f4526',.07,.09,.56,0,.3,0).cyl('#6f4526',.28,.32,.06,0,.03,0,0,0,32)},
  parcel:k=>{k.with({tex:'paint',rough:.95}).box('#b98a54',.6,.42,.46,0,.21,0,0,.02).flat('#d9c7a0',.62,.02,.1,0,.43,0).flat('#d9c7a0',.1,.43,.02,0,.21,.232)},
  clipboard:k=>{k.with({tex:'plank',rough:.5}).box('#8a5a34',.42,.58,.04,0,.3,0,0,.02).flat(PAPER,.34,.46,.01,0,.27,.026);k.with({metal:.9,rough:.2}).box('#aab4c0',.18,.07,.06,0,.57,.02,0,.01);for(let i=0;i<5;i++)k.flat(INK,.22,.015,.002,0,.4-i*.07,.033)},
  receipt:k=>{k.with({rough:.8}).box(PAPER,.24,.86,.012,0,.44,0,0,0);for(let i=0;i<10;i++)k.flat(INK,.1+(i%3)*.04,.014,.002,0,.8-i*.075,.008)},
  bell:k=>{k.with({tex:'plank',rough:.5}).cyl('#6f4526',.24,.26,.07,0,.035,0);k.with({tex:'metal',metal:.9,rough:.2}).ball(GOLD,.2,0,.09,0,1,.75,1).cyl(GOLD,.03,.03,.08,0,.27,0).ball(GOLD,.05,0,.32,0)},
  clock:k=>{k.with({tex:'metal',metal:.5,rough:.3}).cyl('#c2403c',.3,.3,.14,0,.33,0,Math.PI/2,0,40);k.with({rough:.4}).cyl(PAPER,.25,.25,.15,0,.33,.005,Math.PI/2,0,40);k.flat(INK,.025,.18,.02,0,.41,.09).flat(INK,.13,.025,.02,.05,.33,.09);for(const x of[-.2,.2])k.with({metal:.9,rough:.2}).ball(GOLD,.09,x,.62,0)},
  lemon:k=>{k.with({tex:'paint',rough:.6}).ball('#f6d33c',.2,0,.18,0,1.25,.9,.95);k.ball('#e8c22f',.05,.26,.18,0)},
  onion:k=>{k.with({tex:'paint',rough:.45}).ball('#b77a3f',.23,0,.2,0,1,.88,1).cone('#d9b27a',.06,.16,0,.43,0)},
  carrot:k=>{k.with({tex:'paint',rough:.7}).cone('#ef7d22',.13,.62,0,.14,0,0,Math.PI/2,24);for(let i=-1;i<2;i++)k.cone('#4f9a3a',.04,.24,.42,.17+i*.05,i*.04,0,-Math.PI/2+i*.4,8)},
  price_tag:k=>{k.with({tex:'paint',rough:.8}).box('#f2c94c',.46,.3,.03,0,.16,0,0,.04);k.ring(INK,.035,.01,-.16,.16,.02,0);k.flat(INK,.2,.05,.004,.06,.16,.018)},
  checkout:k=>{k.with({tex:'paint',rough:.3,metal:.2}).box('#d9dde5',1.1,.9,.7,0,.45,0,0,.08).box('#30284f',.46,.62,.14,.2,1.24,-.16,0,.05);k.flat('#63d7ff',.36,.44,.02,.2,1.28,-.08,0,true);k.with({metal:.8,rough:.25}).box('#aab4c0',.6,.05,.5,-.2,.93,.02,0,.01);k.flat('#ff4a3d',.3,.015,.02,-.2,.96,.1,0,true)},
  trolley:k=>{k.with({tex:'metal',metal:.85,rough:.25});for(let i=0;i<6;i++){k.cyl('#c9ccd6',.012,.012,.5,-.4+i*.16,.72,.28).cyl('#c9ccd6',.012,.012,.5,-.4+i*.16,.72,-.28)}for(const y of[.48,.97])for(const z of[-.28,.28])k.cyl('#c9ccd6',.018,.018,.86,0,y,z,0,Math.PI/2);for(const x of[-.43,.43])for(const y of[.48,.97])k.cyl('#c9ccd6',.018,.018,.56,x,y,0,Math.PI/2);k.with({rough:.5}).cyl('#d8453c',.03,.03,.62,-.52,1.08,0,Math.PI/2);for(const x of[-.36,.36])for(const z of[-.24,.24]){k.cyl('#aab4c0',.018,.018,.34,x,.3,z);k.with({rough:.9}).cyl('#161320',.09,.09,.06,x,.09,z,Math.PI/2)}},
  door:k=>{k.with({tex:'plank',rough:.5}).box(PAPER,1.32,2.42,.12,0,1.21,-.03,0,.03).box('#2f6b8a',1.1,2.26,.14,0,1.15,0,0,.04);for(const y of[.6,1.6])k.box('#28607c',.8,.7,.05,0,y,.08,0,.04);k.with({metal:.9,rough:.2}).ball(GOLD,.07,.4,1.12,.14)},
  umbrella:k=>{k.with({tex:'denim',rough:.7}).cone('#d8453c',.72,.34,0,1.5,0,0,0,10);k.with({metal:.8,rough:.3}).cyl('#aab4c0',.02,.02,1.4,0,.75,0).ring(GOLD,.09,.025,.09,.08,0,0)},
  warning_cone:k=>{k.with({tex:'paint',rough:.5}).box('#ef6c1f',.5,.07,.5,0,.035,0,0,.02).cone('#ef6c1f',.2,.74,0,.44,0);k.cyl(PAPER,.105,.135,.12,0,.4,0)},
  cloud:k=>{for(const[x,y,r]of[[0,0,.34],[.34,-.05,.26],[-.34,-.06,.25],[.12,.16,.27],[-.16,.12,.24]])k.with({tex:'boucle',rough:1}).ball('#ffffff',r,x,2.2+y,0)},
  storm_cloud:k=>{for(const[x,y,r]of[[0,0,.34],[.34,-.05,.26],[-.34,-.06,.25],[.12,.16,.27],[-.16,.12,.24]])k.with({tex:'boucle',rough:1}).ball('#6a6f86',r,x,2.2+y,0);k.cone('#ffd84d',.09,.5,0,1.62,0,Math.PI,.3,4);k.cone('#ffd84d',.07,.36,.12,1.28,0,Math.PI,-.3,4)},
  fridge:k=>{k.with({tex:'paint',rough:.22,metal:.35}).box('#e9eef2',.9,1.9,.75,0,.95,0,0,.12).box('#dbe3ea',.86,.04,.77,0,1.3,0,0,.01);k.with({metal:.9,rough:.2}).cyl('#aab4c0',.03,.03,.5,.32,1.6,.41).cyl('#aab4c0',.03,.03,.6,.32,.85,.41)},
  milk:k=>{k.with({rough:.3}).box('#f6f8fb',.3,.5,.3,0,.25,0,0,.07).cyl('#f6f8fb',.07,.1,.12,0,.55,0).cyl('#2f7fd1',.075,.075,.06,0,.64,0);k.flat('#2f7fd1',.28,.14,.01,0,.24,.155)},
  sandwich:k=>{for(const[y,c,t]of[[.05,'#d9a35c','bread'],[.12,'#6fae45','grass'],[.17,'#e8b93a','paint'],[.21,'#d8574a','paint'],[.28,'#d9a35c','bread']])k.with({tex:t,rough:.85}).box(c,.46,t==='bread'?.1:.045,.46,0,y,0,0,.04)},
  crisps:k=>{k.with({tex:'paint',rough:.18,metal:.5}).box('#c2307a',.38,.52,.18,0,.27,0,0,.09);k.flat('#ffd84d',.26,.2,.01,0,.28,.095);for(const y of[.02,.54])k.flat('#a8265f',.36,.04,.04,0,y,0)},
  glue_stick:k=>{k.with({rough:.3}).cyl('#f2c94c',.09,.09,.36,0,.18,0).cyl('#d8453c',.095,.095,.09,0,.4,0).cyl(PAPER,.095,.095,.14,0,.18,0)},
  kettle:k=>{k.with({tex:'metal',metal:.85,rough:.2}).cyl('#c9ccd6',.2,.27,.36,0,.18,0,0,0,40).ball('#c9ccd6',.2,0,.36,0,1,.45,1).cyl('#c9ccd6',.03,.055,.28,.3,.28,0,0,-.8);k.with({rough:.4}).ring(INK,.15,.03,0,.5,0,0).ball(INK,.04,0,.47,0)},
  bone:k=>{k.with({tex:'paint',rough:.7}).cyl('#efe3c8',.07,.07,.44,0,.12,0,0,Math.PI/2);for(const x of[-.23,.23])for(const y of[.07,.18])k.ball('#efe3c8',.085,x,y,0)},
  biscuit:k=>{k.with({tex:'bread',rough:.95}).cyl('#c98f4e',.24,.24,.07,0,.035,0,0,0,32);for(let i=0;i<6;i++)k.ball('#4a2a17',.032,Math.cos(i*1.1)*.13,.075,Math.sin(i*1.7)*.13,1,.6,1)},
  sock:k=>{k.with({tex:'knit',rough:1}).cyl('#e8574a',.11,.12,.42,0,.34,0).ball('#e8574a',.13,.08,.11,0,1.7,.85,1).cyl(PAPER,.117,.117,.08,0,.54,0)},
  hat:k=>{k.with({tex:'velvet',rough:.9}).cyl('#2f2a4f',.44,.44,.04,0,.02,0,0,0,40).cyl('#2f2a4f',.25,.27,.34,0,.2,0,0,0,40).cyl('#d8453c',.272,.276,.07,0,.08,0,0,0,40)},
  crown:k=>{k.with({tex:'metal',metal:.95,rough:.18}).cyl(GOLD,.27,.27,.16,0,.08,0,0,0,40);for(let i=0;i<7;i++){const a=i*.897;k.cone(GOLD,.07,.2,Math.cos(a)*.25,.25,Math.sin(a)*.25);k.with({rough:.1,metal:.4}).ball(['#e8404a','#3a9bd9'][i%2],.035,Math.cos(a)*.275,.09,Math.sin(a)*.275)}},
  flowers:k=>{k.with({tex:'paint',rough:.25}).cyl('#5b7fd1',.12,.16,.3,0,.15,0);for(let i=0;i<7;i++){const x=Math.cos(i*2.4)*(.05+i*.022),z=Math.sin(i*2.4)*.1,y=.5+(i%3)*.08;k.with({rough:.9}).cyl('#4f9a3a',.012,.012,y-.24,x*.6,(y+.2)/2,z*.6,0,-x);k.ball(['#ff5a8a','#ffd84d','#b085ff','#ff9a3c'][i%4],.075,x,y,z,1,.6,1).ball(GOLD,.03,x,y+.04,z)}},
  chair:k=>{k.with({tex:'plank',rough:.5}).box('#9b6236',.56,.08,.56,0,.5,0,0,.02).box('#9b6236',.56,.62,.07,0,.9,-.25,0,.03);for(const x of[-.23,.23])for(const z of[-.23,.23])k.box('#6f4526',.07,.5,.07,x,.25,z,0,.01)},
  tv:k=>{k.with({tex:'paint',rough:.3,metal:.3}).box('#23232e',1.1,.7,.12,0,.5,0,0,.05).box('#23232e',.4,.05,.3,0,.03,0,0,.02).box('#23232e',.08,.14,.08,0,.1,0,0,.01);k.flat('#5cc8ff',1,.6,.01,0,.5,.065,0,true).flat('#a6e4ff',.3,.5,.002,-.2,.5,.072,0,true,0,.5)},
  spade:k=>{k.with({tex:'plank',rough:.6}).cyl('#9b6236',.03,.03,.9,0,.72,0).ring('#9b6236',.08,.025,0,1.22,0,0);k.with({tex:'metal',metal:.8,rough:.35}).box('#8b93a5',.28,.34,.04,0,.17,0,0,.02)},
  trophy:k=>{k.with({tex:'plank',rough:.4}).box('#3a2415',.34,.12,.34,0,.06,0,0,.03);k.with({tex:'metal',metal:.95,rough:.15}).cyl(GOLD,.04,.07,.2,0,.22,0).cyl(GOLD,.22,.09,.3,0,.46,0,0,0,40);for(const s of[-1,1])k.ring(GOLD,.1,.022,s*.23,.48,0,0)},
  guitar:k=>{k.with({tex:'deck',rough:.25}).cyl('#c9782f',.3,.3,.12,0,.32,0,Math.PI/2,0,40).cyl('#c9782f',.22,.22,.119,0,.66,0,Math.PI/2,0,40);k.with({rough:.6}).cyl('#23150c',.09,.09,.13,0,.42,0,Math.PI/2,0,32);k.with({tex:'plank',rough:.5}).box('#5c351c',.09,.6,.06,0,1.1,.03,0,.01).box('#3a2415',.16,.18,.07,0,1.47,.03,0,.02);for(const x of[-.025,0,.025])k.flat('#d9dde5',.004,1.16,.002,x,.86,.068)},
  scarf:k=>{for(let i=0;i<9;i++)k.with({tex:'knit',rough:1}).box(i%2?'#e8574a':PAPER,.2,.1,.08,-.36+i*.09,.36+Math.sin(i*.9)*.06,0,0,.03,.2);for(const x of[-.4,.42])k.box('#e8574a',.14,.36,.07,x,.18,0,0,.03)},
  soup:k=>{k.with({tex:'paint',rough:.25}).cyl('#e8eef5',.3,.18,.18,0,.09,0,0,0,40);k.with({rough:.15}).cyl('#d9662a',.27,.27,.02,0,.18,0,0,0,40);for(let i=0;i<5;i++)k.ball('#5aa574',.025,Math.cos(i*2)*.14,.195,Math.sin(i*2)*.12,1,.5,1)},
  bike:k=>{for(const x of[-.55,.55]){k.with({rough:.9}).ring('#161320',.36,.05,x,.4,0,0);k.with({metal:.9,rough:.2}).ring('#c9ccd6',.3,.015,x,.4,0,0);for(let i=0;i<6;i++)k.cyl('#c9ccd6',.006,.006,.6,x,.4,0,0,i*.524)}k.with({tex:'paint',rough:.25,metal:.5}).cyl('#d8453c',.035,.035,.66,-.28,.62,0,0,-.7).cyl('#d8453c',.035,.035,.72,.15,.6,0,0,.75).cyl('#d8453c',.035,.035,.62,0,.8,0,0,Math.PI/2).cyl('#d8453c',.03,.03,.62,.46,.68,0,0,.28);k.with({tex:'denim',rough:.6}).box(INK,.3,.07,.14,-.34,.92,0,0,.03);k.cyl(INK,.025,.025,.4,.37,.99,0,Math.PI/2)},
  pizza:k=>{k.with({tex:'bread',rough:.9}).cyl('#d9a35c',.46,.46,.07,0,.035,0,0,0,48);k.with({rough:.5}).cyl('#e8b93a',.4,.4,.02,0,.075,0,0,0,48);for(let i=0;i<9;i++)k.cyl('#b8372c',.06,.06,.02,Math.cos(i*2.4)*(.1+i*.03),.092,Math.sin(i*2.4)*(.1+i*.03),0,0,20)},
  toaster:k=>{k.with({tex:'metal',metal:.85,rough:.22}).box('#c9ccd6',.62,.38,.32,0,.21,0,0,.12);k.flat('#23232e',.44,.02,.07,0,.405,.05).flat('#23232e',.44,.02,.07,0,.405,-.08);k.with({tex:'bread',rough:.95}).box('#d9a35c',.36,.2,.05,0,.47,.05,0,.04);k.with({rough:.4}).box(INK,.05,.09,.1,.33,.28,0,0,.01)},
  bread:k=>{k.with({tex:'bread',rough:.95}).box('#c98f4e',.6,.3,.32,0,.15,0,0,.13);for(const x of[-.15,.02,.19])k.flat('#a86f35',.04,.02,.24,x,.3,0,.4)},
  bank_card:k=>{k.with({rough:.2,metal:.4}).box('#3a2f9b',.56,.36,.02,0,.19,0,0,.008);k.with({metal:.9,rough:.2}).box(GOLD,.09,.07,.025,-.16,.24,0,0,.008);for(let i=0;i<4;i++)k.flat(PAPER,.09,.022,.002,-.18+i*.12,.13,.013)},
  phone:k=>{k.with({tex:'metal',metal:.7,rough:.25}).box('#23232e',.28,.56,.05,0,.29,0,0,.04);k.flat('#5cc8ff',.23,.48,.004,0,.29,.028,0,true);for(let i=0;i<9;i++)k.flat(['#ff5a8a','#ffd84d','#7cf29a'][i%3],.045,.045,.002,-.06+(i%3)*.06,.44-Math.floor(i/3)*.08,.032,0,true)},
  tablet:k=>{k.with({tex:'metal',metal:.7,rough:.25}).box('#aab4c0',.56,.74,.04,0,.38,0,0,.04);k.flat('#5cc8ff',.48,.64,.004,0,.38,.023,0,true)},
  laptop:k=>{k.with({tex:'metal',metal:.75,rough:.3}).box('#b9bfc9',.72,.04,.5,0,.02,0,0,.012).box('#b9bfc9',.72,.48,.03,0,.27,-.27,0,.012,0,-.2);k.flat('#5cc8ff',.64,.4,.004,0,.27,-.25,0,true,-.2);for(let r=0;r<4;r++)for(let c=0;c<10;c++)k.flat(INK,.045,.006,.04,-.28+c*.062,.043,-.1+r*.07)},
  cash:k=>{for(let i=0;i<5;i++){k.with({tex:'paint',rough:.85}).box('#6fae7a',.56,.028,.28,(i%2)*.02,.015+i*.03,0,(i-2)*.05,.004)}k.flat(PAPER,.1,.155,.29,0,.075,0)},
  keys:k=>{k.with({tex:'metal',metal:.95,rough:.2}).ring('#c9ccd6',.1,.018,0,.4,0,0);for(const[a,c]of[[-.35,GOLD],[.05,'#c9ccd6'],[.45,GOLD]]){k.cyl(c,.018,.018,.28,Math.sin(a)*.22,.22,0,0,a);k.box(c,.07,.03,.03,Math.sin(a)*.34+.03,.1,0,0,.006)}},
  shopping_bag:k=>{k.with({tex:'paint',rough:.9}).box('#d9b27a',.5,.56,.28,0,.28,0,0,.03);for(const z of[-.08,.08])k.ring('#6f4526',.13,.018,0,.58,z,0);k.flat('#d8453c',.3,.2,.004,0,.3,.143)},
  letter:k=>{k.with({rough:.9}).box(PAPER,.58,.38,.02,0,.2,0,0,.004);k.flat('#d9c7a0',.32,.012,.002,-.13,.3,.012,0,false,0,-.55).flat('#d9c7a0',.32,.012,.002,.13,.3,.012,0,false,0,.55).flat('#d8453c',.09,.11,.004,.2,.31,.012)},
  bin:k=>{k.with({tex:'metal',metal:.6,rough:.45}).cyl('#5f6b7c',.34,.28,.82,0,.41,0,0,0,32).cyl('#6d7a8c',.37,.37,.07,0,.86,0,0,0,32).cyl('#6d7a8c',.05,.05,.08,0,.93,0)},
  bus:k=>{k.with({tex:'paint',rough:.25,metal:.3}).box('#d8352f',2.2,1.5,.9,0,.95,0,0,.16);for(const y of[.9,1.38])for(let i=0;i<5;i++){k.with({rough:.08,metal:.6}).box('#203047',.3,.28,.93,-.72+i*.36,y,0,0,.04)}for(const x of[-.72,.72])for(const z of[-.45,.45])k.with({rough:.9}).cyl('#161320',.22,.22,.16,x,.22,z,Math.PI/2,0,28)},
  car:k=>car(k,0,0,'#3a78c9'),
};
// Anything the scripts name that is better as a real scanned model.
const SCANNED={banana:['bananas',.34],basket:['basket',.45],mug:['mug',.3],cake:['cake',.4],duck:['duck',.45],balloon:['balloon',1.5],ball:['football',.4],brush:['broom',1.4],pillow:['pillow',.3],alarm_clock:['alarm',.45],vending_machine:['vending',2.2]};
const SIZE={door:1,checkout:1,trolley:1,fridge:1,bus:1,car:.8,bike:1,bin:1,tv:1,chair:1,umbrella:1,cloud:1,storm_cloud:1,warning_cone:1,guitar:.9,spade:.9};
export const isBig=n=>['door','checkout','trolley','fridge','vending_machine','bus','car','bike','bin','umbrella','cloud','storm_cloud','chair'].includes(n);

// One prop as its own group, ready to be moved about.
export function makeProp(name){
  const g=new THREE.Group();
  if(SCANNED[name]){const[model,h]=SCANNED[name],k=kit();k.prop(model,0,0,0,{h});k.finish(g);return g}
  const build=P[name]||P.parcel,small=piece(k=>build(chain(k)));
  // Hand-sized things are shown a touch larger than life, so they read on a phone.
  if(!SIZE[name])small.scale.setScalar(1.15);
  g.add(small);return g;
}

