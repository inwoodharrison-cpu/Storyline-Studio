// Walk the factory as the Director. Third person, real stations, real work on the belt.
import {compact} from './walkSlim.js';
import React,{useEffect,useRef,useState} from 'react';
import * as THREE from 'three';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {ArrowUp,Camera,ChevronsDown,Clapperboard,DoorOpen,Eye,Globe,Hand,Map as MapIcon,Megaphone,Music,Settings,Trophy,Volume2,VolumeX,Wind,Zap} from 'lucide-react';
import {NAMES} from './cast.js';
import {loadToys} from './walkToys.js';
import {animate,DANCES} from './walkAnim.js';
import {shared} from './walkKit.js';
import {createFx} from './walkFx.js';
import {noises} from './walkSound.js';
import {createPowers,createHands,POWERS} from './walkPowers.js';
import {createMoves,ledge,OPEN,LEVELS as PACED,EYE,TAC} from './walkMoves.js';
import {createDeck} from './walkDeck.js';
import {createMap} from './walkMap.js';
import {createArena} from './arena/game.js';
import {portrait} from './walkPortrait.js';
import {buildDirector} from './walkDirector.js';
import {OUTFITS,wearOutfit} from './walkOutfits.js';
import {createPad,navigate,choose as padChoose} from './walkPad.js';
import {blank,createGame,wallet} from './walkGame.js';
import {boardSkin,createBoard,createRide,TRICKS} from './walkBoard.js';
import {GameMenu,Powers,Results,WorldBar} from './GameHud.jsx';
import CharacterSelect,{PICKS} from './CharacterSelect.jsx';
import {createStage} from './walkStage.js';
import JobPanel from './JobPanel.jsx';
import {KEYS,JOBS,progress} from './walkJobs.js';
import {createStudio,studioQueue} from './walkStudio.js';
import StudioPanel from './StudioPanel.jsx';
import {createLook,autoLevel,LEVEL,LEVELS} from './walkGfx.js';
import {createWorld,signFont,HALL,PLACES,NORTH_BELT,SOUTH_BELT} from './walkWorld.js';
import './walk.css';
import './game.css';

// World Story uses the worker's word-timed renderer, not the legacy clay
// camera. Observe the actual film jobs here without starting or simulating one.
function WorldFilmDesk({onClose,onEpisode}){
  const [state,setState]=useState(null),[error,setError]=useState('');
  useEffect(()=>{let active=true,controller;
    const refresh=async()=>{controller?.abort();const c=new AbortController();controller=c;
      try{const r=await fetch('/api/factory',{credentials:'same-origin',cache:'no-store',signal:c.signal});if(!r.ok)throw Error('Studio returned '+r.status);const d=await r.json();if(!Array.isArray(d.episodes))throw Error('Invalid studio record');if(active&&!c.signal.aborted){setState(d);setError('')}}
      catch(e){if(active&&!c.signal.aborted)setError(e.message||'Studio unavailable')}};
    refresh();const timer=setInterval(refresh,5000);return()=>{active=false;clearInterval(timer);controller?.abort()}},[]);
  const connected=!error&&state?.worker_last_seen_seconds!=null&&state.worker_last_seen_seconds<120;
  const rows=(state?.episodes||[]).filter(e=>e.format==='world'&&e.approval!=='rejected').slice(0,12);
  return <div className="g-veil st-veil" role="dialog" aria-label="World Story film desk"><div className="g-card st-card">
    <header><h2><Globe size={22}/>World Story film desk</h2><button className="g-x" onClick={onClose} aria-label="Close film desk">✕</button></header>
    <p>Separate from the clay camera stage. The PC's word-timed production renderer films these approved scripts.</p>
    {error&&<p className="st-error" role="alert">{error}{state?' Last reported records below.':''}</p>}
    {!state&&!error&&<p className="st-empty" role="status">Checking production records…</p>}
    {state&&<><p role="status">{error?'Connection unavailable':connected?'Worker connected':'Worker not connected'}</p>
      {!rows.length?<p className="st-empty">No World Story records on the current production floor.</p>:<ul className="st-list">{rows.map(e=>{
        const job=e.render_job,frames=job?.frames_rendered,total=job?.frames_total;
        const verified=Number.isInteger(frames)&&frames>=0&&Number.isInteger(total)&&total>0&&frames<=total;
        const showFrame=connected&&job?.stage==='picture'&&job?.pictures>0&&verified&&frames>0;
        const status=e.video_missing?'Registered video file missing':e.video?'Rendered video available':job?.status==='running'?(connected&&job.work_active===true?'Rendering':error?'Connection unavailable':!connected?'Waiting for worker':job.waiting_reason||'Waiting for actual progress'):job?.status==='failed'?'Render failed':e.needs_ok?'Awaiting individual script approval':job?.status==='queued'?'Queued for renderer':'Awaiting worker';
        return <li key={e.id}><div><b>{e.title}</b><small>{status}</small>
          {job?.stage&&<small>{job.stage}</small>}
          {showFrame&&<img className="world-live-frame" alt="Latest actual rendered frame" src={'/api/episodes/'+e.id+'/live.jpg?v='+frames+'-'+job.pictures} onError={ev=>{ev.currentTarget.style.display='none'}}/>}
          {verified&&<><progress value={frames} max={total} aria-label={'Recorded frames for '+e.title}/><small>{frames.toLocaleString('en-GB')} / {total.toLocaleString('en-GB')} frames reported</small></>}
        </div>{e.video?<a className="btn outline" href={'/api/episodes/'+e.id+'/video'} target="_blank" rel="noreferrer">Watch rendered video</a>:e.needs_ok&&<button className="btn outline" onClick={()=>onEpisode(e.id)}>Review script</button>}</li>
      })}</ul>}
    </>}
  </div></div>
}

const damp=(a,b,rate,dt)=>a+(b-a)*(1-Math.exp(-rate*dt));
const turn=(a,b,rate,dt)=>a+Math.atan2(Math.sin(b-a),Math.cos(b-a))*(1-Math.exp(-rate*dt));
const load=(k,d)=>{try{return JSON.parse(localStorage.getItem('storyline-walk-'+k))??d}catch{return d}};
const save=(k,v)=>{try{localStorage.setItem('storyline-walk-'+k,JSON.stringify(v))}catch{}};
const REELS='reels-'+new Date().toISOString().slice(0,10); // they come back every day
const DEFAULTS={autofilm:true,fov:60,look:1,invert:false,sound:true,first:false,graphics:'auto',music:true,motion:!matchMedia('(prefers-reduced-motion:reduce)').matches};
const WALK=4.6,SPRINT=8.6,RADIUS=.5,OPEN_GROUND=['factory','backlot','arena'];

// The same rules the studio uses, so a phone and a PC add up rather than overwrite each other.
const join=(a,b)=>{if(!b)return a;const levels={};for(const k of new Set([...Object.keys(a.levels),...Object.keys(b.levels)])){const x=a.levels[k]||b.levels[k],y=b.levels[k]||a.levels[k];levels[k]={stars:x.stars|y.stars,best:Math.min(x.best,y.best)}}
  const all=k=>[...new Set([...(a[k]||[]),...(b[k]||[])])],quick=[a.race,b.race].filter(t=>t>0);return{...blank(),coins:Math.max(a.coins,b.coins),goals:Math.max(a.goals,b.goals),squashed:Math.max(a.squashed,b.squashed),race:quick.length?Math.min(...quick):0,trail:a.trail||b.trail||'',board:a.board||b.board||'',levels,own:all('own'),trophies:all('trophies'),cast:all('cast')}};

