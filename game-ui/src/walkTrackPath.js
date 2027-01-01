// The Storyline Circuit as pure numbers: one closed lap through every building, with three loops and one big jump.
// Samples every half metre: where the middle of the deck is, which way is forward, and which way is up.
import * as THREE from 'three';

const V=(x,y,z)=>new THREE.Vector3(x,y,z),STEP=.5,UP=V(0,1,0);
export const TOWER={x:-42.3,z:-109,r:11.5};
export const HALF=1.6;

const road=pts=>({kind:'road',pts:pts.map(([x,y,z])=>V(x,y,z))});
// A loop from a to b: it goes over once and comes down a little to one side, so the way in and the way out never meet.
const loop=(a,b,r=6.5)=>({kind:'loop',a:V(...a),b:V(...b),r});
// A gap you fly across.
const jump=(a,b,peak)=>({kind:'air',a:V(...a),b:V(...b),peak});

const spiral=()=>{const out=[],{x,z,r}=TOWER;for(let d=0;d<=540;d+=30){const t=d*Math.PI/180;out.push(V(x-Math.sin(t)*r,22*(1-Math.cos(Math.PI*d/540))/2,z+Math.cos(t)*r))}return{kind:'road',pts:out}};

// Clockwise on the map, starting on the north straight and heading east.
const LAP=[
  // Through the Cafe and the Costume House, then up the yard into the works.
  road([[-40,0,-54],[-27,0,-54],[-5,0,-54],[8,0,-54],[17,0,-57],[22,0,-65],[25,0,-78],[26,0,-91],[23,0,-98.5],[15,0,-101.5],[0,0,-101.5],[-14,0,-101.5],[-28,0,-100.5],[-36,0,-98],[-42.3,0,-97.5]]),
  spiral(),
  // Across the roof of the works and the long dive home.
  road([[-42.3,22,-120.5],[-32,23,-119],[-18,23.5,-111],[0,23.5,-108],[20,22,-108],[38,18,-106],[54,13,-96],[64,8,-80],[66,3,-62],[63,0,-46],[62,0,-38],[62,0,-28],[62,0,-19]]),
  loop([62,0,-18],[58.4,0,-12]),
  road([[58.4,0,-12],[58.4,0,2],[58.4,0,14],[58.4,0,22],[58.4,1.4,28],[57,3.6,33]]),
  jump([57,3.6,33],[38,3.6,55],9),
  road([[38,3.6,55],[31,1.2,56],[24,0,56],[14,0,56],[5,0,56],[1,0,56]]),
  loop([0,0,56],[-6,0,52.4]),
  road([[-6,0,52.4],[-11,0,55],[-16,0,56],[-24,0,56],[-34,0,56],[-46,0,53],[-56,0,45],[-61,0,34],[-62,0,24],[-62,0,19]]),
  loop([-62,0,18],[-58.4,0,12]),
  road([[-58.4,0,12],[-58.4,0,0],[-58.4,0,-18],[-58.4,0,-32],[-56.5,0,-43],[-50,0,-51],[-40,0,-54]])];

function sampleRoad({pts}){
  const c=new THREE.CatmullRomCurve3(pts,false,'centripetal'),n=Math.max(2,Math.round(c.getLength()/STEP));
  return c.getSpacedPoints(n).map(p=>({p:p.setY(Math.max(0,p.y)),up:null,air:false}));
}
function sampleLoop({a,b,r}){
  const d=b.clone().sub(a),dir=Math.abs(d.z)>Math.abs(d.x)?V(0,0,Math.sign(d.z)):V(Math.sign(d.x),0,0),along=d.dot(dir),side=d.clone().addScaledVector(dir,-along);
  const out=[],n=Math.round((Math.PI*2*r+along)/STEP);
  for(let i=0;i<=n;i++){const u=i/n,w=u*Math.PI*2,base=a.clone().addScaledVector(dir,along*u).addScaledVector(side,u*u*(3-2*u));
    const p=base.clone().addScaledVector(dir,r*Math.sin(w)).setY(a.y+r*(1-Math.cos(w)));
    out.push({p,up:base.setY(a.y+r).sub(p).normalize(),air:false,loop:true})}
  return out;
}
function sampleJump({a,b,peak}){
  const n=Math.round(a.distanceTo(b)*1.5/STEP);
  return Array.from({length:n+1},(_,i)=>{const u=i/n,p=a.clone().lerp(b,u);p.y+=4*peak*u*(1-u);return{p,up:null,air:u>.01&&u<.99}});
}

export function buildPath(){
  const raw=LAP.flatMap(s=>s.kind==='road'?sampleRoad(s):s.kind==='loop'?sampleLoop(s):sampleJump(s));
  // Drop doubled joints, and close the lap.
  const S=raw.filter((s,i)=>!i||s.p.distanceTo(raw[i-1].p)>.12);if(S.at(-1).p.distanceTo(S[0].p)<.4)S.pop();
  const N=S.length;let at=0;
  for(let i=0;i<N;i++){const s=S[i],a=S[(i-1+N)%N].p,b=S[(i+1)%N].p;s.t=b.clone().sub(a).normalize();s.s=at;at+=s.p.distanceTo(b)}
  const length=at;
  // Which way is up: level, leaning into bends where the deck is raised, and inward round a loop.
  const flat=v=>V(v.x,0,v.z).normalize();
  const lean=S.map((s,i)=>{if(s.up||s.air)return 0;const a=flat(S[(i-6+N)%N].t),b=flat(S[(i+6)%N].t),turn=Math.atan2(a.z*b.x-a.x*b.z,a.dot(b));return THREE.MathUtils.clamp(turn*1.5,-.5,.5)*THREE.MathUtils.clamp(s.p.y/3,0,1)});
  const smooth=lean.map((_,i)=>{let n=0;for(let j=-8;j<=8;j++)n+=lean[(i+j+N)%N];return n/17});
  S.forEach((s,i)=>{const up=s.up||UP.clone().applyAxisAngle(flat(s.t),-smooth[i]);s.up=up.addScaledVector(s.t,-up.dot(s.t)).normalize();s.side=s.t.clone().cross(s.up).normalize()});
  // Everything about the lap at any distance round it.
  const out={p:V(0,0,0),t:V(0,0,0),up:V(0,0,0),side:V(0,0,0),air:false,loop:false,i:0};
  function frame(dist,into=out){
    const d=((dist%length)+length)%length;let lo=0,hi=N-1;while(lo<hi){const m=lo+hi+1>>1;S[m].s<=d?lo=m:hi=m-1}
    const a=S[lo],b=S[(lo+1)%N],k=(d-a.s)/((lo===N-1?length:b.s)-a.s||1);
    into.p.lerpVectors(a.p,b.p,k);into.t.lerpVectors(a.t,b.t,k).normalize();into.up.lerpVectors(a.up,b.up,k).normalize();into.side.lerpVectors(a.side,b.side,k).normalize();
    into.air=a.air;into.loop=!!a.loop;into.i=lo;return into;
  }
  // True where the deck is low enough to get in the way of things on the ground.
  const low=S.filter(s=>s.p.y<6);
  const near=(x,z,m=0)=>low.some(s=>Math.abs(s.p.x-x)<HALF+m&&Math.abs(s.p.z-z)<HALF+m);
  return{S,N,length,frame,near};
}
export const path=buildPath();
