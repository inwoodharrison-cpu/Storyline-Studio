// How everything on the factory floor moves. The same feel on a 60Hz phone and a 240Hz monitor.
export const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
// A critically damped spring: off the mark at once, no overshoot, soft landing, and it can be sent somewhere new half way.
export const spring=(from,to,s,time,dt)=>{const w=2/time,x=w*dt,e=1/(1+x+.48*x*x+.235*x*x*x),c=from-to,m=(s.v+w*c)*dt;s.v=(s.v-w*m)*e;return to+(c+m)*e};
// The larger of two values without the corner where they swap over, which is felt as a hitch.
export const softMax=(a,b,k)=>{const h=Math.max(k-Math.abs(a-b),0)/k;return Math.max(a,b)+h*h*k*.25};
export const softRise=x=>.5*(x+Math.sqrt(x*x+.05));
// Moves off straight away and settles gently, 0 to 1.
const K=7.5,END=1-(1+K)*Math.exp(-K);
export const glideIn=t=>t<=0?0:t>=1?1:(1-(1+K*t)*Math.exp(-K*t))/END;

// Taking hold of the campus. While you hold it, it goes exactly where your hand goes; let go and it carries on at the speed you left it.
export function createSpin(){
  const s={turn:0,tilt:0,zoom:1,aim:{turn:0,tilt:0,zoom:1},v:{turn:0,tilt:0},near:{v:0},trail:[],bounds:null};
  const REST=.42; // seconds for the carry-on to fall to about a third
  return Object.assign(s,{
    grab(){s.v.turn=s.v.tilt=0;s.aim.turn=s.turn;s.aim.tilt=s.tilt;s.trail.length=0},
    drag(turn,tilt,at){s.aim.turn+=turn;s.aim.tilt+=tilt;s.trail.push([at,turn,tilt]);while(s.trail.length>2&&at-s.trail[0][0]>90)s.trail.shift()},
    // Speed over the last tenth of a second, in real time, so a fast mouse or screen makes no difference.
    release(at){const t=s.trail.filter(x=>at-x[0]<100);if(t.length>1&&at-t.at(-1)[0]<50){const span=Math.max(12,t.at(-1)[0]-t[0][0])/1000,sum=i=>t.slice(1).reduce((n,x)=>n+x[i],0)/span;s.v.turn=clamp(sum(1),-4.5,4.5);s.v.tilt=clamp(sum(2),-2,2)}s.trail.length=0},
    push(turn,tilt){s.v.turn+=turn;s.v.tilt+=tilt},
    closer(by,min=.42,max=1.35){s.aim.zoom=clamp(s.aim.zoom*by,min,max)},
    reset(){s.turn=s.tilt=s.aim.turn=s.aim.tilt=s.v.turn=s.v.tilt=s.near.v=0;s.zoom=s.aim.zoom=1;s.trail.length=0},
    limit(low,high,left=-Infinity,right=Infinity){for(const[k,a,b]of[['tilt',low,high],['turn',left,right]]){const v=clamp(s.aim[k],a,b);if(v!==s.aim[k]){s.aim[k]=v;s.v[k]=0}}},
    step(dt,holding){
      if(!holding&&(s.v.turn||s.v.tilt)){const fall=Math.exp(-dt/REST),far=REST*(1-fall);s.aim.turn+=s.v.turn*far;s.aim.tilt+=s.v.tilt*far;s.v.turn*=fall;s.v.tilt*=fall;if(Math.abs(s.v.turn)+Math.abs(s.v.tilt)<.002)s.v.turn=s.v.tilt=0}
      const k=1-Math.exp(-dt/.02);s.turn+=(s.aim.turn-s.turn)*k;s.tilt+=(s.aim.tilt-s.tilt)*k;s.zoom=spring(s.zoom,s.aim.zoom,s.near,.15,dt);
      return Math.abs(s.aim.turn-s.turn)+Math.abs(s.aim.tilt-s.tilt)+Math.abs(s.aim.zoom-s.zoom)>.0015;
    },
  });
}

// When to draw. Very fast screens ask for more frames than most graphics cards can fill, and dropping them unevenly is what looks like stutter:
// so either every refresh is drawn, or exactly every second one, and it does not flick between the two.
export function createPacer(){
  let refresh=16.7,run=[],last=0,halve=false,odd=false,late=0,smooth=1/60,drawn=0;
  return{
    get refresh(){return refresh},get target(){return Math.max(halve?refresh*2:refresh,1000/125)},get halve(){return halve},
    // Returns 0 to skip this refresh, or how many seconds to move things on by.
    tick(now){
      const gap=now-last;last=now;
      if(gap>1&&gap<60){run.push(gap);if(run.length>6)run.shift();if(run.length===6){const g=Math.max(...run);if(g<refresh*.97)refresh=Math.max(3.9,g)}}
      if(refresh<6.2){halve=true}else halve=false;
      if(halve&&gap<refresh*1.6&&(odd=!odd))return 0;
      const raw=(now-(drawn||now-16))/1000;drawn=now;smooth+=(Math.min(.05,raw)-smooth)*.2;
      // One late frame becomes a slightly slower moment, never a jump.
      return Math.max(.001,Math.min(raw,.05,smooth*1.7));
    },
    pause(now){last=drawn=now;late=0},
  };
}
