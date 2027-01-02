// The rules: where you are, what hurts, what you have collected, and when you have won.
import * as THREE from 'three';
import {piece,shared} from './walkKit.js';
import {BOARDS} from './walkBoard.js';
import {createPlaces,door as doorway,glitch,LEVELS} from './walkPlaces.js';

const damp=(a,b,rate,dt)=>a+(b-a)*(1-Math.exp(-rate*dt)),{hypot,sin,cos,abs,max,min,PI}=Math;
export const TRAILS=[
  {key:'spark',title:'Sparkles',cost:60,colors:['#ffd84d','#fff']},{key:'bubble',title:'Bubbles',cost:90,colors:['#9be9f5','#ffffff','#c9f4ff']},
  {key:'fire',title:'Fire',cost:140,colors:['#ffd21f','#ff7a1a','#ff3d2e']},{key:'ghost',title:'Glitch',cost:180,colors:['#ff3d9a','#37d6ff','#ffffff']},{key:'rainbow',title:'Rainbow',cost:260,colors:['#ff5a5f','#ff9a3d','#ffd84d','#6fdc4c','#37b6ff','#b06bff']}];
export const BOOSTS=[
  {key:'heart',title:'Extra heart',say:'Six hearts instead of five',cost:150},{key:'quick',title:'Quick hands',say:'Powers come back 28% faster',cost:220},{key:'triple',title:'Triple jump',say:'One more jump in the air',cost:300}];
export const TROPHIES=[
  {key:'first',title:'First steps',say:'Finish any level',of:s=>done(s)>0},{key:'half',title:'Halfway there',say:'Finish three levels',of:s=>done(s)>=3},{key:'all',title:'Box set',say:'Finish all five levels',of:s=>LEVELS.slice(0,5).every(l=>s.levels[l.key])},
  {key:'boss',title:'Met the deadline',say:'Beat the giant clock',of:s=>!!s.levels.boss},{key:'star9',title:'Rising star',say:'Collect 9 stars',of:s=>stars(s)>=9},{key:'star18',title:'Every star',say:'Collect all 18 stars',of:s=>stars(s)>=18},
  {key:'rich',title:'Big budget',say:'Collect 500 coins',of:s=>s.coins>=500},{key:'goal',title:'Top scorer',say:'Score five goals in the Backlot',of:s=>s.goals>=5},{key:'race',title:'Ring master',say:'Finish the ring race',of:s=>s.race>0},
  {key:'fast',title:'Speed demon',say:'Finish the ring race in under 30 seconds',of:s=>s.race>0&&s.race<30},{key:'stomp',title:'Bug fixer',say:'Squash 50 glitches',of:s=>s.squashed>=50},{key:'cast',title:'Whole cast',say:'Finish a level with every character',of:s=>s.cast.length>=6}];
export const starCount=n=>(n&1)+(n>>1&1)+(n>>2&1),done=s=>Object.keys(s.levels).length,stars=s=>Object.values(s.levels).reduce((n,l)=>n+starCount(l.stars),0);
export const blank=()=>({coins:0,own:[],trail:'',levels:{},trophies:[],goals:0,race:0,squashed:0,cast:[],board:''});
const price=k=>[...TRAILS,...BOOSTS,...BOARDS].find(x=>x.key===k)?.cost||0;
export const wallet=s=>s.coins-s.own.reduce((n,k)=>n+price(k),0);
// A level opens when the one before it is finished.
export const open=(s,i)=>i===0||!!s.levels[LEVELS[i-1].key];

