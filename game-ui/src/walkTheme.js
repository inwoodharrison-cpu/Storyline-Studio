// The one look every building wears: pearl white panels, electric blue light, orange bolts and film reels.
import * as THREE from 'three';
import {piece} from './walkKit.js';

export const PEARL='#f3f1ec',SHADE='#c9ced8',BLUE='#1e7bff',GLOW='#46b4ff',BOLT='#ff7a1a',GLASS='#0d1230';
const FRAMES=['#ff4d9d','#37d6ff','#ffc83d','#5fd47a','#b085ff','#ff7a1a'];

// A wall of separate panels over a dark core, so the joints are real gaps, bolted at the corners, with a strip of light
// along the top and a ribbon of film running along it.
export function panelWall(q,cx,cz,ww,dd,H){
  const alongX=ww>=dd,len=alongX?ww:dd,thick=alongX?dd:ww,n=Math.max(1,Math.round(len/1.5)),step=len/n;
  const box=(c,l,h,t,o,y,off=0,round=.03,glow=false)=>{const x=alongX?cx+o:cx+off,z=alongX?cz+off:cz+o,W=alongX?l:t,D=alongX?t:l;glow?q.flat(c,W,h,D,x,y,z,0,true):q.box(c,W,h,D,x,y,z,0,round)};
  q.with({tex:'metal',rough:.5,metal:.6});box('#5a6486',len,H,thick*.7,0,H/2);
  for(let i=0;i<n;i++){const o=-len/2+step*(i+.5);
    q.with({tex:'paint',rough:.22,metal:.3});box(PEARL,step-.07,H-1.62,thick+.08,o,.92+(H-1.62)/2,0,.09);
    q.with({tex:'metal',rough:.3,metal:.75});box(SHADE,step-.07,.8,thick+.14,o,.44,0,.07);
    q.with({rough:.25,metal:.7});for(const s of[-1,1])for(const u of[-1,1])for(const y of[1.06,H-.86])q.ball(BOLT,.055,alongX?cx+o+u*(step/2-.16):cx+s*(thick/2+.05),y,alongX?cz+s*(thick/2+.05):cz+o+u*(step/2-.16),1,1,1,false,10)}
  q.with({rough:.08,metal:.5});box(GLASS,len,.46,thick+.1,0,H-.42);
  for(let i=0,k=Math.floor(len/.46);i<k;i++){const o=-len/2+.23+i*(len-.46)/Math.max(1,k-1);box(FRAMES[i%6],.26,.24,thick+.13,o,H-.42,0,0,true);for(const y of[H-.24,H-.6])box(PEARL,.09,.05,thick+.12,o,y,0,0,true)}
  box(GLOW,len,.07,thick+.18,0,H-.1,0,0,true);box(GLOW,len,.05,thick+.2,0,.87,0,0,true);
  q.with({tex:'paint',rough:.25,metal:.3});box(PEARL,len+.06,.16,thick+.22,0,H+.02,0,.05);
}

// A film reel standing in the x-y plane, with the film wound on it.
export function reel(k,x,y,z,R,thick=.6){
  k.with({tex:'knit',rough:.55});k.cyl('#241a2e',R*.64,R*.64,thick*.8,x,y,z,Math.PI/2,0,36);
  k.with({rough:.3,metal:.6});for(const r of[.4,.52])k.ring('#6b4a2a',R*r,.015,x,y,z+thick*.41,0,0);
  for(const s of[-1,1]){const fz=z+s*thick/2;
    k.with({tex:'metal',rough:.22,metal:.75});k.ring(PEARL,R,R*.085,x,y,fz,0,0);k.ring(SHADE,R*.86,R*.025,x,y,fz,0,0);
    for(let i=0;i<5;i++){const a=i/5*Math.PI*2;k.box(PEARL,R*.2,R*.82,.09,x+Math.sin(a)*R*.5,y+Math.cos(a)*R*.5,fz,0,.04,-a);k.ball(BOLT,R*.055,x+Math.sin(a)*R*.86,y+Math.cos(a)*R*.86,fz+s*.09,1,1,.6,false,10)}
    k.cyl(PEARL,R*.27,R*.27,.14,x,y,fz,Math.PI/2);k.cyl(BOLT,R*.13,R*.15,.18,x,y,fz+s*.06,Math.PI/2);
    for(let i=0;i<3;i++){const a=i/3*Math.PI*2+.5;k.cyl(GLASS,R*.028,R*.028,.04,x+Math.sin(a)*R*.2,y+Math.cos(a)*R*.2,fz+s*.08,Math.PI/2,0,10)}}
  k.ring(GLOW,R*1.075,.035,x,y,z,0,0,true);
}

