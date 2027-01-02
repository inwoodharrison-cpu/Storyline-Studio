// Riding the circuit. Once your board is on the deck you are held to it: it steers the bends, the loops and the jump
// for you, and you choose how fast, which side of the deck, when to hop and what to do in the air.
import * as THREE from 'three';
import {HALF} from './walkTrackPath.js';

export const SPEED={slow:7,raised:14,cruise:18,boost:25,nitro:33,loose:27};
const DECK=.12,EDGE=HALF-.35;
const damp=(a,b,r,dt)=>a+(b-a)*(1-Math.exp(-r*dt));

export function createRail(path){
  const pos=new THREE.Vector3(),basis=new THREE.Matrix4(),quat=new THREE.Quaternion(),left=new THREE.Vector3();
  let f=path.frame(0,{p:new THREE.Vector3(),t:new THREE.Vector3(),up:new THREE.Vector3(),side:new THREE.Vector3()});
  const cells=new Map(),CELL=4;
  for(const s of path.S){if(s.air||s.loop&&s.p.y>1)continue;const k=Math.floor(s.p.x/CELL)+','+Math.floor(s.p.z/CELL);(cells.get(k)||cells.set(k,[]).get(k)).push(s)}
  const r={on:false,
    // The height of the deck under a point, or nothing: lets you walk and ride the track like any other ground.
    floorAt(x,y,z){let top=-Infinity;const cx=Math.floor(x/CELL),cz=Math.floor(z/CELL);
      for(let i=cx-1;i<=cx+1;i++)for(let j=cz-1;j<=cz+1;j++)for(const s of cells.get(i+','+j)||[]){const h=s.p.y+DECK;if(h<=y+.9&&h>top&&(s.p.x-x)**2+(s.p.z-z)**2<HALF*HALF)top=h}return top},
    s:0,lat:0,v:0,hop:0,hv:0,push:0,wait:0,pos,quat,get f(){return f},path,
    // Takes hold if you are on the deck and heading the right way along it.
    try(player){
      if(r.wait>0)return false;const speed=Math.hypot(player.vx,player.vz);if(speed<3)return false;
      let best=null,bd=1e9;for(const s of path.S){if(s.air||s.loop&&s.p.y>1||Math.abs(s.p.y+DECK-player.y)>.9)continue;const d=(s.p.x-player.x)**2+(s.p.z-player.z)**2;if(d<bd){bd=d;best=s}}
      if(!best||bd>HALF*HALF||(player.vx*best.t.x+player.vz*best.t.z)/speed<.45)return false;
      r.on=true;r.s=best.s;r.v=speed;r.lat=THREE.MathUtils.clamp((player.x-best.p.x)*best.side.x+(player.z-best.p.z)*best.side.z,-EDGE,EDGE);r.hop=Math.max(0,player.y-best.p.y-DECK);r.hv=player.vy;r.push=0;r.place();return true;
    },
    // True where the deck is on the ground, so you can leave it.
    get canLeave(){return r.on&&f.p.y<.4&&!f.loop&&!f.air},
    off(){r.on=false;r.wait=.9;r.hop=r.hv=0},
    tick(dt){r.wait=Math.max(0,r.wait-dt)},
    place(){f=path.frame(r.s,f);pos.copy(f.p).addScaledVector(f.side,r.lat).addScaledVector(f.up,DECK+r.hop);
      left.crossVectors(f.up,f.t).normalize();basis.makeBasis(left,f.up,f.t);quat.setFromRotationMatrix(basis)},
    step(dt,{fwd,side,boost,nitro,jump}){
      const raised=f.p.y>.4||f.loop||f.air,want=nitro?SPEED.nitro:boost?SPEED.boost:fwd<-.2?(raised?SPEED.raised:SPEED.slow):SPEED.cruise;
      r.v=damp(r.v,want,r.v<want?2.2:1.6,dt);if(raised)r.v=Math.max(r.v,SPEED.raised);
      r.s+=r.v*dt;r.lat=THREE.MathUtils.clamp(r.lat+side*5.5*dt,-EDGE,EDGE);
      let landed=false;
      if(jump&&r.hop<=0&&!f.air){r.hv=7.5;r.hop=.001}
      if(r.hop>0){r.hv-=19*dt;r.hop+=r.hv*dt;if(r.hop<=0){r.hop=0;landed=true}}
      r.place();
      // Keep pushing off the side, where it is on the ground, and you come off.
      r.push=r.canLeave&&Math.abs(r.lat)>=EDGE-.01&&side*r.lat>0?r.push+dt:0;
      if(r.push>.3){r.off();return{left:true,landed}}
      return{left:false,landed,air:f.air||r.hop>0};
    }
  };
  return r;
}