export function createGame({scene,factory,player,fx,sound,hud,store,who,tall,say,award,shake,hitch,results,wipe,release,look,cast}){
  const places=createPlaces(scene);
  let armed=false;
  let place=factory,run=null,invul=0,hearts=5,wt=0,race=null,squish=0,travelling=false,saveIn=0,jumps=0;
  const powers=()=>api.powers.st,s=()=>store.now;
  const change=f=>{f(store.now);for(const t of TROPHIES)if(!store.now.trophies.includes(t.key)&&t.of(store.now)){store.now.trophies.push(t.key);say('Trophy: '+t.title);sound.win()}saveIn=.8;store.show({...store.now})};
  // The door out of the factory.
  const door=doorway({group:factory.group,ticks:factory.ticks},'backlot',0,-8.6,0,'#37d6ff','The Backlot');door.allow(true);
  for(const d of[-1,1])factory.boxes.push({x0:d*2.6-.35,x1:d*2.6+.35,z0:-9,z1:-8.2,y0:0,h:5,step:false});
  const full=()=>5+(s().own.includes('heart')?1:0);
  const level=()=>LEVELS.find(l=>l.key===place.key);
  const showCoins=()=>hud({got:place.coins?.filter(c=>c.got).length||0,of:place.coins?.length||0});
  const warp=(x,y,z,yaw)=>{Object.assign(player,{x,y,z,vx:0,vy:0,vz:0,face:yaw+PI,grounded:true,on:null,trip:0});look(yaw)};

  function reset(){
    // Everything in this world back to how it started.
    for(const c of place.coins||[]){c.got=false;c.pull=0;if(c.x0==null){c.x0=c.x;c.y0=c.y;c.z0=c.z}c.x=c.x0;c.y=c.y0;c.z=c.z0}
    for(const f of place.foes||[]){if(f.extra){place.group.remove(f.g);continue}Object.assign(f,{x:f.hx,y:f.hy,z:f.hz,dead:0,stun:0});f.g.visible=true;f.g.scale.setScalar(1)}if(place.foes)place.foes=place.foes.filter(f=>!f.extra);
    for(const c of place.checks||[]){c.on=false;c.flag.material.color.set('#8d86b5')}
    for(const m of place.movers||[]){m.t=m.down=0;seat(m,m.x,m.y,m.z)}
    if(place.boss){const b=place.boss;Object.assign(b,{hp:b.full,state:'wait',t:0,round:0,flash:0});b.arms.visible=false;b.waves.forEach(w=>{w.on=w.m.visible=false});b.clock.visible=true;b.clock.position.set(0,4,0);b.clock.scale.setScalar(1);b.clock.rotation.set(0,0,0);b.core.h=7;hud({boss:1})}
    race=null;place.race?.forEach(r=>{r.g.material.opacity=.25;r.g.scale.setScalar(1)});
    place.gates?.forEach(g=>g.allow(open(s(),g.level)));hearts=full();invul=0;run=level()?{t:0,at:place.spawn,over:false}:null;
  }
  const seat=(m,x,y,z)=>{const b=m.b;m.dx=x-m.g.position.x;m.dy=y-m.g.position.y;m.dz=z-m.g.position.z;m.g.position.set(x,y,z);b.x0=x-m.w/2;b.x1=x+m.w/2;b.z0=z-m.d/2;b.z1=z+m.d/2;b.y0=y-m.high;b.h=y};
  function enter(key,at){
    place.group.visible=false;const from=place.key;place=key==='factory'?factory:places.get(key);place.group.visible=true;api.place=place;shared.arm.value=0;
    fx.clear();api.powers.stop();player.board=false;reset();
    let a=place.spawn;if(key==='backlot'){const g=place.gates.find(g=>g.key===from);if(g)a={x:g.x+sin(g.yaw)*9,y:0,z:g.z+cos(g.yaw)*9,yaw:g.yaw+PI}}if(key==='factory'&&from==='backlot')a={x:0,y:0,z:-1.2,yaw:PI};
    if(at)a=at;warp(a.x,a.y,a.z,a.yaw);if(at){safeSpot={...at};nudge(at)}const l=level();const next=LEVELS.find((l,i)=>!s().levels[l.key]&&open(s(),i));
    hud({place:key,title:place.title,hearts,full:full(),boss:l?.boss?1:null,racing:false,board:false,say:l?l.say:key==='backlot'?(next?'Next up: '+next.title:'You have finished every world'):''});showCoins();
    api.changed?.(place);if(l)sound.start();
  }
  // Close the curtain, change the set behind it, open it again.
  // A fast-travel spot that something is standing on gets shifted to the nearest clear ground.
  function nudge(a){const clear=(x,z)=>!api.blocked(x,z,.5,0,1.6)&&place.floor(x,z)>-1e9;if(clear(a.x,a.z))return;for(let r=1;r<9;r+=.6)for(let i=0;i<16;i++){const x=a.x+sin(i*PI/8)*r,z=a.z+cos(i*PI/8)*r;if(clear(x,z)){warp(x,a.y,z,a.yaw);return}}}
  function travel(key,at){if(key==='arena'){armed=false;api.onArena?.();return}if(travelling)return;travelling=true;armed=false;release();sound.whoosh();wipe(key);const done=()=>{travelling=false;setTimeout(()=>wipe(false),20)};
    // The curtain stays shut until that world's models have arrived.
    Promise.all([key==='factory'?null:places.load(key),new Promise(r=>setTimeout(r,750))]).then(()=>{try{if(place.rail?.on)place.rail.off();enter(key,at);api.warm?.()}finally{done()}},e=>{console.error(e);done();say('That world would not load. Check your connection and try again')})}

  function hurt(x,z){if(invul>0||powers().safe>0||!run||run.over)return;hearts--;invul=1.7;sound.ouch();shake(.7);hitch(.08);const d=hypot(player.x-x,player.z-z)||1;player.vx=(player.x-x)/d*11;player.vz=(player.z-z)/d*11;player.vy=6;player.grounded=false;fx.burst(player.x,player.y+1,player.z,16,{color:['#ff3d5f','#fff']});hud({hearts});if(hearts<=0)again()}
  function fall(){sound.splash();shared.splash.value.set(player.x,player.z,shared.time.value);fx.burst(player.x,place.fallAt+1,player.z,30,{color:place.splash||['#fff'],speed:7,up:9});shake(.4);
    if(run&&!run.over){hearts--;hud({hearts});if(hearts<=0)return again()}const a=run?run.at:safeSpot;warp(a.x,a.y+.2,a.z,a.yaw??0);api.powers.stop();invul=1.5}
  let safeSpot={x:0,y:0,z:30,yaw:0};
  function again(){travelling=true;release();wipe(place.key);say('Out of hearts. Back to the start');setTimeout(()=>{reset();const a=place.spawn;warp(a.x,a.y,a.z,a.yaw);hud({hearts,full:full()});showCoins();travelling=false;wipe(false)},500)}
  function squash(f,x,z){f.dead=1;f.fx=x;f.fz=z;sound.pop();hitch(.045);fx.burst(f.x,f.y+.6,f.z,20,{color:f.kind==='spike'?['#ff5a2e','#ffd21f','#fff']:f.kind==='fly'?['#b085ff','#7cf29a','#fff']:['#ff3d9a','#37d6ff','#fff'],speed:8,size:1.3});fx.ring(f.x,f.y+.4,f.z,{color:'#fff',to:2.2,life:.3});change(v=>{v.squashed++;v.coins++})}
  function win(){if(run.over)return;run.over=true;const l=level(),got=place.coins.filter(c=>c.got).length,need=Math.ceil(place.coins.length*.8),t=run.t,bits=1|(got>=need?2:0)|(t<=l.par?4:0);
    sound.win();shake(.4);api.cheer?.();for(let i=0;i<5;i++)setTimeout(()=>fx.burst(player.x+(Math.random()-.5)*4,player.y+2+Math.random()*2,player.z+(Math.random()-.5)*4,26,{color:['#ffd84d','#ff4d9d','#37d6ff','#7cf29a','#fff'],speed:8,up:5,size:1.4,life:1.3}),i*180);
    const was=s().levels[l.key],best=was?min(was.best,t):t;change(v=>{v.levels[l.key]={stars:(was?.stars||0)|bits,best};if(!v.cast.includes(who()))v.cast.push(who())});award('level-'+l.key,l.title+' finished');
    setTimeout(()=>{release();results({level:l,stars:bits,t,best,record:!!was&&t<was.best,got,of:place.coins.length,need})},1500)}

  function bossTick(b,dt,wdt){
    b.t+=wdt;const hard=1-b.hp/b.full,c=b.clock,px=player.x,pz=player.z,d=hypot(px,pz),next=(state)=>{b.state=state;b.t=0;b.did=0};
    b.flash=max(0,b.flash-dt);b.hands[0].rotation.z-=wdt*(1+hard*3);b.hands[1].rotation.z-=wdt*(3+hard*9);
    const dizzy=b.state==='dizzy',aim=Math.atan2(px,pz);if(b.hp>0&&!dizzy&&wdt)c.rotation.y+=Math.atan2(sin(aim-c.rotation.y),cos(aim-c.rotation.y))*(1-Math.exp(-2.5*wdt));
    c.rotation.z=dizzy?sin(wt*5)*.16:sin(wt*26)*.02*(1+hard*3);c.rotation.x=damp(c.rotation.x,dizzy?.42:0,5,dt);c.scale.setScalar(1+b.flash*.5);
    if(b.hp<=0){b.arms.visible=false;c.position.y-=dt*1.6;c.rotation.z+=dt*5;c.scale.setScalar(max(.01,1-b.t*.45));if(wdt&&Math.random()<.35)fx.burst((Math.random()-.5)*5,c.position.y+(Math.random()-.5)*4,(Math.random()-.5)*5,14,{color:['#ffc83d','#ff4d4d','#fff'],speed:9,size:1.7});if(b.t>2.2&&!run.over){c.visible=false;b.core.h=-99;win()}return}
    if(d<2.9&&player.y<6)hurt(0,0);
    if(b.state==='wait'){c.position.y=damp(c.position.y,4+sin(wt*2)*.2,5,dt);if(b.t>2.6)next('sweep')}
    else if(b.state==='sweep'){c.position.y=damp(c.position.y,4.6,4,dt);b.arms.visible=true;const warn=b.t<1;if(!warn){b.armA+=wdt*(1.15+hard*.75)*(b.round%2?-1:1)}b.arms.rotation.y=b.armA;b.arms.position.y=warn?sin(wt*30)*.05:0;
        if(!warn&&player.y<.95&&d<13.2){const a=b.armA,off=abs(px*sin(a)+pz*cos(a));if(off<.55)hurt(px-sin(a)*.3,pz-cos(a)*.3)}if(b.t>8){b.arms.visible=false;next('slam')}}
    else if(b.state==='slam'){const beat=1.55-hard*.4,k=(b.t%beat)/beat;c.position.y=k<.7?4+k/.7*2.4:max(3.6,6.4-(k-.7)*11);const n=Math.floor(b.t/beat);if(k>.93&&b.did===n){b.did=n+1;const w=b.waves[n%4];Object.assign(w,{on:true,r:2.5});w.m.visible=true;shake(.7);sound.slam();fx.burst(0,.3,0,22,{color:['#ffd21f','#fff'],speed:10})}if(n>=3+Math.round(hard*2)+1)next(b.round%2?'dizzy':'brood')}
    else if(b.state==='brood'){c.position.y=damp(c.position.y,4.4,4,dt);if(!b.did&&b.t>.7){b.did=1;sound.horn();for(let i=0;i<2+Math.round(hard*2);i++){const a=b.round+i*2.1,g=glitch(i%3===2?'fly':'walk'),x=sin(a)*8,z=cos(a)*8;g.position.set(x,0,z);place.group.add(g);const y=i%3===2?1.1:0;place.foes.push({g,kind:i%3===2?'fly':'walk',x,y,z,hx:x,hy:y,hz:z,range:9,dead:0,stun:.8,face:0,phase:i,r:.75,extra:true});fx.ring(x,.2,z,{color:'#ff3d9a',to:2})}}if(b.t>2.4)next('dizzy')}
    else if(dizzy){c.position.y=damp(c.position.y,3.3,4,dt);if(Math.random()<.2&&wdt)fx.trail(c.position.x+(Math.random()-.5)*3,c.position.y+3.4,(Math.random()-.5)*3,{color:['#ffd84d','#fff'],size:1.2});if(!b.did){b.did=1;say('It is dizzy. Hit it now!')}if(b.t>5.5){b.round++;next('sweep')}}
    for(const w of b.waves)if(w.on){w.r+=wdt*(8+hard*3);w.m.scale.set(w.r,w.r,6);w.m.position.y=.25;if(abs(d-w.r)<.5&&player.y<.6)hurt(0,0);if(w.r>15){w.on=w.m.visible=false}}
  }

  const api={
    place,powers:null,places,
    get hearts(){return hearts},get full(){return full()},get wallet(){return wallet(s())},get invul(){return invul},get run(){return run},travel,enter,
    inside:(x,z,r)=>place.inside(x,z,r),
    // What is underfoot at this height, and which piece it is.
    under(x,y,z,r=.3){let top=place.floor(x,z),on=null;if(place.rail&&!place.rail.on)top=Math.max(top,place.rail.floorAt(x,y,z));for(const b of place.boxes)if(b.step&&b.h<=y+.1&&b.h>top&&x>b.x0-r&&x<b.x1+r&&z>b.z0-r&&z<b.z1+r){top=b.h;on=b}return{top,on}},
    blocked(x,z,r,y,h){for(const b of place.boxes)if(x>b.x0-r&&x<b.x1+r&&z>b.z0-r&&z<b.z1+r&&y<b.h-(b.step?.08:.35)&&y+h>(b.y0??0))return true;return false},
    roof(x,y,z,h){for(const b of place.boxes)if((b.y0??0)>0&&x>b.x0&&x<b.x1&&z>b.z0&&z<b.z1&&y+h>b.y0&&y<b.y0)return true;return false},
    air:()=>1+(s().own.includes('triple')?1:0),
    jumps:n=>n==null?jumps:jumps=n,
    used(){},
    // ---- what powers can do to the world ----
    stun(x,y,z,r,t){for(const f of place.foes||[])if(!f.dead&&hypot(f.x-x,f.z-z)<r)f.stun=t},
    drag(x,y,z,r,k){for(const f of place.foes||[]){const d=hypot(f.x-x,f.z-z);if(!f.dead&&d<r&&d>.6){f.x+=(x-f.x)/d*k;f.z+=(z-f.z)/d*k;f.stun=max(f.stun,.3)}}for(const c of place.coins||[])if(!c.got&&hypot(c.x-x,c.y-y,c.z-z)<r*.7)c.pull=1},
    blast(x,y,z,r,dmg){let n=0;for(const f of place.foes||[])if(!f.dead&&hypot(f.x-x,f.y+.5-y,f.z-z)<r+.5){squash(f,x,z);n++}
      const b=place.boss;if(b&&b.hp>0&&!b.flash&&hypot(x,z)<r+2.9&&y<8){const k=b.state==='dizzy'?2:1;b.hp=max(0,b.hp-max(.5,dmg)*k);b.flash=.28;sound.bell();shake(.5);hitch(.06);fx.burst(x*.4,3.6,z*.4,22,{color:['#ffc83d','#fff'],speed:9});hud({boss:b.hp/b.full});if(b.hp<=0){b.state='gone';b.t=0;sound.boom();say('You beat the Deadline!');for(const f of place.foes)if(!f.dead)squash(f,0,0)}n++}
      const k=place.ball;if(k&&!k.won&&hypot(k.x-x,k.z-z)<r+.8){const d=hypot(k.x-x,k.z-z)||1;k.vx+=(k.x-x)/d*13;k.vz+=(k.z-z)/d*13;k.vy+=6;n++}return n},
    foeNear(x,y,z,r){for(const f of place.foes||[])if(!f.dead&&hypot(f.x-x,f.y+.5-y,f.z-z)<r+.3)return true;return!!(place.boss&&place.boss.hp>0&&hypot(x,z)<3.1&&y<8)},
    // ---- things you can press E at ----
    near(){
      if(place===factory){if(hypot(player.x-door.x,player.z-door.z)<2.6)return{kind:'go',to:'backlot',say:'Go outside to the Backlot',color:'#37d6ff'};return null}
      if(place.home&&hypot(player.x-place.home.x,player.z-place.home.z)<3)return{kind:'go',to:'factory',say:'Back to the factory',color:'#8f7bff'};
      if(place.arenaDoor&&hypot(player.x-place.arenaDoor.x,player.z-place.arenaDoor.z)<3.4)return{kind:'go',to:'arena',say:'Play 5 v 5 in the Arena',color:'#ff7a1a'};
      for(const g of place.gates||[])if(hypot(player.x-g.x,player.z-g.z)<3.4)return open(s(),g.level)?{kind:'go',to:g.key,say:'Play '+g.title,color:g.color}:{kind:'shut',say:'Finish '+LEVELS[g.level-1].title+' first',color:'#a9a3cf'};
      if(!race)for(const u of place.uses||[])if(hypot(player.x-u.x,player.z-u.z)<u.r)return u;return null},
    act(p){if(p.kind==='go')travel(p.to);else if(p.kind==='shut'){sound.no();say(p.say)}else if(p.kind==='race')api.startRace()},
    startRace(){race={i:0,t:0};player.board=true;hud({racing:true,board:true});warp(2,0,36,-PI/2);sound.start();say('Follow the yellow rings')},
    // Where to go next, for the arrow and the floor marker.
    goal(){
      if(race)return{...place.race[race.i],color:'#ffd21f'};
      if(place===factory)return null;
      if(place.key==='backlot'){const i=LEVELS.findIndex((l,i)=>!s().levels[l.key]&&open(s(),i));if(i<0)return null;const g=place.gates[i];return{x:g.x+sin(g.yaw)*1.6,z:g.z+cos(g.yaw)*1.6,color:g.color}}
      if(place.boss||!(place.goal||place.checks.length))return null;const c=place.checks.find(c=>!c.on)||place.goal;if(!c)return null;return{x:c.rx??c.x,z:c.rz??c.z,y:c.y,color:'#ffd21f'}},
    buy(k){const st=s();if(st.own.includes(k)||wallet(st)<price(k))return false;change(v=>{v.own.push(k);if(TRAILS.some(t=>t.key===k))v.trail=k;if(BOARDS.some(t=>t.key===k))v.board=k});sound.win();if(k==='heart'){hearts=full();hud({hearts,full:full()})}return true},
    wear(k){change(v=>{if(BOARDS.some(t=>t.key===k))v.board=k;else v.trail=v.trail===k?'':k})},
    // Coins won by riding.
    earn(n){change(v=>{v.coins+=n})},
    retry(){enter(place.key)},

    tick(dt,t){
      const st=powers(),frozen=st.freeze>0,wdt=frozen?0:dt;wt+=wdt;shared.time.value=wt;invul=max(0,invul-dt);squish=max(0,squish-dt);shared.feet.value.set(player.x,player.y,player.z);
      if(saveIn>0&&(saveIn-=dt)<=0)store.keep();
      for(const f of place.ticks)f(wt,wdt);
      // Portals: walk or ride into one and you are through. It arms once you are clear of them all.
      if(!race&&!travelling){let hit_=null,clear=true;
        const test=(g,act)=>{const d=hypot(player.x-g.x,player.z-g.z);if(d<3)clear=false;if(d<1.5&&player.y<(g.y||0)+3)hit_=act};
        if(place===factory)test(door,{kind:'go',to:'backlot'});
        else{if(place.home)test(place.home,{kind:'go',to:'factory'});if(place.arenaDoor)test(place.arenaDoor,{kind:'go',to:'arena'});for(const g of place.gates||[])test(g,open(s(),g.level)?{kind:'go',to:g.key}:{kind:'shut',say:'Finish '+LEVELS[g.level-1].title+' first'})}
        if(clear)armed=true;else if(hit_&&armed){armed=false;api.act(hit_)}}
      if(place===factory)return;
      if(run&&!run.over){run.t+=wdt}
      if(player.grounded&&!run&&player.on==null&&hypot(player.x,player.z)<54)safeSpot={x:player.x,y:0,z:player.z,yaw:0};
      // Platforms that move, and ones that give way.
      for(const m of place.movers){let x=m.x,y=m.y,z=m.z;if(m.move){const[a,amp,sp]=m.move;m.t+=wdt;const o=sin(m.t*sp)*amp;if(a==='x')x+=o;else if(a==='y')y+=o;else z+=o}
        if(m.fall){if(player.on===m.b&&!m.t&&!frozen)m.t=.001;if(m.t){m.t+=wdt;if(m.t<.75){x+=sin(wt*60)*.05;m.g.rotation.z=sin(wt*50)*.02}else if(m.t<4){m.down+=wdt*16;y-=m.down*(m.t-.75)*.9;m.g.rotation.z+=wdt*.4}else{m.t=m.down=0;m.g.rotation.z=0;m.g.position.set(x,y,z);fx.ring(x,y+.1,z,{color:'#fff',to:m.w*.7,life:.35})}}}
        seat(m,x,y,z);if(player.on===m.b&&!(m.fall&&m.t>.75)){player.x+=m.dx;player.z+=m.dz;if(player.grounded)player.y=m.b.h}}
      // Coins spin together, and fly to you when called.
      if(place.coins.length){const im=place.coinMesh,M=api.m4,Q=api.q4,P=api.v3,S=api.s3;Q.setFromAxisAngle(api.up,t*2.6);let changed=false;
        for(const c of place.coins){if(c.got){im.setMatrixAt(c.i,api.zero);continue}const d=hypot(player.x-c.x,player.y+.8-c.y,player.z-c.z);if(st.magnet>0&&d<15)c.pull=1;if(c.pull){const k=min(d,dt*(10+c.pull*14));c.pull+=dt;c.x+=(player.x-c.x)/(d||1)*k;c.y+=(player.y+.8-c.y)/(d||1)*k;c.z+=(player.z-c.z)/(d||1)*k}
          if(d<1.15||(d<1.8&&abs(player.y+.8-c.y)<1.6&&hypot(player.x-c.x,player.z-c.z)<1)){c.got=true;changed=true;sound.coin();fx.burst(c.x,c.y,c.z,7,{color:['#ffd84d','#fff'],speed:3.5,life:.45});im.setMatrixAt(c.i,api.zero);continue}
          im.setMatrixAt(c.i,M.compose(P.set(c.x,c.y+sin(t*2.4+c.i*.6)*.1,c.z),Q,S.setScalar(1)))}im.instanceMatrix.needsUpdate=true;if(changed){change(v=>{v.coins++});showCoins()}}
      for(const p of place.pads){p.t=max(0,p.t-dt);if(p.mesh){const k=p.t>0?sin(p.t*22)*p.t*.7:0;p.mesh.scale.set(1+k*.4,1-k,1+k*.4)}if(player.grounded&&!p.t&&hypot(player.x-p.x,player.z-p.z)<p.r&&abs(player.y-p.y)<.7){player.vy=p.power;player.launch=null;
        // With somewhere to go, the throw is worked out so it lands there: 2 above it, whoever you are and however you ran in.
        if(p.to){const h=p.to.y-player.y,peak=p.peak??h+2.1,vy=Math.sqrt(36*peak);player.vy=vy;player.launch={x:p.to.x,z:p.to.z,from:player.y,t:vy/18+Math.sqrt(2*(peak-h)/25)}}
        player.grounded=false;player.boing=true;player.squash=-.8;player.coyote=0;p.t=.45;jumps=0;sound.boing();fx.ring(p.x,p.y+.5,p.z,{color:'#fff',to:2.4,life:.35});fx.burst(p.x,p.y+.4,p.z,12,{color:['#fff','#ffd84d'],speed:4,up:5})}}
      // Glitches wander, chase, get stamped on.
      for(const f of place.foes){if(f.dead){f.dead+=dt;const k=max(0,1-(f.dead-1)*5);f.g.scale.set(1.5-k*.5,k,1.5-k*.5);f.g.visible=k>0;continue}
        const dx=player.x-f.x,dz=player.z-f.z,d=hypot(dx,dz),dy=player.y-f.y,body=f.g.userData.body;f.stun=max(0,f.stun-wdt);
        if(!f.stun&&wdt){const chase=d<6.5&&abs(dy)<2.5,tx=chase?player.x:f.hx+sin(wt*.6+f.phase)*f.range,tz=chase?player.z:f.hz+cos(wt*.45+f.phase)*f.range,a=Math.atan2(tx-f.x,tz-f.z),v=(chase?2.5:1.3)*wdt;f.face+=Math.atan2(sin(a-f.face),cos(a-f.face))*(1-Math.exp(-7*wdt));
          f.x=max(f.hx-f.range,min(f.hx+f.range,f.x+sin(a)*v));f.z=max(f.hz-f.range,min(f.hz+f.range,f.z+cos(a)*v));if(f.kind==='fly')f.y=f.hy+sin(wt*2+f.phase)*.35}
        // They stutter, like a bad file.
        const tick=Math.floor(wt*9+f.phase*3);f.g.position.set(f.x+(tick%7===0?.09:0),f.y+(f.kind==='fly'?0:abs(sin(wt*8+f.phase))*.14),f.z);f.g.rotation.y=f.face;body.scale.set(1+(tick%5===0?.16:0),1-(tick%5===0?.1:0),1);body.rotation.z=f.stun?sin(wt*18)*.25:0;
        if(d<1.15&&player.vy<-1&&dy>.35&&dy<1.7&&f.kind!=='spike'){squash(f,player.x,player.z);player.vy=player.held?10.5:8;player.grounded=false;jumps=0;player.squash=-.5}
        else if(d<.95&&dy>-1.2&&dy<1.15){if(st.safe>0&&st.bounce)squash(f,player.x,player.z);else if(!f.stun)hurt(f.x,f.z)}}
      for(const h of place.hurts){
        if(h.kind==='pole'){h.a+=h.speed*wdt;h.g.rotation.y=h.a;const dx=player.x-h.x,dz=player.z-h.z,d=hypot(dx,dz),off=abs(dx*sin(h.a)+dz*cos(h.a));if(d<h.len+.2&&d>.4&&off<.5&&player.y-h.y<.72&&player.y-h.y>-1.4)hurt(h.x,h.z)}
        else{const u=(wt+h.shift)%(h.on+h.off);h.lit=u<h.on;const soon=!h.lit&&u>h.on+h.off-.4;h.beams.forEach(b=>{b.visible=h.lit||soon&&Math.floor(wt*20)%2===0;const k=h.lit?1:.3;b.scale.set(k,1,k)});if(h.lit){const dx=player.x-h.x,dz=player.z-h.z,along=dx*cos(h.yaw)-dz*sin(h.yaw),off=dx*sin(h.yaw)+dz*cos(h.yaw);if(abs(along)<h.w/2&&abs(off)<.45&&player.y-h.y<1.75&&player.y-h.y>-1)hurt(h.x+sin(h.yaw)*-Math.sign(off||1),h.z+cos(h.yaw)*-Math.sign(off||1))}}}
      for(const c of place.checks){const p=c.flag.geometry.attributes.position,r=c.flag.userData.rest;for(let i=0;i<p.count;i++)p.setZ(i,sin(wt*5+r[i*3]*4)*.1*(r[i*3]+.55));p.needsUpdate=true;
        if(!c.on&&run&&hypot(player.x-c.rx,player.z-c.rz)<3.2&&abs(player.y-c.y)<1.5){c.on=true;c.flag.material.color.set('#ffc83d');run.at={x:c.rx,y:c.y,z:c.rz,yaw:c.yaw};hearts=full();hud({hearts});sound.check();say('Checkpoint. Hearts refilled');fx.burst(c.x,c.y+2,c.z,22,{color:['#ffc83d','#fff'],speed:5})}}
      if(place.goal&&run&&!run.over&&hypot(player.x-place.goal.x,player.z-place.goal.z)<1.9&&abs(player.y-place.goal.y)<2.5)win();
      if(place.boss&&run&&!run.over)bossTick(place.boss,dt,wdt);
      // The football.
      const k=place.ball;if(k){const dx=k.x-player.x,dz=k.z-player.z,d=hypot(dx,dz);if(d<1.15&&player.y-k.y<1&&!k.won){const v=hypot(player.vx,player.vz)*1.35+2.4;k.vx=dx/d*v;k.vz=dz/d*v;k.vy=max(k.vy,v*.2);k.x=player.x+dx/d*1.16;k.z=player.z+dz/d*1.16;if(v>5)sound.kick()}
        k.vy-=20*wdt;k.x+=k.vx*wdt;k.y+=k.vy*wdt;k.z+=k.vz*wdt;const fl=api.under(k.x,k.y,k.z,0).top+.55;if(k.y<fl){k.y=fl;k.vy=abs(k.vy)>2?-k.vy*.55:0}const drag=Math.exp(-wdt*(k.y<fl+.05?.9:.2));k.vx*=drag;k.vz*=drag;if(api.blocked(k.x,k.z,.45,k.y-.4,.8)&&!k.won){k.x-=k.vx*wdt*1.5;k.z-=k.vz*wdt*1.5;k.vx*=-.6;k.vz*=-.6}
        k.g.position.set(k.x,k.y,k.z);k.g.rotation.x+=k.vz*wdt/.55;k.g.rotation.z-=k.vx*wdt/.55;
        if(!k.won&&k.x>k.goal.x&&k.x<k.goal.x+1.6&&k.z>k.goal.z0&&k.z<k.goal.z1&&k.y<k.goal.h){k.won=2.2;sound.win();say('Goal! Ten coins');change(v=>{v.goals++;v.coins+=10});fx.burst(k.x,2,k.z,60,{color:['#ffd84d','#ff4d9d','#37d6ff','#fff'],speed:10,up:6,size:1.4,life:1.2});award('goal','Goal!')}
        if(k.won&&(k.won-=dt)<=0||k.y<-2||hypot(k.x,k.z)>57)Object.assign(k,{x:k.home[0],z:k.home[1],y:3,vx:0,vy:0,vz:0,won:0})}
      if(race){race.t+=wdt;const r=place.race[race.i];place.race.forEach((o,i)=>{const on=i===race.i;o.g.material.opacity=i<race.i?0:on?1:.25;o.g.scale.setScalar(on?1+sin(wt*6)*.06:1)});
        if(hypot(player.x-r.x,player.z-r.z)<2.3&&player.y<5){sound.reel();fx.ring(r.x,r.y+.3,r.z,{color:'#ffd21f',flat:false,yaw:r.g.rotation.y,from:1.7,to:4,life:.4});if(++race.i>=place.race.length){const tt=race.t;race=null;hud({racing:false});place.race.forEach(o=>{o.g.material.opacity=.25});sound.win();say('Ring race done in '+tt.toFixed(1)+' seconds');change(v=>{v.race=v.race?min(v.race,tt):tt;v.coins+=25});award('race','Ring race')}}
        else if(race.t>120){race=null;hud({racing:false});say('Too slow. Try the race again');place.race.forEach(o=>{o.g.material.opacity=.25})}}
      if(player.y<place.fallAt&&!travelling)fall();
      const tr=s().trail;if(tr&&hypot(player.vx,player.vz)>3&&(api.trailT=(api.trailT||0)+dt)>.05){api.trailT=0;const c=TRAILS.find(x=>x.key===tr);fx.trail(player.x,player.y+.35,player.z,{color:c.colors,size:tr==='bubble'?1.5:1,spread:.5,up:tr==='bubble'?1.5:.4,life:.9})}
    },
    clock:()=>race?race.t:run?run.t:null,
    m4:new THREE.Matrix4(),q4:new THREE.Quaternion(),v3:new THREE.Vector3(),s3:new THREE.Vector3(),up:new THREE.Vector3(0,1,0),zero:new THREE.Matrix4().makeScale(0,0,0),
    dispose(){places.dispose()},places,door
  };
  return api;
}

// The board you stand on.
export const makeBoard=()=>piece(k=>{k.with({rough:.3,metal:.3}).box('#4a2bd0',.72,.1,2.1,0,.28,0,0,.05);k.box('#ff4d9d',.5,.03,1.5,0,.34,0,0,.01);for(const s of[-1,1]){k.cyl('#37d6ff',.22,.3,.1,0,.18,s*.62,0,0,18,true);k.box('#ffc83d',.72,.11,.18,0,.28,s*.8,0,.04)}});