// What stands on each roof to say what the place is for. Built round 0,0,0, about 1.6 tall.
const ICONS={
  screening(k){k.with({rough:.25,metal:.6}).box(GLASS,1.3,.75,.8,0,.75,0,0,.16);k.cyl(SHADE,.24,.3,.45,0,.75,.6,Math.PI/2);k.cyl(GLOW,.2,.2,.04,0,.75,.84,Math.PI/2,0,24,true);reel(k,-.35,1.52,0,.42,.2);reel(k,.45,1.45,0,.34,.2);k.cyl(SHADE,.08,.1,.4,0,.18,0)},
  wardrobe(k){k.with({rough:.25,metal:.85});k.ring(BOLT,.16,.035,0,1.72,0,0,0);k.cyl(BOLT,.04,.04,.28,0,1.45,0);for(const s of[-1,1])k.box(BOLT,1.05,.07,.09,s*.48,1.1,0,0,.03,-s*.48);k.box(BOLT,1.9,.07,.09,0,.86,0,0,.03);k.with({tex:'knit',rough:1}).box(BLUE,.9,.8,.16,0,.45,0,0,.12);for(const s of[-1,1])k.box(BLUE,.22,.55,.14,s*.55,.58,0,0,.07,s*.4)},
  cafe(k){k.with({tex:'tile',rough:.18}).cyl(PEARL,.62,.48,1,0,.62,0);k.cyl(BLUE,.6,.57,.3,0,.66,0);k.cyl('#5a3a2a',.55,.55,.04,0,1.13,0);k.ring(PEARL,.3,.08,.72,.68,0,0,0);k.cyl(SHADE,.9,.75,.1,0,.08,0);for(let i=0;i<3;i++)for(let j=0;j<4;j++)k.ball('#ffffff',.08-j*.012,(i-1)*.26+Math.sin(j*1.8+i)*.08,1.32+j*.17,0,1,1,1,true,10)},
  props(k){k.with({rough:.3,metal:.3}).box(GLASS,1.7,1.05,.22,0,.6,0,0,.05);k.box(GLASS,1.7,.24,.24,.06,1.32,0,0,.03,.22);for(let i=0;i<5;i++){k.flat(PEARL,.17,.2,.26,-.62+i*.32,1.2+i*.07,0,0,false,0,.75);k.flat(PEARL,.17,.18,.24,-.62+i*.32,1.02,0,0,false,0,.75)}for(const y of[.4,.68])k.flat(PEARL,1.3,.045,.25,0,y,0,0,true);k.ball(BOLT,.09,-.8,1.18,.1)},
  games(k){k.with({rough:.3,metal:.5}).box(GLASS,1.8,.4,1,0,.25,0,0,.16);k.cyl(SHADE,.07,.07,.9,-.4,.85,0);k.with({rough:.12,metal:.3}).ball(BOLT,.3,-.4,1.36,0);for(const[x,c]of[[.25,GLOW],[.62,'#ff4d9d']])k.cyl(c,.15,.17,.14,x,.52,0,0,0,20,true)},
  post(k){k.with({tex:'paint',rough:.35}).box(PEARL,1.9,1.2,.22,0,.75,0,0,.08);for(const s of[-1,1]){k.flat(BLUE,1.16,.08,.25,s*.47,1.02,0,0,false,0,s*.6);k.flat(SHADE,.95,.05,.24,s*.55,.5,0,0,false,0,-s*.55)}k.with({rough:.2,metal:.6}).cyl(BOLT,.19,.19,.28,0,.72,0,Math.PI/2)},
  shop(k){k.with({tex:'paint',rough:.25,metal:.3}).box(BLUE,1.4,1.2,.6,0,.65,0,0,.12);k.with({rough:.25,metal:.85}).ring(PEARL,.35,.05,0,1.28,0,0,0);k.with({rough:.3}).ball(BOLT,.24,0,.66,.28,1,1,.35)}
};

