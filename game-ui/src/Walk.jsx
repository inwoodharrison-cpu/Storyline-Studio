// Walk the factory as the Director. Third person, real stations, real work on the belt.
import React,{useEffect,useRef,useState} from 'react';
import * as THREE from 'three';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {ArrowUp,DoorOpen,Eye,Hand,Megaphone,Settings,Volume2,VolumeX,Zap} from 'lucide-react';
import {NAMES} from './cast.js';
import {loadToys} from './walkToys.js';
import {animate} from './walkAnim.js';
import CharacterSelect,{PICKS} from './CharacterSelect.jsx';
import {createStage} from './walkStage.js';
import JobPanel from './JobPanel.jsx';
import {KEYS,JOBS,progress} from './walkJobs.js';
import {createLook,autoLevel,LEVEL,LEVELS} from './walkGfx.js';
import {createWorld,signFont,HALL,PLACES,NORTH_BELT,SOUTH_BELT} from './walkWorld.js';
import './walk.css';

const damp=(a,b,rate,dt)=>a+(b-a)*(1-Math.exp(-rate*dt));
const turn=(a,b,rate,dt)=>a+Math.atan2(Math.sin(b-a),Math.cos(b-a))*(1-Math.exp(-rate*dt));
const load=(k,d)=>{try{return JSON.parse(localStorage.getItem('storyline-walk-'+k))??d}catch{return d}};
const save=(k,v)=>{try{localStorage.setItem('storyline-walk-'+k,JSON.stringify(v))}catch{}};
const REELS='reels-'+new Date().toISOString().slice(0,10); // they come back every day
const DEFAULTS={fov:60,look:1,invert:false,sound:true,first:false,graphics:'auto',motion:!matchMedia('(prefers-reduced-motion:reduce)').matches};
const WALK=4.6,SPRINT=8.6,RADIUS=.55;

// Tiny made-up sounds, so nothing has to be downloaded.
function noises(on){
  let ctx=null,noise=null,bed=null;
  const ready=()=>{if(!on())return null;if(!ctx){const A=window.AudioContext||window.webkitAudioContext;if(!A)return null;ctx=new A();noise=ctx.createBuffer(1,ctx.sampleRate*.2,ctx.sampleRate);const d=noise.getChannelData(0);for(let i=0;i<d.length;i++)d[i]=Math.random()*2-1}if(ctx.state==='suspended')ctx.resume();return ctx};
  const tone=(from,to,len,vol,type='sine',wait=0)=>{const c=ready();if(!c)return;const o=c.createOscillator(),g=c.createGain(),at=c.currentTime+wait;o.type=type;o.frequency.setValueAtTime(from,at);o.frequency.exponentialRampToValueAtTime(to,at+len);g.gain.setValueAtTime(vol,at);g.gain.exponentialRampToValueAtTime(.001,at+len);o.connect(g).connect(c.destination);o.start(at);o.stop(at+len+.02)};
  const puff=(freq,len,vol)=>{const c=ready();if(!c)return;const s=c.createBufferSource(),f=c.createBiquadFilter(),g=c.createGain(),at=c.currentTime;s.buffer=noise;f.type='lowpass';f.frequency.value=freq;g.gain.setValueAtTime(vol,at);g.gain.exponentialRampToValueAtTime(.001,at+len);s.connect(f).connect(g).connect(c.destination);s.start(at);s.stop(at+len)};
  return{wake:ready,step:run=>puff(run?900:620,.09,run?.22:.14),jump:()=>tone(220,480,.18,.12,'triangle'),land:()=>puff(300,.16,.35),
    reel:()=>[660,880,1320].forEach((f,i)=>tone(f,f,.18,.1,'sine',i*.07)),open:()=>tone(420,700,.12,.09,'triangle'),hi:()=>{tone(520,780,.14,.1,'square');tone(780,620,.16,.08,'square',.13)},horn:()=>{tone(311,300,.5,.13,'sawtooth');tone(392,380,.5,.1,'sawtooth')},
    // The factory floor: a low rumble, a motor hum, and now and then something clanks.
    bed:()=>{const c=ready();if(!c||bed)return;const out=c.createGain(),n=c.createBufferSource(),f=c.createBiquadFilter(),o=c.createOscillator(),g=c.createGain();out.gain.value=0;out.gain.linearRampToValueAtTime(1,c.currentTime+2);
      n.buffer=noise;n.loop=true;f.type='lowpass';f.frequency.value=170;const ng=c.createGain();ng.gain.value=.09;n.connect(f).connect(ng).connect(out);o.type='triangle';o.frequency.value=58;g.gain.value=.018;o.connect(g).connect(out);out.connect(c.destination);n.start();o.start();bed={out,stop:()=>{n.stop();o.stop();out.disconnect()}}},
    clank:()=>{const f=380+Math.random()*500;tone(f,f*.92,.22,.018,'square');tone(f*2.7,f*2.6,.12,.01,'sine',.01)},
    quiet:()=>{bed?.stop();bed=null},
    close:()=>ctx?.close()};
}

