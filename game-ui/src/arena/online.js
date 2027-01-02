// What goes over the wire in a match, and what each side does with it.
// The host runs the clock, the bots, health and the score. Each player moves and aims on their own screen.
import {createNet} from './net.js';

const r2=v=>Math.round(v*100)/100,RATE=1/20;
const turnTo=(a,b,k)=>a+Math.atan2(Math.sin(b-a),Math.cos(b-a))*k;

export function createOnline(g){
  const peers=new Map();          // host only: id -> {name,cls,i}
  let events=[],since=0,dropped=-9,want=null,found=[],listed=null,waiting='';
  const net=createNet(message);
  const idx=a=>g.actors().indexOf(a);
  const status=text=>{waiting=text;g.menu()};
  const push=e=>{if(net.role==='host')events.push(e)};

  // ---------- getting in and out ----------
  async function ask(m){
    if(!g.name()){want=m;return g.askName()}
    status('Searching');
    try{await net.open();net.send({...m,name:g.name(),map:g.map(),cls:g.cls()})}catch(e){status(e.message)}
  }
  function leave(){if(!net.role&&!want)return;net.leave();peers.clear();events=[];want=null;waiting='';g.badge('')}
  const badge=()=>g.badge(net.role?'Game '+net.code+'  '+(g.actors().filter(a=>a.you||a.net!=null).length)+' playing':'');

  function message(m){
    if(m.t==='rooms'){found=m.rooms;listed?.(found)}
    else if(m.t==='hosted'){waiting='';peers.clear();g.hostStart()}
    else if(m.t==='joined'){status('Joined '+m.host+'. Waiting for the match to start.')}
    else if(m.t==='no'){net.leave();status(m.why)}
    else if(m.t==='closed'){const again=g.state()!=='lobby';peers.clear();events=[];g.badge('');g.lobby();
      // The one who was running it has gone: search again, and the first back opens a new game for the rest.
      if(again){status('The host left. Finding another game.');setTimeout(()=>ask({t:'quick'}),300+Math.random()*900)}else status('The host left')}
    else if(m.t==='peer'){peers.set(m.id,{name:m.name,cls:m.cls,i:-1});if(g.running())seat(m.id)}
    else if(m.t==='gone'){const p=peers.get(m.id);peers.delete(m.id);if(p&&p.i>=0&&g.actors()[p.i]){const a=g.actors()[p.i];g.seat(a,null);push({k:'seat',i:p.i,name:a.name,human:false});g.say(p.name+' left');badge()}}
    else if(m.t==='d'){if(net.role==='host')fromGuest(m.from,m.d);else if(net.role==='guest')fromHost(m.d)}
  }

  // ---------- host ----------
  const row=a=>[r2(a.x),r2(a.y),r2(a.z),r2(a.yaw),r2(a.pitch),a.grounded?1:0,a.alive?1:0,Math.round(a.hp),r2(a.ads),r2(a.speed||0),a.gun.key,a.gun.camo,a.safe>0?1:0,a.you?g.stance():a.stance||'',a.stats.kills,a.stats.deaths,a.stats.assists,a.stats.score];
  function seat(id){
    const p=peers.get(id),list=g.actors();if(!p||!list.length)return;
    // The side with fewer people on it gets them; a bot there makes way.
    const people=t=>list.filter(a=>a.team===t&&(a.you||a.net!=null)).length,team=people(1)<=people(0)?1:0;
    const a=list.find(a=>a.team===team&&!a.you&&a.net==null)||list.find(a=>!a.you&&a.net==null);if(!a)return;
    g.seat(a,{id,name:p.name,cls:p.cls});p.i=idx(a);
    push({k:'seat',i:p.i,name:p.name,human:true});g.say(p.name+' joined');badge();
    net.d({k:'start',you:p.i,...g.setup(),actors:list.map(o=>({name:o.you?g.name():o.name,team:o.team,human:o.you||o.net!=null,gun:o.gun.key,camo:o.gun.camo,perks:o.perks,x:r2(o.x),z:r2(o.z),yaw:r2(o.yaw),life:o.life||0}))},id);
  }
  function fromGuest(id,d){
    const p=peers.get(id),a=p&&g.actors()[p.i];if(!a||!d)return;
    if(d.k==='p'){if(d.life!==(a.life||0))return;const[x,y,z,yaw,pitch,grounded,ads,speed]=d.v;if(![x,y,z,yaw,pitch,ads,speed].every(Number.isFinite))return;
      a.to={x,y,z,yaw,pitch};a.grounded=!!grounded;a.ads=ads;a.speed=speed;a.stance=d.stance;g.hold(a,d.gun,d.camo)}
    else if(d.k==='hit'){const v=g.actors()[d.i];if(v&&Number.isFinite(d.amt))g.damage(v,Math.max(0,Math.min(999,d.amt)),a,{...d.info,claim:true})}
    else if(d.k==='fire'){a.safe=0;g.remoteShot(a,d.o,d.d);push({k:'fire',i:p.i,o:d.o,d:d.d})}
    else if(d.k==='toss'){g.remoteToss(a,...d.v);push({k:'toss',i:p.i,v:d.v})}
    else if(d.k==='cls')p.cls=d.cls;
  }

  // ---------- guest ----------
  function fromHost(d){
    if(d.k==='start'){waiting='';g.guestStart(d).then(badge);return}
    const list=g.actors();if(!list.length||!list.some(a=>a.you))return;
    if(d.k==='s'){
      for(const e of d.e)apply(e,list);
      g.clock(d.s,d.t);
      d.a.forEach((v,i)=>{const a=list[i];if(!a)return;const[x,y,z,yaw,pitch,grounded,alive,hp,ads,speed,gun,camo,safe,stance,kills,deaths,assists,score]=v;
        Object.assign(a.stats,{kills,deaths,assists,score});a.hp=hp;a.safe=safe?1:0;
        if(a.you)return;
        g.hold(a,gun,camo);a.to={x,y,z,yaw,pitch};a.grounded=!!grounded;a.ads=ads;a.speed=speed;a.stance=stance||'stand';
        if(!alive&&a.alive){a.alive=false;a.die=.001}});
    }else if(d.k==='over')g.over(d.s);
  }
  function apply(e,list){
    const a=list[e.i];
    if(e.k==='spawn'&&a){g.spawn(a,e);a.life=e.life;a.to={x:e.x,y:0,z:e.z,yaw:e.yaw,pitch:0}}
    else if(e.k==='kill'){const v=list[e.v],by=list[e.by];if(v&&by&&v.alive)g.kill(v,by,e.info)}
    else if(e.k==='fire'&&a&&!a.you)g.remoteShot(a,e.o,e.d);
    else if(e.k==='toss'&&a&&!a.you)g.remoteToss(a,...e.v);
    else if(e.k==='hurt'&&a?.you&&list[e.by])g.hurt(list[e.by]);
    else if(e.k==='seat'&&a&&!a.you){g.rename(a,e.name);a.net=e.human?-1:null;g.say(e.human?e.name+' joined':'A player left');badge()}
  }

  return{
    get role(){return net.role},get code(){return net.code},get waiting(){return waiting},get rooms(){return found},
    quick:()=>ask({t:'quick'}),host:()=>ask({t:'host'}),join:code=>ask({t:'join',code}),leave,badge,
    named(){const m=want;want=null;if(m)ask(m)},
    async list(done){listed=done;try{await net.open();net.send({t:'list'})}catch{}},
    // The host has started a match: everyone waiting takes a place.
    begun(){if(net.role!=='host')return;for(const id of peers.keys())seat(id);badge()},
    reset(){events=[];for(const p of peers.values())p.i=-1},
    spawned(a){if(net.role!=='host')return;a.life=(a.life||0)+1;a.to=null;push({k:'spawn',i:idx(a),x:r2(a.x),z:r2(a.z),yaw:r2(a.yaw),life:a.life})},
    killed(v,by,info){push({k:'kill',v:idx(v),by:idx(by),info})},
    hurt(a,by){if(a.net!=null)push({k:'hurt',i:idx(a),by:idx(by)})},
    fired(a,o,d){if(!net.role)return;o=o.map(r2);d=d.map(v=>Math.round(v*1000)/1000);if(net.role==='host')push({k:'fire',i:idx(a),o,d});else if(a.you)net.d({k:'fire',o,d})},
    tossed(a,v){if(net.role==='host')push({k:'toss',i:idx(a),v});else if(net.role==='guest'&&a.you)net.d({k:'toss',v})},
    // A guest's bullets are judged on the guest's own screen, where they saw them land.
    claim(a,amt,by,info,clock){if(!by.you)return;if(a.you){if(clock-dropped<1.5)return;dropped=clock}net.d({k:'hit',i:idx(a),amt,info})},
    over(score){if(net.role==='host'){flush();net.d({k:'over',s:score})}},
    frame(dt){
      if(!net.role)return;const list=g.actors();if(!list.length)return;
      const k=1-Math.exp(-14*dt);
      for(const a of list){const t=a.to;if(a.you||!t||!a.alive)continue;
        if(Math.hypot(t.x-a.x,t.z-a.z)>6){a.x=t.x;a.y=t.y;a.z=t.z}else{a.x+=(t.x-a.x)*k;a.y+=(t.y-a.y)*k;a.z+=(t.z-a.z)*k}
        a.yaw=turnTo(a.yaw,t.yaw,k);a.pitch+=(t.pitch-a.pitch)*k;a.phase+=a.grounded?(a.speed||0)*dt*1.9:0}
      since+=dt;if(since<RATE)return;since=0;
      if(net.role==='host')flush();
      else{const a=list.find(a=>a.you);if(a?.alive)net.d({k:'p',life:a.life||0,v:[r2(a.x),r2(a.y),r2(a.z),r2(a.yaw),r2(a.pitch),a.grounded?1:0,r2(a.ads),r2(a.speed||0)],stance:g.stance(),gun:a.gun.key,camo:a.gun.camo})}
    }
  };
  function flush(){if(!peers.size){events=[];return}const{s,t}=g.tally();net.d({k:'s',s,t:r2(t),a:g.actors().map(row),e:events});events=[]}
}