// The roof: a pearl vault with blue ribs and a film parapet, a great reel turning on top and the building's own emblem.
export function reelRoof(p,lid,w,d,H,kind){
  const W=w+1,D=d+.8,R=Math.min(1.9,w*.15),top=H+.22;
  lid.add(piece(k=>{
    k.with({tex:'paint',rough:.22,metal:.35}).box(PEARL,W,.34,D,0,H+.14,0,0,.16);
    for(const s of[-1,1]){k.flat(GLOW,W-.3,.07,.05,0,H+.14,s*(D/2+.01),0,true);k.flat(GLOW,.05,.07,D-.3,s*(W/2+.01),H+.14,0,0,true)}
    // The vault, in panels with lit ribs between them.
    const rise=1.15,span=d*.34,n=Math.max(4,Math.round(w/1.7)),step=(w-1)/n,arc=v=>[top+Math.sin(v*Math.PI)*rise,(v-.5)*span*2-d*.08];
    for(let i=0;i<n;i++){const x=-(w-1)/2+step*(i+.5);for(let j=0;j<9;j++){const[y0,z0]=arc(j/9),[y1,z1]=arc((j+1)/9),len=Math.hypot(y1-y0,z1-z0),tilt=-Math.atan2(y1-y0,z1-z0);
        k.with({tex:'metal',rough:.24,metal:.65}).box(j===4?GLASS:PEARL,step-.08,.1,len+.02,x,(y0+y1)/2,(z0+z1)/2,0,.03,0,tilt);
        for(const e of[-1,1])if(e<0||i===n-1)k.flat(GLOW,.07,.14,len+.03,x+e*step/2,(y0+y1)/2,(z0+z1)/2,0,true,tilt)}
      k.with({rough:.25,metal:.7});for(const v of[.02,.98]){const[y,z]=arc(v);k.ball(BOLT,.09,x,y+.08,z,1,1,1,false,10)}}
    // Film canisters stacked at the back corners.
    for(const s of[-1,1])for(let i=0;i<2+(s>0);i++){k.with({tex:'metal',rough:.25,metal:.8}).cyl(i%2?SHADE:PEARL,.8,.8,.3,s*(W/2-1.1),top+.17+i*.32,-D/2+1.1);k.ring(GLOW,.81,.025,s*(W/2-1.1),top+.17+i*.32,-D/2+1.1,Math.PI/2,0,true);k.cyl(BOLT,.16,.16,.33,s*(W/2-1.1),top+.17+i*.32,-D/2+1.1)}
    // A strip of film pouring from the reel down over the roof.
    for(let i=0;i<22;i++){const u=i/21,x=R*.5+u*(w/2-R*.5-.2),y=top+.12+Math.pow(1-u,2)*(1.6+R)+Math.sin(u*9)*.12,z=d/2-1.5+Math.sin(u*5)*.45,tilt=-.9*(1-u);
      k.with({rough:.15,metal:.4}).box(GLASS,(w/2-R*.5)/21+.06,.06,.62,x,y,z,0,.01,tilt);k.flat(FRAMES[i%6],.17,.075,.36,x,y,z,0,true,0,tilt)}
    // Legs under the reel and the sign, and the emblem's plinth.
    k.with({tex:'metal',rough:.35,metal:.75});for(const s of[-1,1]){k.cyl(SHADE,.09,.11,R+1.9,s*R*.55,H+.2+(R+1.9)/2,d/2-1.5);k.cyl(SHADE,.07,.07,2.1,s*Math.min(w-2,8)*.42,H+1.2,d/2+.5)}
    k.with({tex:'paint',rough:.25,metal:.3}).cyl(PEARL,.85,1,.9,-w/2+1.5,H+.75,d/2-1.2);k.ring(GLOW,.9,.04,-w/2+1.5,H+1.18,d/2-1.2,Math.PI/2,0,true);
  }));
  const spin=piece(k=>reel(k,0,0,0,R,.55));spin.position.set(0,H+2.25+R,d/2-1.5);lid.add(spin);
  const icon=piece(k=>ICONS[kind]?.(k));icon.position.set(-w/2+1.5,H+1.2,d/2-1.2);icon.scale.setScalar(Math.min(1,w/12));lid.add(icon);
  p.ticks.push(t=>{spin.rotation.z=t*.35;icon.rotation.y=Math.sin(t*.5)*.5});
}
