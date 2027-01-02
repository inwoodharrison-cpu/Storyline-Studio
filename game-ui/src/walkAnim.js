// How the toys move. Each action has a few takes; PICK says which one the game uses.
// A limb hangs down from its joint, so a negative x turn swings it forward.
const{sin,cos,abs,max,PI}=Math;
const blank=()=>({legs:[0,0],lift:[0,0],arms:[[0,.1],[0,.1]],elbows:[[0,0],[0,0]],y:0,lean:0,twist:0,roll:0,headX:0,headY:0,headZ:0,sx:1,sy:1});
// arms[i] = [forward swing, out to the side]; elbows[i] = [bend forward, side wag]
export const TAKES={
  idle:{
    breathe(s,o){const b=sin(s.t*2.2);o.y=b*.008;o.sy=1+b*.008;o.arms=[[0,.1+b*.015],[0,.1+b*.015]];o.elbows=[[-.12,0],[-.12,0]]},
    sway(s,o){const b=sin(s.t*2.1),w=sin(s.t*.75);o.sy=1+b*.009;o.y=b*.006;o.roll=w*.035;o.headY=sin(s.t*.45)*.35*max(0,abs(sin(s.t*.23))-.2);o.headZ=-w*.045;o.arms=[[w*.05,.11+b*.02],[-w*.05,.11+b*.02]];o.elbows=[[-.15-b*.03,0],[-.15-b*.03,0]]},
    bouncy(s,o){const b=abs(sin(s.t*3));o.y=b*.035;o.sy=.985+b*.03;o.sx=1.012-b*.02;o.arms=[[0,.12+b*.06],[0,.12+b*.06]];o.headZ=sin(s.t*1.5)*.05}
  },
  walk:{
    plain(s,o){const a=sin(s.p);o.legs=[a*.6,-a*.6];o.lift=[max(0,cos(s.p))*.06,max(0,-cos(s.p))*.06];o.arms=[[-a*.45,.1],[a*.45,.1]];o.elbows=[[-.2,0],[-.2,0]]},
    springy(s,o){const a=sin(s.p),up=abs(cos(s.p));o.legs=[a*.62,-a*.62];o.lift=[max(0,cos(s.p))*.11,max(0,-cos(s.p))*.11];o.y=up*.06-.015;o.sy=1+(up-.6)*.025;o.sx=1-(up-.6)*.018;
      o.arms=[[-sin(s.p-.35)*.62,.13],[sin(s.p-.35)*.62,.13]];o.elbows=[[-.28-max(0,sin(s.p-.7))*.35,0],[-.28-max(0,-sin(s.p-.7))*.35,0]];o.twist=a*.09;o.roll=cos(s.p)*.028;o.headX=-abs(sin(s.p))*.04;o.headZ=-cos(s.p)*.02;o.lean=.04},
    waddle(s,o){const a=sin(s.p);o.legs=[a*.48,-a*.48];o.lift=[max(0,cos(s.p))*.09,max(0,-cos(s.p))*.09];o.y=abs(cos(s.p))*.035;o.roll=cos(s.p)*.12;o.headZ=-cos(s.p)*.08;o.arms=[[-a*.2,.3+cos(s.p)*.1],[a*.2,.3-cos(s.p)*.1]]}
  },
  run:{
    pump(s,o){const a=sin(s.p),up=abs(cos(s.p));o.legs=[a*.82,-a*.82];o.lift=[max(0,cos(s.p))*.2,max(0,-cos(s.p))*.2];o.y=up*.1;o.lean=.15;o.twist=a*.16;o.headX=-.14;
      o.arms=[[-a*.95-.1,.16],[a*.95-.1,.16]];o.elbows=[[-1.35-a*.25,0],[-1.35+a*.25,0]];o.sy=1+(up-.6)*.04;o.sx=1-(up-.6)*.03},
    zoom(s,o){const a=sin(s.p);o.legs=[a*1.05,-a*1.05];o.lift=[max(0,cos(s.p))*.18,max(0,-cos(s.p))*.18];o.y=abs(cos(s.p))*.05-.03;o.lean=.38;o.headX=-.3;o.arms=[[1.15+a*.12,.35],[1.15-a*.12,.35]];o.elbows=[[-.25,0],[-.25,0]]},
    gallop(s,o){const a=sin(s.p),hop=abs(sin(s.p));o.legs=[a*.8,-a*.5];o.lift=[max(0,cos(s.p))*.16,max(0,-cos(s.p))*.16];o.y=hop*.18-.04;o.lean=.14;o.sy=1+(hop-.5)*.09;o.sx=1-(hop-.5)*.06;o.arms=[[-a*.6,.5+hop*.3],[a*.6,.5+hop*.3]];o.elbows=[[-.8,0],[-.8,0]]}
  },
  jump:{
    cheer(s,o){const rise=s.vy>0;o.arms=[[-.2,2.5],[-.2,2.5]];o.elbows=[[-.15,0],[-.15,0]];o.legs=rise?[-.25,.35]:[-.35,-.15];o.lift=[.1,.04];o.headX=rise?-.15:.08;o.sy=1+s.vy*.012;o.sx=1-s.vy*.008},
    tuck(s,o){const rise=s.vy>0,k=max(0,1-abs(s.vy)/8);o.legs=[-.55-k*.3,.25+k*.2];o.lift=[.15+k*.1,.08+k*.06];o.arms=rise?[[-1.35,.35],[.55,.4]]:[[-.5,1.15],[-.5,1.15]];o.elbows=[[-.9,0],[-.7,0]];o.lean=rise?.1:-.04;o.sy=1+s.vy*.014;o.sx=1-s.vy*.01;o.headX=rise?-.1:.12},
    star(s,o){o.arms=[[0,1.7],[0,1.7]];o.legs=[-.1,.1];o.lift=[.06,.06];o.sy=1+s.vy*.018;o.sx=1-s.vy*.012;o.elbows=[[-.1,0],[-.1,0]]}
  },
  wave:{
    wholeArm(s,o,k){o.arms[k]=[0,2.45+sin(s.t*11)*.38];o.elbows[k]=[-.1,0]},
    forearm(s,o,k,side){const a=sin(s.t*10.5),toyReach=s.reach??1;o.arms[k]=[-.12-(toyReach<1?.5:0),1.85*toyReach+a*.07];o.elbows[k]=[0,side*(.95+a*.55)];o.headZ=-side*.09;o.roll=-side*.035},
    highHello(s,o,k,side){const a=sin(s.t*9);o.arms[k]=[-.35,2.6+a*.14];o.elbows[k]=[-.2,side*a*.5];o.y+=abs(sin(s.t*9))*.035;o.headZ=side*.07}
  }
};
// Poses for powers and dances. They sit on top of whatever the legs are doing.
export const POSES={
  aim(s,o){const r=s.reload?Math.sin(Math.min(1,s.reload*1.1)*Math.PI):0,w=s.swap||0;
    // Reloading drops the support hand to the belt for a fresh magazine; swapping lowers both.
    o.arms=[[-1.38+w*.8,.02],[-1.12+r*.75+w*.7,.16+r*.12]];o.elbows=[[-.22-w*.3,0],[-.62-r*.85,0]];o.headX=-(s.look||0)*.5+r*.22},
  shout(s,o){o.arms=[[-1.75,.25],[-.5,.9]];o.elbows=[[-.35,0],[-.3,0]];o.lean=-.14;o.headX=-.18},
  cheer(s,o){o.arms=[[-.2,2.5],[-.2,2.5]];o.headX=-.15},
  glide(s,o){const f=sin(s.t*9)*.14;o.arms=[[0,1.5+f],[0,1.5+f]];o.legs=[.5,.35];o.lean=.42;o.headX=-.35},
  listen(s,o){o.arms=[[-.5,2.1],[-.5,2.1]];o.elbows=[[-1.5,0],[-1.5,0]];o.headZ=sin(s.t*3)*.15},
  dash(s,o){o.arms=[[1.2,.3],[1.2,.3]];o.legs=[.9,-.9];o.lean=.55;o.headX=-.45},
  tuck(s,o){o.arms=[[-1,.3],[-1,.3]];o.elbows=[[-1.2,0],[-1.2,0]];o.legs=[-1,-1];o.lift=[.2,.2];o.lean=.3},
  star(s,o){o.arms=[[0,1.5],[0,1.5]];o.legs=[-.15,.15]},
  hang(s,o){const w=sin(s.t*7);o.arms=[[w*.25,.5],[-w*.25,.5]];o.legs=[w*.4,-w*.4];o.roll=w*.07},
  spin(s,o){o.arms=[[-.15,1.55],[-.15,1.55]];o.legs=[.12,-.12]},
  throw(s,o){const k=s.throw||0;o.arms=[[.3,.4],[-2.6+k*2.9,.25]];o.twist=.5-k;o.lean=k*.22},
  frog(s,o){const up=s.vy>0;o.legs=up?[.55,.55]:[-.9,-.9];o.lift=up?[0,0]:[.2,.2];o.arms=up?[[-2.6,.3],[-2.6,.3]]:[[-.6,1.2],[-.6,1.2]];o.lean=up?.35:-.1},
  slide(s,o){o.legs=[-1.45,-1.15];o.lift=[0,.05];o.lean=-.75;o.y=-.28*(s.reach?1:1);o.arms=[[.7,.9],[-.5,1.1]];o.elbows=[[-.3,0],[-.5,0]];o.headX=.5},
  crouch(s,o){const go=Math.min(1,s.speed/2),a=sin(s.p)*go;o.legs=[-.95+a*.45,-.3-a*.45];o.lift=[.17+max(0,cos(s.p))*.07*go,.1+max(0,-cos(s.p))*.07*go];o.y=-.22;o.lean=.34;o.headX=-.28;o.arms=[[-.55,.28],[-.35,.32]];o.elbows=[[-1.1,0],[-.9,0]]},
  tac(s,o){const a=sin(s.p);o.legs=[a*1.02,-a*1.02];o.lift=[max(0,cos(s.p))*.22,max(0,-cos(s.p))*.22];o.lean=.3;o.headX=-.25;o.twist=a*.12;o.y=abs(cos(s.p))*.08;o.arms=[[-a*1.1-.1,.18],[-2.25+a*.15,.22]];o.elbows=[[-1.4,0],[-1.15,0]]},
  dive(s,o){o.arms=[[-2.9,.25],[-2.9,.25]];o.elbows=[[-.1,0],[-.1,0]];o.legs=[.12,-.08];o.lift=[.04,.02];o.lean=-.06;o.headX=-.75},
  prone(s,o){const go=Math.min(1,s.speed),a=sin(s.t*7)*go;o.arms=[[-2.5+a*.4,.35],[-2.5-a*.4,.35]];o.elbows=[[-1.3,0],[-1.3,0]];o.legs=[a*.25,-a*.25];o.lift=[max(0,a)*.06,max(0,-a)*.06];o.lean=-.08;o.headX=-1.05},
  mantle(s,o){o.arms=[[-2.7,.35],[-2.7,.35]];o.elbows=[[-.5,0],[-.5,0]];o.legs=[-1.1,-.2];o.lift=[.24,.08];o.lean=.28;o.headX=-.2},
  ride(s,o){o.arms=[[-.1,1.1+sin(s.t*2)*.15],[-.1,1.1-sin(s.t*2)*.15]];o.legs=[-.2,.2];o.lift=[.05,.05];o.lean=.05;o.y=-.03},
  indy(s,o){o.legs=[-1.05,-.95];o.lift=[.2,.2];o.lean=.5;o.y=-.16;o.arms=[[-1.05,.15],[-.3,1.9]];o.elbows=[[-.4,0],[-.2,0]];o.headX=-.25},
  method(s,o){o.legs=[-1.2,-.5];o.lift=[.22,.1];o.lean=-.35;o.y=-.1;o.arms=[[.9,.55],[-2.3,.7]];o.elbows=[[-.9,0],[-.3,0]];o.twist=.35;o.headX=-.1},
  floss(s,o){const a=sin(s.t*9),side=a*.9;o.arms=[[sin(s.t*4.5)*.5,.35+side*.6],[-sin(s.t*4.5)*.5,.35-side*.6]];o.roll=-a*.16;o.twist=a*.18;o.y=abs(a)*.03;o.headZ=a*.1},
  disco(s,o){const b=sin(s.t*7),up=sin(s.t*3.5)>0;o.arms=up?[[-.2,.5],[-.35,2.5]]:[[-.9,.35],[-.9,-.25]];o.elbows=[[-.5,0],[up?-.1:-.7,0]];o.roll=b*.1;o.y=abs(b)*.05;o.legs=[b*.14,-b*.14];o.headZ=-b*.12;o.twist=up?.3:-.3},
  robot(s,o){const n=Math.floor(s.t*3)%4;o.arms=[[[-1.5,.1],[0,.1],[-1.5,1.4],[0,.1]][n],[[0,.1],[-1.5,.1],[0,.1],[-1.5,1.4]][n]];o.elbows=[[n%2?-1.4:0,0],[n%2?0:-1.4,0]];o.headY=[.6,0,-.6,0][n];o.twist=[.25,-.25,0,.1][n]},
  hop(s,o){const a=abs(sin(s.t*7));o.y=a*.16;o.sy=.94+a*.12;o.sx=1.05-a*.08;o.arms=[[0,1.2+a*1.2],[0,1.2+a*1.2]];o.legs=[a*.25,-a*.25];o.headX=-a*.2}
};
export const DANCES=['floss','disco','robot','hop'];
export const PICK={idle:'sway',walk:'springy',run:'pump',jump:'tuck',wave:'forearm'};

