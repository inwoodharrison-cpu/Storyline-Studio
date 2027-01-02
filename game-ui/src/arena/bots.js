import {base} from './weapons.js';
// The other nine: finding their way round, spotting people, and shooting back like players would.
const{hypot,atan2,cos,sin,abs,max,min,random,PI,floor}=Math;

export const SKILL={recruit:{react:.8,err:.11,fire:.55,hurt:.42},regular:{react:.48,err:.065,fire:.85,hurt:.6},veteran:{react:.28,err:.035,fire:1,hurt:.85}};
export const NAMES=['Reel Deal','Boom Mic','Dolly Zoom','Key Grip','Gaffer','Foley','Clapper Kid','Best Boy','Matte Paint','Jump Scare','Cold Open','Plot Twist'];

// A grid over the map and A* across it.
export function createNav(map){
  const C=.9,W=Math.ceil(map.X*2/C),H=Math.ceil(map.Z*2/C),free=new Uint8Array(W*H);
  const X=i=>-map.X+(i+.5)*C,Z=j=>-map.Z+(j+.5)*C;
  for(let j=0;j<H;j++)for(let i=0;i<W;i++){const x=X(i),z=Z(j);free[j*W+i]=map.ground(x,z)&&!map.boxes.some(b=>b.y0<1.6&&b.y1>.45&&x>b.x0-.36&&x<b.x1+.36&&z>b.z0-.36&&z<b.z1+.36)?1:0}
  const cell=(x,z)=>[max(0,min(W-1,floor((x+map.X)/C))),max(0,min(H-1,floor((z+map.Z)/C)))];
  const nearest=(i,j)=>{if(free[j*W+i])return j*W+i;for(let r=1;r<8;r++)for(let dj=-r;dj<=r;dj++)for(let di=-r;di<=r;di++){const a=i+di,b=j+dj;if(a>=0&&b>=0&&a<W&&b<H&&free[b*W+a])return b*W+a}return-1};
  const open=[];for(let k=0;k<W*H;k++)if(free[k])open.push(k);
  return{
    any(){const k=open[(random()*open.length)|0];return{x:X(k%W),z:Z((k/W)|0)}},
    path(ax,az,bx,bz){
      const s=nearest(...cell(ax,az)),t=nearest(...cell(bx,bz));if(s<0||t<0)return[];
      const g=new Float32Array(W*H).fill(1e9),from=new Int32Array(W*H).fill(-1),heap=[];
      const push=(f,k)=>{heap.push([f,k]);let i=heap.length-1;while(i){const p=(i-1)>>1;if(heap[p][0]<=heap[i][0])break;[heap[p],heap[i]]=[heap[i],heap[p]];i=p}};
      const pop=()=>{const top=heap[0],last=heap.pop();if(heap.length){heap[0]=last;let i=0;for(;;){let m=i;for(const c of[2*i+1,2*i+2])if(c<heap.length&&heap[c][0]<heap[m][0])m=c;if(m===i)break;[heap[m],heap[i]]=[heap[i],heap[m]];i=m}}return top[1]};
      const h=k=>hypot(k%W-t%W,((k/W)|0)-((t/W)|0));g[s]=0;push(h(s),s);
      while(heap.length){const k=pop();if(k===t)break;const i=k%W,j=(k/W)|0;
        for(let dj=-1;dj<=1;dj++)for(let di=-1;di<=1;di++){if(!di&&!dj)continue;const a=i+di,b=j+dj;if(a<0||b<0||a>=W||b>=H||!free[b*W+a]||(di&&dj&&(!free[j*W+a]||!free[b*W+i])))continue;const n=b*W+a,c=g[k]+(di&&dj?1.414:1);if(c<g[n]){g[n]=c;from[n]=k;push(c+h(n),n)}}}
      const out=[];for(let k=t;k!==s&&k>=0;k=from[k])out.push({x:X(k%W),z:Z((k/W)|0)});return from[t]>=0?out.reverse():[]
    }
  };
}

const turn=(a,b,k)=>{let d=b-a;d=atan2(sin(d),cos(d));return a+max(-k,min(k,d))};

