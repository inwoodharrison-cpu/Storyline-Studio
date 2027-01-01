// Acting out what is said. Each picture name from the storyboard is a small piece of physical business between
// the narrator, the thing the line is about, and whatever flies, pours or pops up around them.
// Everything here is worked out from the time alone, so a take looks the same every time.
import {DANCES} from './walkAnim.js';

const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v)),ease=k=>k*k*(3-2*k),hop=(t,f=7)=>Math.abs(Math.sin(t*f));
const rand=n=>{const v=Math.sin(n*127.1+31.7)*43758.5453;return v-Math.floor(v)};

// Throw n of something from one point to another, one after the other, in arcs.
function stream(c,name,n,from,to,{gap=.09,fly=.7,arc=.8,spin=9,size=1,stay=false}={}){
  for(let i=0;i<n;i++){const u=(c.b-i*gap)/fly;if(u<0||(!stay&&u>1))continue;const k=Math.min(1,u),g=c.pool.get(name),j=rand(i)-.5;
    g.position.set(from.x+(to.x+j*.5-from.x)*k,from.y+(to.y-from.y)*k+Math.sin(k*Math.PI)*arc*(1+j*.6),from.z+(to.z+(rand(i+9)-.5)*.5-from.z)*k);g.rotation.set(spin*k*(j+1),i,spin*k*.5);g.scale.setScalar(size)}
}
// A burst from a point: pieces fly out and fall.
function burst(c,name,n,at,start,{speed=2.4,size=1,fall=5,life=1.1}={}){
  const u=c.b-start;if(u<0||u>life)return;
  for(let i=0;i<n;i++){const a=i*2.4,v=speed*(.5+rand(i)),up=1+rand(i+3)*2,g=c.pool.get(name);
    g.position.set(at.x+Math.cos(a)*v*u*.6,Math.max(.03,at.y+up*u*1.4-fall*u*u),at.z+Math.sin(a)*v*u*.5);g.rotation.set(u*7+i,u*5,i);g.scale.setScalar(size*(1-ease(clamp(u/life))*.6))}
}
const chest=c=>({x:c.me.x+.1,y:c.h*.55,z:c.me.z+.3});
const over=(c,lift=0)=>({x:c.star.pos.x,y:c.star.pos.y+c.star.high*c.star.size+lift,z:c.star.pos.z});
const floor=(c,s=c.star)=>({x:s.pos.x,y:.05,z:s.pos.z+.35});
// Bring the thing down off its stand, onto the floor beside him.
const down=(c,x=c.star.slot[0],z=c.star.slot[2])=>{const q=ease(clamp(c.b/.3));c.star.pos={x,y:c.star.slot[1]*(1-q),z};c.star.loose=true};
const lift=(c,x,y,z)=>{const q=ease(clamp(c.b/.3)),p=c.star.pos;c.star.pos={x:p.x+(x-p.x)*q,y:p.y+(y-p.y)*q,z:p.z+(z-p.z)*q};c.star.loose=true};
const turnTo=(c,x,z)=>Math.atan2(x-c.me.x,z-c.me.z);
const other=(c,n=1)=>((c.shot.lead.who-1+n)%5)+1;
const guest=(c,n,x,z,extra={})=>{const a=c.actor(other(c,n)),e={a,x,y:0,z,face:Math.atan2(c.me.x-x,c.me.z-z+2),speed:0,air:0,vy:0,pose:null,poseK:0,wave:0,cheer:0,lie:0,...extra};c.extras.push(e);return e};
// Copies of the thing, popping up in rows.
const copies=(c,n,ring=false)=>{for(let i=0;i<n;i++){const u=clamp((c.b-.1-i*.07)/.3);if(u<=0)continue;const g=c.pool.get(c.star.name),row=Math.floor(i/4),col=i%4;
  const x=ring?Math.cos(i*2.4)*(1.3+i*.07):-1.8+col*1.2+(row%2)*.5,z=ring?Math.sin(i*2.4)*.9-.6:-.6-row*.75,s=(c.star.big?.55:.9)*(1+Math.sin(u*Math.PI)*.35)*u;
  g.position.set(x,hop(c.t+i,5)*.07,z);g.rotation.y=Math.sin(c.t*2+i)*.3;g.scale.setScalar(Math.max(.001,s))}};