const mix=(a,b,k)=>{if(Array.isArray(a))return a.map((v,i)=>mix(v,b[i],k));return a+(b-a)*k};
const blend=(a,b,k)=>{if(k<=0)return a;const o={};for(const key in a)o[key]=mix(a[key],b[key],k);return o};
const take=(kind,name,s,k,side)=>{const o=blank();TAKES[kind][name||PICK[kind]](s,o,k,side);return o};

// s: {t, p (stride phase), speed (metres a second), vy, air (0..1), wave (0..1), squash, cheer}
export function animate(toy,s,takes=PICK){
  const{info}=toy;s.reach=info.reach??1;const walking=Math.min(1,s.speed/2.2),running=Math.max(0,Math.min(1,(s.speed-5)/2.6));
  let o=take('idle',takes.idle,s);
  if(walking>0){let go=take('walk',takes.walk,s);if(running>0)go=blend(go,take('run',takes.run,s),running);o=blend(o,go,walking)}
  if(s.air>0)o=blend(o,take('jump',takes.jump,s),s.air);
  const side=info.free?1:-1;
  // A hand that is holding something still swings with the stride, just less, so nobody walks with a stiff arm.
  for(let k=0;k<2;k++)if(info.carry[k]){const c=info.carry[k],a=o.arms[k],e=o.elbows[k];o.arms[k]=mix(a,[a[0]*.62,.13],c);o.elbows[k]=mix(e,[e[0]*.6-.08*walking,0],c)}
  if(s.wave>0){const w=take('wave',takes.wave,s,info.free,side),k=info.free;o.arms[k]=mix(o.arms[k],w.arms[k],s.wave);o.elbows[k]=mix(o.elbows[k],w.elbows[k],s.wave);o.headZ+=w.headZ*s.wave;o.roll+=w.roll*s.wave;o.y+=w.y*s.wave}
  if(s.cheer>0){const hop=abs(sin(s.t*12));for(let k=0;k<2;k++)if(!info.carry[k])o.arms[k]=mix(o.arms[k],[-.2,2.4+hop*.25],s.cheer)}
  if(s.pose&&s.poseK>0){const p=blank();p.legs=[...o.legs];p.lift=[...o.lift];p.y=o.y;POSES[s.pose](s,p);o=blend(o,p,s.poseK)}
  o.headY+=s.head||0;
  const q=s.squash||0;o.sy*=(1-q*.22)*(s.sy||1);o.sx*=(1+q*.16)*(s.sx||1);
  toy.root.scale.set(toy.scale*o.sx,toy.scale*o.sy,toy.scale*o.sx);
  if(toy.rig)return toy.rig(o,s,toy.scale,toy.hip,info.free);
  // Joints. As the legs spread, the hips drop so the feet stay on the floor.
  const drop=toy.hip*(1-cos(max(abs(o.legs[0]),abs(o.legs[1]))*(1-s.air)))*.45;
  toy.legs.forEach((leg,i)=>{leg.rotation.x=o.legs[i];leg.position.y=toy.legX[i]-drop+o.lift[i]*toy.hip*1.1});
  toy.body.position.y=toy.hip-drop+o.y;toy.body.rotation.set(o.lean,o.twist,o.roll);
  for(let k=0;k<2;k++){const dir=k?1:-1;toy.arms[k].rotation.set(o.arms[k][0],0,dir*o.arms[k][1]);toy.fores[k].rotation.set(o.elbows[k][0],0,o.elbows[k][1]);
    // Both hands stay on the pineapple unless this one is waving.
    if(info.single&&!(k===info.free&&(s.wave>0||s.pose==='throw')))toy.arms[k].rotation.set(sin(s.p*2)*.1*walking-.12*running,0,dir*sin(s.p)*.07*walking),toy.fores[k].rotation.set(-abs(sin(s.p))*.14*walking,0,0)}
  toy.head.rotation.set(o.headX,o.headY,o.headZ);toy.head.scale.set(s.ears||1,1,1);
}