export default function Walk({data,stations,next,words,blocked,onStation,onEpisode,onNext,onLeave}){
  const box=useRef(),map=useRef(),arrow=useRef(),stick=useRef(),knob=useRef();
  const [opts,setOpts]=useState(()=>({...DEFAULTS,...load('opts',{})})),[menu,setMenu]=useState(false),[prompt,setPrompt]=useState(null),[reels,setReels]=useState(()=>load(REELS,[])),[toast,setToast]=useState(''),[ready,setReady]=useState(false),[run,setRun]=useState(false),[locked,setLocked]=useState(false),[touch]=useState(()=>matchMedia('(pointer:coarse)').matches),[failed,setFailed]=useState(''),[phase,setPhase]=useState('pick'),[who,setWho]=useState(()=>{const w=load('who',0);return w>=0&&w<6?w:0});
  const tag=useRef();
  const [board,setBoard]=useState(null),[counts,setCounts]=useState({}),[tracked,setTracked]=useState(null),[gain,setGain]=useState(null),[atResearch,setAtResearch]=useState(false);
  useEffect(()=>{fetch('/api/walk',{credentials:'same-origin',cache:'no-store'}).then(r=>r.ok?r.json():null).then(b=>b&&setBoard(b)).catch(()=>{})},[]);
  useEffect(()=>{if(!gain)return;const t=setTimeout(()=>setGain(null),2700);return()=>clearTimeout(t)},[gain]);
  useEffect(()=>{setTracked(null)},[who]);
  const got=useRef(null);got.current||=progress();
  const tally=w=>Object.fromEntries(JOBS[w].map(j=>[j.id,got.current.list(KEYS[w],j.id).length]));
  useEffect(()=>{setCounts(tally(who))},[who]);
  // A finished job goes to the studio, which holds the points. If it cannot be reached, it is tried again.
  const sending=useRef(new Set()),failedAt=useRef({});
  const claim=(w,job)=>{const k=KEYS[w]+job.id;if(sending.current.has(k)||live.current.board?.done?.[KEYS[w]]?.includes(job.id)||Date.now()-(failedAt.current[k]||0)<8000)return;sending.current.add(k);
    fetch('/api/walk/done',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({character:KEYS[w],job:job.id})}).then(r=>{if(!r.ok)throw 0;return r.json()}).then(b=>{
      live.current.board=b;setBoard(b);if(b.awarded){const up=Math.floor(b.xp[KEYS[w]]/100)>Math.floor((b.xp[KEYS[w]]-b.awarded)/100);setGain({xp:b.awarded,say:up?'Level '+(Math.floor(b.xp[KEYS[w]]/100)+1)+'!':job.say,color:PICKS[w].color,n:Date.now()});api.current.cheer?.()}})
      .catch(()=>{failedAt.current[k]=Date.now();setToast('Could not save that XP yet. It will try again.')}).finally(()=>sending.current.delete(k))};
  // Something happened on the floor: count it toward any of your jobs that care.
  const note=(kind,key,id)=>{const w=live.current.who;for(const j of JOBS[w]){if(j.kind!==kind||(id&&j.id!==id)||(j.only!=null&&j.only!==key))continue;
      const added=got.current.add(KEYS[w],j.id,key??0);if(added)setCounts(tally(w));if(got.current.list(KEYS[w],j.id).length>=j.need)claim(w,j)}};
  const sendIdea=async text=>{try{const r=await fetch('/api/ideas/own',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({idea:text})}),j=await r.json().catch(()=>({}));
      if(!r.ok||j.error)return j.error||j.detail||'The studio did not take that. Try again.';note('idea',j.episode_id);setToast('Sent to Research');return''}catch{return'Could not reach the studio. Try again.'}};
  const live=useRef({}),api=useRef({});
  const pickOne=i=>{if(i===who)return;setWho(i);save('who',i);api.current.choose?.(i)};
  live.current={pickOne,note,claim,board,tracked,data,next,words,blocked,opts,menu,run,who,onStation,onEpisode,onNext,reels};
  useEffect(()=>{save('opts',opts)},[opts]);
  useEffect(()=>{if(blocked||menu){if(document.pointerLockElement)document.exitPointerLock();api.current.release?.()}},[blocked,menu]);
  useEffect(()=>{if(!toast)return;const t=setTimeout(()=>setToast(''),3200);return()=>clearTimeout(t)},[toast]);

  const [models,setModels]=useState(null);
  useEffect(()=>{let gone=false;Promise.all([loadToys(),signFont()]).then(([toys])=>{if(!gone)setModels(toys)}).catch(()=>{if(!gone)setFailed('The characters did not download. Check your connection and walk in again.')});return()=>{gone=true}},[]);

  useEffect(()=>{
    if(!models)return;
    const host=box.current;let renderer;
    try{renderer=new THREE.WebGLRenderer({antialias:false,stencil:false,powerPreference:'high-performance'})}catch{setFailed('This device could not open the 3D factory.');return}
    let auto=autoLevel(),ratio=0;host.appendChild(renderer.domElement);
    const scene=new THREE.Scene();scene.background=new THREE.Color('#2a1d55');scene.fog=new THREE.Fog('#3a2a6b',38,90);
    const pmrem=new THREE.PMREMGenerator(renderer);scene.environment=pmrem.fromScene(new RoomEnvironment(),.04).texture;scene.environmentIntensity=.42;pmrem.dispose();
    const camera=new THREE.PerspectiveCamera(60,1,.1,140);camera.layers.enable(1);
    const look_=createLook(renderer,scene,camera,HALL),world=createWorld(scene,stations),sound=noises(()=>live.current.opts.sound);
        const player={x:0,z:2.5,y:0,vy:0,vx:0,vz:0,face:Math.PI,phase:0,stride:0,coyote:0,buffer:0,air:0,squash:0,shake:0,held:false,grounded:true};
    const cam={yaw:0,pitch:.3,dist:6.2,arm:6.2};
    const ROAM=[[-18,-6],[-3,-6],[12,-7],[19,0],[10,1],[-4,2],[-17,1],[-26,-8],[24,-8],[-12,-2.5],[4,-2.5],[18,18],[-18,18],[-2,19]];
    const all=models.map((m,who)=>({...world.toy(m,who),who,name:NAMES[who],waving:0,to:ROAM[(who*3)%ROAM.length],wait:who,phase:who,hop:0,call:0,stuck:0,wave:0,due:0}));
    // Whoever you picked is you; the other five walk the floor.
    let me=all[live.current.who],cast=[],mode='pick',since=0;
    const STAGE={x:0,z:2.5};
    const stage=createStage(scene,camera,all,PICKS,STAGE);
    const choose=i=>{me=all[i];stage.choose(i)};
    const toPick=()=>{release();if(document.pointerLockElement)document.exitPointerLock();mode='pick';marker.visible=false;world.beacons.forEach(b=>b.visible=false);me=all[live.current.who];stage.open(live.current.who);setPrompt(null);nearKey='';setPhase('pick')};
    const spawn=()=>{if(mode!=='pick')return;sound.wake();sound.reel();mode='spawn';since=0;setPhase('play');canvas.style.cursor='';
      const face=stage.close(me);
      cast=all.filter(c=>c!==me);cast.forEach((c,i)=>{const at=ROAM[(i*2+1)%ROAM.length];c.g.position.set(at[0],0,at[1]);c.g.visible=true;c.shade.position.y=.09;c.call=c.wave=c.due=0});
      Object.assign(player,{x:STAGE.x,z:STAGE.z,y:me.g.position.y,vx:0,vz:0,vy:7.4,grounded:false,face});const reach=2.3+me.t.info.height*1.4;Object.assign(cam,{yaw:0,pitch:.24,dist:reach,arm:reach});focus.set(player.x,1.5,player.z);from.copy(camera.position);fromAim.copy(stage.aim)};
    const from=new THREE.Vector3(),fromAim=new THREE.Vector3(),aim=new THREE.Vector3(),toward=new THREE.Vector3();
    const dust=[...Array(14)].map(()=>{const m=new THREE.Mesh(new THREE.SphereGeometry(.16,8,6),new THREE.MeshBasicMaterial({color:'#f7e3c4',transparent:true,opacity:0,depthWrite:false}));scene.add(m);return{m,life:0}});let puffAt=0;
    const keys=new Set(),stickV={x:0,y:0};let raf=0,last=performance.now(),slow=0,frames=0,near=null,nearKey='';

    const free=(x,z,r)=>!(Math.abs(x)>HALL.x-.5-r||Math.abs(z)>HALL.z-.5-r)&&!world.boxes.some(b=>x>b.x0-r&&x<b.x1+r&&z>b.z0-r&&z<b.z1+r);
    // Slide along things instead of stopping dead against them.
    const slide=(o,dx,dz,r,y=0)=>{const hit=(x,z)=>Math.abs(x)>HALL.x-.4-r||Math.abs(z)>HALL.z-.4-r||world.boxes.some(b=>x>b.x0-r&&x<b.x1+r&&z>b.z0-r&&z<b.z1+r&&y<b.h-(b.step?.06:.35));
      if(!hit(o.x+dx,o.z))o.x+=dx;if(!hit(o.x,o.z+dz))o.z+=dz};
    // A press is remembered for a moment, so jumping just before landing or just after stepping off still works.
    const jump=()=>{player.buffer=.13;player.held=true};
    const ground=()=>{let top=0;for(const b of world.boxes)if(b.step&&b.h<=player.y+.08&&b.h>top&&player.x>b.x0-.3&&player.x<b.x1+.3&&player.z>b.z0-.3&&player.z<b.z1+.3)top=b.h;return top};
    const call=()=>{live.current.note('call');sound.horn();cast.forEach(c=>{c.call=10;c.wait=0});setToast('Everyone, over here!')};
    const act=()=>{const p=near;if(!p)return;const l=live.current;
      if(p.kind==='station'){sound.open();l.note('desks',p.index);l.onStation(p.index)}
      else if(p.kind==='film'){sound.open();l.onEpisode(world.latest())}
      else if(p.kind==='cast'){l.note('hello',p.c.who);p.c.hop=1.2;sound.hi();setToast(p.c.name+' says hello back')}};
    let waving=0;
    const wave=()=>{if(waving>0)return;waving=1.8;sound.hi();const seen=world.waveAt(player.x,player.z);seen.forEach(i=>live.current.note('agents',i));let n=seen.length;
      for(const c of cast)if(Math.hypot(player.x-c.g.position.x,player.z-c.g.position.z)<8){c.due=.35+n*.12;n++}};
    const view=()=>setOpts(o=>({...o,first:!o.first}));
    const release=()=>{keys.clear();stickV.x=stickV.y=0;pads.clear();if(stick.current)stick.current.style.opacity=0};
    api.current={jump,jumpEnd:()=>{player.held=false},call,act,view,release,wave,choose,spawn,toPick,hover:i=>stage.hover(i),cheer:()=>{cheering=1.6;sound.reel()}};
    let cheering=0;
    window.__walk={player,cam,world,all,spawn,stage,teleport:(x,z,yaw)=>{player.x=x;player.z=z;if(yaw!=null)cam.yaw=yaw}};

    const typing=e=>/INPUT|TEXTAREA|SELECT|VIDEO/.test(e.target?.tagName);
    const down=e=>{if(typing(e))return;if(live.current.blocked||mode==='pick')return;
      if(e.code==='Escape'){if(live.current.menu)setMenu(false);return}
      if(/^(Key[WASD]|Arrow|Shift|Space)/.test(e.code))e.preventDefault();
      if(live.current.menu)return;
      keys.add(e.code);if(e.repeat)return;sound.wake();
      if(e.code==='Space')jump();if(e.code==='KeyE'||e.code==='Enter')act();if(e.code==='KeyQ')call();if(e.code==='KeyF')wave();if(e.code==='KeyV')view()};
    const up=e=>{keys.delete(e.code);if(e.code==='Space')player.held=false};
    // Mouse to look once clicked; on touch the left thumb walks and the right thumb looks.
    const pads=new Map(),canvas=renderer.domElement;
    const look=(dx,dy,rate)=>{const o=live.current.opts;if(Math.abs(dx)+Math.abs(dy)>1)looked=performance.now();cam.yaw-=dx*rate*o.look;cam.pitch=Math.max(o.first?-1.1:-.12,Math.min(1.15,cam.pitch+dy*rate*o.look*(o.invert?-1:1)))};
    let turning=null,looked=0,clankIn=4,roll=0,pull=0;
    const pdown=e=>{if(live.current.blocked||live.current.menu)return;sound.wake();
      if(mode==='pick'){turning={id:e.pointerId,x:e.clientX,from:e.clientX};stage.point(e,canvas);return}
      if(e.pointerType==='mouse'){if(e.button!==0)return;if(!document.fullscreenElement){try{document.documentElement.requestFullscreen?.()?.catch?.(()=>{})}catch{}}if(!document.pointerLockElement){try{canvas.requestPointerLock()?.catch?.(()=>{})}catch{}}}
      const r=host.getBoundingClientRect(),walker=e.pointerType!=='mouse'&&e.clientX-r.left<r.width*.45&&![...pads.values()].some(p=>p.walk);
      pads.set(e.pointerId,{walk:walker,x:e.clientX,y:e.clientY,ox:e.clientX,oy:e.clientY});try{canvas.setPointerCapture(e.pointerId)}catch{}
      if(walker&&stick.current){Object.assign(stick.current.style,{opacity:1,left:e.clientX-r.left+'px',top:e.clientY-r.top+'px'});knob.current.style.transform=''}};
    const pmove=e=>{if(mode==='pick'){const over=stage.point(e,canvas);canvas.style.cursor=over>=0?'pointer':turning?'grabbing':'grab';if(turning?.id===e.pointerId){stage.spin((e.clientX-turning.x)*.012);turning.x=e.clientX}return}
      if(document.pointerLockElement===canvas){look(e.movementX,e.movementY,.0024);return}
      const p=pads.get(e.pointerId);if(!p)return;
      if(p.walk){let dx=e.clientX-p.ox,dy=e.clientY-p.oy;const d=Math.hypot(dx,dy),max=55;if(d>max){dx*=max/d;dy*=max/d}const m=Math.min(1,d/max),live_=m<.14?0:(m-.14)/.86;stickV.x=d?dx/Math.hypot(dx,dy)*live_:0;stickV.y=d?dy/Math.hypot(dx,dy)*live_:0;knob.current.style.transform='translate('+dx+'px,'+dy+'px)'}
      else{look(e.clientX-p.x,e.clientY-p.y,.0055);p.x=e.clientX;p.y=e.clientY}};
    const pup=e=>{if(mode==='pick'&&turning?.id===e.pointerId&&e.type==='pointerup'){const moved=e.clientX-turning.from,over=stage.point(e,canvas),i=live.current.who;
        if(Math.abs(moved)<8){if(over>=0&&over!==i)live.current.pickOne(over)}else if(Math.abs(moved)>60&&e.pointerType!=='mouse')live.current.pickOne((i+(moved<0?1:5))%6);
        if(e.pointerType!=='mouse')stage.point(null)}
      turning=null;const p=pads.get(e.pointerId);if(p?.walk){stickV.x=stickV.y=0;if(stick.current)stick.current.style.opacity=0}pads.delete(e.pointerId)};
    const wheel=e=>{e.preventDefault();if(mode==='pick')return;cam.dist=Math.max(3,Math.min(11,cam.dist+e.deltaY*.005))};
    const lock=()=>{setLocked(document.pointerLockElement===canvas);if(!document.pointerLockElement)keys.clear()};
    addEventListener('keydown',down);addEventListener('keyup',up);addEventListener('blur',release);document.addEventListener('pointerlockchange',lock);
    canvas.addEventListener('pointerdown',pdown);canvas.addEventListener('pointermove',pmove);canvas.addEventListener('pointerup',pup);canvas.addEventListener('pointercancel',pup);canvas.addEventListener('pointerleave',()=>stage.point(null));canvas.addEventListener('wheel',wheel,{passive:false});
    const size=()=>{const w=host.clientWidth,h=host.clientHeight;if(!w||!h)return;const pick=live.current.opts.graphics,name=pick==='auto'?auto:pick,full=Math.min(devicePixelRatio||1,LEVEL[name].ratio);
      if(!ratio||ratio>full)ratio=full;camera.aspect=w/h;camera.updateProjectionMatrix();renderer.setSize(w,h);look_.resize(w,h,name,ratio);host.dataset.level=name};
    let graphics=live.current.opts.graphics;
    const watch=new ResizeObserver(size);watch.observe(host);size();

    // The floor plan in the corner.
    const draw=(target)=>{const c=map.current;if(!c)return;const g=c.getContext('2d'),W=c.width,H=c.height,X=x=>(x+HALL.x)/(HALL.x*2)*W,Z=z=>(z+HALL.z)/(HALL.z*2)*H;
      g.clearRect(0,0,W,H);g.fillStyle='#171036e6';g.fillRect(0,0,W,H);g.strokeStyle='#5d4d99';g.lineWidth=3;g.beginPath();g.moveTo(X(-26),Z(NORTH_BELT));g.lineTo(X(26.8),Z(NORTH_BELT));g.lineTo(X(26.8),Z(SOUTH_BELT));g.lineTo(X(-26),Z(SOUTH_BELT));g.stroke();
      stations.forEach(([, , ,color],i)=>{g.fillStyle=color;g.globalAlpha=target===i?1:.75;g.fillRect(X(PLACES[i][0])-7,Z(PLACES[i][1])-5,14,10);g.globalAlpha=1;if(target===i){g.strokeStyle='#fff';g.lineWidth=2;g.strokeRect(X(PLACES[i][0])-10,Z(PLACES[i][1])-8,20,16)}});
      g.fillStyle='#f4b93a';for(const r of world.reels)if(r.g.visible){g.beginPath();g.arc(X(r.x),Z(r.z),2,0,7);g.fill()}
      g.fillStyle='#ff9bc8';for(const c2 of cast){g.beginPath();g.arc(X(c2.g.position.x),Z(c2.g.position.z),3,0,7);g.fill()}
      g.save();g.translate(X(player.x),Z(player.z));g.rotate(-cam.yaw);g.fillStyle='#fff';g.beginPath();g.moveTo(0,-8);g.lineTo(5.5,6);g.lineTo(-5.5,6);g.closePath();g.fill();g.restore()};

    const focus=new THREE.Vector3(player.x,1.5,player.z);
    const held={};let dashFrom=0,wasAtResearch=false;
    const marker=new THREE.Group(),paint=()=>new THREE.MeshBasicMaterial({transparent:true,opacity:.92,depthWrite:false,toneMapped:false});
    const point_=new THREE.Mesh(new THREE.OctahedronGeometry(.34),paint());point_.scale.y=1.5;const floor_=new THREE.Mesh(new THREE.RingGeometry(.75,.95,48),paint());floor_.rotation.x=-Math.PI/2;floor_.position.y=.13;marker.add(point_,floor_);marker.visible=false;scene.add(marker);let shown=false,dataAt=null;
    function frame(now){
      raf=requestAnimationFrame(frame);const dt=Math.min(.05,(now-last)/1000);last=now;const t=now/1000,l=live.current,o=l.opts;
      if(l.data&&l.data!==dataAt){dataAt=l.data;world.update(l.data,l.words)}
      since+=dt;
      if(mode==='pick'){
        stage.frame(t,dt,host.clientWidth,host.clientHeight);
        for(const r of world.reels)r.g.visible=false;
        const name=tag.current,over=stage.tag(host.clientWidth,host.clientHeight);
        if(name){if(over){name.textContent=NAMES[over.i];name.style.setProperty('--own',PICKS[over.i].color);name.style.transform='translate('+over.x+'px,'+over.y+'px)';name.dataset.on=1}else delete name.dataset.on}
        world.tick(t,dt,STAGE.x,STAGE.z);look_.follow(STAGE.x,STAGE.z);if(o.graphics!==graphics){graphics=o.graphics;ratio=0;size()}
        if(!l.blocked)look_.render(dt);
        if(!shown){shown=true;setReady(true)}
        return}
      const busy=l.blocked||l.menu||(mode==='spawn'&&since<.9);
      // Walking: speed builds and fades instead of snapping, and follows where the camera looks.
      let fwd=(keys.has('KeyW')||keys.has('ArrowUp')?1:0)-(keys.has('KeyS')||keys.has('ArrowDown')?1:0)-stickV.y,side=(keys.has('KeyD')||keys.has('ArrowRight')?1:0)-(keys.has('KeyA')||keys.has('ArrowLeft')?1:0)+stickV.x;
      if(busy)fwd=side=0;const mag=Math.min(1,Math.hypot(fwd,side)),sprint=mag>.1&&(keys.has('ShiftLeft')||keys.has('ShiftRight')||l.run),top=sprint?SPRINT:WALK;
      // On a phone, pushing the stick forward and sideways also steers the view, so one thumb can drive.
      if(o.motion&&!o.first&&mode==='play'&&stickV.y<-.3&&performance.now()-looked>900)cam.yaw-=stickV.x*.9*dt;
      // Factory sounds.
      if(o.sound){sound.bed();if((clankIn-=dt)<0){clankIn=3+Math.random()*7;sound.clank()}}else sound.quiet();
      const sin=Math.sin(cam.yaw),cos=Math.cos(cam.yaw),len=Math.hypot(fwd,side)||1,wx=(-sin*fwd+cos*side)/len*mag*top,wz=(-cos*fwd-sin*side)/len*mag*top,rate=mag>.01?10:14;
      player.vx=damp(player.vx,wx,rate,dt);player.vz=damp(player.vz,wz,rate,dt);
      const bx=player.x,bz=player.z;slide(player,player.vx*dt,player.vz*dt,RADIUS,player.y);
      const gone=Math.hypot(player.x-bx,player.z-bz),speed=gone/(dt||1);
      const floor=ground(),wasUp=!player.grounded;
      player.buffer-=dt;player.coyote=player.grounded?.12:player.coyote-dt;
      if(player.buffer>0&&player.coyote>0&&!busy){player.vy=7.4;player.buffer=player.coyote=0;player.grounded=false;player.squash=-.55;sound.jump()}
      // Letting go early gives a smaller hop; falling is quicker than rising.
      player.vy-=(player.vy<0?25:player.held?18:34)*dt;const fell=player.vy;player.y+=player.vy*dt;
      if(player.y<=floor&&player.vy<=0){player.y=floor;player.vy=0;player.grounded=true;if(wasUp&&fell<-3){sound.land();player.squash=Math.min(1,-fell/11);player.shake=Math.min(.12,-fell/90);const d=dust[puffAt++%dust.length];d.life=1;d.m.position.set(player.x,floor+.15,player.z)}}
      else if(player.y>floor+.02)player.grounded=false;
      player.air=damp(player.air,player.grounded?0:1,player.grounded?22:14,dt);player.squash=damp(player.squash,0,12,dt);player.shake=damp(player.shake,0,9,dt);
      if(mag>.05&&!o.first)player.face=turn(player.face,Math.atan2(wx,wz),12,dt);if(o.first)player.face=cam.yaw+Math.PI;
      player.phase+=gone*(sprint?1.5:2.15);
      const steps=Math.floor(player.phase/Math.PI);if(steps!==player.stride&&player.grounded&&speed>1){sound.step(sprint);if(sprint){const d=dust[puffAt++%dust.length];d.life=1;d.m.position.set(player.x,player.y+.15,player.z)}}player.stride=steps;
      for(const d of dust){if(d.life>0){d.life-=dt*2.4;d.m.scale.setScalar(1.8-d.life);d.m.position.y+=dt*.5}d.m.material.opacity=Math.max(0,d.life)*.5}
      const lean=Math.atan2(Math.sin(Math.atan2(wx,wz)-player.face),Math.cos(Math.atan2(wx,wz)-player.face));
      me.g.position.set(player.x,player.y,player.z);me.g.rotation.y=player.face;me.g.rotation.z=damp(me.g.rotation.z,mag>.05&&!o.first?-Math.max(-.6,Math.min(.6,lean))*Math.min(1,speed/SPRINT)*.3:0,8,dt);me.shade.position.y=.09-player.y+floor;
      waving=Math.max(0,waving-dt);me.waveAmount=damp(me.waveAmount??0,waving>0?1:0,11,dt);
      animate(me.t,{t,p:player.phase,speed,vy:player.vy,air:player.air,wave:me.waveAmount,squash:player.squash,cheer:Math.min(1,cheering)});cheering=Math.max(0,cheering-dt);me.g.visible=!o.first&&cam.arm>1.4;
      // The five wander about, stop to look around, and come running when you call.
      for(const c of cast){const p=c.g.position;let tx=c.to[0],tz=c.to[1],pace=1.6;
        if(c.call>0){c.call-=dt;const a=cast.indexOf(c)/cast.length*Math.PI*2;tx=player.x+Math.cos(a)*2.2;tz=player.z+Math.sin(a)*2.2;pace=5}
        const dx=tx-p.x,dz=tz-p.z,d=Math.hypot(dx,dz),close=Math.hypot(player.x-p.x,player.z-p.z)<2.4;let moved=0;
        if(c.wait>0&&!c.call){c.wait-=dt}else if(d>.4&&!(close&&c.call<=0)){const s=Math.min(d,pace*dt),o2={x:p.x,z:p.z};slide(o2,dx/d*s,dz/d*s,.45);moved=Math.hypot(o2.x-p.x,o2.z-p.z);p.x=o2.x;p.z=o2.z;c.stuck=moved<s*.4?c.stuck+dt:0;
            if(c.stuck>.8){c.stuck=0;c.to=ROAM[Math.floor(Math.random()*ROAM.length)]}c.g.rotation.y=turn(c.g.rotation.y,Math.atan2(dx,dz),8,dt)}
          else if(!c.call&&d<=.4){c.wait=2+Math.random()*4;c.to=ROAM[Math.floor(Math.random()*ROAM.length)]}
        if(!moved&&(close||c.call>0))c.g.rotation.y=turn(c.g.rotation.y,Math.atan2(player.x-p.x,player.z-p.z),6,dt);
        if(c.due>0){c.due-=dt;if(c.due<=0)c.wave=2.2}c.wave=Math.max(0,c.wave-dt);if(c.wave||c.due>0){c.wait=Math.max(c.wait,.5);c.g.rotation.y=turn(c.g.rotation.y,Math.atan2(player.x-p.x,player.z-p.z),9,dt)}
        const pace_=moved/(dt||1);c.smooth=damp(c.smooth??0,pace_,10,dt);c.phase+=moved*(pace_>4?1.9:2.9);
        c.hop=Math.max(0,c.hop-dt);p.y=c.hop?Math.abs(Math.sin(c.hop*8))*.55:0;c.shade.position.y=.09-p.y;c.waving=damp(c.waving,c.wave>0?1:0,11,dt);
        animate(c.t,{t:t+c.who*1.7,p:c.phase,speed:c.smooth*2,vy:Math.cos(c.hop*8)*5,air:c.hop?Math.min(1,p.y*4):0,wave:c.waving,squash:0,cheer:c.hop?1:0})}
      // Golden reels.
      for(const r of world.reels){const got=l.reels.includes(r.i);r.g.visible=!got;if(got)continue;r.g.rotation.y=t*2+r.i;r.g.position.y=1.1+Math.sin(t*2.4+r.i)*.15;
        if(Math.hypot(player.x-r.x,player.z-r.z)<1.1){const now_=[...l.reels,r.i];l.reels=now_;save(REELS,now_);setReels(now_);sound.reel();l.note('reels',r.i);setToast(now_.length===world.reels.length?'Every golden reel found!':'Golden reel '+now_.length+' of '+world.reels.length)}}
      world.tick(t,dt,player.x,player.z);
      // Jobs done by being somewhere, and where the one you are following is.
      let goal=null;
      {const w=l.who,done=l.board?.done?.[KEYS[w]]||[],list=JOBS[w],job=list.find(j=>j.id===l.tracked&&!done.includes(j.id))||list.find(j=>!done.includes(j.id));
        for(const j of list){if(done.includes(j.id))continue;const had=got.current.list(KEYS[w],j.id);if(had.length>=j.need){l.claim(w,j);continue}
          if(j.kind==='places'){const i=j.at.findIndex(([x,z])=>Math.hypot(player.x-x,player.z-z)<j.reach);
            const here=i>=0&&!had.includes(i)&&(!j.above||(player.grounded&&player.y>=j.above))&&(!j.stay||speed<.4);
            const k=j.id;if(!here)held[k]=0;else{held[k]=(held[k]||0)+dt;if(held[k]>=(j.stay||0)){held[k]=0;sound.open();l.note('places',i,j.id)}}
            if(here&&j.stay&&j===job)goal={holding:Math.min(1,held[k]/j.stay)}}
          if(j.kind==='dash'){if(!sprint)dashFrom=0;else{if(!dashFrom&&Math.abs(player.x)>21)dashFrom=Math.sign(player.x);if(dashFrom&&player.x*dashFrom<-21){dashFrom=0;l.note('dash',0)}}}}
        if(job){const had=got.current.list(KEYS[w],job.id);let spots_=[];
          if(job.kind==='places')spots_=job.at.filter((_,i)=>!had.includes(i));
          else if(job.kind==='desks')spots_=world.spots.filter(s=>!had.includes(s.index)).map(s=>[s.x,s.z]);
          else if(job.kind==='agents')spots_=world.robots.filter((_,i)=>!had.includes(i)).map(r=>[r.bot.position.x,r.bot.position.z]);
          else if(job.kind==='hello')spots_=cast.filter(c=>!had.includes(c.who)&&(job.only==null||c.who===job.only)).map(c=>[c.g.position.x,c.g.position.z]);
          else if(job.kind==='reels')spots_=world.reels.filter(r=>!l.reels.includes(r.i)).map(r=>[r.x,r.z]);
          else if(job.kind==='idea')spots_=[[world.spots[0].x,world.spots[0].z]];
          else if(job.kind==='dash')spots_=[[dashFrom?-23*dashFrom:(player.x>0?23:-23),-2.5]];
          let best=null,far=1e9;for(const[x,z]of spots_){const d=Math.hypot(player.x-x,player.z-z);if(d<far){far=d;best=[x,z]}}
          if(best)goal={...goal,x:best[0],z:best[1],far,color:PICKS[w].color}}}
      marker.visible=!!(goal&&goal.x!=null);if(marker.visible){marker.position.set(goal.x,0,goal.z);marker.children[0].position.y=3.1+Math.sin(t*4)*.18;marker.children[0].rotation.y=t*2;marker.children[1].scale.setScalar(1+Math.sin(t*4)*.08-(goal.holding||0)*.5);for(const m of marker.children)m.material.color.set(goal.color)}
      const near_=Math.hypot(player.x-world.spots[0].x,player.z-world.spots[0].z)<4;if(near_!==wasAtResearch){wasAtResearch=near_;setAtResearch(near_)}
      // What can be used from where you stand.
      near=null;for(const s of world.spots)if(Math.hypot(player.x-s.x,player.z-s.z)<2.6){near={kind:'station',index:s.index,say:'Open '+s.title,color:s.color};break}
      if(!near&&world.latest()&&Math.hypot(player.x+28,player.z+2.5)<4)near={kind:'film',say:'Watch the latest film',color:'#ff3d9a'};
      if(!near){const c=cast.find(c=>Math.hypot(player.x-c.g.position.x,player.z-c.g.position.z)<2.4);if(c)near={kind:'cast',c,say:'Say hi to '+c.name,color:'#ff9bc8'}}
      const key=near?near.say:'';if(key!==nearKey){nearKey=key;setPrompt(near?{say:near.say,color:near.color}:null)}
      // The camera: a sprung arm over the shoulder that pulls in rather than going through things.
      focus.x=damp(focus.x,player.x,18,dt);focus.z=damp(focus.z,player.z,18,dt);focus.y=damp(focus.y,(o.first?me.t.info.height*.85:.3+me.t.info.height*.68)+player.y*.7-(o.motion?player.squash*.28:0),14,dt);
      const pace=o.motion&&player.grounded?Math.min(1.4,speed/WALK):0,bob=Math.sin(player.phase*2)*pace;pull=damp(pull,sprint&&o.motion?.7:0,3,dt);
      const cp=Math.cos(cam.pitch),bk=Math.sin(cam.yaw),bz2=Math.cos(cam.yaw),narrow=camera.aspect<1;
      if(o.first){const eyes=me.t.info.height*.85;const up=eyes+bob*.045-(o.motion?player.squash*.2:0);camera.position.set(player.x,up+player.y,player.z);camera.lookAt(player.x-bk*cp,up+player.y-Math.sin(cam.pitch),player.z-bz2*cp);cam.arm=0}
      else{const want=cam.dist*(narrow?1.15:1)+pull;let clear=want;
        for(let s=.6;s<=want;s+=.25){const x=focus.x+bk*cp*s,z=focus.z+bz2*cp*s,y=focus.y+Math.sin(cam.pitch)*s;if(Math.abs(x)>HALL.x-.8||Math.abs(z)>HALL.z-.8||world.boxes.some(b=>x>b.x0-.2&&x<b.x1+.2&&z>b.z0-.2&&z<b.z1+.2&&y<b.h+.2)){clear=Math.max(1,s-.35);break}}
        cam.arm=clear<cam.arm?damp(cam.arm,clear,25,dt):damp(cam.arm,clear,4,dt);
        camera.position.set(focus.x+bk*cp*cam.arm,Math.max(.4,focus.y+Math.sin(cam.pitch)*cam.arm),focus.z+bz2*cp*cam.arm);camera.position.y+=bob*.022;camera.lookAt(focus.x,focus.y+.25,focus.z)}
      // A slight bank into sideways steps.
      roll=damp(roll,o.motion&&mode==='play'?-side*Math.min(1,speed/SPRINT)*.028:0,6,dt);camera.rotateZ(roll);
      camera.position.y+=Math.sin(t*55)*player.shake;
      // A wider view while sprinting gives the sense of speed; tall phones need more to see sideways.
      const fov=o.fov-(2.15-me.t.info.height)*6+(narrow?10:0)+(sprint&&speed>WALK+.5?9:0);if(Math.abs(camera.fov-fov)>.05){camera.fov=damp(camera.fov,fov,8,dt);camera.updateProjectionMatrix()}
      // The arrow points at your job; the light beam marks the studio's next one.
      const target=l.next?.index??-1;world.beacons.forEach((b,i)=>{b.visible=i===target;b.material.opacity=.14+Math.sin(t*3)*.06;b.scale.x=b.scale.z=1+Math.sin(t*3)*.08});
      if(arrow.current){if(goal?.x!=null&&goal.far>3){const a=Math.atan2(goal.x-player.x,-(goal.z-player.z))+cam.yaw;arrow.current.style.opacity=1;arrow.current.style.color=goal.color;arrow.current.style.transform='rotate('+a+'rad)';arrow.current.style.setProperty('--a',a+'rad');arrow.current.dataset.far=Math.round(goal.far)}else arrow.current.style.opacity=0}
      // Fly from the menu shot round to behind the shoulder.
      if(mode==='spawn'){const k=Math.min(1,since/1.15),ease=k<.5?4*k*k*k:1-Math.pow(-2*k+2,3)/2;
        toward.set(focus.x,focus.y+.25,focus.z);camera.position.lerpVectors(from,camera.position,ease);aim.lerpVectors(fromAim,toward,ease);camera.lookAt(aim);
        const w=host.clientWidth,h=host.clientHeight,phone=w<760;camera.setViewOffset(w,h,phone?0:-w*.17*(1-ease),phone?h*.17*(1-ease):0,w,h);
        stage.fade(1-k);if(k>=1){mode='play';camera.clearViewOffset()}}
      const rushing=sprint&&speed>WALK+.5;if(host.dataset.rush!==String(+rushing))host.dataset.rush=+rushing;
      if(frames++%4===0)draw(target);
      look_.follow(player.x,player.z);if(o.graphics!==graphics){graphics=o.graphics;ratio=0;size()}
      if(!(l.blocked))look_.render(dt);
      
      // Keep it smooth on slower machines by drawing slightly fewer pixels.
      slow=slow*.95+(dt>.024?1:0)*.05;if(slow>.6&&frames>150){if(ratio>1){ratio=Math.max(1,ratio-.2);size()}else if(o.graphics==='auto'&&auto!=='low'){auto=LEVELS[LEVELS.indexOf(auto)-1];size()}slow=0;frames=150}
      if(!shown){shown=true;setReady(true)}
    }
    toPick();
    raf=requestAnimationFrame(frame);
    return()=>{cancelAnimationFrame(raf);watch.disconnect();if(document.pointerLockElement)document.exitPointerLock();
      removeEventListener('keydown',down);removeEventListener('keyup',up);removeEventListener('blur',release);document.removeEventListener('pointerlockchange',lock);
      sound.close();stage.dispose();look_.dispose();world.dispose();scene.environment?.dispose();renderer.dispose();renderer.forceContextLoss();canvas.remove();delete window.__walk};
  },[models]);

  const set=(k,v)=>setOpts(o=>({...o,[k]:v}));
  if(failed)return <div className="walk"><p className="walk-fail">{failed}</p><button className="walk-leave" onClick={onLeave}><DoorOpen size={18}/>Leave</button></div>;
  return <div className="walk">
    <div className="walk-view" ref={box}/>
    {ready&&phase==='pick'&&!blocked&&<CharacterSelect who={who} onPick={pickOne} onHover={i=>api.current.hover?.(i)} onSpawn={()=>api.current.spawn()} onLeave={onLeave}/>}
    <div className="select-tag" ref={tag} aria-hidden="true" hidden={phase!=='pick'}/>
    {!ready&&<div className="factory-wait" aria-live="polite"><i/>Walking in</div>}
    <div className="walk-hud" hidden={phase!=='play'}>
    <div className="walk-top">
      {next?<button className="walk-next" style={{'--c':next.color}} onClick={onNext}><small>Your next job, at {next.place}</small><b>{next.say}: {next.title}</b></button>
        :<div className="walk-next" style={{'--c':'#f4b93a'}}><small>Nothing needs you</small><b>Find the golden reels</b></div>}
      <span className="walk-reels" aria-label={reels.length+' of 12 golden reels found'}><i/>{reels.length}/12</span>
    </div>
    <canvas ref={map} className="walk-map" width="200" height="142" aria-hidden="true"/>
    <div className="walk-arrow" ref={arrow} aria-hidden="true"><ArrowUp size={34} strokeWidth={3}/></div>
    <JobPanel who={who} state={board?{xp:board.xp[KEYS[who]],done:board.done[KEYS[who]]}:null} counts={counts} active={tracked} onTrack={setTracked} canType={atResearch&&JOBS[who].some(j=>j.kind==='idea')} onIdea={sendIdea}/>
    {gain&&<div className="walk-gain" key={gain.n} role="status" style={{'--c':gain.color}}><b>+{gain.xp} XP</b><span>{gain.say}</span></div>}
    <div className="walk-side">
      <button onClick={onLeave} aria-label="Leave the factory floor"><DoorOpen size={20}/></button>
      <button onClick={()=>setMenu(m=>!m)} aria-expanded={menu} aria-label="Game settings"><Settings size={20}/></button>
      <button onClick={()=>set('sound',!opts.sound)} aria-label={opts.sound?'Mute':'Sound on'}>{opts.sound?<Volume2 size={20}/>:<VolumeX size={20}/>}</button>
      <button onClick={()=>api.current.wave()} aria-label="Wave"><Hand size={20}/></button>
      <button onClick={()=>api.current.view()} aria-label={opts.first?'Third person view':'First person view'}><Eye size={20}/></button>
    </div>
    {toast&&<div className="walk-toast" role="status">{toast}</div>}
    {prompt&&!menu&&<button className="walk-prompt" style={{'--c':prompt.color}} onClick={()=>api.current.act()}>{touch?<Hand size={18}/>:<kbd>E</kbd>}{prompt.say}</button>}
    {!touch&&!locked&&ready&&!menu&&<p className="walk-help">Click to look with the mouse. <kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> walk, <kbd>Shift</kbd> sprint, <kbd>Space</kbd> jump, <kbd>E</kbd> use, <kbd>Q</kbd> call everyone, <kbd>F</kbd> wave, <kbd>V</kbd> view, <kbd>Esc</kbd> frees the mouse.</p>}
    {touch&&<>
      <div className="walk-stick" ref={stick}><i ref={knob}/></div>
      <div className="walk-pad">
        <button onClick={()=>api.current.call()} aria-label="Call everyone"><Megaphone size={22}/></button>
        <button aria-pressed={run} onClick={()=>setRun(r=>!r)} aria-label="Sprint"><Zap size={22}/></button>
        <button className="big" onPointerDown={()=>api.current.jump()} onPointerUp={()=>api.current.jumpEnd()} onPointerLeave={()=>api.current.jumpEnd()} aria-label="Jump"><ArrowUp size={28}/></button>
      </div></>}
    {menu&&<div className="walk-menu" role="dialog" aria-label="Game settings">
      <h2>Settings</h2>
      <label>Field of view <b>{opts.fov}</b><input type="range" min="50" max="80" value={opts.fov} onChange={e=>set('fov',+e.target.value)}/></label>
      <label>Look speed <b>{opts.look.toFixed(1)}</b><input type="range" min=".4" max="2.2" step=".1" value={opts.look} onChange={e=>set('look',+e.target.value)}/></label>
      <fieldset><legend>Graphics</legend>{[['auto','Auto'],['high','High'],['medium','Medium'],['low','Fast']].map(([k,n])=><button key={k} aria-pressed={opts.graphics===k} onClick={()=>set('graphics',k)}>{n}</button>)}</fieldset>
      <label className="row"><input type="checkbox" checked={opts.invert} onChange={e=>set('invert',e.target.checked)}/>Flip up and down</label>
      <label className="row"><input type="checkbox" checked={opts.motion} onChange={e=>set('motion',e.target.checked)}/>Camera movement (head bob, lean)</label>
      <button className="btn outline wide" onClick={()=>{setMenu(false);api.current.toPick()}}>Change character</button>
      <button className="btn outline wide" onClick={()=>{save(REELS,[]);setReels([]);setMenu(false)}}>Hide the golden reels again</button>
      <button className="btn primary wide" onClick={()=>setMenu(false)}>Back to the floor</button></div>}
    </div>
  </div>;
}