// A card held up in the world with the actual words on it.
const cards=new Map();

const V={
  act(c){c.me.wave=c.b<1&&c.bi%4===0?1:0;c.me.face=c.bi%3===2?turnTo(c,c.star.slot[0],c.star.slot[2])*.6:.1;c.star.pos.y+=hop(c.t,3)*.03},
  show(c){lift(c,c.me.x+.25,c.h*.62,c.me.z+.75);c.me.pose='shout';c.me.poseK=.6;c.star.size*=1+Math.sin(clamp(c.b/.5)*Math.PI)*.25},
  hold(c){lift(c,c.me.x,c.h*(c.star.big?1.05:.58),c.me.z+.45);c.me.cheer=c.star.big?1:0;c.me.pose=c.star.big?null:'tuck';c.me.poseK=c.star.big?0:.4;if(c.star.big)c.star.size*=.42},
  carry(c){V.run(c,2.2)},
  run(c,pace=5){const u=ease(c.k),x=-1.5+3*u;c.me.x=x;c.me.face=Math.PI/2*.8;c.me.speed=pace;c.star.pos={x:x+.35,y:c.h*.5+hop(c.t,8)*.08,z:c.me.z+.2};c.star.loose=true;if(c.star.big)c.star.size*=.4;burst(c,'puff',5,{x:x-.3,y:.1,z:c.me.z},0,{speed:.8,fall:2,size:.7})},
  follow(c){const x=1.3-2.6*c.k;c.me.x=x;c.me.face=-Math.PI/2*.75;c.me.speed=2.2;const q=hop(c.t,6);c.star.pos={x:x+1.15,y:q*.4,z:c.me.z-.25};c.star.loose=true;c.star.rz=Math.sin(c.t*6)*.14;c.star.squash=(1-q)*.16},
  legs(c){V.follow(c)},
  chase(c){const x=1.7-3.4*c.k;c.me.x=x;c.me.face=-Math.PI/2*.85;c.me.speed=7;c.me.cheer=1;const q=hop(c.t,9);c.star.pos={x:x+1.4,y:q*.6,z:c.me.z};c.star.loose=true;c.star.rz=.25+Math.sin(c.t*9)*.18;c.star.size*=1.2},
  ride(c){const x=-2+4*c.k;down(c,x,-.3);c.star.rz=Math.sin(c.t*14)*.03;c.me.x=x-1.5;c.me.face=Math.PI/2*.8;c.me.speed=6;burst(c,'puff',6,{x:x-.8,y:.2,z:-.3},0,{speed:1,fall:1,life:c.dur})},
  steal(c){const x=.6+2*ease(c.k);down(c,x,0);c.star.pos.y+=hop(c.t,10)*.25;const bag=c.pool.get('cash');bag.position.set(x,c.star.pos.y+c.star.high+.05,0);c.me.x=-.9+1.6*ease(c.k);c.me.face=Math.PI/2*.85;c.me.speed=6;c.me.wave=1},
  pay(c){const to={x:c.star.pos.x,y:c.star.pos.y+c.star.high*.6,z:c.star.pos.z+.2};stream(c,'coin',14,chest(c),to,{gap:.08,size:.7});stream(c,'note',7,chest(c),to,{gap:.15,arc:1.1,size:.8});c.me.pose='throw';c.me.poseK=.5+.4*hop(c.t,9);c.me.face=turnTo(c,to.x,to.z)*.6;c.star.squash=hop(c.t,12)*.09},
  feed(c){stream(c,'bit',7,chest(c),over(c,-.1),{gap:.14});const q=hop(c.t,8);c.star.rz=-.15*q;c.star.size*=1+q*.08;burst(c,'bit',8,over(c),c.dur*.6,{size:.6})},
  grow(c){down(c,.9,-.6);const q=ease(clamp(c.b/(c.dur*.75)));c.star.size*=1+q*(c.star.big?.9:2.6)+Math.sin(c.b*16)*.07*(1-q);c.me.face=turnTo(c,.9,-.6)*.7;c.me.pose='star';c.me.poseK=q*.7;c.me.x=-.9},
  giant(c){down(c,.8,-1.2);c.star.size*=c.star.big?1.8:3.6;c.me.x=-.8;c.me.face=2.6;c.me.pose='shout';c.me.poseK=.3},
  shrink(c){const q=ease(clamp(c.b/(c.dur*.8)));c.star.size*=1-q*.72;c.me.face=turnTo(c,c.star.pos.x,c.star.pos.z);c.me.lean=.2;burst(c,'puff',6,over(c),c.dur*.75,{size:.5})},
  multiply(c){copies(c,14);c.me.cheer=c.b>.6?1:0;c.me.x=-.4;c.me.z=.9},
  swarm(c){copies(c,16,true);c.me.pose='star';c.me.poseK=hop(c.t,5)},
  pile(c){for(let i=0;i<12;i++){const u=clamp((c.b-i*.09)/.35);if(!u)continue;const g=c.pool.get(c.star.name);g.position.set(c.me.x+(rand(i)-.5)*.7,(1-u*u)*3+i*(c.star.big?.12:.09),c.me.z+.35+(rand(i+4)-.5)*.4);g.rotation.set(rand(i)*1.2-.6,i,rand(i+2)*1.2-.6);g.scale.setScalar(c.star.big?.35:.9)}c.me.cheer=1},
  queue(c){for(let i=1;i<5;i++){const a=guest(c,i,-1.9+i*.85,-.9-(i%2)*.15,{face:-1.2,speed:.5});const g=c.pool.get(c.star.name);g.position.set(a.x-.3,c.h*.42,a.z+.25);g.scale.setScalar(c.star.big?.28:.75)}c.me.z=.8;c.me.x=-.6},
  crowd(c){guest(c,1,-1.5,-.8);guest(c,2,1.5,-1,{pose:'star',poseK:.35});guest(c,3,.4,-1.7);V.hold(c)},
  help(c){const w=Math.sin(c.t*7)*.18;lift(c,w,c.h*.5,c.me.z+.1);c.me.x=-.75+w;c.me.face=Math.PI/2*.7;c.me.pose='tuck';c.me.poseK=.5;guest(c,1,.85+w,c.me.z,{face:-Math.PI/2*.7,pose:'tuck',poseK:.5});burst(c,'puff',6,{x:w,y:c.h*.8,z:.4},c.dur*.5,{size:.5})},
  slam(c){const hit=c.b>.35;c.me.face=turnTo(c,c.star.pos.x,c.star.pos.z);c.me.pose='throw';c.me.poseK=clamp(c.b/.35);if(hit){const q=Math.exp(-(c.b-.35)*3);c.star.rz=Math.sin(c.b*40)*.3*q;c.star.squash=.3*q;c.shake=c.b<.8?(.8-c.b)*.08:0;burst(c,'star',9,over(c),.35,{size:.9,fall:4})}},
  throw(c){const u=clamp((c.b-.3)/(c.dur*.6)),from={x:c.me.x+.3,y:c.h*.7,z:c.me.z},to={x:1.6,y:0,z:-1.6};c.star.pos={x:from.x+(to.x-from.x)*u,y:from.y+(to.y-from.y)*u+Math.sin(u*Math.PI)*1.6,z:from.z+(to.z-from.z)*u};c.star.loose=true;c.star.rx=u*12;c.me.pose='throw';c.me.poseK=c.b<.9?1:0;if(c.big)c.star.size*=.4;burst(c,'puff',10,to,.3+c.dur*.6,{size:1.2})},
  drop(c){const u=clamp(c.b/.5);down(c,.7,.4);c.star.pos.y=(1-u*u)*4;c.star.squash=u>=1?.35*Math.exp(-(c.b-.5)*6):0;burst(c,'puff',10,{x:.7,y:.1,z:.4},.5,{size:1.1,fall:3});c.shake=c.b>.5&&c.b<.85?(.85-c.b)*.14:0;c.me.air=c.b>.5&&c.b<.9?1:0;c.me.y=c.me.air*Math.sin((c.b-.5)/.4*Math.PI)*.3},
  shout(c){c.me.face=turnTo(c,c.star.pos.x,c.star.pos.z);c.me.pose='shout';c.me.poseK=1;const q=hop(c.t,10);c.star.rz=(c.star.pos.x>c.me.x?-1:1)*(.18+q*.08);c.star.pos.x+=q*.06;for(let i=0;i<6;i++){const u=(c.b*1.8+i/6)%1,g=c.pool.get('puff');g.position.set(c.me.x+(c.star.pos.x-c.me.x)*u,c.h*.65+(i%3-1)*.12,c.me.z+(c.star.pos.z-c.me.z)*u);g.scale.setScalar(.25+u*.7)}},
  bark(c){V.shout(c);c.star.size*=1+hop(c.t,11)*.14;c.star.pos.y+=hop(c.t,11)*.12},
  sneeze(c){const wind=c.b<c.dur*.35;c.star.size*=wind?1+c.b/c.dur*.6:1;if(!wind){burst(c,'puff',18,over(c,-.2),c.dur*.35,{speed:3.5,size:1.4,fall:1});burst(c,'drop',20,over(c,-.2),c.dur*.35,{speed:4,size:1.6});const q=Math.exp(-(c.b-c.dur*.35)*2.5);c.me.x-=1*q;c.me.pose='star';c.me.poseK=q;c.shake=q*.07;c.star.rx=q*.4}},
  boom(c){const at=c.dur*.35,after=c.b>at&&c.b<c.dur*.85;c.star.size*=c.b<at?1+Math.sin(c.b*40)*.08+c.b/at*.2:after?.001:1;burst(c,'bit',28,over(c,-.15),at,{speed:3.4,size:1.2});burst(c,'puff',12,over(c,-.15),at,{speed:2,size:2.2,fall:1});c.shake=c.b>at?Math.max(0,.4-(c.b-at))*.2:0;c.me.pose=c.b>at?'star':null;c.me.poseK=1},
  boil(c){c.star.rz=Math.sin(c.t*38)*.08;c.star.pos.x+=Math.sin(c.t*51)*.02;for(let i=0;i<9;i++){const u=(c.b*.9+i/9)%1,g=c.pool.get('puff'),o=over(c);g.position.set(o.x+Math.sin(i*2.4+c.t)*.18*u,o.y+u*1.1,o.z);g.scale.setScalar(.3+u*.9*(1-u*.4))}},
  rain(c){const cl=c.pool.get('cloud_rain'),o=over(c,.45),q=ease(clamp(c.b/.35));cl.position.set(o.x,o.y+(1-q)*2,o.z);cl.scale.setScalar(Math.max(c.star.big?1.3:.75,.01));for(let i=0;i<34;i++){const u=(c.b*1.9+rand(i))%1,g=c.pool.get('drop');g.position.set(o.x+(rand(i+2)-.5)*(c.star.big?1.3:.7),o.y+.3-u*(o.y+.25),o.z+(rand(i+5)-.5)*.5);g.scale.setScalar(.8)}c.me.face=turnTo(c,o.x,o.z)*.6},
  flood(c){const level=ease(clamp(c.b/(c.dur*.8)))*c.h*.3;c.water.visible=level>.01;c.water.scale.y=Math.max(.01,level);c.water.position.y=level/2;stream(c,'drop',26,over(c,-.1),{x:c.star.pos.x-.5,y:level,z:c.star.pos.z+.5},{gap:.06,fly:.55,arc:.45,size:1.8});stream(c,'drop',26,over(c,-.1),{x:c.star.pos.x+.6,y:level,z:c.star.pos.z+.2},{gap:.06,fly:.55,arc:.5,size:1.8});c.star.rz=Math.sin(c.t*12)*.08;c.me.cheer=1;const u=c.pool.get('umbrella');u.position.set(c.me.x+.25,0,c.me.z);u.scale.setScalar(clamp(c.b/.3)*c.h/1.35)},
  cry(c){V.flood(c)},
  spill(c){const o=over(c,-c.star.high*c.star.size*.4),name=c.beat.with&&c.beat.with!==c.star.name?c.beat.with:'coin';c.star.rz=ease(clamp(c.b/.4))*1.25*(o.x>0?1:-1)*.7+Math.sin(c.t*18)*.05;stream(c,name,26,o,{x:o.x-.7,y:.06,z:o.z+.55},{gap:.07,fly:.5,arc:.35,size:name==='coin'?1.6:.6,stay:true});c.me.face=turnTo(c,o.x,o.z)*.6},
  sit(c){const chair=c.pool.get('chair'),q=ease(clamp(c.b/.3));chair.position.set(.9,0,.1);chair.scale.setScalar(Math.max(.001,q*1.15));lift(c,.9,.62,.12);if(c.star.big)c.star.size*=.45;c.me.face=turnTo(c,.9,.1)*.8;c.me.pose='star';c.me.poseK=.35},
  push(c){const x=-.2+1.6*ease(c.k);down(c,x+.8,0);c.me.x=x;c.me.z=0;c.me.face=Math.PI/2;c.me.speed=1.3;c.me.pose='shout';c.me.poseK=.7;c.star.rz=Math.sin(c.t*11)*.06;burst(c,'puff',6,{x:x+.4,y:.08,z:.3},0,{speed:.6,life:c.dur,fall:1,size:.7})},
  dance(c){c.me.pose=DANCES[c.bi%DANCES.length];c.me.poseK=1;const q=hop(c.t,7);c.star.pos.y+=q*.3;c.star.rz=Math.sin(c.t*7)*.25;c.star.ry+=c.t*3;guest(c,1,-1.5,-.8,{pose:DANCES[(c.bi+1)%4],poseK:1});guest(c,2,1.7,-1,{pose:DANCES[(c.bi+2)%4],poseK:1});for(let i=0;i<22;i++){const g=c.pool.get(i%2?'star':'coin');g.position.set((rand(i)-.5)*4,3-((c.t*.8+rand(i+3))%1)*3,(rand(i+7)-.5)*2-.5);g.rotation.set(c.t*3+i,c.t*2,i);g.scale.setScalar(.7)}},
  hug(c){lift(c,c.me.x+.18,c.h*.42,c.me.z+.34);if(c.star.big){c.star.size*=.4;c.star.pos.y=0}c.me.pose='tuck';c.me.poseK=.55;c.star.squash=.1+Math.sin(c.t*5)*.05;for(let i=0;i<6;i++){const u=(c.b*.7+i/6)%1,g=c.pool.get('star');g.position.set(c.me.x+Math.sin(i*2.4)*.5,c.h*.8+u*.9,c.me.z+.3);g.scale.setScalar((1-u)*.8)}},
  hide(c){const box=c.pool.get('parcel'),q=ease(clamp(c.b/.3));box.position.set(c.me.x,0,c.me.z+.5);box.scale.set(2.1*q+.001,c.h*1.15*q+.001,1.2*q+.001);c.me.y=-c.h*.22*q;c.me.face=.5;c.star.ry+=Math.sin(c.t*3)*1.2;down(c);c.star.pos.x+=Math.sin(c.t*2)*.3},
  floor(c){const bed=c.pool.get('blanket'),q=ease(clamp(c.b/.35));bed.position.set(.75,0,-.5);bed.scale.setScalar(Math.max(.001,q*1.5));lift(c,.75,.5,-.5);if(c.star.big)c.star.size*=.5;c.me.lie=q;c.me.x=-.95;c.me.y=q*.22;c.me.z=.7;c.star.squash=Math.sin(c.t*2)*.05},
  bed(c){const bed=c.pool.get('blanket');bed.position.set(c.star.slot[0],.5,c.star.slot[2]+.1);bed.scale.setScalar(Math.max(.001,ease(clamp((c.b-.25)/.35))));down(c);c.star.pos.y=.35;for(let i=0;i<3;i++){const u=(c.b*.6+i/3)%1,g=c.pool.get('puff'),o=over(c);g.position.set(o.x+u*.4,o.y+u*.9,o.z);g.scale.setScalar(.25+u*.5)}c.me.face=turnTo(c,c.star.pos.x,c.star.pos.z)*.6},
  call(c){const p=c.pool.get('phone');p.position.set(c.me.x+.32,c.h*.55,c.me.z+.25);p.rotation.z=-.3;c.me.x+=Math.sin(c.t*2.4)*.55;c.me.face=Math.cos(c.t*2.4)*1.1;c.me.speed=1.6;p.position.x=c.me.x+.32;c.star.rz=Math.sin(c.t*22)*.05},
  door(c){const d=c.pool.get('door'),q=ease(clamp(c.b/.3));d.position.set(1,0,-.9);d.scale.set(1,Math.max(.001,q),1);const open=ease(clamp((c.b-c.dur*.4)/.5));down(c,1,-1.4+open*1.5);d.position.x=1-open*1.1;d.rotation.y=open*1.3;c.me.face=turnTo(c,1,-.9)*.8;c.shake=c.b<c.dur*.35&&hop(c.t,19)>.9?.012:0},
  knock(c){V.door(c)},
  wear(c){const hat=c.pool.get('hat'),u=clamp(c.b/.45),o=over(c,-.05);hat.position.set(o.x,o.y+(1-u*u)*2,o.z);hat.scale.setScalar(c.star.big?1.5:.8);hat.rotation.z=.12;c.star.squash=u>=1?.18*Math.exp(-(c.b-.45)*6):0;c.star.ry+=ease(clamp((c.b-.6)/.6))*6.28},
  wait(c){const k=c.pool.get('clock'),o=over(c,.35);k.position.set(o.x-.1,o.y,o.z);k.scale.setScalar(1.3*ease(clamp(c.b/.25))+.001);k.rotation.z=Math.sin(c.t*8)*.18;c.me.pose=null;c.me.face=.5},
  hit(c){V.slam(c)},
};
V.says=c=>{card(c,c.beat.quote||c.beat.words);c.me.face=turnTo(c,c.star.pos.x,c.star.pos.z)*.5};
V.wants=c=>{V.says(c);c.star.pos.y+=hop(c.t,6)*.12};
V.note=c=>{card(c,c.beat.quote||c.beat.words);c.me.pose='tuck';c.me.poseK=.35};
V.number=c=>card(c,(c.beat.quote||c.beat.words.match(/\d[\d,.]*|\b(?:two|three|four|five|six|seven|eight|nine|ten|twelve|twenty|thirty|forty|fifty|hundred|thousand)\b/i)?.[0]||c.beat.words),'#c2403c');
V.day=c=>card(c,c.beat.quote||'Today','#d8453c');

