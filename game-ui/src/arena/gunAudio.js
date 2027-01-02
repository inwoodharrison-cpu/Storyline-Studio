// Every gun's own voice, worked out sample by sample once and then replayed, so a shot sounds the instant it fires.
const{sin,exp,PI,min,max,abs,tanh,floor}=Math;

// A small repeatable random source, so each take is a little different but stays the same from match to match.
const rng=seed=>()=>{seed=(seed*16807)%2147483647;return seed/1073741823.5-1};

// crack: the snap at the front. blast: the body. thump: the chest punch. tail: what rolls back off the buildings.
export const VOICE={
  // Heavy bolt gun: a hard crack, a deep double boom and a long rolling echo with a glassy film-reel ring.
  sniper:{len:2.2,crack:[1.25,.011],blast:[1.15,.13,5200,380],thump:[1.2,165,34,.24],tail:[.5,.55,1300],echo:[[.085,.5],[.19,.34],[.34,.22],[.56,.13],[.83,.07]],ring:[[612,.05,.5],[917,.032,.38]],mech:[[.03,.18,2100]],drive:2.2},
  rifle:{len:.5,crack:[.9,.007],blast:[.8,.052,4200,600],thump:[.75,180,62,.07],tail:[.18,.14,1800],echo:[[.07,.22],[.15,.1]],ring:[[1480,.035,.04]],mech:[[.046,.3,3100]],drive:1.8},
  smg:{len:.36,crack:[.75,.005],blast:[.62,.032,6200,1300],thump:[.48,240,105,.045],tail:[.1,.09,2600],echo:[[.052,.18]],ring:[[2240,.03,.028]],mech:[[.03,.36,4200]],drive:1.6},
  marksman:{len:1,crack:[1.05,.009],blast:[.9,.085,4600,520],thump:[.95,170,48,.13],tail:[.3,.3,1500],echo:[[.095,.34],[.22,.18],[.4,.08]],ring:[[880,.07,.22],[1322,.04,.16]],mech:[[.085,.34,2400]],drive:1.9},
  pistol:{len:.5,crack:[.95,.006],blast:[.7,.042,3600,800],thump:[.6,260,90,.05],tail:[.16,.13,2100],echo:[[.066,.24],[.13,.09]],ring:[[1180,.05,.06]],mech:[[.062,.34,3600]],drive:1.7},
  // The Premiere is a launcher: a hollow thunk and a rush of air. The blast itself comes where it lands.
  boom:{len:1.1,crack:[.4,.01],blast:[.8,.2,1500,180],thump:[1.1,130,38,.2],tail:[.45,.4,700],echo:[[.13,.28]],ring:[[236,.14,.3]],mech:[],drive:1.7},
  // A wide, fat bang with a short slap back and the shells rattling.
  shotgun:{len:1.2,crack:[1.1,.012],blast:[1.35,.11,3800,300],thump:[1.25,150,36,.2],tail:[.5,.34,1100],echo:[[.09,.4],[.21,.2],[.38,.1]],ring:[[390,.07,.12]],mech:[[.06,.14,1700]],drive:2.4},
  // Working the bolt: up and back, then forward and down.
  bolt:{len:.6,crack:[0,.001],blast:[0,.01,1000,500],thump:[0,100,60,.01],tail:[0,.01,800],echo:[],ring:[],mech:[[.02,.7,2300],[.1,.55,1500],[.33,.85,2900],[.4,.6,1900]],drive:1.2},
};

export function render(kind,sr=44100,seed=1){
  const v=VOICE[kind],n=floor(v.len*sr),x=new Float32Array(n),r=rng(seed*48271+kind.length*977),wob=1+r()*.04;
  const lp=f=>1-exp(-2*PI*f/sr);
  let low=0,tlow=0,hp=0,prev=0,ph=0;
  const[ca,cd]=v.crack,[ba,bd,f0,f1]=v.blast,[ta,h0,h1,td]=v.thump,[ra,rd,rf]=v.tail;
  for(let i=0;i<n;i++){const t=i/sr,w=r(),w2=r();
    hp=.72*(hp+w-prev);prev=w;
    low+=lp(f1+(f0-f1)*exp(-t/(bd*.7)))*(w2-low);
    tlow+=lp(rf*(.35+.65*exp(-t/rd)))*(w-tlow);
    ph+=2*PI*(h1+(h0-h1)*exp(-t/(td*.35)))*wob/sr;
    let s=hp*ca*exp(-t/cd)+low*ba*2*exp(-t/bd)+sin(ph)*ta*exp(-t/td)+tlow*ra*1.8*(1-exp(-t/.02))*exp(-t/rd);
    for(const[f,a,d]of v.ring)s+=sin(2*PI*f*wob*t)*a*exp(-t/d);
    x[i]=tanh(s*v.drive)}
  // Steel on steel: short ringing clicks for the action.
  for(const[at,a,f]of v.mech){const k=floor(at*sr),m=floor(.05*sr);for(let i=0;i<m&&k+i<n;i++){const t=i/sr;x[k+i]+=a*(r()*.55+sin(2*PI*f*wob*t)*.5+sin(2*PI*f*2.31*t)*.25)*exp(-t/.007)}}
  // Echoes come back duller each time.
  const dry=x.slice();for(const[d,g]of v.echo){const k=floor(d*wob*sr);let m=0;for(let i=k;i<n;i++){m+=lp(1900)*(dry[i-k]-m);x[i]+=m*g}}
  let peak=1e-6;for(let i=0;i<n;i++)peak=max(peak,abs(x[i]));
  const fade=floor(sr*.03);for(let i=0;i<n;i++)x[i]*=min(1,(n-i)/fade)*.94/peak;
  return x
}
