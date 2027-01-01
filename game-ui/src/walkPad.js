// Controller support: sticks with a round dead zone and a response curve, buttons as presses, rumble,
// and moving round the menus without a mouse.
const{abs,min,max,hypot,cos,sin,PI}=Math;

// The browser's standard layout.
export const NAMES=['a','b','x','y','lb','rb','lt','rt','back','start','l3','r3','up','down','left','right'];

export function stick(x,y,dead=.12,outer=.95){
  const m=hypot(x,y);if(m<=dead)return[0,0,0];const k=min(1,(m-dead)/(outer-dead));return[x/m*k,y/m*k,k]
}
// Gentle near the middle for aiming, quick at the edge for turning.
export const curve=k=>.38*k+.62*k*k*k;

export function createPad(){
  const was=new Array(NAMES.length).fill(false),s={on:false,lx:0,ly:0,rx:0,ry:0,turn:0,lm:0};let gp=null,full=0;
  return{
    state:s,
    held:n=>was[NAMES.indexOf(n)],
    // Reads the first controller and reports presses and releases.
    poll(dt,press,release){
      const list=navigator.getGamepads?.()||[];gp=null;for(const p of list)if(p&&p.connected&&(p.mapping==='standard'||!gp))gp=p;
      if(!gp){if(s.on){NAMES.forEach((n,i)=>{if(was[i]){was[i]=false;release(n)}});Object.assign(s,{on:false,lx:0,ly:0,rx:0,ry:0,turn:0,lm:0})}return s}
      const[lx,ly,lm]=stick(gp.axes[0]||0,gp.axes[1]||0,.14),[rx,ry,rm]=stick(gp.axes[2]||0,gp.axes[3]||0,.11),out=curve(rm);
      s.lx=lx;s.ly=ly;s.lm=lm;s.rx=rm?rx/rm*out:0;s.ry=rm?ry/rm*out:0;
      // Holding the stick right over picks up turning speed.
      full=rm>.96?min(1,full+dt*3.2):0;s.turn=full;
      for(let i=0;i<NAMES.length;i++){const b=gp.buttons[i],now=!!b&&(b.pressed||b.value>(i===6||i===7?.35:.5));if(now!==was[i]){was[i]=now;s.on=true;(now?press:release)(NAMES[i])}}
      if(lm>.2||rm>.2)s.on=true;
      return s
    },
    rumble(strong=.5,weak=.5,ms=120){try{gp?.vibrationActuator?.playEffect('dual-rumble',{duration:ms,strongMagnitude:min(1,strong),weakMagnitude:min(1,weak)})?.catch?.(()=>{})}catch{}}
  };
}

// ---- menus ----
const PICK='button:not(:disabled),input,select,a[href],[role="button"]';
// Only what is on top and on screen can be chosen.
function reachable(){
  return[...document.querySelectorAll(PICK)].filter(e=>{const r=e.getBoundingClientRect();if(r.width<4||r.height<4)return false;
    const x=r.left+r.width/2,y=r.top+r.height/2;if(x<0||y<0||x>innerWidth||y>innerHeight){return!!e.closest('[role="dialog"],[data-scroll]')}
    const at=document.elementFromPoint(x,y);return!!at&&(e===at||e.contains(at)||at.contains(e)&&at.tagName==='LABEL')})
}
export function navigate(dir){
  document.body.classList.add('pad');
  const els=reachable();if(!els.length)return;const now=els.includes(document.activeElement)?document.activeElement:null;
  if(!now){(els.find(e=>e.matches('.primary,[data-first]'))||els[0]).focus();return}
  if(now.tagName==='INPUT'&&now.type==='range'&&(dir==='left'||dir==='right')){
    const set=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set,step=+now.step||1;
    set.call(now,String(max(+now.min,min(+now.max,+now.value+(dir==='right'?step:-step)))));now.dispatchEvent(new Event('input',{bubbles:true}));return}
  const a=now.getBoundingClientRect(),ax=a.left+a.width/2,ay=a.top+a.height/2,[vx,vy]={up:[0,-1],down:[0,1],left:[-1,0],right:[1,0]}[dir];
  let best=null,score=1e9;
  for(const e of els){if(e===now)continue;const r=e.getBoundingClientRect(),dx=r.left+r.width/2-ax,dy=r.top+r.height/2-ay,along=dx*vx+dy*vy,off=abs(dx*vy-dy*vx);
    if(along<6)continue;const v=along+off*2.2;if(v<score){score=v;best=e}}
  if(best){best.focus();best.scrollIntoView({block:'nearest',inline:'nearest'})}
}
export function choose(){const e=document.activeElement;if(e&&e!==document.body){if(e.type==='checkbox'){e.click();return true}e.click();return true}navigate('down');return false}