// Big words on a real card that swings down on two strings.
let board=null;
export function setCardMaker(make){board=make}
function card(c,words,colour){if(!board)return;const g=board(String(words).slice(0,60),colour,c.pool),q=ease(clamp(c.b/.35));g.position.set(0,c.h*1.45+(1-q)*2,-.5);g.rotation.z=Math.sin(c.t*3)*.05*(1.4-q)}

export function performVerb(name,c){(V[name]||V.act)(c)}
// What you hear for each, and how far through the moment.
export const VERB_SOUND={pay:[['coins',.1],['coins',.5]],spill:[['coins',.15],['coins',.55]],flood:[['splash',.15],['splash',.6]],cry:[['splash',.2]],rain:[['splash',.15]],sneeze:[['whoosh',.35],['splash',.38]],boom:[['thud',.35],['splash',.38]],
  slam:[['thud',.14],['ding',.18]],drop:[['thud',.2]],grow:[['boing',.15],['boing',.5]],shrink:[['pop',.75]],multiply:[['pop',.1],['pop',.25],['pop',.4],['pop',.55]],swarm:[['pop',.1],['pop',.3],['pop',.5]],pile:[['thud',.2],['thud',.5]],
  follow:[['steps',0]],chase:[['steps',0],['boing',.5]],run:[['steps',0]],carry:[['steps',0]],push:[['steps',0]],call:[['buzz',.05]],knock:[['knock',.1]],door:[['knock',.08]],dance:[['boing',.1],['boing',.5]],shout:[['boing',.2]],bark:[['boing',.15],['boing',.55]],
  hug:[['pop',.3]],wear:[['pop',.25]],day:[['rustle',.02]],note:[['rustle',.02]],says:[['pop',.05]],wants:[['pop',.05]],number:[['ding',.1]],throw:[['whoosh',.15],['thud',.7]],ride:[['buzz',.1]],boil:[['buzz',.3]],steal:[['steps',0]],wait:[['ding',.5]]};