import LoadScreen from './LoadScreen.jsx';
import {cover} from './loadCover.js';
import {LEVELS as WORLDS} from './walkPlaces.js';
// What the curtain says while a place gets ready, so waiting never looks like a freeze.
const PLACE_NAMES={factory:['The factory','Opening the studio doors'],backlot:['The city','Rolling out the streets'],map:['World map','Drawing the map. Only slow the first time.'],arena:['Smack Ops 2','Loading its own game']};
const waiting=key=>{const w=WORLDS.find(l=>l.key===key);return cover(...(w?[w.title,w.say]:PLACE_NAMES[key]||['Loading','Nearly there']))};
export default function Walk({data,stations,next,words,blocked,onStation,onEpisode,onNext,onLeave}){
  const box=useRef(),map=useRef(),arrow=useRef(),stick=useRef(),knob=useRef();
  // On a phone the Arena runs on a page of its own, with none of the town in memory behind it.
  // Smack Ops 2 has its own address. There the town is never built, on any device.
  const [smack]=useState(()=>/\/smackops\/?$/.test(location.pathname)),[solo]=useState(()=>smack);
  useEffect(()=>{if(smack)document.title='Smack Ops 2';else if(solo)history.replaceState(null,'','#walk')},[solo]);
  // Browsers only allow full screen after a touch or a key, so Smack Ops takes it on the first one.
  useEffect(()=>{if(!smack)return;const go=()=>{const d=document.documentElement;if(document.fullscreenElement||document.webkitFullscreenElement)return;try{Promise.resolve((d.requestFullscreen||d.webkitRequestFullscreen)?.call(d,{navigationUI:'hide'})).then(()=>screen.orientation?.lock?.('landscape')).catch(()=>{})}catch{}};
    document.body.classList.add('smackops');addEventListener('pointerup',go,true);addEventListener('keydown',go,true);return()=>{removeEventListener('pointerup',go,true);removeEventListener('keydown',go,true)}},[]);
  const [tray,setTray]=useState(false);const full=()=>{const d=document.documentElement,go=d.requestFullscreen||d.webkitRequestFullscreen;
    if(!go){setToast('For full screen on iPhone: tap Share, then Add to Home Screen, and open it from there');return}
    if(document.fullscreenElement||document.webkitFullscreenElement)(document.exitFullscreen||document.webkitExitFullscreen).call(document);
    else Promise.resolve(go.call(d,{navigationUI:'hide'})).then(()=>screen.orientation?.lock?.('landscape')).catch(()=>{})};
  const [opts,setOpts]=useState(()=>({...DEFAULTS,...load('opts',{})})),[menu,setMenu]=useState(false),[prompt,setPrompt]=useState(null),[reels,setReels]=useState(()=>load(REELS,[])),[toast,setToast]=useState(''),[ready,setReady]=useState(false),[run,setRun]=useState(false),[locked,setLocked]=useState(false),[touch]=useState(()=>matchMedia('(pointer:coarse)').matches),[failed,setFailed]=useState(''),[phase,setPhase]=useState('pick'),[who,setWho]=useState(()=>{const w=load('who',0);return w>=0&&w<6?w:0});
  const tag=useRef(),clockEl=useRef(),powersEl=useRef(),boostEl=useRef(),nitroEl=useRef();
  const [trick,setTrick]=useState(null);
  useEffect(()=>{if(!trick)return;const id=setTimeout(()=>setTrick(null),2200);return()=>clearTimeout(id)},[trick]);
  const [outfits,setOutfits]=useState({});
  const [hud,setHud]=useState({place:'factory',title:'The factory',hearts:5,full:5,got:0,of:0,boss:null,racing:false,board:false,say:''}),[screen,setScreen]=useState(''),[result,setResult]=useState(null),[closing,setClosing]=useState(false),[won,setWon]=useState(()=>join({...blank(),...load('game',{})},null)),[fresh,setFresh]=useState(false);
  const keepSave=s=>{save('game',s);fetch('/api/walk/save',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({save:s})}).catch(()=>{})};
  const store=useRef(null);store.current||={now:won,show:s=>setWon(s),keep:()=>keepSave(store.current.now)};
  const [board,setBoard]=useState(null),[counts,setCounts]=useState({}),[tracked,setTracked]=useState(null),[gain,setGain]=useState(null),[atResearch,setAtResearch]=useState(false);
  useEffect(()=>{fetch('/api/walk',{credentials:'same-origin',cache:'no-store'}).then(r=>r.ok?r.json():null).then(b=>{if(!b)return;setBoard(b);if(b.save){store.current.now=join(store.current.now,b.save);setWon(store.current.now)}}).catch(()=>{})},[]);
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
  const live=useRef({}),api=useRef({}),atlasEl=useRef(null),arenaEl=useRef(null);
  const pickOne=i=>{if(i===who)return;setWho(i);save('who',i);api.current.choose?.(i)};
  const [filming,setFilming]=useState(false),[worldDesk,setWorldDesk]=useState(false);
  // A panel on top needs a real pointer: let the mouse go whenever one opens.
  useEffect(()=>{if((blocked||filming||worldDesk||menu||result||(screen&&screen!=='arena'))&&document.pointerLockElement)document.exitPointerLock()},[blocked,filming,worldDesk,menu,result,screen]);
  live.current={pickOne,note,claim,screen:screen||result||((filming||worldDesk)?'studio':''),board,tracked,data,next,words,blocked,opts,menu,run,who,onStation,onEpisode,onNext,reels};
  useEffect(()=>{save('opts',opts)},[opts]);
  useEffect(()=>{if(blocked||menu||screen||result||filming||worldDesk){if(document.pointerLockElement)document.exitPointerLock();api.current.release?.()}},[blocked,menu,screen,result,filming,worldDesk]);
  useEffect(()=>{if(!toast)return;const t=setTimeout(()=>setToast(''),3200);return()=>clearTimeout(t)},[toast]);

  const offered=useRef(new Set());
  useEffect(()=>{if(phase!=='play'||!opts.autofilm||filming||worldDesk||hud.place!=='factory')return;
    const check=()=>studioQueue().then(l=>{const s=l.find(x=>x.approved&&!offered.current.has(x.id));const now=live.current;if(!s||now.blocked||now.menu||now.screen||document.hidden)return;offered.current.add(s.id);setFilming(true)}).catch(()=>{});
    const first=setTimeout(check,8000),every=setInterval(check,60000);return()=>{clearTimeout(first);clearInterval(every)}},[phase,opts.autofilm,filming,worldDesk,hud.place]);
  const [models,setModels]=useState(null);
  useEffect(()=>{let gone=false;Promise.all([loadToys(),signFont()]).then(([toys])=>{if(!gone)setModels(toys)}).catch(()=>{if(!gone)setFailed('The characters did not download. Check your connection and walk in again.')});return()=>{gone=true}},[]);

  useEffect(()=>{
    if(!models)return;
    const host=box.current;let renderer;
    try{renderer=new THREE.WebGLRenderer({antialias:false,stencil:false,powerPreference:'high-performance'})}catch{setFailed(document.body.classList.contains('smackops')?'This device could not run the 3D graphics Smack Ops needs. Try Chrome or Safari on a newer phone or computer.':'This device could not open the 3D factory.');return}
    renderer.domElement.addEventListener('webglcontextlost',()=>setFailed('The graphics card ran out of memory. Refresh the page, and set graphics to Low if it happens again.'));
    let auto=autoLevel(),ratio=0;host.appendChild(renderer.domElement);
    const scene=new THREE.Scene();scene.background=new THREE.Color('#2a1d55');scene.fog=new THREE.Fog('#3a2a6b',38,90);
    const pmrem=new THREE.PMREMGenerator(renderer);scene.environment=pmrem.fromScene(new RoomEnvironment(),.04).texture;scene.environmentIntensity=.42;pmrem.dispose();
    const camera=new THREE.PerspectiveCamera(60,1,.08,900);camera.layers.enable(1);
    const scenery=()=>scene.add(indoors);const look_=createLook(renderer,scene,camera,HALL),indoors=new THREE.Group(),world=createWorld(indoors,stations,scene),sound=noises(()=>live.current.opts.sound,()=>live.current.opts.music);
    // A phone has far less memory than a computer: it only loads what is on screen, and the rest when you get there.
    const lite=matchMedia('(pointer:coarse)').matches;
    // A phone that closes the page says nothing. A note of how far it got is left behind, and sent on the next visit.
    const mark=at=>{if(!lite)return;try{at?localStorage.setItem('storyline-walk-at',at):localStorage.removeItem('storyline-walk-at')}catch{}};
    try{const at=lite&&localStorage.getItem('storyline-walk-at');if(at)fetch('/walk-stopped?at='+encodeURIComponent(at)).catch(()=>{})}catch{}
    const pagehide=()=>mark('');mark('loading');addEventListener('pagehide',pagehide);
    let dressed=false;const dress=()=>{if(dressed)return;dressed=true;world.dress().catch(e=>console.error('dress',e))};if(!lite&&!solo)dress();else if(lite) renderer.capabilities.maxTextureSize=512;
    scene.add(camera);const fx=createFx(scene),hands=createHands(camera),board_=createBoard(),boardMesh=board_.g,ride_=createRide();let climb=0,nitro=1,onRail=false,dry=false;const ahead={p:new THREE.Vector3(),t:new THREE.Vector3(),up:new THREE.Vector3(),side:new THREE.Vector3()},tilt=new THREE.Quaternion(),yawQ=new THREE.Quaternion(),Y=new THREE.Vector3(0,1,0);boardMesh.visible=false;board_.light.intensity=0;scene.add(board_.light,boardMesh,board_.ribbon);
        const player={x:0,z:2.5,y:0,vy:0,vx:0,vz:0,face:Math.PI,phase:0,stride:0,coyote:0,buffer:0,air:0,squash:0,held:false,grounded:true,on:null,board:false,boing:false};scenery();
    const cam={yaw:0,pitch:.3,dist:6.2,arm:6.2};
    const ROAM=[[-18,-6],[-3,-6],[12,-7],[19,0],[10,1],[-4,2],[-17,1],[-26,-8],[24,-8],[-12,-2.5],[4,-2.5],[18,18],[-18,18],[-2,19]];
    const all=models.map((m,who)=>({...world.toy(m,who),who,name:NAMES[who],waving:0,to:ROAM[(who*3)%ROAM.length],wait:who,phase:who,hop:0,call:0,stuck:0,wave:0,due:0}));
    // Whoever you picked is you; the other five walk the floor.
    // What each of the six is wearing, remembered on this computer.
    let worn={};try{worn=JSON.parse(localStorage.getItem('storyline-outfits'))||{}}catch{}
    const wearing=(i,n)=>{wearOutfit(all[i].t,i,n)};
    all.forEach((c,i)=>{if(worn[i])wearing(i,worn[i])});setOutfits({...worn});
    const outfit=(i,n)=>{worn={...worn,[i]:n};wearing(i,n);try{localStorage.setItem('storyline-outfits',JSON.stringify(worn))}catch{}setOutfits({...worn});sound.grow()};
    let me=all[live.current.who],cast=[],mode='pick',since=0;
    const STAGE={x:0,z:2.5};
    const stage=createStage(scene,camera,all,PICKS,STAGE);
    const choose=i=>{me=all[i];stage.choose(i)};
    const toPick=()=>{release();powers.stop();if(game.place.key!=='factory')game.enter('factory');player.board=false;me.t.root.rotation.x=0;me.t.root.position.set(0,0,0);all.forEach(c=>{c.g.visible=true;c.shade.visible=true;c.shade.scale.setScalar(1);c.g.rotation.z=0});if(document.pointerLockElement)document.exitPointerLock();mode='pick';marker.visible=false;world.beacons.forEach(b=>b.visible=false);me=all[live.current.who];stage.open(live.current.who);setPrompt(null);nearKey='';setPhase('pick')};
    const spawn=()=>{if(mode!=='pick')return;sound.wake();sound.reel();mode='spawn';since=0;setPhase('play');canvas.style.cursor='';
      const face=stage.close(me);
      cast=all.filter(c=>c!==me);cast.forEach((c,i)=>{const at=ROAM[(i*2+1)%ROAM.length];c.g.position.set(at[0],0,at[1]);c.g.visible=true;c.shade.position.y=.09;c.call=c.wave=c.due=0});
      Object.assign(player,{x:STAGE.x,z:STAGE.z,y:me.g.position.y,vx:0,vz:0,vy:7.4,grounded:false,face,on:null,board:false,slide:0});const reach=2.3+me.t.info.height*1.4;Object.assign(cam,{yaw:0,pitch:.24,dist:reach,arm:reach});focus.set(player.x,1.5,player.z);from.copy(camera.position);fromAim.copy(stage.aim);game.travel('backlot',{x:0,y:13,z:18,yaw:0})};
    const from=new THREE.Vector3(),fromAim=new THREE.Vector3(),aim=new THREE.Vector3(),toward=new THREE.Vector3();
    const dust=[...Array(14)].map(()=>{const m=new THREE.Mesh(new THREE.SphereGeometry(.16,8,6),new THREE.MeshBasicMaterial({color:'#f7e3c4',transparent:true,opacity:0,depthWrite:false}));scene.add(m);return{m,life:0}});let puffAt=0;
    const keys=new Set(),stickV={x:0,y:0};let raf=0,last=performance.now(),slow=0,hot=0,frames=0,near=null,nearKey='';

    const free=(x,z,r)=>!(Math.abs(x)>HALL.x-.5-r||Math.abs(z)>HALL.z-.5-r)&&!world.boxes.some(b=>x>b.x0-r&&x<b.x1+r&&z>b.z0-r&&z<b.z1+r);
    // Slide along things instead of stopping dead against them.
    const slide=(o,dx,dz,r,y=0)=>{const hit=(x,z)=>Math.abs(x)>HALL.x-.4-r||Math.abs(z)>HALL.z-.4-r||world.boxes.some(b=>x>b.x0-r&&x<b.x1+r&&z>b.z0-r&&z<b.z1+r&&y<b.h-(b.step?.06:.35));
      if(!hit(o.x+dx,o.z))o.x+=dx;if(!hit(o.x,o.z+dz))o.z+=dz};
    // A press is remembered for a moment, so jumping just before landing or just after stepping off still works.
    const jump=()=>{player.buffer=.13;player.held=true};
    // Phones keep their own buttons where the instruments would sit.
    const touchOnly=matchMedia('(pointer:coarse)').matches,deck=createDeck(renderer);
    // The map is built the first time it is opened.
    let atlas=null;const theMap=()=>atlas||(atlas=createMap(renderer,atlasEl.current,{level:live.current.opts.graphics==='low'?'low':'high',onClose:()=>setScreen(''),onGo:p=>{setScreen('');sound.grow();const[world,x,z,yaw]=p.to;if(world==='arena'){game.onArena();return}game.travel(world,x==null?{...(world==='factory'?{x:0,y:0,z:2.5,yaw:0}:{})}:{x,y:0,z,yaw})}}));
    // What the instruments show, read from the game each frame.
    const drawDeck=(dt,t,l,o)=>{const w=l.who,m=moves.m,sp=Math.hypot(player.vx,player.vz),st_=m.mantle?'mantle':player.board?'ride':m.stance!=='stand'?m.stance:!player.grounded?'air':m.sprinting?(m.tac?'tac':'sprint'):sp>.5?'walk':'stand';
      let turn=cam.yaw-deckYaw;turn=Math.atan2(Math.sin(turn),Math.cos(turn))/(dt||1);deckYaw=cam.yaw;
      deck.frame(dt,t,{who:w,speed:sp,stance:st_,air:!player.grounded,vy:player.vy,phase:player.phase,turn,tac:m.tacLeft/TAC,hearts:game.hearts,full:game.full,coins:game.wallet,pad:pad.state.on,look:OUTFITS[w][worn[w]||0],env:scene.environment,
        powers:[0,1].map(i=>({name:POWERS[w][i].name,ready:powers.ready[i],cool:POWERS[w][i].cool}))});deck.render()};
    let deckYaw=0,mapWait=0;
    let arena=null;const theArena=()=>arena||(arena=createArena(renderer,arenaEl.current,{toys:models,pad,who:()=>live.current.who,whoName:i=>NAMES[i],level:()=>'low',smack,onExit:()=>{if(smack)return;if(solo){history.replaceState(null,'','#walk');location.reload();return}setClosing(game.place.key);setScreen('');setTimeout(()=>setClosing(false),700)}}));
    const moves=createMoves(),pad=createPad();let padSprint=false,navWait=0,proneK=0,wasSprint=false,tacPose=0;
    // The same sliding along things for you, in whichever world you are in. If something has moved into you, you can always walk out.
    const glide=(dx,dz)=>{const r=RADIUS,h=player.tall*moves.m.body,hit=(x,z)=>!game.inside(x,z,r)||game.blocked(x,z,r,player.y,h),stuck=game.blocked(player.x,player.z,r,player.y,h),ok=(x,z)=>game.inside(x,z,r)&&(stuck||!game.blocked(x,z,r,player.y,h));if(ok(player.x+dx,player.z))player.x+=dx;if(ok(player.x,player.z+dz))player.z+=dz};
    const call=()=>{if(game.place.key!=='factory')return setToast('The cast are back at the factory');live.current.note('call');sound.horn();cast.forEach(c=>{c.call=10;c.wait=0});setToast('Everyone, over here!')};
    const act=()=>{const p=near;if(!p)return;const l=live.current;
      if(p.kind==='shop'){sound.open();setScreen('shop');return}
      if(p.kind==='board'){const v=store.current.now,b=boardSkin(p.key);if(!b.cost||v.own.includes(b.key)){game.wear(b.key);sound.open();setToast('Riding the '+b.title+' board')}else if(game.buy(b.key))setToast('Bought the '+b.title+' board');else{sound.no();setToast('You need '+(b.cost-wallet(v))+' more coins for that')}return}if(/go|shut|race/.test(p.kind)){game.act(p);return}
      if(p.kind==='station'){sound.open();l.note('desks',p.index);l.onStation(p.index)}
      else if(p.kind==='run'){sound.open();p.fn()}
      else if(p.kind==='film'){if(!world.latest()){sound.no();setToast('No finished video yet')}else{sound.open();l.onEpisode(world.latest())}}
      else if(p.kind==='cast'){l.note('hello',p.c.who);p.c.hop=1.2;p.c.t.root.userData.talk=performance.now()+2200;sound.hi();setToast(p.c.name+' says hello back')}};
    let waving=0;
    const wave=()=>{if(waving>0)return;waving=1.8;me.t.root.userData.talk=performance.now()+900;sound.hi();if(game.place.key!=='factory')return;const seen=world.waveAt(player.x,player.z);seen.forEach(i=>live.current.note('agents',i));let n=seen.length;
      for(const c of cast)if(Math.hypot(player.x-c.g.position.x,player.z-c.g.position.z)<8){c.due=.35+n*.12;n++}};
    const view=()=>setOpts(o=>({...o,first:!o.first}));
    const release=()=>{keys.clear();moves?.release();padSprint=false;stickV.x=stickV.y=0;pads.clear();if(stick.current)stick.current.style.opacity=0};
    let cheering=0,dance='',danceN=0,kick=0,trauma=0,hit=0,T=performance.now()/1000,flip=0,photo=false,bladeAt=0,wantYaw=null;
    const factory={key:'factory',title:'The factory',group:indoors,boxes:world.boxes,ticks:[],spawn:{x:0,y:0,z:2.5,yaw:0},floor:()=>0,inside:(x,z,r)=>Math.abs(x)<HALL.x-.4-r&&Math.abs(z)<HALL.z-.4-r,fallAt:-50};
    const game=createGame({scene,factory,player,fx,sound,store:store.current,who:()=>live.current.who,tall:()=>player.tall,say:setToast,hud:o=>setHud(h=>({...h,...o})),
      award:(id,say)=>live.current.claim(live.current.who,{id,say}),shake:k=>{trauma=Math.min(1,trauma+k)},hitch:k=>{hit=Math.max(hit,k)},results:setResult,wipe:setClosing,release:()=>release(),look:yaw=>{cam.yaw=yaw;cam.pitch=.24;focus.set(player.x,player.y+1,player.z)},cast:()=>cast});
    const g={fx,player,sound,scene,dt:0,get who(){return live.current.who},get tall(){return player.tall},get floorY(){return game.under(player.x,player.y,player.z).top},get busy(){return mode!=='play'||!!live.current.screen||live.current.blocked||live.current.menu},get quick(){return store.current.now.own.includes('quick')},
      heading:()=>Math.hypot(player.vx,player.vz)>1?Math.atan2(player.vx,player.vz):live.current.opts.first?cam.yaw+Math.PI:player.face,aimYaw:()=>cam.yaw+Math.PI,shake:k=>{trauma=Math.min(1,trauma+k)},kick:k=>{kick=k},hitch:k=>{hit=Math.max(hit,k)},damp,say:setToast,
      blast:(...v)=>game.blast(...v),stun:(...v)=>game.stun(...v),drag:(...v)=>game.drag(...v),floorAt:(x,y,z)=>game.under(x,y,z).top,foeNear:(...v)=>game.foeNear(...v),used:(w,i)=>{dance='';setHud(h=>h.used?h:{...h,used:true})}};
    const powers=game.powers=createPowers(g);
    game.changed=p=>{mark('in-'+p.key);const home=p.key==='factory';if(home&&mode!=='pick')dress();if(lite&&!home){indoors.traverse(o=>o.geometry?.dispose());compact(p.group)}if(mode==='spawn'){mode='play';stage.fade(0);camera.clearViewOffset()}if(!home)game.places.made.backlot?.quiet?.();
      // Out in town the cast are in its buildings; back home they return to the floor.
      cast.forEach((c,i)=>{const r=p.residents?.[i];c.g.visible=home||!!r;c.shade.visible=c.g.visible;c.call=c.due=c.wave=0;c.smooth=0;if(r){c.g.position.set(r.x,0,r.z);c.g.rotation.y=r.ry;c.shade.position.y=.09}else if(home){const at=ROAM[(i*2+1)%ROAM.length];c.g.position.set(at[0],0,at[1])}});look_.mood(home?null:p.look);saddle(p);setReelsShown(home);nearKey='';setPrompt(null)};
    const setReelsShown=()=>{};
    // Three of the others take boards and ride the circuit, each at their own pace and side of the deck.
    const riders=[0,1,2].map(i=>{const b=createBoard({lamp:false});b.dress(['b-sunset','b-ocean','b-tiger'][i]);b.g.visible=false;scene.add(b.g);return{board:b,s:0,v:12.5+i*2,lat:[-.8,.8,.1][i],f:null,q:new THREE.Quaternion(),m:new THREE.Matrix4(),x:new THREE.Vector3()}});
    const saddle=p=>{const rail=home_(p)?null:p.rail;riders.forEach((r,i)=>{const c=cast[i];r.board.g.visible=!!rail&&!!c;if(!c)return;if(!rail){if(c.ride){c.ride=null;c.g.rotation.set(0,c.g.rotation.y,0)}return}c.ride=r;r.s=rail.path.length*(i+.4)/3;c.g.visible=true;c.shade.visible=false;r.board.fit(c.t.info.height)})};
    const home_=p=>p.key==='factory';
    const gallop=(c,t,dt,rail)=>{const r=c.ride;r.s+=r.v*dt;r.f=rail.path.frame(r.s,r.f||{p:new THREE.Vector3(),t:new THREE.Vector3(),up:new THREE.Vector3(),side:new THREE.Vector3()});const f=r.f;
      r.x.crossVectors(f.up,f.t).normalize();r.m.makeBasis(r.x,f.up,f.t);r.q.setFromRotationMatrix(r.m);const lift=.5+Math.sin(t*3+c.who)*.03;
      c.g.position.copy(f.p).addScaledVector(f.side,r.lat).addScaledVector(f.up,.12+lift);r.board.g.position.copy(c.g.position).addScaledVector(f.up,-.04);r.board.g.quaternion.copy(r.q);c.g.quaternion.copy(r.q).multiply(yawQ.setFromAxisAngle(Y,1.25));
      if(Math.hypot(f.p.x-player.x,f.p.z-player.z)<70){r.board.glow(t,.4,9);c.pose='ride';animate(c.t,{t:t+c.who*1.7,p:0,speed:0,vy:0,air:0,wave:0,squash:0,cheer:0,pose:'ride',poseK:1})}};
    const power=i=>{if(mode==='play'&&!g.busy)powers.use(i)};
    const ground=()=>OPEN_GROUND.includes(game.place.key)?OPEN:PACED;
    // Crouch: a tap slides out of a sprint or ducks; held, it dives or goes prone.
    const crouch=()=>{if(mode!=='play'||g.busy||player.board||moves.m.mantle)return;const speed=Math.hypot(player.vx,player.vz),r=moves.press({grounded:player.grounded,speed,yaw:Math.atan2(player.vx,player.vz),sprinting:moves.m.sprinting,P:ground()});
      if(r==='slide'){kick=Math.max(kick,7);sound.slide();pad.rumble(.35,.5,160)}else if(r==='cancel'){sound.tick()}};
    const uncrouch=()=>moves.release();
    const slip=()=>{crouch();uncrouch()};
    const prone=()=>{if(mode!=='play'||g.busy||player.board||!player.grounded)return;moves.m.stance=moves.m.stance==='prone'?'crouch':'prone'};
    // Anything open on top of the game is worked with the stick or arrows, A and B.
    const covered=()=>{const l=live.current;return l.blocked||l.menu||!!l.screen||mode==='pick'||!!document.querySelector('[role="dialog"]')};
    const back=()=>{if(live.current.menu)return setMenu(false);if(live.current.screen)return setScreen('');dispatchEvent(new KeyboardEvent('keydown',{code:'Escape',key:'Escape',bubbles:true}));document.querySelector('[role="dialog"] [aria-label^="Close"]')?.click()};
    const TRICK_PAD={x:'KeyA',b:'KeyS',y:'KeyW',lb:'KeyQ',rb:'KeyZ',lt:'KeyD',rt:'KeyR'};
    const padDown=n=>{sound.wake();
      if(live.current.screen==='map'){atlas?.press(n);return}
      if(live.current.screen==='arena'){if(!arena)return;if(arena.playing)arena.press(n);else if(n==='up'||n==='down'||n==='left'||n==='right')navigate(n);else if(n==='a')padChoose();else arena.press(n);return}
      if(covered()){if(n==='up'||n==='down'||n==='left'||n==='right')navigate(n);else if(n==='a')padChoose();else if(n==='b'||n==='start'||n==='back')back();return}
      document.activeElement?.blur?.();
      if(player.board&&!player.grounded&&TRICK_PAD[n]){const k=ride_.start(TRICK_PAD[n],true);if(k){sound.trick();setTrick({name:k.name,n:Date.now()})}return}
      if(n==='a')jump();else if(n==='b')crouch();else if(n==='x')act();else if(n==='y')ride();else if(n==='lb')call();else if(n==='rb')boogie();
      else if(n==='rt')power(0);else if(n==='lt'){if(player.board)keys.add('KeyX');else power(1)}
      else if(n==='l3'){if(padSprint){moves.m.tac=moves.m.tacLeft>.3}else padSprint=true}else if(n==='r3')view();
      else if(n==='up')wave();else if(n==='down')photo=true;else if(n==='back')setScreen('map');else if(n==='start')setMenu(true)};
    const padUp=n=>{if(live.current.screen==='arena'){arena?.release(n);return}if(n==='a')player.held=false;else if(n==='b')uncrouch();else if(n==='lt')keys.delete('KeyX')};
    const ride=()=>{if(game.place.key!=='factory'&&game.place.key!=='backlot')return setToast('Hoverboards stay outside the levels');if(player.board&&game.place.rail?.on){if(!game.place.rail.canLeave)return setToast('Get off where the track is on the ground');game.place.rail.off()}player.board=!player.board;sound.grow();fx.burst(player.x,player.y+.2,player.z,12,{color:['#ff4d9d','#37d6ff'],speed:4});setHud(h=>({...h,board:player.board}))};
    const boogie=()=>{dance=DANCES[danceN++%DANCES.length];sound.start()};
    window.__walkStance=()=>moves.m.stance;api.current={outfit,jump,crouch,uncrouch,jumpEnd:()=>{player.held=false},call,act,view,release,wave,choose,spawn,toPick,power,slip,ride,boogie,snap:()=>{photo=true},travel:(k,at)=>game.travel(k,at),retry:()=>game.retry(),buy:k=>game.buy(k),wear:k=>game.wear(k),hover:i=>stage.hover(i),cheer:()=>{cheering=1.6;sound.reel()}};
    game.cheer=()=>{cheering=2.4};
    // Only what is on screen, plus the board, has its shaders built. Drawing everything at once ran graphics memory out.
    const warmUp=()=>{const rt=new THREE.WebGLRenderTarget(4,4,{type:THREE.HalfFloatType}),was=renderer.getRenderTarget(),shown=[boardMesh,board_.ribbon].map(o=>[o,o.visible]);
      for(const[o]of shown)o.visible=true;camera.updateMatrixWorld();renderer.setRenderTarget(rt);renderer.compile(scene,camera);renderer.setRenderTarget(was);rt.dispose();for(const[o,v]of shown)o.visible=v};
    game.warm=()=>{try{warmUp()}catch(e){console.warn('warm-up',e)}};game.onArena=()=>{release();setClosing('arena');setTimeout(()=>location.assign('/smackops'),200)};
    // Coming back with the browser's Back button finds the curtain still shut.
    addEventListener('pageshow',e=>{if(e.persisted)setClosing(false)});
    // The factory and the city are built and warmed before the game is shown, so neither stops the game later.
    let warming=true;
    (lite||solo?Promise.reject(null):Promise.all([world.dress(),game.places.load('backlot')])).catch(e=>e&&console.warn('load',e)).then(async()=>{const frame_=()=>new Promise(r=>setTimeout(r,30));
      try{if(solo){setScreen('arena')}else if(lite){await frame_();game.warm()}else{game.places.get('backlot');await frame_();game.warm();const m=theMap();m.show({place:'factory',x:0,z:2.5});m.settle();m.frame(.016,0);m.render(.016);m.hide();look_.mood(null);}}catch(e){console.warn('warm-up',e)}
      warming=false;mark(solo?'arena':'loaded')});
    window.__walk={portrait:o=>portrait(renderer,null,{...o,build:buildDirector}),map:()=>theMap(),arena:()=>theArena(),openArena:()=>setScreen('arena'),openMap:()=>setScreen('map'),outfit:(i,n)=>api.current.outfit(i,n),studio:()=>studio,renderer,scene,camera,load:()=>Promise.all([game.places.loadAll(),world.dress()]),info:()=>{renderer.info.autoReset=false;renderer.info.reset();look_.render(.016);const r={...renderer.info.render};renderer.info.autoReset=true;return r},player,cam,world,all,spawn,stage,game,powers,keys,act,near:()=>near,teleport:(x,z,yaw,y=0)=>{Object.assign(player,{x,z,y,vx:0,vz:0,vy:0,on:null});focus.set(x,y+1,z);if(yaw!=null)cam.yaw=yaw},
      // Runs the game forward without drawing, so a whole level can be checked in seconds.
      run:(n,dt=1/60)=>{for(let i=0;i<n;i++){T+=dt;since+=dt;padTick(dt);step(dt,T,live.current,live.current.opts)}}};

    const typing=e=>/INPUT|TEXTAREA|SELECT|VIDEO/.test(e.target?.tagName);
    const down=e=>{if(typing(e))return;if(live.current.blocked||live.current.screen||mode==='pick')return;
      if(e.code==='Escape'){if(live.current.menu)setMenu(false);return}
      if(/^(Key[WASD]|Arrow|Shift|Space)/.test(e.code))e.preventDefault();
      if(live.current.menu)return;
      keys.add(e.code);if(e.repeat)return;sound.wake();
      // On the board, Alt plus a key is a trick. It needs air under you.
      if(player.board&&(e.altKey||e.key==='Alt')){e.preventDefault();if(e.key==='Alt')return;const k=ride_.start(e.code,!player.grounded&&mode==='play');if(k){sound.trick();setTrick({name:k.name,n:Date.now()})}else if(TRICKS[e.code]&&player.grounded)setToast('Jump first: tricks need air');return}
      if(e.code==='Space')jump();if(e.code==='KeyE'||e.code==='Enter')act();if(e.code==='KeyQ')call();if(e.code==='KeyF')wave();if(e.code==='KeyV')view();if(e.code==='KeyR'||e.code==='Digit1')power(0);if(e.code==='KeyT'||e.code==='Digit2')power(1);if(e.code==='KeyC')crouch();if(e.code==='KeyZ')prone();if(e.code==='ShiftLeft'||e.code==='ShiftRight')moves.tapSprint();if(e.code==='KeyH')ride();if(e.code==='KeyG')boogie();if(e.code==='KeyP')photo=true;if(e.code==='KeyM'||e.code==='Tab'){e.preventDefault();setScreen('map')}};
    const up=e=>{if(e.key==='Alt'&&player.board)e.preventDefault();keys.delete(e.code);if(e.code==='Space')player.held=false;if(e.code==='KeyC')uncrouch()};
    // Mouse to look once clicked; on touch the left thumb walks and the right thumb looks.
    const pads=new Map(),canvas=renderer.domElement;
    const look=(dx,dy,rate)=>{const o=live.current.opts;if(Math.abs(dx)+Math.abs(dy)>1)looked=performance.now();cam.yaw-=dx*rate*o.look;cam.pitch=Math.max(o.first?-1.1:-.12,Math.min(1.15,cam.pitch+dy*rate*o.look*(o.invert?-1:1)))};
    let turning=null,looked=0,roll=0,pull=0;
    const pdown=e=>{if(live.current.blocked||live.current.menu||live.current.screen)return;sound.wake();
      if(mode==='pick'){turning={id:e.pointerId,x:e.clientX,from:e.clientX};stage.point(e,canvas);return}
      if(e.pointerType==='mouse'){if(document.pointerLockElement===canvas){if(e.button===0)power(0);if(e.button===2)power(1);return}if(e.button!==0)return;if(!document.fullscreenElement){try{document.documentElement.requestFullscreen?.()?.catch?.(()=>{})}catch{}}if(!document.pointerLockElement){try{canvas.requestPointerLock()?.catch?.(()=>{})}catch{}}}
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
    canvas.addEventListener('pointerdown',pdown);canvas.addEventListener('pointermove',pmove);canvas.addEventListener('pointerup',pup);canvas.addEventListener('pointercancel',pup);canvas.addEventListener('pointerleave',()=>stage.point(null));canvas.addEventListener('wheel',wheel,{passive:false});canvas.addEventListener('contextmenu',e=>e.preventDefault());
    const size=()=>{if(api.current.studio?.rolling)return;const w=host.clientWidth,h=host.clientHeight;if(!w||!h)return;const pick=live.current.opts.graphics,name=pick==='auto'?auto:pick,full=Math.min(devicePixelRatio||1,LEVEL[name].ratio,lite?1.15:9);
      if(!ratio||ratio>full)ratio=full;camera.aspect=w/h;camera.updateProjectionMatrix();renderer.setSize(w,h);look_.resize(w,h,name,ratio);deck.resize(w,h);host.dataset.level=name};
    // The sound stage borrows the camera and the screen while it films, then hands them back.
    const studio=createStudio({scene,toy:i=>world.toy(models[i],i),camera,renderer,look:look_,
      frameSize:(w,h)=>{release();sound.hum(0);hands.tick(0,false,{});boardMesh.visible=board_.ribbon.visible=false;shared.arm.value=0;shared.blur=true;look_.drain(0);look_.resize(w,h,auto==='low'?'low':'high',1)},quality:()=>auto,
      restore:()=>{shared.blur=false;look_.mood(game.place.key==='factory'?null:game.place.look);ratio=0;size()}});
    api.current.studio=studio;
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
    // The controller is read every frame, including while a menu is open.
    function padTick(dt){const ps=pad.poll(dt,padDown,padUp);if(ps.on&&covered()&&!arena?.playing&&live.current.screen!=='map'){navWait-=dt;const d=ps.ly<-.6?'up':ps.ly>.6?'down':ps.lx<-.6?'left':ps.lx>.6?'right':null;if(!d)navWait=0;else if(navWait<=0){navigate(d);navWait=.22}}}
    window.__deck=(who)=>drawDeck(1/60,T,{...live.current,who:who??live.current.who},live.current.opts);
    // The Arena needs the graphics memory the town is using. It all comes back by itself when you return.
    let shed=false;const unload=()=>{const seen=new Set(),drop=t=>{if(t?.isTexture&&!t.isRenderTargetTexture&&!t.isVideoTexture&&!seen.has(t)){seen.add(t);t.dispose()}};
      scene.traverse(o=>{o.geometry?.dispose();for(const m of [].concat(o.material||[])){for(const v of Object.values(m))drop(v);m.dispose()}if(o.isLight&&o.shadow?.map){o.shadow.map.dispose();o.shadow.map=null}})};
    function frame(now){
      raf=requestAnimationFrame(frame);const dt=Math.min(.05,(now-last)/1000);last=now;if(studio.rolling||warming)return;
      padTick(dt);T+=dt;const t=T,l=live.current,o=l.opts;
      if(l.data&&l.data!==dataAt){dataAt=l.data;world.update(l.data,l.words)}
      since+=dt;
      if(mode==='pick'&&l.screen!=='arena'){
        stage.frame(t,dt,host.clientWidth,host.clientHeight);
        for(const r of world.reels)r.g.visible=false;hands.tick(0,false,{});boardMesh.visible=board_.ribbon.visible=false;board_.light.intensity=0;sound.hum(0);shared.arm.value=0;
        const name=tag.current,over=stage.tag(host.clientWidth,host.clientHeight);
        if(name){if(over){name.textContent=NAMES[over.i];name.style.setProperty('--own',PICKS[over.i].color);name.style.transform='translate('+over.x+'px,'+over.y+'px)';name.dataset.on=1}else delete name.dataset.on}
        world.tick(t,dt,STAGE.x,STAGE.z);look_.follow(STAGE.x,STAGE.z);if(o.graphics!==graphics){graphics=o.graphics;ratio=0;size()}fx.tick(dt);
        if(!l.blocked)look_.render(dt);
        if(!shown){shown=true;setReady(true)}
        return}
      // The Arena takes the whole screen and runs on its own.
      if(l.screen==='arena'){if(!shed){shed=true;unload()}const a=theArena();if(!a.open)a.show();a.muted=document.body.classList.contains('smackops')?false:!o.sound;
        // A slow picture is what makes the controls feel late, so a match draws fewer pixels until it keeps up. Resized before drawing, or that frame is blank.
        if(a.playing){slow=slow*.95+(dt>.022?1:0)*.05;if(++hot>90&&slow>.5&&ratio>.7){ratio=Math.max(.7,ratio-.15);renderer.setPixelRatio(ratio);a.resized();slow=0;hot=0}}
        a.frame(dt,t);a.render(dt);if(!shown){shown=true;setReady(true)}
        return}
      shed=false;if(arena?.open){arena.hide();ratio=0;size()}
      step(dt,t,l,o);
      const target=l.next?.index??-1;if(game.place.key==='factory'&&frames%4===0)draw(target);frames++;
      // Keep it smooth on slower machines by drawing slightly fewer pixels. Changed before drawing, never after, or that frame would be blank.
      slow=slow*.95+(dt>.024?1:0)*.05;if(slow>.6&&frames>150){if(ratio>1){ratio=Math.max(1,ratio-.2);size()}else if(o.graphics==='auto'&&auto!=='low'){auto=LEVELS[LEVELS.indexOf(auto)-1];size()}slow=0;frames=150}
      if(o.graphics!==graphics){graphics=o.graphics;ratio=0;size()}
      look_.follow(player.x,player.z,game.place.key==='factory'?0:player.y);game.place.sky?.position.copy(camera.position);look_.drain(powers.st.freeze>0?Math.min(1,powers.st.freeze*2):0);
      if(l.screen==='map'&&!atlas&&mapWait<3){if(!mapWait++)setClosing('map')}
      else if(l.screen==='map'){const m=theMap();if(mapWait){mapWait=0;setClosing(false)}if(!m.open)m.show({place:game.place.key,x:player.x,z:player.z});m.stick(pad.state.lx,pad.state.ly,pad.state.rx,pad.state.ry,dt);m.frame(dt,t);m.render(dt)}
      else{if(atlas?.open)atlas.hide();if(!l.blocked){look_.render(dt);if(mode==='play'&&!l.menu&&!l.screen&&!touchOnly)drawDeck(dt,t,l,o)}}
      if(photo){photo=false;sound.shutter();canvas.toBlob(b=>{if(!b)return;const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='storyline-'+Date.now()+'.png';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),4000);setToast('Photo saved')},'image/png')}
      if(!shown){shown=true;setReady(true)}
    }
    function step(real,t,l,o){
      const st=powers.st,busy=l.blocked||l.menu||!!l.screen||(mode==='spawn'&&since<.9),out=game.place.key!=='factory';
      // A hit freezes everything for an instant, which is what makes it feel solid.
      hit=Math.max(0,hit-real);const dt=hit>0?real*.08:real;g.dt=dt;player.tall=me.t.info.height;
      if(!busy||mode==='spawn')powers.tick(dt);
      // Walking: speed builds and fades instead of snapping, and follows where the camera looks.
      let fwd=(keys.has('KeyW')||keys.has('ArrowUp')?1:0)-(keys.has('KeyS')||keys.has('ArrowDown')?1:0)-stickV.y-pad.state.ly,side=(keys.has('KeyD')||keys.has('ArrowRight')?1:0)-(keys.has('KeyA')||keys.has('ArrowLeft')?1:0)+stickV.x+pad.state.lx;
      if(busy)fwd=side=0;const mag=Math.min(1,Math.hypot(fwd,side)),sprint=mag>.1&&(keys.has('ShiftLeft')||keys.has('ShiftRight')||l.run||padSprint);
      if(mag>.1||busy)dance='';
      if(padSprint&&pad.state.lm<.5)padSprint=false;
      // The right stick looks round.
      if(!busy&&mode==='play'&&(pad.state.rx||pad.state.ry)){const q=1+pad.state.turn*.65;cam.yaw-=pad.state.rx*3.3*q*o.look*dt;cam.pitch=Math.max(o.first?-1.1:-.12,Math.min(1.15,cam.pitch+pad.state.ry*2.3*o.look*dt*(o.invert?-1:1)));looked=performance.now()}
      const P=ground(),mm=moves.m;
      // In the platform levels a sprint still opens with its burst, which the jumps there are built around.
      if(P===PACED&&sprint&&!wasSprint&&mm.tacLeft>.3)mm.tac=true;wasSprint=sprint;
      const pace_=moves.step({dt,grounded:player.grounded,speed:Math.hypot(player.vx,player.vz),yaw:Math.atan2(player.vx,player.vz),sprint,forward:fwd,side,mag,P,roomToStand:!game.blocked(player.x,player.z,RADIUS,player.y,player.tall*.9)});
      if(pace_.events.includes('dive')){player.vy=3.9;player.grounded=false;player.coyote=0;kick=Math.max(kick,6);sound.dash();pad.rumble(.5,.4,200)}
      if(pace_.events.includes('slide')){kick=Math.max(kick,7);sound.dash();pad.rumble(.35,.5,160)}
      if(player.board)moves.stand();player.slide=mm.slide;
      const sliding=mm.stance==='slide'&&player.grounded,diving=mm.stance==='dive';
      // Nitrous: hold X on the board. Its own tank, which fills again when you let go.
      const rail=game.place.rail;if(rail){rail.tick(dt);if(!player.board&&rail.on)rail.off();if(player.board&&!rail.on&&!busy&&mode==='play'&&(keys.has('ShiftLeft')||keys.has('ShiftRight')||touchOnly||pad.state.on&&moves.m.sprinting))rail.try(player)}
      if(nitro<=.02)dry=true;else if(nitro>.2)dry=false;const burn=player.board&&!busy&&keys.has('KeyX')&&!dry;nitro=Math.max(0,Math.min(1,nitro+(burn?-.33:.12)*dt));
      const top=(player.board?(burn?27:ride_.boosting?20:12.5):pace_.top)*st.fast;
      // On a phone, pushing the stick forward and sideways also steers the view, so one thumb can drive.
      if(o.motion&&!o.first&&mode==='play'&&stickV.y<-.3&&performance.now()-looked>900)cam.yaw-=stickV.x*.9*dt;
      sound.play(game.place.key,dt);
      const sin=Math.sin(cam.yaw),cos=Math.cos(cam.yaw),len=Math.hypot(fwd,side)||1;let wx=(-sin*fwd+cos*side)/len*mag*top,wz=(-cos*fwd-sin*side)/len*mag*top;
      if(sliding||diving){wx=Math.sin(mm.yaw)*top*.88+wx*.12;wz=Math.cos(mm.yaw)*top*.88+wz*.12}
      const rate=player.board?3.4:!player.grounded?(mm.boost>1?2.6:P===OPEN?3.6:6.5):sliding?9:mag>.01?12:15;
      // A pad throw stays aimed until your feet touch something, even if a stomp stretches the flight.
      if(player.launch){player.launch.t-=dt;if(player.grounded||player.y<player.launch.from-4)player.launch=null}
      const go=player.launch;
      if(st.push){player.vx=st.push.x;player.vz=st.push.z}else if(go){const left=Math.max(go.t,.22);player.vx=(go.x-player.x)/left+wx*.15;player.vz=(go.z-player.z)/left+wz*.15}else{player.vx=damp(player.vx,wx,rate,dt);player.vz=damp(player.vz,wz,rate,dt)}
      let under,floor,wasUp,fell,gone,speed;
      // Reaching a ledge in the air pulls you up onto it.
      if(!mm.mantle&&!busy&&!player.board&&!player.grounded&&fwd>.5&&player.vy<3&&mode==='play'){const to=ledge(game.under,game.blocked,player.x,player.y,player.z,-Math.sin(cam.yaw),-Math.cos(cam.yaw),player.tall,RADIUS);if(to){mm.mantle={t:0,dur:.26+(to.y-player.y)*.09,from:{x:player.x,y:player.y,z:player.z},to};mm.stance='stand';sound.land();pad.rumble(.25,.2,140)}}
      onRail=!!rail?.on&&player.board;
      if(mm.mantle){
        // Up first, then over: hands on the edge, body after.
        const c=mm.mantle;c.t=Math.min(c.dur,c.t+dt);const k=c.t/c.dur,up=1-Math.pow(1-Math.min(1,k*1.4),2),over=Math.max(0,(k-.35)/.65);
        player.x=c.from.x+(c.to.x-c.from.x)*over;player.z=c.from.z+(c.to.z-c.from.z)*over;player.y=c.from.y+(c.to.y-c.from.y)*up;player.vx=player.vz=player.vy=0;player.buffer=0;
        gone=0;speed=0;fell=0;wasUp=false;floor=c.to.y;under={top:floor,on:null};player.grounded=false;
        if(k>=1){player.grounded=true;player.y=c.to.y;mm.mantle=null;const v=P.walk;player.vx=-Math.sin(cam.yaw)*v;player.vz=-Math.cos(cam.yaw)*v}
      }else
      if(onRail){
        // Held to the circuit: the track does the steering, you choose pace, side and hops.
        wasUp=!player.grounded;fell=Math.min(0,rail.hv);const px=rail.pos.x,py=rail.pos.y,pz=rail.pos.z;
        const ev=rail.step(dt,{fwd,side,boost:sprint,nitro:burn,jump:player.buffer>0&&!busy});player.buffer=Math.max(0,player.buffer-dt);
        const q=rail.pos,k=dt||1;player.x=q.x;player.y=q.y;player.z=q.z;player.vx=(q.x-px)/k;player.vz=(q.z-pz)/k;player.vy=(q.y-py)/k;
        speed=rail.v;gone=rail.v*dt;player.grounded=!ev.air;player.coyote=0;player.launch=null;floor=q.y-rail.hop;under={top:floor,on:null};player.on=null;
        player.face=Math.atan2(rail.f.t.x,rail.f.t.z);
        if(ev.landed){sound.land();game.jumps(0)}
        if(ev.left){onRail=false;player.vy=0}
      }else{
      const bx=player.x,bz=player.z;
      // Fast moves are taken in short steps so nothing thin can be jumped through.
      const far=Math.hypot(player.vx,player.vz)*dt,bits=Math.max(1,Math.ceil(far/.4));for(let i=0;i<bits;i++)glide(player.vx*dt/bits,player.vz*dt/bits);
      gone=Math.hypot(player.x-bx,player.z-bz);speed=gone/(dt||1);if(speed<far/(dt||1)*.3)mm.boost*=.8;
      // Nothing may leave the world: off the factory floor, or a number gone wrong, puts you straight back.
      if(!Number.isFinite(player.x+player.y+player.z)){const a=game.place.spawn;Object.assign(player,{x:a.x,y:a.y,z:a.z,vx:0,vy:0,vz:0});focus.set(a.x,a.y+1,a.z)}
      if(!out){const ex=HALL.x-.4-RADIUS,ez=HALL.z-.4-RADIUS;player.x=Math.max(-ex,Math.min(ex,player.x));player.z=Math.max(-ez,Math.min(ez,player.z));if(player.y<-.5){player.y=0;player.vy=0}if(player.y>9){player.y=9;player.vy=Math.min(0,player.vy)}}
      if(!game.place.group.visible)game.place.group.visible=true;
      under=game.under(player.x,player.y,player.z);floor=under.top;wasUp=!player.grounded;
      player.buffer-=dt;player.coyote=player.grounded?.13:player.coyote-dt;
      if(player.buffer>0&&!busy){
        if(player.coyote>0){const r=moves.jump({speed,P});
          if(r==='up'){player.vy=P.jump*st.jump;player.buffer=player.coyote=0;player.grounded=false;player.boing=false;player.squash=-.55;game.jumps(0);sound.jump();if(mm.hops)kick=Math.max(kick,3)}
          else{player.buffer=0;if(r==='stand')sound.tick()}}
        else if(game.jumps()<game.air()&&!player.grounded){game.jumps(game.jumps()+1);player.vy=7.1*st.jump;player.launch=null;player.buffer=0;player.boing=false;flip=.44;sound.flip();fx.ring(player.x,player.y+.1,player.z,{color:PICKS[l.who].color,to:1.5,life:.3});fx.burst(player.x,player.y+.1,player.z,8,{color:['#fff',PICKS[l.who].color],speed:3,up:-1})}}
      // Letting go early gives a smaller hop; falling is quicker than rising.
      if(player.vy<=0)player.boing=false;player.vy-=(player.vy<0?P.gravity[1]:player.held||player.boing||st.push?P.gravity[0]:P.gravity[2])*dt;player.vy=Math.max(player.vy,-st.fall,-32);fell=player.vy;
      if(player.vy>0&&game.roof(player.x,player.y,player.z,player.tall))player.vy=0;
      player.y+=player.vy*dt;
      if(player.y<=floor&&player.vy<=0&&player.y>floor-1.6){player.y=floor;player.vy=0;player.on=under.on;if(!player.grounded){if(moves.land()==='flop'){trauma=Math.min(1,trauma+.28);pad.rumble(.6,.3,160);sound.land()}game.jumps(0)}player.grounded=true;
        if(wasUp&&fell<-3){sound.land();pad.rumble(Math.min(1,-fell/22),.25,110);player.squash=Math.min(1,-fell/11);trauma=Math.min(1,trauma+Math.max(0,-fell-8)/40);const d=dust[puffAt++%dust.length];d.life=1;d.m.position.set(player.x,floor+.15,player.z);if(st.bounce){player.vy=st.bounce;player.grounded=false;player.boing=true;sound.boing();game.blast(player.x,player.y,player.z,2.2,1);fx.ring(player.x,player.y+.1,player.z,{color:'#4f8cff',to:2.4,life:.35})}}}
      else if(player.y>floor+.02){player.grounded=false;player.on=null}
      }
      if(mode==='play')game.tick(dt,t);
      player.air=damp(player.air,player.grounded?0:1,player.grounded?22:14,dt);player.squash=damp(player.squash,0,12,dt);flip=Math.max(0,flip-dt);trauma=Math.max(0,trauma-real*1.5);kick=damp(kick,0,5,real);
      if(st.push||sliding||diving)player.face=turn(player.face,Math.atan2(player.vx,player.vz),16,dt);else if(mag>.05&&!o.first)player.face=turn(player.face,Math.atan2(wx,wz),player.board?5:12,dt);if(o.first&&!st.push)player.face=cam.yaw+Math.PI;
      player.phase+=player.board||sliding||diving?0:gone*(sprint?1.5:2.15)*Math.min(1,1.9/player.tall+.15);
      const steps=Math.floor(player.phase/Math.PI);if(steps!==player.stride&&player.grounded&&speed>1){sound.step(sprint);if(sprint){const d=dust[puffAt++%dust.length];d.life=1;d.m.position.set(player.x,player.y+.15,player.z)}}player.stride=steps;
      if(sliding&&(bladeAt+=dt)>.03){bladeAt=0;fx.trail(player.x,player.y+.12,player.z,{color:['#fff3dc','#ffd9a0'],size:1.1,spread:.5,up:1.2,pull:6})}
      if(player.board&&(bladeAt+=dt)>.04&&speed>2){bladeAt=0;fx.trail(player.x-Math.sin(player.face)*.8,player.y+.2,player.z-Math.cos(player.face)*.8,{color:['#ff4d9d','#37d6ff'],size:.9,spread:.25})}
      for(const d of dust){if(d.life>0){d.life-=dt*2.4;d.m.scale.setScalar(1.8-d.life);d.m.position.y+=dt*.5}d.m.visible=d.life>0;d.m.material.opacity=Math.max(0,d.life)*.5}
      const lean=mag>.05?Math.atan2(Math.sin(Math.atan2(wx,wz)-player.face),Math.cos(Math.atan2(wx,wz)-player.face)):0;
      // The board: what it is doing, and what that earns.
      if(player.board&&mode==='play'){
        const at=(f,s)=>{const y=game.under(player.x+Math.sin(player.face)*f+Math.cos(player.face)*s,player.y+.3,player.z+Math.cos(player.face)*f-Math.sin(player.face)*s).top;return Math.abs(y-player.y)<.9?y:player.y};
        const was=ride_.boosting,ev=ride_.step({dt,t,grounded:player.grounded,landed:wasUp&&player.grounded,fell,wantBoost:sprint,speed,lean,ground:{front:at(.7,0),back:at(-.7,0),left:at(0,.3),right:at(0,-.3)}});
        if(ride_.boosting&&!was){sound.dash();kick=Math.max(kick,6)}
        if(ev?.type==='land'){sound.landed(ev.names.length);game.earn(ev.coins);setTrick({name:ev.names.join(' + '),score:ev.score,combo:ev.combo,coins:ev.coins,n:Date.now()});fx.ring(player.x,player.y+.15,player.z,{color:'#ffd84d',to:2.6,life:.4});cheering=.6}
        else if(ev?.type==='bail'){sound.ouch();trauma=Math.min(1,trauma+.5);player.vx*=.25;player.vz*=.25;setTrick({name:'Bailed the '+ev.name,bad:true,n:Date.now()})}
        if(ride_.boosting){kick=Math.max(kick,5);for(const s of[-.16,.16])fx.trail(player.x-Math.sin(player.face)*1.3+Math.cos(player.face)*s,player.y+ride_.lift,player.z-Math.cos(player.face)*1.3-Math.sin(player.face)*s,{color:['#fff','#ffd9a0',boardSkin(store.current.now.board).glow],size:.5,spread:.14,up:.1,life:.3})}
        sound.hum(.08+Math.min(1,speed/20),ride_.boosting);
        const bar=boostEl.current;if(bar){const v=ride_.boost.toFixed(2);if(bar.dataset.k!==v){bar.dataset.k=v;bar.style.setProperty('--k',v)}}
      }else{if(!player.board)ride_.reset();sound.hum(0)}
      const lift=player.board?ride_.lift:0,off=ride_.offs,hop=ride_.trick?Math.sin(Math.PI*Math.min(1,ride_.trick.t/ride_.trick.dur))*(ride_.trick.roll?.3:.08):0;
      me.g.position.set(player.x,player.y+lift+hop,player.z);me.g.rotation.y=player.face+st.spin+(player.board?1.25+off.spin+Math.sin(t*23)*ride_.wobble*.25:0);me.g.rotation.z=damp(me.g.rotation.z,mag>.05&&!o.first&&!player.board?-Math.max(-.6,Math.min(.6,lean))*Math.min(1,speed/SPRINT)*.3:0,8,dt);
      me.shade.visible=floor>-90&&player.y-floor<9&&!(onRail&&floor>.4);me.shade.position.y=.09-player.y-lift-hop+floor;me.shade.scale.setScalar(Math.max(.35,1-(player.y-floor)*.08));
      // On the circuit the rider and board lean with the deck, right round the loops.
      if(onRail){me.g.quaternion.copy(rail.quat).multiply(yawQ.setFromAxisAngle(Y,1.25+off.spin));me.g.position.copy(rail.pos).addScaledVector(rail.f.up,lift+hop)}else if(Math.abs(me.g.rotation.x)>1e-3)me.g.rotation.x=0;
      // Motion blur only when you are really moving.
      shared.blur=mode==='play'&&speed>8;
      boardMesh.visible=player.board&&mode==='play';if(boardMesh.visible){board_.dress(store.current.now.board);{const ahead_=o.first?.55:0;boardMesh.position.set(player.x+Math.sin(player.face)*ahead_,player.y+lift-.04,player.z+Math.cos(player.face)*ahead_)}boardMesh.rotation.set(0,player.face+off.spin,0);board_.tilt.rotation.set(ride_.pitch,0,ride_.roll+Math.sin(t*19)*ride_.wobble*.3);board_.flip.rotation.set(0,off.yaw,off.roll);if(onRail){boardMesh.quaternion.copy(rail.quat).multiply(yawQ.setFromAxisAngle(Y,off.spin));boardMesh.position.copy(rail.pos).addScaledVector(rail.f.up,lift-.04)}const drop=player.y+lift-Math.max(floor,0);board_.fit(player.tall);board_.glow(t,ride_.boosting||speed>26?1:Math.min(.4,speed/34),floor>-90?drop:9)}
      if(boardMesh.visible)board_.light.position.set(boardMesh.position.x,boardMesh.position.y-.3,boardMesh.position.z);else board_.light.intensity=0;
      board_.streak(ride_.boosting||speed>26?1:Math.min(.45,Math.max(0,speed-5)/22),boardMesh.visible);
      waving=Math.max(0,waving-dt);me.waveAmount=damp(me.waveAmount??0,waving>0?1:0,11,dt);
      const stance=mm.mantle?'mantle':sliding?'slide':diving?'dive':mm.stance==='prone'?'prone':mm.stance==='crouch'?'crouch':mm.sprinting&&mm.tac&&player.grounded?'tac':null;
      if(stance)dance='';const pose=st.pose||(player.board?null:stance)||(dance||(player.board?ride_.trick?.pose||(player.grounded?'ride':null):null));
      me.poseK=damp(me.poseK??0,pose&&!st.pose?1:0,12,dt);if(pose&&!st.pose)me.pose=pose;
      animate(me.t,{t,p:player.phase,speed:player.board||sliding||diving?0:speed,vy:player.vy,air:player.air,wave:me.waveAmount,squash:player.squash,cheer:Math.min(1,cheering),pose:st.pose||me.pose,poseK:st.pose?st.k:me.poseK,throw:st.throw,head:st.head,ears:st.ears,sx:st.sx,sy:st.sy});cheering=Math.max(0,cheering-dt);
      // Somersaults and headstands turn about the middle of the body, not the feet.
      {const a=st.tip||(flip>0?(1-flip/.44)*Math.PI*2:0),c=player.tall*.5*st.sy,root=me.t.root;root.rotation.x=a;root.position.y=a?c-c*Math.cos(a):0;root.position.z=a?-c*Math.sin(a):0;
        // Flat out for a dive and prone: tipped forward and held just off the floor.
        proneK=damp(proneK,diving||mm.stance==='prone'?1:0,14,dt);if(proneK>.01&&!a){const tip=1.46*proneK;root.rotation.x=tip;root.position.y=player.tall*.14*proneK;root.position.z=-player.tall*.46*proneK}}
      me.g.visible=!o.first&&cam.arm>1.1&&!(game.invul>0&&Math.floor(t*16)%2);
      const indoor=!out;
      // The five wander about, stop to look around, and come running when you call.
      if(indoor)for(const c of cast){const p=c.g.position;let tx=c.to[0],tz=c.to[1],pace=1.6;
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
      if(indoor)for(const r of world.reels){const got=l.reels.includes(r.i);r.g.visible=!got;if(got)continue;r.g.rotation.y=t*2+r.i;r.g.position.y=1.1+Math.sin(t*2.4+r.i)*.15;
        if(Math.hypot(player.x-r.x,player.z-r.z)<1.1){const now_=[...l.reels,r.i];l.reels=now_;save(REELS,now_);setReels(now_);sound.reel();l.note('reels',r.i);setToast(now_.length===world.reels.length?'Every golden reel found!':'Golden reel '+now_.length+' of '+world.reels.length)}}
      if(!indoor&&game.place.rail&&!busy)for(const c of cast)if(c.ride)gallop(c,t,dt,game.place.rail);
      if(!indoor&&game.place.residents)for(const c of cast){if(c.ride)continue;const p=c.g.position,d=Math.hypot(player.x-p.x,player.z-p.z);if(!c.g.visible||d>45)continue;c.shade.position.set(p.x,.09,p.z);
        const close=d<3.2;if(close)c.g.rotation.y=turn(c.g.rotation.y,Math.atan2(player.x-p.x,player.z-p.z),6,dt);c.wave=Math.max(0,c.wave-dt);if(c.due>0){c.due-=dt;if(c.due<=0)c.wave=2.2}c.waving=damp(c.waving,c.wave>0?1:0,11,dt);animate(c.t,{t:t+c.who*1.7,p:0,speed:0,vy:0,air:0,wave:c.waving,squash:0,cheer:0})}
      if(!indoor&&game.place.screens&&l.data&&game.place.shown!==l.data)game.place.screens((l.data.episodes||[]).filter(e=>e.video&&e.approval!=='rejected').sort((a,b)=>b.id-a.id).map(e=>({id:e.id,title:e.title||'Clip '+e.id})),game.place.shown=l.data);
      if(indoor)world.tick(t,dt,player.x,player.z);fx.tick(dt);
      // Jobs done by being somewhere, and where the one you are following is.
      let goal=null;
      if(!indoor){const a=game.goal();if(a)goal={...a,far:Math.hypot(player.x-a.x,player.z-a.z)}}
      else{const w=l.who,done=l.board?.done?.[KEYS[w]]||[],list=JOBS[w],job=list.find(j=>j.id===l.tracked&&!done.includes(j.id))||list.find(j=>!done.includes(j.id));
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
          if(best)goal={...goal,x:best[0],z:best[1],far,color:PICKS[w].color}}
        else if(l.board){const d=game.door;goal={x:d.x,z:d.z+1.4,far:Math.hypot(player.x-d.x,player.z-d.z),color:'#37d6ff'}}}
      marker.visible=!!(goal&&goal.x!=null);if(marker.visible){marker.position.set(goal.x,goal.y||0,goal.z);marker.children[0].position.y=3.1+Math.sin(t*4)*.18;marker.children[0].rotation.y=t*2;marker.children[1].scale.setScalar(1+Math.sin(t*4)*.08-(goal.holding||0)*.5);for(const m of marker.children)m.material.color.set(goal.color)}
      const near_=indoor&&Math.hypot(player.x-world.spots[0].x,player.z-world.spots[0].z)<4;if(near_!==wasAtResearch){wasAtResearch=near_;setAtResearch(near_)}
      // What can be used from where you stand.
      near=mode==='play'?game.near():null;if(indoor){if(!near)for(const s of world.spots)if(Math.hypot(player.x-s.x,player.z-s.z)<2.6){near={kind:'station',index:s.index,say:'Open '+s.title,color:s.color};break}
      if(!near&&world.latest()&&Math.hypot(player.x+28,player.z+2.5)<4)near={kind:'film',say:'Watch the latest film',color:'#ff3d9a'};
      if(!near){const c=cast.find(c=>Math.hypot(player.x-c.g.position.x,player.z-c.g.position.z)<2.4);if(c)near={kind:'cast',c,say:'Say hi to '+c.name,color:'#ff9bc8'}}}
      else if(!near&&mode==='play'&&game.place.residents){const c=cast.find(c=>c.g.visible&&Math.hypot(player.x-c.g.position.x,player.z-c.g.position.z)<2.4);if(c)near={kind:'cast',c,say:'Say hi to '+c.name,color:'#ff9bc8'}}
      const key=near?near.say:'';if(key!==nearKey){nearKey=key;setPrompt(near?{say:near.say,color:near.color}:null)}
      // The camera: a sprung arm over the shoulder that looks slightly ahead and pulls in rather than going through walls.
      const eye=mm.eye,tall=player.tall*(o.first?1:.35+.65*eye/EYE.stand)*Math.min(1.7,st.sy);focus.x=damp(focus.x,player.x+(o.motion?player.vx*.05:0),18,real);focus.z=damp(focus.z,player.z+(o.motion?player.vz*.05:0),18,real);
      focus.y=damp(focus.y,(o.first?player.tall*eye*Math.min(1.7,st.sy):.3+tall*.68)+lift+player.y-(player.grounded?0:Math.max(-.6,Math.min(.6,player.vy*.04)))-(o.motion?player.squash*.28:0),player.vy<-12?24:14,real);
      const pace=o.motion&&player.grounded&&!player.board&&!sliding&&!diving?Math.min(mm.tac?1.9:1.4,speed/WALK):0,sway=Math.sin(player.phase*2)*pace;pull=damp(pull,(sprint||player.board)&&o.motion?.7:0,3,real);
      const cp=Math.cos(cam.pitch),bk=Math.sin(cam.yaw),bz2=Math.cos(cam.yaw),narrow=camera.aspect<1;
      if(o.first){camera.position.set(player.x+Math.cos(cam.yaw)*Math.cos(player.phase)*pace*.018,focus.y+sway*.04,player.z-Math.sin(cam.yaw)*Math.cos(player.phase)*pace*.018);const ey=camera.position.y;camera.lookAt(camera.position.x-bk*cp,ey-Math.sin(cam.pitch),camera.position.z-bz2*cp);cam.arm=0}
      else{const want=(cam.dist+Math.max(0,st.sy-1)*2.2)*(narrow?1.15:1)*(out?1.18:1)+pull;let clear=want;
        // With a wall at your back the camera climbs over you instead of pushing into it.
        const room=tip=>{const c=Math.cos(tip),n=Math.sin(tip);for(let s=.6;s<=want;s+=.25){const x=focus.x+bk*c*s,z=focus.z+bz2*c*s,y=focus.y+n*s;if(indoor&&(Math.abs(x)>HALL.x-.8||Math.abs(z)>HALL.z-.8||y>9.8)||game.place.boxes.some(b=>!(tip>=.75&&b.h<focus.y+1.6&&focus.x>b.x0-.5&&focus.x<b.x1+.5&&focus.z>b.z0-.5&&focus.z<b.z1+.5)&&b.x1-b.x0>.95&&b.z1-b.z0>.45&&x>b.x0-.2&&x<b.x1+.2&&z>b.z0-.2&&z<b.z1+.2&&y<b.h+.2&&y>(b.y0??0)-.2))return Math.max(.8,s-.35)}return want};
        let tip=cam.pitch;clear=room(tip);for(const up of[.75,1.1,1.45]){if(clear>=2.4)break;const t2=Math.max(cam.pitch,up),c2=room(t2);if(c2>clear){clear=c2;tip=t2}}
        climb=damp(climb,tip-cam.pitch,8,real);const pitch=cam.pitch+climb,cq=Math.cos(pitch);
        cam.arm=clear<cam.arm?damp(cam.arm,clear,25,real):damp(cam.arm,clear,4,real);
        camera.position.set(focus.x+bk*cq*cam.arm,Math.max(out?-1e3:.4,focus.y+Math.sin(pitch)*cam.arm),focus.z+bz2*cq*cam.arm);camera.position.y+=sway*.022;const within=game.place.rooms?.find(r=>player.x>r.x0&&player.x<r.x1&&player.z>r.z0&&player.z<r.z1&&player.y<r.h-1);if(within){const c_=camera.position;c_.x=Math.min(within.x1-.5,Math.max(within.x0+.5,c_.x));c_.z=Math.min(within.z1,Math.max(within.z0+.7,c_.z));c_.y=Math.min(c_.y,within.h-.6)}camera.lookAt(focus.x,focus.y+.25,focus.z)}
      shared.arm.value=cam.arm;
      // A slight bank into sideways steps, more in a slide; shakes come from every direction and die away fast.
      roll=damp(roll,o.motion&&mode==='play'?-side*Math.min(1,speed/SPRINT)*(player.board?.07:.028)+(sliding?o.first?.09:.05:0)+(mm.mantle&&o.first?Math.sin(Math.PI*mm.mantle.t/mm.mantle.dur)*.07:0):0,8,real);camera.rotateZ(roll);
      if(o.first&&o.motion){tacPose=damp(tacPose,diving?-.16:mm.mantle?.1:0,10,real);camera.rotateX(tacPose)}
      if(o.motion&&trauma>0){const k=trauma*trauma;camera.position.x+=Math.sin(t*61)*k*.3;camera.position.y+=Math.sin(t*73+2)*k*.3;camera.rotateZ(Math.sin(t*47+1)*k*.05)}
      // A wider view while sprinting gives the sense of speed; tall phones need more to see sideways.
      const fov=o.fov-(o.first?0:(2.15-player.tall)*6)+(narrow?10:0)+Math.min(13,Math.max(0,speed-WALK-.5)*1.5)*(sprint||player.board||sliding||diving||st.push?1:.3)+(o.motion?kick:0);if(Math.abs(camera.fov-fov)>.05){camera.fov=damp(camera.fov,fov,8,real);camera.updateProjectionMatrix()}
      hands.tick(l.who,o.first&&mode==='play',{sprint:mm.sprinting&&player.grounded,tac:mm.tac&&mm.sprinting,slide:sliding,dive:diving||mm.stance==='prone',crouch:mm.stance==='crouch',mantle:mm.mantle?mm.mantle.t/mm.mantle.dur:0,t,dt:real,phase:player.phase,speed:player.board||sliding?0:speed,air:player.air,wave:me.waveAmount,st,yaw:cam.yaw,pitch:cam.pitch,ready:powers.ready,narrow});
      if(clockEl.current){const c=game.clock();if(c!=null)clockEl.current.textContent=Math.floor(c/60)+':'+String((c%60).toFixed(1)).padStart(4,'0')}
      if(powersEl.current)for(const i of[0,1]){const b=powersEl.current.children[i],k=Math.min(1,powers.ready[i]/(POWERS[l.who][i].cool*(g.quick?.72:1))),v=k.toFixed(2);if(b&&b.dataset.k!==v){b.dataset.k=v;b.style.setProperty('--k',v);b.dataset.ready=v==='0.00'?1:0}}
      // Behind you on the circuit, the camera follows the deck itself, so loops turn the world over.
      if(onRail&&mode==='play'&&!o.first){const R=rail.path.frame(rail.s-cam.dist*1.25,ahead);camera.up.copy(R.up);camera.position.copy(R.p).addScaledVector(R.side,rail.lat*.7).addScaledVector(R.up,2.9);
        const L=rail.path.frame(rail.s+4,ahead);camera.lookAt(L.p.x+L.side.x*rail.lat*.5+L.up.x*1.2,L.p.y+L.up.y*1.2+L.side.y*rail.lat*.5,L.p.z+L.side.z*rail.lat*.5+L.up.z*1.2);camera.up.set(0,1,0);cam.yaw=Math.atan2(-rail.f.t.x,-rail.f.t.z);cam.arm=cam.dist;focus.set(player.x,player.y+1.5,player.z)}
      const nbar=nitroEl.current;if(nbar){const v=nitro.toFixed(2);if(nbar.dataset.k!==v){nbar.dataset.k=v;nbar.style.setProperty('--k',v)}}
      // The arrow points at your job; the light beam marks the studio's next one.
      const target=indoor?l.next?.index??-1:-1;world.beacons.forEach((b,i)=>{b.visible=i===target;b.material.opacity=.14+Math.sin(t*3)*.06;b.scale.x=b.scale.z=1+Math.sin(t*3)*.08});
      if(arrow.current){if(goal?.x!=null&&goal.far>3){const a=Math.atan2(goal.x-player.x,-(goal.z-player.z))+cam.yaw;arrow.current.style.opacity=1;arrow.current.style.color=goal.color;arrow.current.style.transform='rotate('+a+'rad)';arrow.current.style.setProperty('--a',a+'rad');arrow.current.dataset.far=Math.round(goal.far)}else arrow.current.style.opacity=0}
      // Fly from the menu shot round to behind the shoulder.
      if(mode==='spawn'){const k=Math.min(1,since/1.15),ease=k<.5?4*k*k*k:1-Math.pow(-2*k+2,3)/2;
        toward.set(focus.x,focus.y+.25,focus.z);camera.position.lerpVectors(from,camera.position,ease);aim.lerpVectors(fromAim,toward,ease);camera.lookAt(aim);
        const w=host.clientWidth,h=host.clientHeight,phone=w<760;camera.setViewOffset(w,h,phone?0:-w*.17*(1-ease),phone?h*.17*(1-ease):0,w,h);
        stage.fade(1-k);if(k>=1){mode='play';camera.clearViewOffset()}}
      const rushing=speed>9;if(host.dataset.rush!==String(+rushing))host.dataset.rush=+rushing;
    }
    toPick();
    raf=requestAnimationFrame(frame);
    return()=>{studio.stop();atlas?.dispose();arena?.dispose();cancelAnimationFrame(raf);watch.disconnect();if(document.pointerLockElement)document.exitPointerLock();
      removeEventListener('keydown',down);removeEventListener('keyup',up);removeEventListener('blur',release);removeEventListener('pagehide',pagehide);mark('');document.removeEventListener('pointerlockchange',lock);
      sound.close();game.dispose();hands.dispose();stage.dispose();look_.dispose();world.dispose();scene.environment?.dispose();deck.dispose();renderer.dispose();renderer.forceContextLoss();canvas.remove();delete window.__walk};
  },[models]);

  const set=(k,v)=>setOpts(o=>({...o,[k]:v}));
  if(failed)return <div className="walk"><p className="walk-fail">{failed}</p><button className="walk-leave" onClick={onLeave}><DoorOpen size={18}/>Leave</button></div>;
  return <div className="walk">
    <div className="walk-view" ref={box}/>
    {ready&&phase==='pick'&&!blocked&&!solo&&<CharacterSelect outfits={OUTFITS} worn={outfits} onOutfit={(i,n)=>api.current.outfit(i,n)} who={who} onPick={pickOne} onHover={i=>api.current.hover?.(i)} onSpawn={()=>{const d=document.documentElement;if(matchMedia('(pointer:coarse)').matches&&(d.requestFullscreen||d.webkitRequestFullscreen)&&!document.fullscreenElement)full();api.current.spawn()}} onLeave={onLeave}/>}
    <div className="select-tag" ref={tag} aria-hidden="true" hidden={phase!=='pick'}/>
    <LoadScreen done={ready} title={smack?'Smack Ops 2':'Storyline'}/>
    <div className="walk-hud" hidden={phase!=='play'}>
    {hud.place==='factory'?<>
    <div className="walk-top">
      {next?<button className="walk-next" style={{'--c':next.color}} onClick={onNext}><small>Your next job, at {next.place}</small><b>{next.say}: {next.title}</b></button>
        :<div className="walk-next" style={{'--c':'#f4b93a'}}><small>Nothing needs you</small><b>Find the golden reels</b></div>}
      <span className="walk-reels" aria-label={reels.length+' of 12 golden reels found'}><i/>{reels.length}/12</span>
    </div>
    <canvas ref={map} className="walk-map" width="200" height="142" aria-hidden="true"/>
    <JobPanel who={who} state={board?{xp:board.xp[KEYS[who]],done:board.done[KEYS[who]]}:null} counts={counts} active={tracked} onTrack={setTracked} canType={atResearch&&JOBS[who].some(j=>j.kind==='idea')} onIdea={sendIdea}/>
    </>:<WorldBar hud={hud} won={won} clockRef={clockEl}/>}
    <div className="walk-arrow" ref={arrow} aria-hidden="true"><ArrowUp size={34} strokeWidth={3}/></div>
    {gain&&<div className="walk-gain" key={gain.n} role="status" style={{'--c':gain.color}}><b>+{gain.xp} XP</b><span>{gain.say}</span></div>}
    <div className={'walk-side'+(tray?' open':'')}>
      <button className="walk-more" onClick={()=>setTray(v=>!v)} aria-expanded={tray} aria-label="More buttons">{tray?'✕':'☰'}</button>
      <button className="walk-full" onClick={full} aria-label="Full screen">⛶</button>
      <button onClick={onLeave} aria-label="Leave the game"><DoorOpen size={20}/></button>
      <button onClick={()=>setMenu(m=>!m)} aria-expanded={menu} aria-label="Game settings"><Settings size={20}/></button>
      <button onClick={()=>set('sound',!opts.sound)} aria-label={opts.sound?'Mute':'Sound on'}>{opts.sound?<Volume2 size={20}/>:<VolumeX size={20}/>}</button>
      {hud.place==='factory'&&<button onClick={()=>setFilming(true)} aria-label="Film studio"><Clapperboard size={20}/></button>}
      {!smack&&hud.place==='factory'&&<button onClick={()=>setWorldDesk(true)} aria-label="World Story film desk"><Globe size={20}/></button>}
      <button onClick={()=>setScreen('map')} aria-label="City map"><MapIcon size={20}/></button>
      <button onClick={()=>setScreen('worlds')} aria-label="Worlds, shop and trophies"><Trophy size={20}/></button>
      <button onClick={()=>api.current.boogie()} aria-label="Dance"><Music size={20}/></button>
      {(hud.place==='factory'||hud.place==='backlot')&&<button aria-pressed={hud.board} onClick={()=>api.current.ride()} aria-label="Hoverboard"><Wind size={20}/></button>}
      <button onClick={()=>api.current.snap()} aria-label="Take a photo"><Camera size={20}/></button>
      <button onClick={()=>api.current.view()} aria-label={opts.first?'Third person view':'First person view'}><Eye size={20}/></button>
    </div>
    {toast&&<div className="walk-toast" role="status">{toast}</div>}
    {hud.board&&phase==='play'&&<div className="ride-hud">
      {trick&&<div className={'ride-trick'+(trick.bad?' bad':'')} key={trick.n}><b>{trick.name}</b>{trick.score&&<span>{trick.score} points{trick.combo>1?', combo '+trick.combo:''}, {trick.coins} {trick.coins===1?'coin':'coins'}</span>}</div>}
      <div className="ride-boost" ref={boostEl}><span>Boost (Shift)</span><i/></div>
      <div className="ride-boost nitro" ref={nitroEl}><span>Nitrous (hold X)</span><i/></div>
      {!touch&&<p className="ride-keys">Space to jump, X for nitrous. In the air, hold Alt: A kickflip, D heelflip, S shove-it, W 360 flip, Q indy, Z method, R 360 spin</p>}
    </div>}
    {!menu&&<Powers ref={powersEl} who={who} touch={touch} onPower={i=>api.current.power(i)} tip={!hud.used}/>}
    {prompt&&!menu&&<button className="walk-prompt" style={{'--c':prompt.color}} onClick={()=>api.current.act()}>{touch?<Hand size={18}/>:<kbd>E</kbd>}{prompt.say}</button>}
    {!touch&&!locked&&ready&&!menu&&<p className="walk-help"><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> move, <kbd>Shift</kbd> sprint, <kbd>Space</kbd> jump (twice to flip), <kbd>C</kbd> slide, <kbd>E</kbd> use, <kbd>M</kbd> map, <kbd>H</kbd> hoverboard, <kbd>G</kbd> dance, <kbd>V</kbd> first person. Click to look with the mouse.</p>}
    {touch&&<>
      <div className="walk-stick" ref={stick}><i ref={knob}/></div>
      <div className="walk-pad">
        {hud.place==='factory'&&<button className="walk-call" onClick={()=>api.current.call()} aria-label="Call everyone"><Megaphone size={22}/></button>}
        <button onPointerDown={()=>api.current.slip()} aria-label="Slide"><ChevronsDown size={24}/></button>
        <button aria-pressed={run} onClick={()=>setRun(r=>!r)} aria-label="Sprint"><Zap size={22}/></button>
        <button className="big" onPointerDown={()=>api.current.jump()} onPointerUp={()=>api.current.jumpEnd()} onPointerLeave={()=>api.current.jumpEnd()} aria-label="Jump"><ArrowUp size={28}/></button>
      </div></>}
    {menu&&<div className="walk-menu" role="dialog" aria-label="Game settings">
      <h2>Settings</h2>
      <label>Field of view <b>{opts.fov}</b><input type="range" min="50" max="80" value={opts.fov} onChange={e=>set('fov',+e.target.value)}/></label>
      <label>Look speed <b>{opts.look.toFixed(1)}</b><input type="range" min=".4" max="2.2" step=".1" value={opts.look} onChange={e=>set('look',+e.target.value)}/></label>
      <fieldset><legend>Graphics</legend>{[['auto','Auto'],['high','High'],['medium','Medium'],['low','Fast']].map(([k,n])=><button key={k} aria-pressed={opts.graphics===k} onClick={()=>set('graphics',k)}>{n}</button>)}</fieldset>
      <label className="row"><input type="checkbox" checked={opts.invert} onChange={e=>set('invert',e.target.checked)}/>Flip up and down</label>
      <label className="row"><input type="checkbox" checked={opts.motion} onChange={e=>set('motion',e.target.checked)}/>Camera movement (head bob, lean, shake)</label>
      <label className="row"><input type="checkbox" checked={opts.music} onChange={e=>set('music',e.target.checked)}/>Music</label>
      <div className="walk-outfits" role="radiogroup" aria-label="Outfit"><b>Outfit</b>{OUTFITS[who].map((o,n)=><button key={n} role="radio" aria-checked={(outfits[who]||0)===n} className="btn outline" onClick={()=>api.current.outfit(who,n)}>{o.name}</button>)}</div>
      <details className="walk-controls"><summary>Controls</summary>
        <table><thead><tr><th/><th>Keyboard</th><th>Controller</th></tr></thead><tbody>
        {[['Move','W A S D','Left stick'],['Look','Mouse','Right stick'],['Sprint','Shift','L3'],['Tactical sprint','Shift twice','L3 twice'],['Jump and mantle','Space','A'],['Crouch, slide','C','B'],['Slide cancel','C or Space while sliding','B or A while sliding'],['Dive','Hold C while sprinting','Hold B while sprinting'],['Prone','Z, or hold C','Hold B'],['Use','E','X'],['Hoverboard','H','Y'],['Powers','R and T, or mouse buttons','RT and LT'],['First or third person','V','R3'],['Call the cast','Q','LB'],['Dance','G','RB'],['Wave','F','D-pad up'],['Photo','P','D-pad down'],['Map','M','View'],['Settings','Esc','Menu']].map(([a,b,c])=><tr key={a}><th>{a}</th><td>{b}</td><td>{c}</td></tr>)}
        </tbody></table></details>
      <button className="btn outline wide" onClick={()=>{setMenu(false);api.current.toPick()}}>Change character</button>
      <button className="btn outline wide" onClick={()=>{save(REELS,[]);setReels([]);setMenu(false)}}>Hide the golden reels again</button>
      <button className="btn primary wide" onClick={()=>setMenu(false)}>Back to the game</button></div>}
    {screen&&screen!=='map'&&screen!=='arena'&&<GameMenu tab={screen} onTab={setScreen} won={won} place={hud.place} onGo={k=>{setScreen('');api.current.travel(k)}} onBuy={k=>api.current.buy(k)} onWear={k=>api.current.wear(k)} onClose={()=>setScreen('')}/>}
    {result&&<Results r={result} won={won} onRetry={()=>{setResult(null);api.current.retry()}} onNext={k=>{setResult(null);api.current.travel(k)}} onHome={()=>{setResult(null);api.current.travel('backlot')}}/>}
    </div>
    {worldDesk&&!smack&&<WorldFilmDesk onClose={()=>setWorldDesk(false)} onEpisode={id=>{setWorldDesk(false);onEpisode?.(id)}}/>}
    {filming&&api.current.studio&&<StudioPanel studio={api.current.studio} auto={opts.autofilm} onAuto={v=>set('autofilm',v)} onClose={()=>setFilming(false)} onNote={s=>setToast('“'+s.title+'” has been filmed and cut')}/>}
    <div className="atlas" ref={atlasEl} hidden/>
    <div className="arena" ref={arenaEl} hidden/>
    <div className={'g-wipe'+(closing?' on':'')} aria-hidden={!closing}>{closing&&<div className="lc" role="status" dangerouslySetInnerHTML={{__html:waiting(closing)}}/>}</div>
  </div>;
}