// One bot's mind. It fills in what it wants to do; the match carries it out just as it does for you.
export function think(b,dt,M){
  const ai=b.ai,S=M.skill,eye=[b.x,b.y+1.55,b.z];
  ai.scan-=dt;
  if(ai.scan<=0){ai.scan=.14+random()*.08;let best=null,bd=1e9;
    for(const o of M.actors){if(o.team===b.team||!o.alive||o.safe>0)continue;const dx=o.x-b.x,dz=o.z-b.z,d=hypot(dx,dz);if(d>60)continue;
      const facing=(-sin(b.yaw)*dx-cos(b.yaw)*dz)/(d||1);if(facing<.25&&d>9&&ai.by!==o&&ai.target!==o)continue;if(d<bd&&M.sees(eye,o)){bd=d;best=o}}
    if(best!==ai.target){ai.target=best;ai.seen=0;ai.errX=(random()-.5)*5;ai.errY=(random()-.5)*3}
    if(best){ai.last={x:best.x,z:best.z};ai.lastT=4}}
  const t=ai.target;b.want={mx:0,mz:0,fire:false,jump:false,sprint:false};
  ai.lastT-=dt;
  if(t&&t.alive){
    ai.seen+=dt;const dx=t.x-b.x,dz=t.z-b.z,d=hypot(dx,dz),w=b.gun.spec,calm=max(.25,1-(ai.seen-S.react)*.9);
    const yaw=atan2(-dx,-dz)+ai.errX*S.err*calm,pitch=atan2(t.y+(t.height*.62)-eye[1],d)+ai.errY*S.err*calm;
    ai.errX+=(random()-.5)*dt*6;ai.errX*=1-dt*.9;ai.errY+=(random()-.5)*dt*4;ai.errY*=1-dt*.9;
    b.yaw=turn(b.yaw,yaw,dt*(5+S.fire*4));b.pitch+=max(-dt*3,min(dt*3,pitch-b.pitch));
    const off=abs(atan2(sin(yaw-b.yaw),cos(yaw-b.yaw)));
    if(ai.seen>S.react&&off<.09){ai.burst-=dt;if(ai.burst<-(.25+random()*.5)/S.fire)ai.burst=.25+random()*.6;b.want.fire=ai.burst>0}
    // Move while shooting: side to side, closing or backing off to suit the gun.
    ai.strafeT-=dt;if(ai.strafeT<=0){ai.strafeT=.4+random()*.8;ai.strafe=random()<.5?-1:1;if(random()<.14)b.want.jump=true}
    const range=base(b.gun.key)==='smg'?7:base(b.gun.key)==='sniper'?30:b.gun.key==='marksman'?22:15,go=d>range*1.3?1:d<range*.5?-.8:0,fx=dx/(d||1),fz=dz/(d||1);
    const still=base(b.gun.key)==='sniper'&&ai.seen<S.react+1.2;
    if(!still){b.want.mx=fx*go+fz*ai.strafe*.8;b.want.mz=fz*go-fx*ai.strafe*.8}
    return
  }
  // Nobody in sight: go hunting.
  ai.repath-=dt;
  if(!ai.path.length||ai.repath<=0){const g=ai.lastT>0&&ai.last?ai.last:random()<.55?M.hotspot(b.team):M.nav.any();ai.path=M.nav.path(b.x,b.z,g.x,g.z);ai.repath=5+random()*4}
  const n=ai.path[0];
  if(n){const dx=n.x-b.x,dz=n.z-b.z,d=hypot(dx,dz);if(d<.7)ai.path.shift();else{b.want.mx=dx/d;b.want.mz=dz/d;b.want.sprint=ai.path.length>5;b.yaw=turn(b.yaw,atan2(-dx,-dz),dt*7);b.pitch*=1-dt*4}}
  // Stuck on something: hop, then think again.
  ai.check-=dt;if(ai.check<=0){ai.check=.8;if(ai.was&&hypot(b.x-ai.was[0],b.z-ai.was[1])<.4){b.want.jump=true;ai.path=[]}ai.was=[b.x,b.z]}
  if(b.gun.ammo<b.gun.spec.mag*.4)b.want.reload=true;
}
