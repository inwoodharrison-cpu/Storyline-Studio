import {answered} from './ask.js';
import React,{useEffect,useRef,useState} from 'react';
import {createPortal} from 'react-dom';
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {UnrealBloomPass} from 'three/addons/postprocessing/UnrealBloomPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';
import {Reflector} from 'three/addons/objects/Reflector.js';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {createFx} from './factoryFx.js';
import {clamp,createPacer,createSpin,glideIn,softMax,softRise,spring} from './motion.js';
import{createBin}from'./binFx.js';
import{createSigns}from'./floorSigns.js';
import Editor from'./Editor.jsx';
import{ArrowUp,Award,Film,LogOut,Pause,Play,Radar,VenetianMask,Volume2,VolumeX,ChartColumn,ChevronLeft,ChevronRight,Clapperboard,Factory as Plant,LayoutGrid,Maximize2,Mic,Minimize2,PanelsTopLeft,PenLine,Send,ShieldCheck,SlidersHorizontal,Sparkles,Telescope,ThumbsUp,X,Footprints}from'lucide-react';
import{createCrew,glow}from'./crew.js';
import{scatter}from'./fuse.js';
import{createTower,TOWER,STEP,DOOR,films}from'./tower.js';
import{RISE,ROOMS,called,createStudio,createLift}from'./studioFloor.js';
import{MeshoptDecoder}from'three/addons/libs/meshopt_decoder.module.js';
import './studioJarvis.js';
import './factory.css';
import './hud.css';
import Walk from './Walk.jsx';
import {STATIONS} from './stations.js';

const PC=seen=>seen==null?'Your PC has not connected yet, so nothing can be filmed.':seen<120?'Your PC is connected.':'Your PC was last seen '+Math.round(seen/60)+' min ago.';
const time=v=>v?new Date(v).toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}):'';

function Step({title,done,busy,children}){
  return <details className="assignment" open={busy}><summary><b>{done?'✓ ':busy?'▶ ':'○ '}{title}</b></summary><div>{children}</div></details>;
}

const ICONS=[Telescope,PenLine,PanelsTopLeft,ShieldCheck,Clapperboard,ThumbsUp,Send,ChartColumn];
const Ring=({part,size=58,children})=><span className="hud-ring" style={{'--p':Math.max(0,Math.min(1,part||0)),width:size,height:size}}><b>{children}</b></span>;
const send=async(url,body)=>{const r=await fetch(url,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(body||{})});const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||j.detail||'That did not work.');return j};
const APPS={tiktok:'TikTok',instagram_reels:'Instagram',youtube_shorts:'YouTube'};

function PostIt({e}){
  const [info,setInfo]=useState(null),[drafts,setDrafts]=useState({}),[note,setNote]=useState(''),[app,setApp]=useState('tiktok'),[url,setUrl]=useState(''),[views,setViews]=useState('');
  const [busy,setBusy]=useState(''),[prepared,setPrepared]=useState(false),[error,setError]=useState('');
  const file=useRef(null),prep=useRef(null),alive=useRef(false),operation=useRef(false);
  const base='/api/episodes/'+e.id;
  useEffect(()=>{alive.current=true;const ctrl=new AbortController();setInfo(null);setDrafts({});setPrepared(false);file.current=null;
    fetch(base+'/post',{credentials:'same-origin',cache:'no-store',signal:ctrl.signal}).then(async r=>{const j=await r.json();if(!r.ok)throw Error(j.detail||j.error||'Could not load posting details');return j}).then(j=>{if(!ctrl.signal.aborted&&alive.current){setInfo(j);setError('')}}).catch(x=>{if(!ctrl.signal.aborted&&alive.current)setError(x.message||'Could not load caption.')});
    return()=>{alive.current=false;ctrl.abort();prep.current?.abort();file.current=null;operation.current=false}},[e.id]);
  const saved=info?.captions?.[app],text=drafts[app]??saved?.caption??info?.caption??'',dirty=Object.hasOwn(drafts,app)&&text!==(saved?.caption??info?.caption??'');
  const ready=info?.delivery_ready===true,sha=info?.render_sha256,cap=16*1024*1024;
  const sharePossible=ready&&Number.isSafeInteger(info?.video_bytes)&&info.video_bytes>0&&info.video_bytes<=cap&&typeof navigator.share==='function'&&typeof navigator.canShare==='function'&&!!globalThis.crypto?.subtle;
  const saveCaption=async()=>{if(operation.current||!ready||!text.trim())return;operation.current=true;setBusy('caption');setNote('');setError('');
    const platform=app;try{const j=await send(base+'/caption',{platform,caption:text,render_sha256:sha});if(alive.current){setInfo(j);setDrafts(old=>{const copy={...old};delete copy[platform];return copy});setNote('Saved '+APPS[platform]+' caption for this exact video.')}}
    catch(x){if(alive.current)setError(x.message)}finally{operation.current=false;if(alive.current)setBusy('')}};
  const copy=async()=>{try{if(!navigator.clipboard?.writeText)throw Error();await navigator.clipboard.writeText(text);setNote('Caption copied.')}catch{setNote('Clipboard unavailable. Select the caption and copy it manually.')}};
  const prepare=async()=>{
    if(operation.current||!sharePossible)return;operation.current=true;setBusy('prepare');setNote('');setError('');setPrepared(false);file.current=null;
    const c=new AbortController();prep.current=c;let reader;
    try{
      const r=await fetch(base+'/video',{credentials:'same-origin',cache:'no-store',signal:c.signal});
      if(!r.ok||!r.body||!r.headers.get('content-type')?.startsWith('video/'))throw Error('Video unavailable for sharing.');
      const declared=Number(r.headers.get('content-length')||0);if(declared&&declared!==info.video_bytes)throw Error('Video size changed. Refresh the episode.');
      reader=r.body.getReader();let size=0;const chunks=[];
      while(true){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;if(size>cap||size>info.video_bytes){await reader.cancel();throw Error('Video exceeds the safe share limit. Use Download instead.')}chunks.push(value)}
      if(size!==info.video_bytes)throw Error('Video size changed. Refresh the episode.');
      const blob=new Blob(chunks,{type:r.headers.get('content-type').split(';')[0]});
      const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await blob.arrayBuffer())),b=>b.toString(16).padStart(2,'0')).join('');
      if(digest!==sha)throw Error('Video hash does not match the approved render. Refresh before sharing.');
      const candidate=new File([blob],'video-'+e.id+(blob.type==='video/webm'?'.webm':blob.type==='video/quicktime'?'.mov':'.mp4'),{type:blob.type});
      if(!navigator.canShare({files:[candidate]}))throw Error('This phone cannot share the prepared video. Use Download instead.');
      if(alive.current&&!c.signal.aborted){file.current={file:candidate,sha};setPrepared(true);setNote('Video verified and ready. Tap Share video to open the phone share sheet.')}
    }catch(x){if(alive.current&&!c.signal.aborted)setError(x.message||'Could not prepare the video. Use Download instead.')}
    finally{try{reader?.releaseLock()}catch{}operation.current=false;if(alive.current)setBusy('')}
  };
  const share=async()=>{
    if(!file.current||file.current.sha!==sha||dirty||operation.current)return;
    try{await navigator.share({files:[file.current.file],text});setNote('Share sheet finished. Confirm any post in the destination app.')}catch(x){setNote(x.name==='AbortError'?'Sharing cancelled.':'The phone could not share the video. Use Download instead.')}
    finally{file.current=null;setPrepared(false)}
  };
  const record=async ev=>{ev.preventDefault();if(operation.current)return;operation.current=true;setBusy('record');setError('');
    try{const j=await send(base+'/posted',{platform:app,url,views});if(alive.current){setInfo(j);setUrl('');setViews('');setNote('Manual post record saved. Views are not verified.')}}catch(x){if(alive.current)setError(x.message)}finally{operation.current=false;if(alive.current)setBusy('')}};
  return <div className="post-it"><h3>Post it</h3>
    {error&&<p role="alert">{error}</p>}
    <label>Platform <select value={app} onChange={v=>setApp(v.target.value)} disabled={!!busy} aria-label="App">{Object.entries(APPS).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
    <textarea rows="5" value={text} maxLength={1800} onChange={v=>setDrafts(d=>({...d,[app]:v.target.value}))} aria-label="Caption" disabled={!info||!!busy}/>
    <small>{saved?.saved&&!dirty?'Saved caption for this approved render':dirty?'Unsaved caption changes':'Suggested caption'} · {text.length}/1,800</small>
    <div className="row"><button className="btn primary" disabled={!ready||!!busy||!text.trim()||(!dirty&&saved?.saved)} onClick={saveCaption}>{busy==='caption'?'Saving…':'Save caption'}</button><button className="btn outline" disabled={!text} onClick={copy}>Copy caption</button></div>
    <p className="muted">The voice is computer made. If the app offers an AI label, switch it on before you post.</p>
    <a className="btn primary wide" href={base+'/video'} download>Download video</a>
    {ready&&<a className="btn outline wide" href={base+'/delivery.zip'} download>Download delivery packet (metadata only)</a>}
    {sharePossible?prepared?<button className="btn outline wide" disabled={!!busy||dirty||!saved?.saved} onClick={share}>Share verified video</button>:<button className="btn outline wide" disabled={!!busy||dirty||!saved?.saved} onClick={prepare}>{busy==='prepare'?'Preparing and checking video…':'Prepare phone share (up to 16 MB)'}</button>:<p className="muted">Use Download and Copy caption separately. Native file sharing is not available for this device or video size.</p>}
    {info&&!ready&&<p className="muted">Caption saving and delivery packet require an available, approved full-quality video.</p>}
    {info?.posted?.map(p=><p key={p.platform}>Recorded on {APPS[p.platform]}{p.views!=null?', '+p.views+' views (manual, unverified)':''} {p.url&&<a href={p.url} target="_blank" rel="noreferrer">open</a>}</p>)}
    <form onSubmit={record}><input value={url} onChange={v=>setUrl(v.target.value)} placeholder="Link to the post" aria-label="Link to the post"/>
      <input value={views} onChange={v=>setViews(v.target.value)} placeholder="Manual views (unverified)" inputMode="numeric" aria-label="Manual views (unverified)"/>
      <button className="btn outline" disabled={!!busy||!info}>Record as posted manually</button></form>
    {note&&<p role="status">{note}</p>}
  </div>;
}

function Kit(){
  const [items,setItems]=useState(null);
  const load=()=>fetch('/api/kit',{credentials:'same-origin'}).then(r=>r.json()).then(j=>setItems(j.items)).catch(()=>setItems([]));
  useEffect(()=>{load();const t=setInterval(load,8000);return()=>clearInterval(t)},[]);
  const decide=async(id,status)=>{await send('/api/kit/'+id,{status}).catch(()=>{});load()};
  return <section className="panel"><h2>Cast and sets</h2><p className="muted">Videos only use what you approve. The scene maker keeps adding sets.</p>
    {['cast','set'].map(kind=><div key={kind}><h3>{kind==='cast'?'Characters':'Sets'}</h3><div className="kit-grid">{items?.filter(i=>i.kind===kind&&i.status!=='rejected').map(i=><figure key={i.id}>
      {i.has_preview?<img src={'/api/kit/'+i.id+'/preview.png'} alt={i.name} loading="lazy"/>:<div className="kit-wait">Your PC will picture this</div>}
      <figcaption>{i.name}</figcaption>
      {i.status==='approved'?<small>Approved</small>:<button className="btn primary" onClick={()=>decide(i.id,'approved')}>Approve</button>}
      <button className="btn outline" onClick={()=>decide(i.id,'rejected')}>Remove</button></figure>)}</div></div>)}
    <Sheets/>
  </section>;
}

function NewIdea({onMade}){
  const [idea,setIdea]=useState(''),[note,setNote]=useState('');
  const go=async e=>{e.preventDefault();try{const j=await send('/api/ideas/own',{idea});setIdea('');if(Number.isSafeInteger(j.episode_id)&&j.episode_id>0)onMade(j.episode_id);else if(j.queued&&j.brief_id!=null)setNote(j.say||'Queued as a World Story creative brief. Open World Story to follow the writer.');else setNote('The studio has not confirmed an episode or brief. Refresh before trying again.')}catch(x){setNote(x.message)}};
  return <section className="panel"><h2>Your idea</h2><form className="post-it" onSubmit={go}><textarea rows="3" value={idea} onChange={e=>setIdea(e.target.value)} placeholder="A parking meter that will only accept compliments" aria-label="Describe your idea"/><button className="btn primary wide">Put it on the line</button></form>{note&&<p role="status">{note}</p>}</section>;
}

// What the PC is doing right now, with the newest frame it has filmed.
function Filming({e}){
  const job=e.render_job,total=job.frames_total,done=job.frames_rendered||0;
  return <div role="status"><p><b>{job.stage||'Waiting for your PC to pick this up'}</b></p>
    {total?<><progress value={done} max={total} style={{width:'100%'}}/><p>{Math.round(done/total*100)}% filmed, {done} of {total} frames</p></>:null}
    {e.render_job.pictures>0?<div className="filming-now"><Thumb e={e}/></div>:null}</div>;
}

const JOURNEY={episode_created:'Idea',idea_received:'Idea',research:'Researched',script_polish:'Script written',storyboard:'Storyboarded',review:'Passed the quality check',render_recorded:'Filmed',change_requested:'Remade from your notes',posted_by_owner:'Posted'};
const journey=e=>{const seen=new Set(),out=[];for(const v of e.events){if(v.status!=='complete')continue;const name=v.action==='approval'?(e.approval==='approved'?'Approved by you':'Turned down'):JOURNEY[v.action];if(name&&!seen.has(name)){seen.add(name);out.push([name,v.created_at])}}return out};
function PostDay({e,onChange}){
  const [note,setNote]=useState('');
  const set=async day=>{try{await send('/api/episodes/'+e.id+'/post-day',{day});setNote('');onChange()}catch(x){setNote(x.message)}};
  return <div className="post-day"><label>Post on <input type="date" value={e.post_day||''} min={today()} onChange={x=>set(x.target.value)}/></label>{e.post_day&&<button className="btn outline" onClick={()=>set('')}>Clear</button>}{note&&<p role="status">{note}</p>}</div>;
}

// One stop on the line: what it does, what is there, and a way to tell its agent something.
function Station({index,data,onOpen,onChange}){
  const [key,title]=STATIONS[index],here=inLine(data.episodes).filter(e=>e.station===key),who=WRITERS_ROOM[key],agent={research:'research',script:'writer',storyboard:'storyboard',review:'reviewer'}[key];
  const [text,setText]=useState(''),[reply,setReply]=useState(''),[busy,setBusy]=useState(false),[video,setVideo]=useState('');
  const orders=(data.orders||[]).filter(o=>o.agent===agent),target=video||here[0]?.id;
  const tell=async x=>{x.preventDefault();setBusy(true);setReply('');try{const j=await send('/api/stations/'+key+'/tell',{text,episode_id:who?undefined:+target}).then(j=>answered(j,setReply));setReply(j.say);setText('');onChange(j.episode_id)}catch(v){setReply(v.message)}finally{setBusy(false)}};
  return <section className="panel station"><h2>{title}</h2><p>{ABOUT[key]}</p>
    {key==='research'&&data.bank?.length>0&&<ol className="ep-lines">{data.bank.slice(0,8).map(b=><li key={b.idea}><p>{b.idea.split('. ')[0]}</p><small>{b.mark==null?'Waiting for Quinn to mark it':'Quinn gave it '+Math.round(b.mark)+' out of 10'}</small></li>)}</ol>}
    {here.length?here.map(e=><div key={e.id} className="station-row"><button className="factory-card" onClick={()=>onOpen(e)}><span className="factory-thumb"><Thumb e={e}/></span><span className="factory-words"><small>{status(e)}{key==='done'?', '+total(e).toLocaleString('en-GB')+' views':''}</small><b>{short(e.title)}</b></span></button>{key==='publish'&&<PostDay e={e} onChange={onChange}/>}</div>):!(key==='research'&&data.bank?.length)&&<p className="muted">Nothing waiting here.</p>}
    {(who||(here.length>0&&['render','approval'].includes(key)))&&<form className="tell" onSubmit={tell}><h3>{who?'Tell '+who+' how to work':'Ask for a change'}</h3>
      {!who&&here.length>1&&<select value={target} onChange={x=>setVideo(x.target.value)} aria-label="Which video">{here.map(e=><option key={e.id} value={e.id}>Video {e.id}: {short(e.title)}</option>)}</select>}
      <textarea rows="2" value={text} onChange={x=>setText(x.target.value)} aria-label={who?'Instruction for '+who:'What to change'} placeholder={{research:'More ideas set in shops',script:'Shorter second lines',storyboard:'Use the field more often',review:'Be tougher on endings'}[key]||'Make the last line shorter'}/>
      <button className="btn primary" disabled={busy||text.trim().length<4}>{busy?'Sending…':'Send'}</button>{reply&&<p role="status">{reply}</p>}
      {orders.length>0&&<><h3>{who} always follows</h3>{orders.map(o=><div key={o.id} className="order"><span>{o.text}</span><button type="button" className="btn outline" onClick={async()=>{await send('/api/orders/'+o.id+'/remove').catch(()=>{});onChange()}}>Remove</button></div>)}</>}</form>}
  </section>;
}

// The same line as a board: one column per stop, plus the bin.
function Board({data,onOpen}){
  const columns=[...STATIONS.map(([k,t,,c])=>[t,c,data.episodes.filter(e=>e.station===k&&e.approval!=='rejected')]),['Bin','#8a94bd',data.episodes.filter(e=>e.approval==='rejected'&&!e.replaced)]];
  return <div className="board" role="list">{columns.map(([t,c,list])=><section key={t} role="listitem" style={{'--c':c}}><h3>{t}<span>{list.length}</span></h3>{list.map(e=><button key={e.id} className="board-card" onClick={()=>onOpen(e)}><span className="factory-thumb"><Thumb e={e}/></span><span className="factory-words"><small>{e.approval==='rejected'?'Binned':status(e)}</small><b>{short(e.title)}</b></span></button>)}{!list.length&&<p className="muted">Empty</p>}</section>)}</div>;
}

function Sheets(){
  const [rows,setRows]=useState([]);
  useEffect(()=>{fetch('/api/reference',{credentials:'same-origin'}).then(r=>r.json()).then(j=>setRows(j.sheets)).catch(()=>{})},[]);
  return [['cast','Characters from every side'],['place','Places from every angle']].map(([k,t])=>rows.some(r=>r.kind===k)&&<div key={k}><h3>{t}</h3><div className="sheets">{rows.filter(r=>r.kind===k).map(r=><a key={r.file} href={'/api/reference/'+r.file} target="_blank" rel="noreferrer"><img src={'/api/reference/'+r.file} alt={r.name+' reference sheet'} loading="lazy"/><b>{r.name}</b><small>{r.about}</small></a>)}</div></div>);
}

// How far along the line a video is.
function Rail({at}){return <ol className="rail" aria-label={'Stop '+(at+1)+' of 8: '+STATIONS[at]?.[1]}>{STATIONS.map(([k,t,,c],i)=><li key={k} style={{'--c':c}} className={i<at?'past':i===at?'now':''} aria-current={i===at?'step':undefined}><i/>{i===at&&<span>{t}</span>}</li>)}</ol>}

// Nothing is filmed until you have read it and said yes.
export function FilmIt({id,onDone}){
  const [busy,setBusy]=useState(false),[note,setNote]=useState('');
  return <><button className="btn primary" disabled={busy} onClick={async()=>{setBusy(true);setNote('');try{await send('/api/episodes/'+id+'/film');await onDone?.()}catch(x){setNote(x.message)}finally{setBusy(false)}}}>{busy?'One moment…':'Film this one'}</button>{note&&<p role="alert">{note}</p>}</>;
}

/** Same script, filmed from scratch with whatever the studio has learned since. */
export function Again({id,onDone,className='btn outline'}){
  const [busy,setBusy]=useState(false),[note,setNote]=useState('');
  return <><button className={className} disabled={busy||!!note} onClick={async()=>{setBusy(true);try{const r=await send('/api/episodes/'+id+'/again');setNote(r.say);await onDone?.(r.episode_id)}catch(x){setNote(x.message)}finally{setBusy(false)}}}>{busy?'One moment…':'Film it again'}</button>{note&&<p role="status">{note}</p>}</>;
}

function Episode({e,onDecide,onEdit,onReopen}){
  const job=e.render_job,running=job?.status==='running',at=Math.max(0,STATIONS.findIndex(s=>s[0]===e.station)),decided=e.approval&&!e.replaced;
  const [tab,setTab]=useState(e.approval==='approved'?'post':'script'),[sure,setSure]=useState(''),[note,setNote]=useState(''),[busy,setBusy]=useState(false),[again,setAgain]=useState('');
  const undo=async then=>{setBusy(true);setNote('');try{await send('/api/episodes/'+e.id+'/reopen');await onReopen(e.id,then)}catch(x){setNote(x.message)}finally{setBusy(false);setSure('')}};
  const tabs=[...(e.approval==='approved'?[['post','Post it']]:[]),['script',e.writing?'Idea':'Script'],['journey','Journey'],['made','How it was made']];
  return <section className="ep" style={{'--c':STATIONS[at][3]}}>
    <header className="ep-hero">{e.video&&<img className="ep-blur" src={poster(e)} alt="" aria-hidden="true"/>}
      {e.video?<video className="ep-video" src={'/api/episodes/'+e.id+'/video'} poster={poster(e)} controls playsInline preload="metadata"/>:<div className="ep-video ep-live"><Thumb e={e}/></div>}
      <div className="ep-title"><span className="ep-chip">{e.approval==='rejected'?'Binned':status(e)}</span><h2>{short(e.title)}</h2><small>Video {e.id}{e.version>1?', version '+e.version:''}{e.scenes.length&&!e.writing?', '+e.scenes.length+' lines':''}</small></div></header>
    <Rail at={at}/>
    {running&&<div className="ep-now" role="status"><b>{job.stage||'Waiting for your PC to pick this up'}</b>{job.frames_total?<><progress value={job.frames_rendered||0} max={job.frames_total}/><small>{Math.round((job.frames_rendered||0)/job.frames_total*100)}% filmed{minutes(job.seconds_left)}</small></>:null}</div>}
    {job?.status==='failed'&&!e.video&&<div className="ep-now"><b>Filming stopped</b><p>{job.error}</p><button className="btn primary" disabled={busy} onClick={async()=>{setBusy(true);setNote('');try{const j=await send('/api/episodes/'+e.id+'/retry');setAgain(j.say);await onReopen(e.id)}catch(x){setAgain('That did not work: '+x.message)}finally{setBusy(false)}}}>{busy?'One moment…':'Try again'}</button></div>}
    {again&&<p className="ep-now" role="status">{again}</p>}
    {e.video&&!e.approval&&<div className="ep-act"><button className="btn primary" onClick={()=>onDecide(e.id,'approved')}>Approve</button><button className="btn outline" onClick={()=>onEdit(e.id)}>Edit and leave notes</button><Again id={e.id} onDone={id=>onReopen(id)}/><button className="btn outline bad" onClick={()=>onDecide(e.id,'rejected')}>Bin it</button></div>}
    {!e.video&&!e.approval&&!running&&['script','render'].includes(e.station)&&<div className="ep-act">{e.needs_ok&&<FilmIt id={e.id} onDone={()=>onReopen(e.id)}/>}<button className="btn outline bad" onClick={()=>onDecide(e.id,'rejected')}>Bin this idea</button></div>}
    {decided&&<div className="ep-mind"><p>{e.approval==='approved'?'You approved this one.':'You binned this one.'} Changed your mind?</p>
      {sure?<div className="ep-act"><button className="btn primary" disabled={busy} onClick={()=>undo(sure)}>{busy?'One moment…':sure==='bin'?'Yes, bin it':sure==='edit'?'Yes, send it back':'Yes, bring it back'}</button><button className="btn outline" onClick={()=>setSure('')}>Leave it</button></div>
      :<div className="ep-act">{e.approval==='approved'?<><button className="btn outline" onClick={()=>setSure('edit')}>Send it back with notes</button><button className="btn outline bad" onClick={()=>setSure('bin')}>Bin it</button></>:<button className="btn outline" onClick={()=>setSure('back')}>Bring it back</button>}</div>}{note&&<p role="alert">{note}</p>}</div>}
    <div className="ep-tabs" role="tablist">{tabs.map(([k,t])=><button key={k} role="tab" aria-selected={tab===k} onClick={()=>setTab(k)}>{t}</button>)}</div>
    <div className="ep-body" role="tabpanel" key={tab}>
      {tab==='post'&&<><PostIt e={e}/>{e.posted?.length>0&&e.posted.map(p=><p key={p.platform}>{APPS[p.platform]}: {p.views==null?'no views added yet':p.views.toLocaleString('en-GB')+' views'}</p>)}</>}
      {tab==='script'&&(e.writing?<><p>{e.premise}</p><p className="muted">Wren is turning this into a script.</p></>:e.scenes.length?<ol className="ep-lines">{e.scenes.map((s,i)=><li key={i}><p>{s.narration}</p><small>{[s.location,s.staging,s.move].filter(Boolean).map(x=>String(x).replaceAll('_',' ')).join(', ')}</small></li>)}</ol>:<p className="muted">No script yet.</p>)}
      {tab==='journey'&&<ol className="ep-trip">{journey(e).map((x,i)=><li key={i}><b>{x[0]}</b><small>{time(x[1])}</small></li>)}</ol>}
      {tab==='made'&&<><Step title={'Research, '+e.sources.length+(e.sources.length===1?' source':' sources')} done={e.sources.length>0}>{e.sources.map((s,i)=><p key={i}><a href={s.url} target="_blank" rel="noreferrer">{s.title}</a><br/><small>{s.notes}</small></p>)}</Step>
        <Step title="Idea" done={!!e.premise}><p>{e.premise}</p></Step>
        <Step title="Quality check" done={!e.writing&&e.checks.length>0&&e.checks.every(c=>c.passed)}>{e.checks.map((c,i)=><p key={i}>{c.passed?'✓':'✗'} {c.name}</p>)}</Step>
        <Step title="Full activity log">{e.events.map((v,i)=><p key={i}><small>{time(v.created_at)}, {v.agent}: {v.action.replaceAll('_',' ')}, {v.status}{v.message?'. '+v.message:''}</small></p>)}</Step></>}
    </div>
  </section>;
}

// Upstairs: one agent's room, with only what their records say.
function Room({index,data,crew,onLine}){
  const room=ROOMS[index],a=crew?.agents?.find(x=>x.name===room.key),m=crew?.missions?.find(x=>x.agent===room.key),desk=data?.desk?.[room.key],rank=crew?.progression?.workers?.find(x=>x.name===room.key);
  const [text,setText]=useState(''),[reply,setReply]=useState(''),[busy,setBusy]=useState(false),stop=STATIONS[index][0],recent=(crew?.events||[]).filter(e=>e.agent===room.key).slice(0,5);
  const tell=async x=>{x.preventDefault();setBusy(true);setReply('');try{const j=await send('/api/stations/'+stop+'/tell',{text}).then(j=>answered(j,setReply));setReply(j.say);setText('')}catch(v){setReply(v.message)}finally{setBusy(false)}};
  return <section className="ep room" style={{'--c':room.color}}>
    <header className="room-hero"><div className="room-level"><small>Level</small><b>{a?.level||1}</b></div><div className="ep-title"><span className="ep-chip">{desk?'Working now':'On shift'}</span><h2>{called(room)}</h2><small>{room.title}{rank?', number '+rank.rank+' in the team':''}</small></div></header>
    <div className="ep-now"><b>{(a?.xp||0).toLocaleString('en-GB')} XP</b><progress value={a?.level_xp||0} max="100"/><small>{100-(a?.level_xp||0)} XP to level {(a?.level||1)+1}</small></div>
    <div className="ep-now"><b>{desk?desk.doing:doing(data,stop)||ABOUT[stop]}</b>{m&&<><progress value={m.progress} max={m.target}/><small>{m.label}: {m.progress} of {m.target}{m.blocker?'. '+m.blocker:''}</small></>}</div>
    {room.key==='research'&&data.bank?.length>0&&<div className="ep-body"><h3>Ideas in the bank</h3><ol className="ep-lines">{data.bank.slice(0,6).map(b=><li key={b.idea}><p>{b.idea.split('. ')[0]}</p><small>{b.mark==null?'Waiting to be marked':'Marked '+Math.round(b.mark)+' out of 10'}</small></li>)}</ol></div>}
    {WRITERS_ROOM[stop]&&<form className="tell ep-body" onSubmit={tell}><h3>Tell {called(room)} how to work</h3><textarea rows="2" value={text} onChange={x=>setText(x.target.value)} aria-label={'Instruction for '+called(room)} placeholder="Shorter second lines"/><button className="btn primary" disabled={busy||text.trim().length<4}>{busy?'Sending…':'Send'}</button>{reply&&<p role="status">{reply}</p>}</form>}
    {recent.length>0&&<div className="ep-body"><h3>Recent work</h3><ol className="ep-trip">{recent.map(e=><li key={e.id}><b>{String(e.action).replaceAll('_',' ').replace(/^./,c=>c.toUpperCase())}</b><small>{time(e.created_at)}</small></li>)}</ol></div>}
    <div className="ep-act"><button className="btn outline" onClick={onLine}>See their station downstairs</button></div>
  </section>;
}

const GAP=5.2;
const ABOUT={research:'Looks at what people are watching and comes up with impossible situations.',script:'Turns an idea into six lines you can hear once and get.',storyboard:'Picks what you see for every line: the place, the camera and who is in it.',review:'Reads every script like a bored viewer and sends weak ones back.',render:'Films it on your PC, one line at a time.',approval:'Finished videos wait here for you.',publish:'Approved videos, ready for you to post.',done:'Posted videos and how they did.'};
const WRITERS_ROOM={research:'Robin',script:'Wren',storyboard:'Sketch',review:'Quinn'};
const today=()=>new Date().toLocaleDateString('en-CA');
const total=e=>(e.posted||[]).reduce((n,p)=>n+(p.views||0),0);
// Everything that is waiting for you, most urgent first.
export function moves(d){const out=[];if(!d)return out;
  for(const e of d.episodes){if(e.approval==='rejected')continue;const v=e.version>1?' v'+e.version:'';
    if(e.video&&!e.approval&&!e.notes_working)out.push({id:e.id,rank:e.notes_check?0:2,go:'editor',tag:'Review'+v,say:e.notes_check?'Check '+(e.notes_check===1?'the fix':e.notes_check+' fixes'):e.notes_open?'Send your '+(e.notes_open===1?'note':e.notes_open+' notes'):'Watch and decide'});
    if(e.needs_ok&&!e.video&&!e.approval)out.push({id:e.id,rank:2.5,go:'episode',tag:'Your OK',say:'Read the script'});
    if(e.station==='publish'){const due=e.post_day&&e.post_day<=today();if(!e.post_day||due)out.push({id:e.id,rank:due?1:3,go:'episode',tag:'Post it',say:due?'Post it today':'Post it or pick a day'})}
    if(e.station==='done'&&e.posted.some(p=>p.views==null&&Date.now()-new Date(p.created_at)>864e5))out.push({id:e.id,rank:4,go:'episode',tag:'Add views',say:'Add the views so the writer learns'})}
  return out.sort((a,b)=>a.rank-b.rank||a.id-b.id)}
const minutes=s=>s==null?'':s<90?', about a minute left':', about '+Math.round(s/60)+' min left';
// What each agent is really doing at this moment, or nothing.
// Everything still going, in the order it will be dealt with: what is being worked on first, then the line behind it.
const inLine=l=>l.filter(e=>e.approval!=='rejected').sort((a,b)=>(b.render_job?.status==='running')-(a.render_job?.status==='running')||!!b.writing_now-!!a.writing_now||(a.writing&&b.writing?a.id-b.id:0));
const doing=(d,key)=>{const agent=STATIONS.find(s=>s[0]===key)?.[2],desk=d.desk?.[agent],on=d.worker_last_seen_seconds!=null&&d.worker_last_seen_seconds<120;if(on&&desk?.doing&&desk.seconds<120)return desk.doing;const here=d.episodes.filter(e=>e.station===key&&e.approval!=='rejected');
  if(key==='script'&&on&&here.some(e=>e.writing_now))return 'Writing video '+here.find(e=>e.writing_now).id;
  if(key==='render'&&on){const e=d.episodes.find(x=>x.render_job?.work_active===true);if(e)return 'Filming '+(e.version>1?'version '+e.version:'video '+e.id)+(e.render_job.frames_total?' '+Math.round((e.render_job.frames_rendered||0)/e.render_job.frames_total*100)+'%':'')}
  return ''};
const nextPost=d=>{const e=d.episodes.filter(x=>x.post_day&&x.station==='publish').sort((a,b)=>a.post_day.localeCompare(b.post_day))[0];return e?'Next post: video '+e.id+', '+(e.post_day<=today()?'today':new Date(e.post_day+'T12:00').toLocaleDateString('en-GB',{weekday:'short',day:'numeric',month:'short'})):''};

function label(text,sub,color){
  const c=document.createElement('canvas');c.width=512;c.height=160;const g=c.getContext('2d');
  g.fillStyle='#0d1230';g.fillRect(0,0,512,160);g.fillStyle=color;g.fillRect(0,0,512,12);
  g.fillStyle='#fff';g.textAlign='center';g.font='bold 52px sans-serif';g.fillText(text.slice(0,18),256,82);
  g.font='34px sans-serif';g.fillStyle='#c9c4bd';g.fillText((sub||'').slice(0,28),256,132);
  const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t;
}
// One plain sentence about where a video is up to.
const status=e=>{const j=e.render_job;
  if(e.notes_working)return 'Agents on your notes';
  if(e.approval==='approved')return e.station==='done'?'Posted':'Approved';
  if(e.video_missing)return 'Registered video file missing';
  if(j?.status==='running'&&j.work_active!==true)return j.waiting_reason||'Waiting for PC progress';
  if(j?.status==='running')return j.frames_total?'Filming '+Math.round((j.frames_rendered||0)/j.frames_total*100)+'%'+(j.seconds_left!=null?', '+Math.max(1,Math.round(j.seconds_left/60))+' min':''):'Starting to film';
  if(j?.status==='failed')return 'Needs another try';
  if(e.video)return e.version>1?'Version '+e.version+' ready':'Ready to watch';
  if(e.writing)return e.writing_now?'Being written':'In line for the writer';
  if(e.needs_ok)return 'Waiting for your OK';
  return e.station==='render'?'Next to film':'In progress'};
const poster=e=>'/api/episodes/'+e.id+'/poster.jpg';
// Pictures filmed so far, loaded once each and played back as a rough cut.
const reels=new Map();
function rough(e){
  const n=e.render_job?.status==='running'?e.render_job.pictures||0:0;if(!n)return null;
  let r=reels.get(e.id);if(!r||r.n>n){r={n:0,shots:[]};reels.set(e.id,r)}
  for(let i=Math.max(r.n,n-48);i<n;i++){const img=new Image();img.onload=()=>{r.shots.push({i,img});r.shots.sort((x,y)=>x.i-y.i);if(r.shots.length>48)r.shots.shift()};img.src='/api/episodes/'+e.id+'/live.jpg?n='+i+'&t='+n}
  r.n=n;return r.shots.length?r.shots[Math.floor(performance.now()/280)%r.shots.length].img:null;
}
const calm=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
// The thumbnail is the video itself: the finished one, or what has been filmed so far.
function Thumb({e}){
  const box=useRef(null),now=useRef(e);now.current=e;
  useEffect(()=>{if(e.video)return;const t=setInterval(()=>{const img=rough(now.current),c=box.current;if(!img||!c)return;c.width=img.width;c.height=img.height;c.getContext('2d').drawImage(img,0,0);c.style.visibility='visible'},280);return()=>clearInterval(t)},[e.video]);
  if(e.video)return <video src={'/api/episodes/'+e.id+'/clip.mp4'} poster={poster(e)} muted loop autoPlay={!calm()} playsInline preload="metadata" aria-hidden="true"/>;
  return <><b>{e.id}</b><canvas ref={box} style={{visibility:'hidden'}} aria-hidden="true"/></>;
}
const short=t=>String(t||'').replace(/^what to do if\s+/i,'').replace(/^./,c=>c.toUpperCase());
// Each phone on the belt is a real video screen: the picture, its progress and what to do next.
function drawPhone(g,e,stationIndex,photo){
  const W=360,H=640,color=STATIONS[stationIndex][3],face="'Mona Sans Variable', sans-serif",text="'Mona Sans Variable', sans-serif";
  const round=(x,y,w,h,r)=>{g.beginPath();g.roundRect(x,y,w,h,r)};
  g.clearRect(0,0,W,H);g.save();round(0,0,W,H,38);g.clip();
  const pw=photo&&(photo.videoWidth||photo.width),ph=photo&&(photo.videoHeight||photo.height);
  if(photo&&pw){const k=Math.max(W/pw,H/ph),w=pw*k,h=ph*k;g.drawImage(photo,(W-w)/2,(H-h)/2,w,h)}
  else{g.fillStyle='#151d45';g.fillRect(0,0,W,H);const glow=g.createRadialGradient(W*.5,H*.36,10,W*.5,H*.36,H*.55);glow.addColorStop(0,color);glow.addColorStop(1,'#151d4500');g.globalAlpha=.75;g.fillStyle=glow;g.fillRect(0,0,W,H);g.globalAlpha=1;
    g.fillStyle='#ffffff';g.textAlign='center';g.font='750 expanded 190px '+face;g.fillText(String(e.id),W/2,H*.44)}
  const shade=g.createLinearGradient(0,H*.45,0,H);shade.addColorStop(0,'#080c2000');shade.addColorStop(.5,'#080c20d9');shade.addColorStop(1,'#080c20');g.fillStyle=shade;g.fillRect(0,H*.45,W,H*.55);
  // Story bars: one per stop on the line, filled as far as it has got.
  for(let i=0;i<8;i++){g.fillStyle=i<=stationIndex?color:'#ffffff55';round(20+i*40.6,20,35,7,4);g.fill()}
  g.textAlign='left';g.font='600 27px '+text;const said=status(e),wide=g.measureText(said).width+36;g.fillStyle='#080c20d0';round(18,42,wide,46,23);g.fill();g.fillStyle='#fff';g.fillText(said,36,74);
  if(e.video&&!e.approval){g.fillStyle='#ffffffee';g.beginPath();g.arc(W/2,H*.42,50,0,7);g.fill();g.fillStyle='#0a0f26';g.beginPath();g.moveTo(W/2-15,H*.42-24);g.lineTo(W/2+27,H*.42);g.lineTo(W/2-15,H*.42+24);g.fill()}
  g.font='750 36px '+face;const lines=[];let line='';for(const w of short(e.title).split(' ')){const next=line?line+' '+w:w;if(g.measureText(next).width>W-44&&line){lines.push(line);line=w}else line=next}lines.push(line);
  const shown=lines.slice(0,4);if(lines.length>4)shown[3]+='…';
  g.fillStyle='#fff';shown.forEach((l,i)=>g.fillText(l,22,H-66-(shown.length-1-i)*43));
  const j=e.render_job;
  if(j?.status==='running'&&j.frames_total){g.fillStyle='#ffffff40';round(22,H-42,W-44,14,7);g.fill();g.fillStyle=color;round(22,H-42,Math.max(14,(W-44)*(j.frames_rendered||0)/j.frames_total),14,7);g.fill()}
  else{g.font='400 25px '+text;g.fillStyle='#c9d3f7';g.fillText('Video '+e.id+(e.video&&!e.approval?', tap to watch':', tap to open'),22,H-26)}
  g.restore();
}

const FLOW={
  uniforms:{time:{value:0},speed:{value:0}},
  vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  // Two-phase flow map: the lanes swirl gently while they travel down the line.
  fragmentShader:`uniform float time;uniform float speed;varying vec2 vUv;
    void main(){vec2 flow=vec2(1.,.18*sin(vUv.x*38.));float a=fract(time*.22),b=fract(time*.22+.5),m=abs(1.-2.*a);
      vec2 p=vec2(vUv.x*42.,vUv.y*3.);
      float s1=smoothstep(.9,1.,sin(6.283*(p.x-flow.x*a*2.*speed)+2.*sin(p.y*3.+flow.y*a)));
      float s2=smoothstep(.9,1.,sin(6.283*(p.x-flow.x*b*2.*speed)+2.*sin(p.y*3.+flow.y*b)));
      float line=mix(s1,s2,m);float edge=smoothstep(.42,.5,abs(vUv.y-.5));
      gl_FragColor=vec4(vec3(.03,.045,.09)+vec3(.1,.55,.9)*line*.5+vec3(.9,.15,.55)*edge,1.);}`
};

function Scene({data,crew,focus,floor,wide,paused,selected,onPick,onReady,onError,stale,tower:want=null,reel,playing,loud,kit}){
  const host=useRef(null),live=useRef({});
  live.current={data,crew,focus,floor,wide,paused,selected,onPick,onReady,onError,stale,tower:want,reel,playing,loud,kit};
  useEffect(()=>{
    const el=host.current;let renderer;
    try{renderer=new THREE.WebGLRenderer({antialias:false,stencil:false,powerPreference:'high-performance'})}catch{live.current.onError?.('3D is not available in this browser.');return}
    const phoneSized=Math.min(screen.width,screen.height)<800;el.studio=()=>({scene,camera,renderer});
    // Light and shade are baked into the building, so there is no live shadow pass; smoothing happens in the composer, not twice.
    const contextLost=()=>live.current.onError?.('The 3D graphics context was lost. Try again or use the production board.');
    renderer.domElement.addEventListener('webglcontextlost',contextLost);
    renderer.shadowMap.enabled=false;renderer.info.autoReset=false;
    renderer.toneMapping=THREE.NeutralToneMapping;renderer.toneMappingExposure=1;
    el.appendChild(renderer.domElement);
    const scene=new THREE.Scene(),ground=new THREE.Group(),up=new THREE.Group(),out=new THREE.Group();up.position.y=RISE;up.visible=out.visible=false;scene.background=new THREE.Color('#5a4a86');scene.fog=new THREE.Fog('#c58a96',40,90);
    // Dusk, painted once: warm at the horizon, deep blue overhead.
    {const c=document.createElement('canvas');c.width=4;c.height=256;const g=c.getContext('2d'),s=g.createLinearGradient(0,0,0,256);[[0,'#141c4a'],[.3,'#2f3478'],[.42,'#7a5a94'],[.5,'#e59a86'],[.56,'#f3b48e'],[1,'#8a6f86']].forEach(([a,b])=>s.addColorStop(a,b));g.fillStyle=s;g.fillRect(0,0,4,256);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;
      const dome=new THREE.Mesh(new THREE.SphereGeometry(110,24,24),new THREE.MeshBasicMaterial({map:t,side:THREE.BackSide,fog:false,depthWrite:false,toneMapped:false}));dome.position.set(18,0,0);dome.renderOrder=-1;scene.add(dome);const land=new THREE.Mesh(new THREE.CircleGeometry(300,64),new THREE.MeshBasicMaterial({color:'#4a4668'}));land.rotation.x=-Math.PI/2;land.position.set(18,-.35,0);land.name='land';scene.add(land)}
    const pmrem=new THREE.PMREMGenerator(renderer);scene.environment=pmrem.fromScene(new RoomEnvironment(),.04).texture;scene.environmentIntensity=.55;scene.add(ground,up,out);
    const still=matchMedia('(prefers-reduced-motion: reduce)').matches;
    const camera=new THREE.PerspectiveCamera(52,1,.2,260);camera.layers.enable(1); // people, robots and phones live on layer 1, which the floor does not mirror
    scene.add(new THREE.HemisphereLight('#f4f9ff','#c99a70',1.25));
    const end=GAP*(STATIONS.length-1),pick=[],rings=[];
    const sun=new THREE.DirectionalLight('#fff0d8',2.1);sun.position.set(-4,12,9);scene.add(sun,sun.target);
    const accent=new THREE.PointLight('#ff3d9a',3,9,1.6),accent2=new THREE.PointLight('#37d6ff',3,9,1.6);scene.add(accent,accent2);

    // Wet-look floor: a planar mirror under the Blender floor, seen through it.
    const mirror=new Reflector(new THREE.PlaneGeometry(end+18,13.4),{textureWidth:phoneSized?384:768,textureHeight:phoneSized?384:768,color:'#9aa4b4'});
    mirror.rotation.x=-Math.PI/2;mirror.position.set(end/2,-.012,.3);scene.add(mirror);
    // The reflection is a second drawing of the room, so while the camera rests it is only refreshed now and then.
    const reflect=mirror.onBeforeRender;let glances=0,moving=true;mirror.onBeforeRender=(...a)=>{if(moving||glances++%4===0)reflect.apply(mirror,a)};mirror.camera.layers.set(0);

    const loader=new GLTFLoader();loader.setMeshoptDecoder(MeshoptDecoder);const floors=[],shared=new Map(),fetchModel=url=>new Promise((ok,no)=>loader.load(url,ok,undefined,no));
    // Every model uses the same paint pots: a material that already exists is reused, so nothing is uploaded twice.
    const dress=(root,upstairs)=>{root.traverse(o=>{if(!o.isMesh)return;let m=o.material;const name=m.name;o.receiveShadow=true;o.castShadow=!/floor|glass|glow|lamp|hazard|plate|brick|rug/.test(name);o.matrixAutoUpdate=false;o.updateMatrix();
      if(name==='floor'&&upstairs){m=o.material=(shared.get('wood')||m).clone();m.name='floor';m.color.set('#ffd9b0').multiplyScalar(2.4);m.userData={toy:true};floors[1]=m}
      else if(shared.has(name)){o.material=shared.get(name);return}else if(name!=='floor')shared.set(name,m);
      if(name==='floor'){if(!upstairs)floors[0]=m;m.transparent=true;m.opacity=.82;m.roughness=.25}
      if(name==='fence'){m.alphaTest=.5;m.transparent=false;m.side=THREE.DoubleSide}
      if(/glow/.test(name))m.emissiveIntensity=1.3;if(name==='lamp')m.emissiveIntensity=1.4;if(name==='glass')m.emissiveIntensity=.35;if(!/glow|lamp|glass|screen|rug/.test(name)&&m.color&&!m.userData.toy){m.userData.toy=true;m.metalness=Math.min(m.metalness,.15);m.roughness=Math.max(m.roughness,.45);const hsl={};m.color.getHSL(hsl);m.color.setHSL(hsl.h,Math.min(1,hsl.s*1.25),Math.min(.82,hsl.l*1.7+.12))}})};
    // The new models carry Blender's own light in their paint. Only glass, glowing parts and the floor need anything from the page.
    const paints={w_painted:new THREE.MeshBasicMaterial({vertexColors:true}),w_lit:new THREE.MeshBasicMaterial({vertexColors:true,color:new THREE.Color(1.25,1.25,1.25)}),
      w_gloss:new THREE.MeshStandardMaterial({vertexColors:true,roughness:.08,metalness:.55,envMapIntensity:1.5,color:new THREE.Color(1.6,1.6,1.6)}),
      w_fence:new THREE.MeshStandardMaterial({color:'#cfe6ff',roughness:.05,metalness:.1,transparent:true,opacity:.14,depthWrite:false,side:THREE.DoubleSide,envMapIntensity:1.6})};
    const clothe=(root,level)=>root.traverse(o=>{if(!o.isMesh)return;const n=o.material.name;o.castShadow=o.receiveShadow=false;o.matrixAutoUpdate=false;o.updateMatrix();
      if(n==='w_floor'){const m=o.material=new THREE.MeshBasicMaterial({vertexColors:true,color:'#a9b6d2',transparent:true,opacity:.8});m.name='floor';floors[level]=m}else o.material=level===3&&n==='w_painted'?(paints.tower||(paints.tower=new THREE.MeshBasicMaterial({vertexColors:true,color:new THREE.Color(1.35,1.32,1.38)}))):paints[n]||o.material});
    const fresh=()=>{};let lift=null,studio=null,dead=false;
    const discardModel=root=>{const seen=new Set();root?.traverse(o=>{for(const v of [o.geometry,...[].concat(o.material||[])]){if(!v||seen.has(v))continue;seen.add(v);if(v.isMaterial)for(const t of Object.values(v))if(t?.isTexture&&!seen.has(t)){seen.add(t);t.dispose()}v.dispose?.()}})};
    const main=fetchModel(new URL('./factory-world.glb',import.meta.url).href).then(gltf=>{if(dead){discardModel(gltf.scene);return}clothe(gltf.scene,0);ground.add(gltf.scene);fresh();el.classList.add('ready');live.current.onReady?.()});
    main.catch(()=>{if(!dead)live.current.onError?.('The factory model could not be loaded. Check your connection and retry, or open the production board.')});
    // Upstairs, the lift and the outside arrive quietly once you can already see the factory.
    main.then(async()=>{await new Promise(r=>setTimeout(r,250));if(dead)return;const[l,u]=await Promise.all([fetchModel(new URL('./lift.glb',import.meta.url).href),fetchModel(new URL('./studio-floor.glb',import.meta.url).href)]);if(dead){discardModel(l.scene);discardModel(u.scene);return}
      dress(l.scene);lift=createLift(scene,l.scene);pick.push(...lift.picks);clothe(u.scene,1);up.add(u.scene);studio=createStudio(up,{gap:GAP});pick.push(...studio.picks);document.fonts?.ready.then(()=>{if(!dead)studio?.redraw()});up.visible=true;await renderer.compileAsync(scene,camera).catch(()=>{});if(dead)return;fresh();
      const o=await fetchModel(new URL('./outside.glb',import.meta.url).href);if(dead){discardModel(o.scene);return}clothe(o.scene,2);out.add(o.scene);if(!phoneSized)setTimeout(()=>{if(!dead)tower.open(g=>{if(!dead)clothe(g,3)}).then(()=>{if(dead)return;tower.group.visible=true;return renderer.compileAsync(scene,camera)}).catch(()=>{}).finally(()=>{if(!dead)tower.group.visible=!!inside})},2500)}).catch(()=>{});

    const beltMaterial=new THREE.ShaderMaterial({uniforms:THREE.UniformsUtils.clone(FLOW.uniforms),vertexShader:FLOW.vertexShader,fragmentShader:FLOW.fragmentShader});
    const belt=new THREE.Mesh(new THREE.PlaneGeometry(end+4.4,1.04),beltMaterial);belt.rotation.x=-Math.PI/2;belt.position.set(end/2,.975,.9);ground.add(belt);

    // Light shafts under the hanging lamps, and dust drifting through them.
    const beam=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,
      vertexShader:'varying float h;varying vec3 n;varying vec3 v;void main(){h=uv.y;vec4 p=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);v=-p.xyz;gl_Position=projectionMatrix*p;}',
      fragmentShader:'varying float h;varying vec3 n;varying vec3 v;void main(){float f=pow(abs(dot(normalize(n),normalize(v))),2.);gl_FragColor=vec4(1.,.95,.85,f*h*h*.02);}'});
    const cone=new THREE.ConeGeometry(1.25,4.3,24,1,true);
    {const shafts=scatter(cone,STATIONS.flatMap((_,i)=>[-1.3,1.3].map(dx=>[i*GAP+dx,4.2,-1.4])),beam);ground.add(shafts);up.add(shafts.clone())}
    const dust=new Float32Array(600*3);for(let i=0;i<600;i++)dust.set([Math.random()*(end+8)-4,Math.random()*5,Math.random()*7-4],i*3);
    const dustGeometry=new THREE.BufferGeometry();dustGeometry.setAttribute('position',new THREE.BufferAttribute(dust,3));
    const motes=new THREE.Points(dustGeometry,new THREE.PointsMaterial({color:'#ffffff',size:.016,transparent:true,opacity:.35,depthWrite:false}));ground.add(motes);

    STATIONS.forEach(([,,,color],i)=>{
      const ring=new THREE.Mesh(new THREE.RingGeometry(.55,.64,40),new THREE.MeshBasicMaterial({color}));ring.rotation.x=-Math.PI/2;ring.position.set(i*GAP-.45,.025,-1.75);ground.add(ring);rings[i]=ring;up.add(ring.clone());
      const zone=new THREE.Mesh(new THREE.BoxGeometry(2.4,2.4,1.4),new THREE.MeshBasicMaterial({visible:false}));zone.position.set(i*GAP,1.6,-1.7);zone.userData={type:'station',index:i};ground.add(zone);const above=zone.clone();above.userData={type:'station',index:i};up.add(above);pick.push(zone,above);
    });
    // The tower: a sign to tap from outside, and four rooms that only exist while you are in them.
    const tower=createTower(scene,{loader:fetchModel}),door=new THREE.Mesh(new THREE.CylinderGeometry(3.6,5.6,27,12),new THREE.MeshBasicMaterial({visible:false}));door.position.set(DOOR.x,13.5,DOOR.z);door.userData={type:'tower',act:'enter'};scene.add(door);
    const plate=document.createElement('canvas');plate.width=640;plate.height=200;const plateMap=new THREE.CanvasTexture(plate);plateMap.colorSpace=THREE.SRGBColorSpace;const letter=()=>{const g=plate.getContext('2d');g.clearRect(0,0,640,200);g.fillStyle='#160d47ee';g.beginPath();g.roundRect(4,4,632,150,40);g.fill();g.beginPath();g.moveTo(290,152);g.lineTo(350,152);g.lineTo(320,192);g.fill();g.fillStyle='#fff';g.textAlign='center';g.font="750 expanded 52px 'Mona Sans Variable', sans-serif";g.fillText('The Tower',320,74);g.fillStyle='#ffc24b';g.font="600 34px 'Mona Sans Variable', sans-serif";g.fillText('Go inside',320,122);plateMap.needsUpdate=true};letter();document.fonts?.ready.then(letter);
    const plaque=new THREE.Sprite(new THREE.SpriteMaterial({map:plateMap,transparent:true,depthTest:false,opacity:0,toneMapped:false}));plaque.position.set(DOOR.x+1.5,16.5,DOOR.z+6);plaque.scale.set(9.6,3,1);plaque.renderOrder=9;plaque.userData={type:'tower',act:'enter'};scene.add(plaque);
    const veil=document.createElement('div');veil.className='tower-veil';el.appendChild(veil);
    const colors=STATIONS.map(s=>s[3]),crew=createCrew(scene,{gap:GAP,keys:STATIONS.map(s=>s[2]),colors,level:RISE}),robots=createCrew(scene,{gap:GAP,keys:STATIONS.map((_,i)=>'bot'+i),colors});
    // The robots stand on the agents' skeleton, so one set of moves drives everybody.
    Promise.all([new URL('./studio-workers.glb',import.meta.url),new URL('./studio-robots.glb',import.meta.url)].map(u=>fetchModel(u.href))).then(([people,machines])=>{if(dead)return;robots.load(machines,people.animations);crew.load(people);tower.hire(machines,people.animations,glow);fresh()}).catch(()=>{});

    const screenGroup=new THREE.Group();screenGroup.position.set(5*GAP+1.55,0,-2.6);screenGroup.rotation.y=-.18;ground.add(screenGroup);
    screenGroup.add(new THREE.Mesh(new THREE.BoxGeometry(1.9,3.3,.14),new THREE.MeshStandardMaterial({color:'#05060c',metalness:.6,roughness:.3})));
    screenGroup.children[0].position.set(0,2.1,0);
    const video=document.createElement('video');video.muted=true;video.loop=true;video.playsInline=true;video.crossOrigin='use-credentials';
    const videoTexture=new THREE.VideoTexture(video);videoTexture.colorSpace=THREE.SRGBColorSpace;
    const panel=new THREE.Mesh(new THREE.PlaneGeometry(1.7,3.02),new THREE.MeshBasicMaterial({map:label('No video yet','filming comes first','#7cf29a'),toneMapped:false}));panel.position.set(0,2.1,.08);screenGroup.add(panel);

    const fx=createFx(ground,scene,{stations:STATIONS.length,gap:GAP,colors:STATIONS.map(s=>s[3])}),signs=createSigns(ground,{stations:STATIONS,gap:GAP}),binned=new Set(),approved=new Set(),bin=createBin(ground,at=>fx.burst(at));let first=true;

    // One phone per video, riding the belt.
    pick.push(...signs.picks);
    const phones=new Map(),allPhones=new Set();let signature='',screenId=null,mediaPaused=false;
    const releaseVideo=v=>{if(!v)return;v.onplaying=null;v.pause();v.removeAttribute('src');v.load()};
    // A soft light that comes up behind a card when you point at it or press it.
    const haloCanvas=document.createElement('canvas');haloCanvas.width=haloCanvas.height=128;{const g=haloCanvas.getContext('2d'),glow=g.createRadialGradient(64,64,18,64,64,64);glow.addColorStop(0,'#fff');glow.addColorStop(.45,'#ffffff90');glow.addColorStop(1,'#ffffff00');g.fillStyle=glow;g.fillRect(0,0,128,128)}
    const haloMap=new THREE.CanvasTexture(haloCanvas),haloShape=new THREE.PlaneGeometry(1.9,2.5);
    const body=new RoundedBoxGeometry(.8,1.38,.1,5,.05),face=new THREE.PlaneGeometry(.73,1.298);
    const makePhone=id=>{
      const g=new THREE.Group();const c=document.createElement('canvas');c.width=360;c.height=640;
      const texture=new THREE.CanvasTexture(c);texture.colorSpace=THREE.SRGBColorSpace;texture.anisotropy=renderer.capabilities.getMaxAnisotropy();
      const shell=new THREE.Mesh(body,new THREE.MeshStandardMaterial({color:'#11162b',metalness:.7,roughness:.25}));shell.castShadow=true;shell.userData={type:'episode',id};
      const front=new THREE.Mesh(face,new THREE.MeshBasicMaterial({map:texture,transparent:true,toneMapped:false,color:'#e4e4e4'}));front.position.z=.052;front.userData={type:'episode',id};
      const halo=new THREE.Mesh(haloShape,new THREE.MeshBasicMaterial({map:haloMap,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,opacity:0,toneMapped:false}));halo.position.z=-.07;halo.visible=false;
      g.add(halo,shell,front);g.rotation.x=-.12;ground.add(g);pick.push(shell,front);
      g.traverse(o=>o.layers.set(1));const p={g,c,texture,shell,front,halo,id,glow:0,pop:0,x:null,drawn:'',src:'',photo:null};allPhones.add(p);return p;
    };
    const drop=(id,p)=>{if(!allPhones.delete(p))return;signs.marker(p,'');for(const m of[p.shell,p.front]){const i=pick.indexOf(m);if(i>=0)pick.splice(i,1);m.material.dispose()}p.halo.material.dispose();if(p.poster){p.poster.onload=null;p.poster.removeAttribute('src');p.poster=null}releaseVideo(p.film);p.film=null;p.photo=null;p.texture.dispose();p.g.removeFromParent();if(phones.get(id)===p)phones.delete(id)};
    const pauseMedia=()=>{mediaPaused=true;video.pause();tower.video.pause();for(const p of allPhones)p.film?.pause()};
    const visibility=()=>{if(document.hidden)pauseMedia()};
    document.addEventListener('visibilitychange',visibility);
    let stops=new Map(),tally={counts:STATIONS.map(()=>0),next:'',filming:false,busy:STATIONS.map(()=>false),films:[]};
    // Real work changing hands: an idea banked, a video moving on, one agent finishing and the next one starting.
    const pass=(a,b)=>{crew.pass(a,b);robots.pass(a,b)};
    const watch=d=>{const online=d.worker_last_seen_seconds!=null&&d.worker_last_seen_seconds<120;
      const next=new Map();for(const e of d.episodes){const i=STATIONS.findIndex(s=>s[0]===e.station),was=stops.get(e.id);
        if(online&&e.approval!=='rejected'&&was!=null&&i===was+1&&(tally.busy[was]||tally.busy[i]))pass(was,i);
        if(i>=0)next.set(e.id,i)}stops=next};

    const rebuild=()=>{
      const d=live.current.data;if(!d||d===signature)return;signature=d;
      const mine=STATIONS.map(s=>d.episodes.filter(e=>e.station===s[0]&&e.approval!=='rejected'));tally={counts:mine.map(l=>l.length),next:nextPost(d),filming:d.worker_last_seen_seconds!=null&&d.worker_last_seen_seconds<120&&d.episodes.some(e=>e.render_job?.work_active===true),busy:STATIONS.map(([k,,agent])=>{const desk=d.desk?.[agent],online=d.worker_last_seen_seconds!=null&&d.worker_last_seen_seconds<120;return k==='render'?online&&d.episodes.some(e=>e.render_job?.work_active===true):!!(online&&((desk?.doing&&desk.seconds<120)||(k==='script'&&d.episodes.some(e=>e.writing_now))))}),films:films(d)};watch(d);
      const count={},seen=new Set(),need=new Map(moves(d).map(m=>[m.id,m.tag]).reverse());
      // An idea you bin is thrown away in front of the crew.
      d.episodes.forEach(e=>{if(e.approval!=='rejected'||binned.has(e.id))return;binned.add(e.id);const p=phones.get(e.id);
        if(!p||first||still||e.replaced)return;phones.delete(e.id);bin.add(p.g,'−5 XP',()=>drop(e.id,p))});
      d.episodes.forEach(e=>{if(e.approval!=='approved'||approved.has(e.id))return;approved.add(e.id);const p=phones.get(e.id);if(p&&!first&&!still)bin.cheer(p.g.position,'+10 XP')});first=false;
      inLine(d.episodes).forEach(e=>{
        const i=STATIONS.findIndex(s=>s[0]===e.station);if(i<0)return;const n=count[i]=(count[i]||0)+1;if(n>8)return;
        seen.add(e.id);let p=phones.get(e.id);if(!p){p=makePhone(e.id);phones.set(e.id,p);p.x=i*GAP-GAP;p.halo.material.color.set(STATIONS[i][3])}p.halo.material.color.set(STATIONS[i][3]);
        /* one at the station, the rest in line behind it on the belt */const line=Math.min(8,mine[i].length)-1,wait=n-1;p.size=wait?.74:1;p.lift=wait?-.18:0;p.lean=wait?.95:0;p.target=i*GAP+(line?.25:0)-(wait?.78+(wait-1)*Math.min(.42,1.75/line):0);p.busy=tally.filming&&e.render_job?.work_active===true;
        const state=[e.station,e.title,e.render_job?.status,e.render_job?.frames_rendered,!!e.video,e.approval,e.scenes.length].join('|');
        p.paint=()=>{drawPhone(p.c.getContext('2d'),e,i,p.photo);p.texture.needsUpdate=true};p.e=e;signs.marker(p,n===1?need.get(e.id):'');
        if(state!==p.drawn){p.drawn=state;p.paint()}
        if(e.video&&!p.film){const v=p.film=document.createElement('video');v.muted=true;v.loop=true;v.playsInline=true;v.preload='none';v.poster=poster(e);v.src='/api/episodes/'+e.id+'/clip.mp4';
          const img=p.poster=new Image();img.onload=()=>{if(!dead&&allPhones.has(p)&&!p.photo){p.photo=img;p.paint()}};img.src=poster(e)}
      });
      for(const[id,p] of phones)if(!seen.has(id))drop(id,p);
      STATIONS.forEach(([k],i)=>{signs.say(i,doing(d,k));signs.more(i,Math.max(0,(count[i]||0)-1))});
      const done=d.episodes.find(e=>e.video&&!e.approval)||d.episodes.find(e=>e.video);
      if(done&&done.id!==screenId){screenId=done.id;video.src='/api/episodes/'+done.id+'/video';const id=done.id,put=m=>{if(dead||screenId!==id)return;if(panel.material.map!==m&&panel.material.map!==videoTexture)panel.material.map?.dispose();panel.material.map=m;panel.material.needsUpdate=true};video.onplaying=()=>put(videoTexture);if(!document.hidden&&!live.current.paused)video.play().catch(()=>{});new THREE.TextureLoader().load(poster(done),t=>{if(dead||screenId!==id){t.dispose();return}t.colorSpace=THREE.SRGBColorSpace;if(panel.material.map!==videoTexture||video.readyState<3)put(t);else t.dispose()});panel.userData={type:'episode',id:done.id};if(!pick.includes(panel))pick.push(panel)}
    };

    camera.layers.enable(1);{const skip=o=>o.traverse(x=>x.layers.set(1));skip(motes);ground.children.forEach(o=>{if(o.material===beam)skip(o)});signs.picks.forEach(o=>skip(o.parent))}
    const composer=new EffectComposer(renderer,new THREE.WebGLRenderTarget(256,256,{type:THREE.HalfFloatType,samples:4}));composer.addPass(new RenderPass(scene,camera));
    const bloom=new UnrealBloomPass(new THREE.Vector2(256,256),.17,.4,.95),full=bloom.setSize.bind(bloom);bloom.setSize=(w,h)=>full(Math.ceil(w/2),Math.ceil(h/2));composer.addPass(bloom);composer.addPass(new OutputPass());
    // Sharpness follows the machine: it climbs towards every pixel your screen has while frames stay quick, and eases off when they do not.
    // What it learns is kept, so the next visit starts at the right setting.
    let level=0,frames=0,spent=0,calmFor=0,ceiling=Infinity;const native=()=>el.clientWidth*el.clientHeight*Math.min(devicePixelRatio,phoneSized?2:1.5)**2,slot='storyline-sharpness-2-'+screen.width+'x'+screen.height;
    let budget=phoneSized?1.5e6:2.6e6;try{const kept=JSON.parse(localStorage.getItem(slot));if(kept?.budget>5e5){budget=kept.budget;level=kept.level||0}}catch{}
    const size=()=>{const w=el.clientWidth,h=el.clientHeight;if(!w||!h)return;renderer.setPixelRatio(Math.min(devicePixelRatio,phoneSized?2:1.5,Math.sqrt(budget/Math.max(1,w*h))));renderer.setSize(w,h);composer.setPixelRatio(renderer.getPixelRatio());composer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix()};
    const keep=()=>{try{localStorage.setItem(slot,JSON.stringify({budget,level}))}catch{}};
    // Smoothness first: on a fast screen it aims for up to 120 pictures a second, then puts back every pixel it can afford.
    const pacer=createPacer();let restless=false,resize=false,late=0,seen=0,sum=0,told=0;
    const pace=ms=>{
      if(document.hidden||ms>1500||travel<1||trip){frames=0;spent=0;return} // a hidden tab or the ride upstairs is not a slow PC
      if(restless){seen++;sum+=ms;if(ms>pacer.target*1.7+2)late++;if(seen>=900&&performance.now()-told>300000){told=performance.now();report({ms:+(sum/seen).toFixed(1),late:+(100*late/seen).toFixed(1)});seen=sum=late=0}}
      if(resize&&!restless){resize=false;size();keep()}
      frames++;if(frames<=5)return;spent+=ms;if(spent<1300)return;const mean=spent/(frames-5),want=Math.min(16.7,pacer.target);frames=0;spent=0;
      const rough=mean>21.5,uneven=mean>Math.max(want*1.3,11)&&Math.min(budget,native())>1.9e6;
      if(rough||uneven){calmFor=0;ceiling=Math.min(ceiling,Math.min(budget,native())*.92);if(budget>1.2e6)budget=Math.max(rough?1.1e6:1.8e6,Math.min(budget,native())*.76);else if(level<3)level++;else return;resize=true}
      else if(mean<want*1.07+.4&&budget<Math.min(native(),ceiling)&&++calmFor>=2){calmFor=0;budget=Math.min(budget*1.22,native(),ceiling);resize=true}
    };
    // So that a stutter on a real device can be found and fixed: how smooth it really was, and nothing else.
    const report=x=>{const g=renderer.getContext(),d=g.getExtension('WEBGL_debug_renderer_info');fetch('/api/smoothness',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({...x,refresh:+pacer.refresh.toFixed(1),pixels:+(renderer.domElement.width*renderer.domElement.height/1e6).toFixed(2),level,calls:+el.dataset.calls||0,screen:screen.width+'x'+screen.height,card:String(d?g.getParameter(d.UNMASKED_RENDERER_WEBGL):'').slice(0,90)})}).catch(()=>{})};
    let inside=0,shut=false,trip=null,roomAt=live.current.tower||0,lift2=null,travel=1,from=0,height=0;const observer=new ResizeObserver(size);observer.observe(el);size();
    const ray=new THREE.Raycaster(),point=new THREE.Vector2();ray.layers.enableAll();let down=null;
    const here=o=>(o.getWorldPosition(probe).y>RISE-1?1:0)===live.current.floor,probe=new THREE.Vector3(),under=e=>{const r=renderer.domElement.getBoundingClientRect();point.set((e.clientX-r.left)/r.width*2-1,-(e.clientY-r.top)/r.height*2+1);ray.setFromCamera(point,camera);if(inside)return ray.intersectObjects(tower.picks,false).find(h=>h.object.visible&&h.object.parent.visible);if(live.current.wide){const hit=ray.intersectObjects([door,plaque],false)[0],near=ray.intersectObjects(pick,false)[0];return hit&&(!near||hit.distance<near.distance)?hit:near}return ray.intersectObjects(pick,false).find(h=>here(h.object))};
    let hover=null,mouse=null,shine=0;const hold=h=>{const id=h?.object.userData;hover=id||null;renderer.domElement.style.cursor=id?'pointer':live.current.wide||inside?'grab':''};
    // Outside you can take hold of the whole campus: drag to spin and tilt, scroll or pinch to come closer. It carries on a little when you let go.
const held=()=>live.current.wide||live.current.tower!=null;
    const spin=createSpin();let fingers=0;const touches=new Map();
    const wheel=e=>{if(!held())return;e.preventDefault();spin.closer(Math.exp(clamp(e.deltaMode?e.deltaY*18:e.deltaY,-160,160)*.0013))};
    const nudge=e=>{if(!held())return;spin.push((e.detail.x||0)*.8,(e.detail.y||0)*.8);if(e.detail.zoom)spin.closer(e.detail.zoom)};
    const pull=e=>{const was=touches.get(e.pointerId);if(!was||!held())return;const dx=e.clientX-was.x,dy=e.clientY-was.y;was.x=e.clientX;was.y=e.clientY;
      if(touches.size>1){const[a,b]=[...touches.values()],gap=Math.hypot(a.x-b.x,a.y-b.y);if(fingers)spin.closer(fingers/Math.max(20,gap));fingers=gap;down=null;return}
      const k=4.6/clamp(el.clientWidth,420,1700);spin.drag(-dx*k,dy*k*.6,e.timeStamp);if(down&&Math.hypot(e.clientX-down.x,e.clientY-down.y)>6){down=null;hold(null);renderer.domElement.style.cursor='grabbing'}};
    const letGo=e=>{const had=touches.delete(e.pointerId);fingers=0;if(had&&!touches.size&&held()){spin.release(e.timeStamp);renderer.domElement.style.cursor='grab'}};
    const press=e=>{if(held()){touches.set(e.pointerId,{x:e.clientX,y:e.clientY});spin.grab();try{renderer.domElement.setPointerCapture(e.pointerId)}catch{}}
      down={x:e.clientX,y:e.clientY};if(e.pointerType!=='mouse')hold(under(e))};
    const drift=e=>{pull(e);if(e.pointerType==='mouse')mouse=touches.size&&held()?null:e},leave=()=>{mouse=null;hold(null)};
    const release=e=>{letGo(e);
      if(!down)return;const dx=e.clientX-down.x,dy=e.clientY-down.y;down=null;
      const touch=e.pointerType!=='mouse';if(touch)setTimeout(()=>hold(null),260);
      if(held()){if(Math.hypot(dx,dy)>8)return}else if(Math.abs(dx)>45&&Math.abs(dx)>Math.abs(dy)){live.current.onPick({type:'move',by:dx<0?1:-1});return}
      if(!held()&&Math.abs(dy)>60&&Math.abs(dy)>Math.abs(dx)*1.4){live.current.onPick({type:'floor',to:dy<0?0:1,soft:true});return}
      if(Math.hypot(dx,dy)>8)return;
      const hit=under(e)?.object.userData;if(!hit)return;
      const card=hit.type==='episode'&&phones.get(hit.id);if(card&&!still){card.pop=1;setTimeout(()=>live.current.onPick(hit),190)}else live.current.onPick(hit);
    };
    renderer.domElement.addEventListener('pointerdown',press);renderer.domElement.addEventListener('pointerup',release);renderer.domElement.addEventListener('pointermove',drift);renderer.domElement.addEventListener('pointerleave',leave);renderer.domElement.addEventListener('pointercancel',letGo);renderer.domElement.addEventListener('wheel',wheel,{passive:false});addEventListener('storyline-spin',nudge);
    const at=new THREE.Vector3(live.current.focus*GAP,1.4,-.4),mix=THREE.MathUtils.lerp,mid=end/2;let goal=live.current.floor;height=goal*RISE;let far=0,raf,t=0,beat=0,last=performance.now(),rides=goal;
    // Moving along the line is a real travelling shot: the eye turns first, the camera follows, easing back to take in the floor and coming in again as it lands.
    const slide={v:0},pull2={v:0},gaze={v:0},ease2={v:0};let look=at.x,away=0,aim=at.x,settle=.5;
    const lastSeen={p:new THREE.Vector3(),q:new THREE.Quaternion()};const frame=now=>{
      raf=requestAnimationFrame(frame);if(live.current.paused||document.hidden){if(!mediaPaused)pauseMedia();last=now;pacer.pause(now);return}
      if(mediaPaused){mediaPaused=false;if(screenId!=null&&video.paused)video.play().catch(()=>{})}
      const dt=pacer.tick(now);if(!dt)return;pace(now-last);last=now;renderer.info.reset();if(!still)t+=dt;rebuild();
      const narrow=camera.aspect<1,x=live.current.focus*GAP;
      if(x!==aim){settle=still?.3:Math.min(.8,.46+.05*Math.abs(x-at.x)/GAP);aim=x}
      const before=at.x;at.x=spring(at.x,x,slide,settle,dt);look=still?at.x:spring(look,x,gaze,settle*.66,dt);const togo=Math.abs(x-at.x);away=still?0:spring(away,Math.min(3.6,togo*.5),ease2,.26,dt);
      far=clamp(spring(far,live.current.wide?1:0,pull2,still?.3:.55,dt),0,1);
      // Going up or down is one crane shot: pull back until the whole building shows, rise, then glide into the room.
      const want=live.current.floor;if(want!==goal){goal=want;from=height;travel=still?.75:0}
      if(travel<1)travel=Math.min(1,travel+dt/2.4);const go=glideIn(travel),sweepOut=Math.sin(Math.PI*Math.min(1,travel*1.06))**1.5*(travel<1?1:0);height=mix(from,goal*RISE,go);
      const crane=sweepOut*(1-far),side=goal>from/RISE?1:-1;
      // The outside camera sits on a ball round the campus: where you have turned it, how high, how close.
      let turning=false;if(held())turning=spin.step(dt,touches.size>0)||touches.size>0;else if(far<.01&&live.current.tower==null&&!inside)spin.reset();
      const core=narrow?mid-9:mid-12,cy=narrow?18:10,ox=narrow?-59:-39,oy=(narrow?34:19)+RISE*.6-cy,oz=(narrow?92:52)+.6,R=Math.hypot(ox,oy,oz)*(narrow?1.06:1.08),low=Math.asin(oy/Math.hypot(ox,oy,oz));
      if(live.current.wide)spin.limit(-low+.02,1.12-low);const lon=Math.atan2(ox,oz)+spin.turn,behind=softRise(-Math.cos(lon)),lat=softMax(low+spin.tilt,.5*behind,.2),Z=R*softMax(spin.zoom,.46+.24*behind,.16);
      camera.position.set(mix(at.x+(narrow?1.1:2.2),core+Math.sin(lon)*Math.cos(lat)*Z,far)-crane*3.4*side,mix((narrow?4.0:3.6)+height+away*.2,cy+Math.sin(lat)*Z,far)+crane*1.6,mix((narrow?8.6:6.4)+away,-.6+Math.cos(lon)*Math.cos(lat)*Z,far)+crane*(narrow?15:11));
      camera.lookAt(mix(look,core,far),mix((narrow?1.95:1.4)+height,cy,far),-.6);camera.rotateZ(crane*.035*side);
      // Into the tower and out again: fly to its wall, pass through a flash of its light, and settle in the room.
      const wantRoom=live.current.tower;
      if(!trip&&(wantRoom!=null)!==!!inside){trip={k:0,into:wantRoom!=null,p:camera.position.clone().copy(lastSeen.p),q:lastSeen.q.clone()};if(trip.into){roomAt=wantRoom;lift2=null;tower.open(g=>clothe(g,3)).catch(()=>{trip=null;live.current.onPick({type:'tower',act:'leave'})})}spin.grab()}
      if(trip){const step=dt/(still?.8:2.3);trip.k=trip.into&&!tower.ready?Math.min(.5,trip.k+step):Math.min(1,trip.k+step);if(trip.k>.5&&inside!==(trip.into?1:0)){inside=trip.into?1:0;spin.reset();fresh()}}
      if(inside&&wantRoom!=null&&(lift2?lift2.to:roomAt)!==wantRoom)lift2={from:roomAt,to:wantRoom,k:0};
      if(lift2){lift2.k=Math.min(1,lift2.k+dt/(still?.4:1.15+.3*Math.abs(lift2.to-lift2.from)));const e=glideIn(lift2.k);roomAt=mix(lift2.from,lift2.to,e);if(lift2.k>=1){roomAt=lift2.to;lift2=null}}
      const flash=trip?Math.max(0,1-Math.abs(trip.k-.5)/.17):0;if(flash!==veil.shade){veil.shade=flash;veil.style.opacity=(flash*flash*(3-2*flash)).toFixed(3);veil.style.setProperty('--c',TOWER[Math.round(roomAt)].color)}
      if(inside){
        spin.limit(-.16,.3,-.8,.8);spin.aim.zoom=clamp(spin.aim.zoom,.52,1.06);restless=turning||!!lift2;
        const near=trip?trip.into?1-(1-Math.max(0,trip.k-.5)*2)**3:1-(trip.k*2)**3:1,D=(narrow?14.2:12.6)*spin.zoom+(1-near)*7,A=.14+spin.turn+Math.sin(t*.13)*.012,E=.05+spin.tilt+Math.sin(t*.17)*.006,y=tower.group.position.y+roomAt*STEP;
        camera.position.set(tower.group.position.x+Math.sin(A)*Math.cos(E)*D,y+2.35+Math.sin(E)*D,-2.4+Math.cos(A)*Math.cos(E)*D);camera.lookAt(tower.group.position.x,y+(narrow?2.6:2.35),-2.4);
        ground.visible=up.visible=out.visible=mirror.visible=plaque.visible=door.visible=false;tower.group.visible=true;scene.fog.near=50;scene.fog.far=150;shut=true;
        crew.update({here:false});robots.update({here:false});const list=tally.films;tower.film(list.length?list[((live.current.reel||0)%list.length+list.length)%list.length]:null);
        tower.update({t,dt:still?0:dt,room:roomAt,data:live.current.data,crew:live.current.crew,kit:live.current.kit,playing:live.current.playing!==false&&!trip,loud:live.current.loud,stations:STATIONS});
        if(mouse&&beat%5===0)hold(under(mouse));lastSeen.p.copy(camera.position);lastSeen.q.copy(camera.quaternion);
        if(trip&&trip.k>=1)trip=null;beat++;el.dataset.quality=level;el.dataset.room=roomAt.toFixed(2);bloom.enabled=level<2;composer.render();el.dataset.calls=renderer.info.render.calls;return}
      if(shut){shut=false;tower.group.visible=false;door.visible=true;tower.video.pause();fresh()}
      if(trip){const wall=new THREE.Vector3(DOOR.x+1.2,3.2+roomAt*5.6,DOOR.z+9.5),gaze=new THREE.Matrix4().lookAt(wall,new THREE.Vector3(DOOR.x,3.2+roomAt*5.6,DOOR.z),camera.up),there=new THREE.Quaternion().setFromRotationMatrix(gaze),a=trip.into?trip.p:wall,b=trip.into?wall:camera.position.clone(),qa=trip.into?trip.q:there,qb=trip.into?there:camera.quaternion.clone();
        const raw=trip.into?trip.k*2:trip.k*2-1,e=trip.into?raw*raw*(1.6-.6*raw):1-(1-raw)**3,bow=new THREE.Vector3((a.x+b.x)/2,Math.max(a.y,b.y)+Math.min(9,a.distanceTo(b)*.12),Math.max(a.z,b.z)+a.distanceTo(b)*.22);
        camera.position.set(0,0,0).addScaledVector(a,(1-e)**2).addScaledVector(bow,2*e*(1-e)).addScaledVector(b,e*e);camera.quaternion.slerpQuaternions(qa,qb,trip.into?Math.min(1,e*1.5):e);if(trip.k>=1&&!trip.into)trip=null}
      lastSeen.p.copy(camera.position);lastSeen.q.copy(camera.quaternion);plaque.material.opacity+=((far>.6&&!trip?1:0)-plaque.material.opacity)*Math.min(1,dt*5);plaque.visible=plaque.material.opacity>.02;
      const open=far>.004||travel<1||!!trip;ground.visible=open||goal===0;up.visible=!!studio&&(open||goal===1);out.visible=true;
      scene.fog.near=mix(40,90,Math.max(far,crane));scene.fog.far=mix(100,230,Math.max(far,crane));moving=open||Math.abs(at.x-before)>.0004;restless=turning||togo>.02||Math.abs(far-(live.current.wide?1:0))>.004;
      if(goal!==rides&&travel>.5){rides=goal;fresh()}
      lift?.update(height);if(studio&&live.current.data)studio.update(live.current.data,live.current.crew);
      if(mouse&&beat%5===0)hold(under(mouse));
      if(live.current.data)signs.update(live.current.data,tally.counts,tally.next);
      sun.position.set(at.x-4,12+height,9);sun.target.position.set(at.x,height,0);accent.position.set(at.x-2.6,2.6+height,1.6);accent2.position.set(at.x+2.8,2.4+height,-2.6);
      const freshReport=!live.current.stale&&Number.isFinite(live.current.data?.receivedAt)&&Date.now()-live.current.data.receivedAt<15000;
      const filming=freshReport&&tally.filming;
      beltMaterial.uniforms.time.value=t;beltMaterial.uniforms.speed.value=filming?1:.35;
      const reach=open?99:camera.aspect*7+4+away*2;
      const active=freshReport?tally.busy:STATIONS.map(()=>false);
      const act={t,dt:still?0:dt,busy:active,glad:bin.glad,sad:bin.sad,x:at.x,reach,far:far>.5};
      crew.update({...act,topics:[],here:open||goal===1});robots.update({...act,here:open||goal===0});
      rings.forEach((r,i)=>{const on=hover?.type==='station'&&hover.index===i;const s=r.scale.x+((on?1.35:1)-r.scale.x)*Math.min(1,dt*10);r.scale.setScalar(s);});
      for(const p of phones.values()){if(p.mark){p.mark.gem.rotation.y=t*1.6;p.mark.gem.position.y=1.2+Math.sin(t*2.6)*.05}p.x+=(p.target-p.x)*(1-Math.exp(-dt*1.6));p.g.visible=Math.abs(p.x-at.x)<reach;if(!p.g.visible){p.film&&!p.film.paused&&p.film.pause();continue}
        // Point at a card and it lifts, turns to you and lights up; press it and it pops.
        const chosen=(hover?.type==='episode'&&hover.id===p.id)||live.current.selected===p.id;p.glow+=((chosen?1:0)-p.glow)*(1-Math.exp(-dt*11));p.pop=Math.max(0,p.pop-dt*3.2);const kick=Math.sin(Math.PI*p.pop)*.16;
        p.g.position.set(p.x,1.68+p.lift+(freshReport&&p.busy?Math.sin(t*4)*.04:0)+p.glow*.1,.9+p.glow*.42);p.g.rotation.y=p.lean*(1-p.glow)+Math.sin(t*.7+p.target)*(p.lean?.03:.14)*(1-p.glow);p.g.scale.setScalar(p.size*(1+p.glow*.1+kick));
        const light=Math.min(1,p.glow*.85+p.pop+(freshReport&&p.busy?.22+.12*Math.sin(t*3):0));p.halo.visible=light>.02;p.halo.material.opacity=light*.9;p.halo.scale.setScalar(1+p.pop*.35+.03*Math.sin(t*4));p.front.material.color.setScalar(.89+p.glow*.11);
        // Only the phones in front of you play, a few pictures a second.
        const near=Math.abs(p.x-at.x)<3.2;if(p.film&&!still){if(near&&p.film.paused&&!p.asked){p.asked=true;p.film.play().catch(()=>{}).finally(()=>{p.asked=false})}else if(!near&&!p.film.paused)p.film.pause()}
        if(near&&p.paint&&now-(p.last||0)>(level<2?110:200)){const view=p.film?(p.film.readyState>1?p.film:null):rough(p.e);if(view&&(view===p.film||view!==p.photo)){p.last=now;p.photo=view;p.paint()}}}
      bin.update(still?0:dt);
      motes.position.y=Math.sin(t*.25)*.25;motes.position.x=Math.sin(t*.11)*.4;
      fx.update({t,dt:still?0:dt,focusX:at.x,filming:!!filming&&!still,phones:[...phones.values()],busy:active,reach});
      mirror.visible=level<1&&!(far>.02||crane>.05);mirror.position.y=height-.012;
      floors.forEach(f=>{if(f&&f.transparent!==mirror.visible){f.transparent=mirror.visible;f.opacity=mirror.visible?.8:1;f.needsUpdate=true}});
      beat++;
      el.dataset.quality=level;el.dataset.pixels=Math.round(renderer.domElement.width*renderer.domElement.height/1e4)/100;el.dataset.floor=goal;el.dataset.travel=travel.toFixed(2);
      bloom.enabled=level<2;composer.render();el.dataset.calls=renderer.info.render.calls;
    };
    raf=requestAnimationFrame(frame);
    return()=>{dead=true;cancelAnimationFrame(raf);removeEventListener('storyline-spin',nudge);document.removeEventListener('visibilitychange',visibility);renderer.domElement.removeEventListener('webglcontextlost',contextLost);pauseMedia();for(const p of [...allPhones])drop(p.id,p);body.dispose();face.dispose();releaseVideo(video);releaseVideo(tower.video);videoTexture.dispose();if(panel.material.map!==videoTexture)panel.material.map?.dispose();panel.material.dispose();crew.dispose();robots.dispose();tower.dispose();plateMap.dispose();veil.remove();studio?.dispose();haloMap.dispose();haloShape.dispose();observer.disconnect();composer.dispose();bin.dispose();fx.dispose();signs.dispose();mirror.dispose();pmrem.dispose();renderer.dispose();renderer.forceContextLoss();renderer.domElement.remove()};
  },[]);
  return <div className="factory-canvas" ref={host}/>;
}

// Every suggestion is something Jarvis can really do with what is on the line right now.
const asks=(data,id)=>{const e=data?.episodes.find(x=>x.id===id);if(e)return e.scenes?.length?['Make it funnier','Make it shorter','Rewrite the last line']:[];
  const w=data?.episodes.find(x=>x.video&&!x.approval)||data?.episodes.find(x=>x.scenes?.length&&x.approval!=='rejected');return['What’s happening?',...(w?['Make video '+w.id+' funnier','Make video '+w.id+' shorter']:[])]};

// Places you can simply ask to be taken to.
const PLACES=[[/\b(cinema|screening room|films?|big screen)\b/i,1,'the screening room'],[/\b(gallery|cast)\b/i,2,'the cast gallery'],[/\b(sky ?deck|deck|top floor)\b/i,3,'the sky deck'],[/\b(tower|welcome hall|lobby|trophies|trophy)\b/i,0,'the tower']];
function JarvisBar({episodeId,onDone,data,onPlace}){
  const [text,setText]=useState(''),[reply,setReply]=useState(''),[busy,setBusy]=useState(false),[near,setNear]=useState(false),[shown,setShown]=useState(false),context=useRef({}),place_=useRef(onPlace),field=useRef(null),root=useRef(null);
  context.current={episodeId,onDone};place_.current=onPlace;
  const send=async words=>{
    const place=/^(go|take|show|open|visit|bring|let'?s)\b/i.test(words.trim())&&words.length<60&&PLACES.find(p=>p[0].test(words));if(place){place_.current(place[1]);const say='On our way to '+place[2]+'.';setReply(say);return say}
    setBusy(true);setReply('');
    try{const r=await fetch('/api/jarvis/command',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:words,episode_id:context.current.episodeId})});
      const j=await answered(await r.json(),setReply);const say=j.say||j.error||'Something went wrong.';setReply(say);context.current.onDone(j.episode_id);return say;
    }catch{setReply('I could not reach the studio.');return 'I could not reach the studio.'}finally{setBusy(false)}
  };
  const jarvis=useRef(null);
  useEffect(()=>{
    jarvis.current=window.StudioJarvis.mount({
      ready:()=>true,
      // HazView's call speaks whatever this returns.
      handleIntent:intent=>send(intent.q),
    });
    window.studioSay=async say=>{try{const r=await fetch('/api/jarvis/tts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:say})});if(!r.ok)throw 0;const a=new Audio(URL.createObjectURL(await r.blob()));await a.play()}catch{try{speechSynthesis.speak(new SpeechSynthesisUtterance(say))}catch{}}};
    return()=>{jarvis.current?.disarm();delete window.studioSay};
  },[]);
  const ask=words=>{setText('');send(words).then(x=>window.studioSay?.(x))},chips=asks(data,episodeId);
  return <div ref={root} className={'jarvis-bar'+(shown?' shown':'')} data-state={busy?'busy':'idle'} onFocus={e=>{if(e.target===field.current)setNear(true)}} onBlur={e=>{if(!root.current?.contains(e.relatedTarget))setNear(false)}}>
    <button type="button" className="jarvis-open" aria-expanded={shown} onClick={()=>{setShown(true);setTimeout(()=>field.current?.focus(),50)}}><i className="orb"/>Jarvis</button>
    <div id="talk" hidden><span id="tkS"/> · <span id="tkQ"/><br/><span id="tkA"/>
      <span hidden><button id="tkToggle"/><span id="tkDetails"/><button id="tkTap"/></span>
      <button id="tkMute" className="btn outline">Sound on</button><button id="tkEnd" className="btn outline">End call</button></div>
    {reply&&<p role="status" className="jarvis-reply"><span>{reply}</span><button type="button" className="jarvis-clear" onClick={()=>setReply('')} aria-label="Dismiss"><X size={17}/></button></p>}
    {(near||shown)&&!busy&&!text&&<div className="jarvis-asks" role="group" aria-label="Things you can ask">{chips.map(c=><button type="button" key={c} onMouseDown={e=>e.preventDefault()} onClick={()=>ask(c)}>{c}</button>)}</div>}
    <form onSubmit={e=>{e.preventDefault();if(text.trim())ask(text.trim())}}>
      <i className="orb" aria-hidden="true"/>
      <input ref={field} value={text} onChange={e=>setText(e.target.value)} placeholder={busy?'Working on it…':episodeId?'What should change in video '+episodeId+'?':'Ask Jarvis, or tell him what to change'} aria-label="Tell Jarvis what to change"/>
      <button type="button" id="hTalk" className="jarvis-call" aria-label="Call Jarvis" title="Call Jarvis"><Mic size={20}/><span/></button>
      <button className="jarvis-send" disabled={!text.trim()||busy} aria-label="Send" title="Send"><ArrowUp size={21}/></button>
      <button type="button" className="jarvis-hide" onClick={()=>setShown(false)} aria-label="Hide Jarvis"><X size={20}/></button>
    </form>
  </div>;
}

const ROOMS_IN=[Award,Film,VenetianMask,Radar];
/** One character or set from the gallery, with your yes or no. */
function KitItem({id,items,onChange}){
  const [busy,setBusy]=useState(false),i=items?.find(x=>x.id===id);if(!i)return <section className="panel"><p>That one has gone.</p></section>;
  const decide=async status=>{setBusy(true);await send('/api/kit/'+id,{status}).catch(()=>{});await onChange();setBusy(false)};
  return <section className="panel kit-one"><h2>{i.name}</h2>{i.has_preview&&<img src={'/api/kit/'+id+'/preview.png'} alt=""/>}<p className="muted">{i.status==='approved'?'You approved this. The agents can use it in any video.':'The agents cannot use this until you approve it.'}</p>
    <div className="ep-act">{i.status!=='approved'&&<button className="btn primary" disabled={busy} onClick={()=>decide('approved')}>Approve</button>}<button className="btn outline" disabled={busy} onClick={()=>decide('rejected')}>Remove</button></div></section>;
}
export default function Factory({onDecide,crew,visit:asked,onGo}){
  const [walking,setWalking]=useState(()=>/walk|arena/.test(location.hash)||/\/smackops\/?$/.test(location.pathname)),[tower,setTower]=useState(null),[reel,setReel]=useState(0),[playing,setPlaying]=useState(true),[loud,setLoud]=useState(false),[kit,setKit]=useState(null);
  const loadKit=()=>fetch('/api/kit',{credentials:'same-origin'}).then(r=>r.json()).then(j=>setKit(j.items)).catch(()=>{});
  useEffect(()=>{if(tower!==2)return;loadKit();const t=setInterval(loadKit,8000);return()=>clearInterval(t)},[tower]);
  const enter=n=>{setOpen(null);setList(false);setMore(false);setMode('floor');setTower(Math.max(0,Math.min(3,n)))};
  const [data,setData]=useState(null),[error,setError]=useState(''),[focus,setFocus]=useState(0),[open,setOpen]=useState(null),[editor,setEditor]=useState(null),[mode,setMode]=useState('floor'),[wide,setWide]=useState(false),[list,setList]=useState(false),[more,setMore]=useState(false),[floor,setFloor]=useState(asked?.floor||0),[full,setFull]=useState(false),[ready,setReady]=useState(false),[sceneError,setSceneError]=useState('');
  useEffect(()=>{if(!asked)return;setTower(null);setFloor(asked.floor);if(asked.room>=0){setFocus(asked.room);setOpen(asked.floor?{type:'room',index:asked.room}:null)}},[asked?.n]);
  // Full screen: the real thing where the browser has it, and the whole window everywhere else (iPhones).
  const fill=on=>{setFull(on);try{if(on)document.documentElement.requestFullscreen?.()?.catch?.(()=>{});else if(document.fullscreenElement)document.exitFullscreen()}catch{}};
  useEffect(()=>{document.body.classList.toggle('factory-full',full);return()=>document.body.classList.remove('factory-full')},[full]);
  useEffect(()=>{const off=()=>{if(!document.fullscreenElement)setFull(false)},key=e=>{if(walking||/INPUT|TEXTAREA|SELECT/.test(e.target.tagName)||editor)return;if(tower!=null&&mode==='floor'&&e.key.startsWith('Arrow')){if(e.key==='ArrowUp')enter(tower+1);else if(e.key==='ArrowDown')enter(tower-1);else if(tower===1)setReel(n=>n+(e.key==='ArrowRight'?1:-1));else dispatchEvent(new CustomEvent('storyline-spin',{detail:{x:e.key==='ArrowRight'?-.9:.9}}));e.preventDefault();return}if(tower!=null&&e.key==='Escape'&&!open){setTower(null);return}const turn={ArrowRight:[-.9,0],ArrowLeft:[.9,0],ArrowUp:[0,.6],ArrowDown:[0,-.6]}[e.key];if(turn&&wide&&mode==='floor')dispatchEvent(new CustomEvent('storyline-spin',{detail:{x:turn[0],y:turn[1]}}));else if(e.key==='ArrowRight')move(1);else if(e.key==='ArrowLeft')move(-1);else if(e.key==='ArrowUp')ride(1);else if(e.key==='ArrowDown')ride(0);else if(e.key==='Escape')open?setOpen(null):setFull(false);else if(e.key==='f'&&!e.ctrlKey&&!e.metaKey)fill(!full);else return;e.preventDefault()};document.addEventListener('fullscreenchange',off);addEventListener('keydown',key);return()=>{document.removeEventListener('fullscreenchange',off);removeEventListener('keydown',key)}});
  const ride=to=>{if(to===floor&&mode==='floor'&&tower==null)return;setTower(null);setOpen(null);setList(false);setMore(false);setMode('floor');setWide(false);setFloor(to)};
  const load=async()=>{try{const r=await fetch('/api/factory',{credentials:'same-origin',cache:'no-store'});if(!r.ok)throw new Error('The studio returned '+r.status);const data=await r.json();setData({...data,receivedAt:Date.now()});setError('')}catch(x){setError(x.message)}};
  useEffect(()=>{load();const t=setInterval(load,5000);return()=>clearInterval(t)},[]);
  const go=i=>{setTower(null);setWide(false);setMode('floor');setFocus(Math.max(0,Math.min(STATIONS.length-1,i)))};
  const move=by=>{setOpen(null);go(focus+by)};
  const show=e=>{setTower(null);setFloor(0);const i=STATIONS.findIndex(s=>s[0]===e.station);if(i>=0)setFocus(i);setWide(false);setList(false);setOpen({type:'episode',id:e.id})};
  // A finished video that is waiting for you opens straight in the editor.
  const visit=e=>{if(e.video&&!e.approval){setList(false);setEditor(e.id)}else show(e)};
  const pick=p=>{
    setList(false);setMore(false);
    if(p.type==='tower'){const page={missions:'missions',awards:'upgrades',pc:'admin',next:'schedule',today:'missions',results:'analytics'}[p.act];
      if(p.act==='enter')return enter(0);if(p.act==='leave')return setTower(null);if(page)return onGo?.(page);if(p.act==='line'){setTower(null);setOpen(null);return setMode('board')}
      if(p.act==='play'){if(!loud)return setLoud(true);return setPlaying(v=>!v)}if(p.act==='kit')return p.id&&setOpen({type:'kitItem',id:p.id});if(p.act==='jarvis')return (document.querySelector('.jarvis-open')?.offsetParent?document.querySelector('.jarvis-open').click():document.querySelector('.jarvis-bar input')?.focus());return}
    if(p.type==='move')return move(p.by);
    if(p.type==='floor')return ride(p.to);
    if(p.type==='calendar'){setOpen({type:'station',index:6});return go(6)}
    if(p.type==='wall'){setOpen(null);setMode('board');return}
    if(p.type==='station'){if(p.index===focus&&!wide)setOpen({type:floor?'room':'station',index:p.index});else{setOpen(null);go(p.index)}return}
    const e=data?.episodes.find(x=>x.id===p.id);if(e)visit(e);
  };
  const [key,title]=STATIONS[focus],here=inLine(data?.episodes||[]).filter(e=>e.station===key),mine=moves(data);
  // Everything at this stop first, then whatever is being filmed right now.
  const filmingNow=data?.episodes.filter(e=>e.render_job?.status==='running')||[],strip=[...here.filter(e=>filmingNow.includes(e)),...here.filter(e=>!filmingNow.includes(e)),...filmingNow.filter(e=>!here.includes(e))];
  const episode=open?.type==='episode'?data?.episodes.find(e=>e.id===open.id):null;
  const decide=async(id,d)=>{if(tower!=null){setEditor(null);setOpen(null);await onDecide(id,d);await load();return}const e=data.episodes.find(x=>x.id===id),i=STATIONS.findIndex(s=>s[0]===e?.station);setEditor(null);setMode('floor');setFloor(0);setWide(false);if(i>=0)setFocus(i);setOpen(null);await onDecide(id,d);await load();if(d==='approved')setTimeout(()=>setOpen(o=>o||{type:'episode',id}),3200)};
  const next=m=>{const e=data.episodes.find(x=>x.id===m.id);if(e)m.go==='editor'?(setList(false),setEditor(e.id)):show(e)};
  // On foot the factory takes the whole window; the same panels open over it.
  useEffect(()=>{if(!walking)return;if(location.hash!=='#arena')history.replaceState(null,'','#walk');setOpen(null);setList(false);setMore(false);setMode('floor');setTower(null);fill(true);return()=>fill(false)},[walking]);
  const words=(key,title)=>{const here=(data?.episodes||[]).filter(e=>e.station===key&&e.approval!=='rejected'),n=here.length+(key==='research'?data?.bank?.length||0:0);
    return[n+' '+(key==='research'?(n===1?'idea':'ideas'):n===1?'video':'videos'),(data&&doing(data,key))||WRITERS_ROOM[key]||'']};
  const job=mine[0],jobEp=job&&data.episodes.find(x=>x.id===job.id),jobAt=jobEp?STATIONS.findIndex(s=>s[0]===jobEp.station):-1;
  const nextUp=jobAt>=0?{index:jobAt,say:job.say,title:short(jobEp.title),place:STATIONS[jobAt][1],color:STATIONS[jobAt][3]}:null;
  return <div className={'factory3d'+(full?' full':'')+(walking?' walking':'')}>
    {walking&&<Walk data={data} stations={STATIONS} words={words} next={nextUp} blocked={!!open||!!editor} onLeave={()=>{history.replaceState(null,'',location.pathname);setOpen(null);setWalking(false)}}
      onStation={i=>{setFocus(i);setOpen({type:'station',index:i})}} onEpisode={id=>{const e=data?.episodes.find(x=>x.id===id);if(e)visit(e)}} onNext={()=>job&&next(job)}/>}
    {!walking&&!sceneError&&<Scene data={data} stale={!!error} crew={crew} focus={focus} floor={floor} wide={wide} paused={!!editor||mode==='board'||walking} selected={episode?.id} tower={tower} reel={reel} playing={playing} loud={loud} kit={kit} onPick={pick} onReady={()=>setReady(true)} onError={message=>{setReady(false);setSceneError(message)}}/>}
    {!ready&&!walking&&mode!=='board'&&<div className="factory-wait" aria-live="polite">{sceneError?<><p role="alert">{sceneError}</p><button className="btn primary" onClick={()=>{setSceneError('');setReady(false);setMode('floor')}}>Retry 3D</button><button className="btn outline" onClick={()=>setMode('board')}>Open production board</button></>:<><i/>Opening the factory</>}</div>}
    {tower!=null?<div className="factory-lift" role="group" aria-label="Rooms in the tower">{TOWER.map((r,i)=>[r,i]).reverse().map(([r,i])=><button key={r.key} aria-pressed={tower===i&&mode==='floor'} onClick={()=>enter(i)} aria-label={r.title}><b>{i+1}</b><span>{['Hall','Films','Cast','Deck'][i]}</span></button>)}<button className="factory-fill" onClick={()=>setTower(null)} aria-label="Leave the tower"><LogOut size={20}/></button></div>:<div className="factory-lift" role="group" aria-label="Floors"><button onClick={()=>enter(0)}><b>T</b><span>Tower</span></button><button aria-pressed={floor===1&&mode==='floor'} onClick={()=>ride(1)}><b>1</b><span>Studio</span></button><button aria-pressed={floor===0&&mode==='floor'} onClick={()=>ride(0)}><b>G</b><span>Factory</span></button><button className="factory-fill" aria-pressed={full} onClick={()=>fill(!full)} aria-label={full?'Leave full screen':'Full screen'}>{full?<Minimize2 size={20}/>:<Maximize2 size={20}/>}</button></div>}
    {mode==='board'&&data&&<Board data={data} onOpen={e=>e.video&&!e.approval?setEditor(e.id):setOpen({type:'episode',id:e.id})}/>}
    {tower!=null&&mode==='floor'?<div className="hud-deck" style={{'--c':TOWER[tower].color}}><div className="factory-top"><button onClick={()=>enter(tower-1)} disabled={!tower} aria-label="Room below"><ChevronLeft size={24}/></button><div className="factory-title"><b key={tower} className="arrive">{TOWER[tower].title}</b><small>{!data?'Loading…':tower===0?(crew?.progression?.achievements||[]).filter(a=>a.unlocked).length+' trophies won so far':tower===1?(films(data).length?films(data).length+' films to watch':'No films yet'):tower===2?(kit?kit.filter(i=>i.status!=='approved'&&i.status!=='rejected').length+' waiting for your yes':'Loading…'):'The whole studio at a glance'}</small></div><button onClick={()=>enter(tower+1)} disabled={tower===3} aria-label="Room above"><ChevronRight size={24}/></button></div>
      <nav className="factory-line four" aria-label="Rooms">{TOWER.map((r,i)=>{const Icon=ROOMS_IN[i];return <button key={r.key} style={{'--c':r.color}} className={'has'+(tower===i?' on':'')} aria-label={r.title} aria-current={tower===i?'step':undefined} onClick={()=>enter(i)}><i><Icon size={18} strokeWidth={2.2}/></i><span>{['Hall','Films','Cast','Deck'][i]}</span></button>})}</nav></div>:
    <div className="hud-deck" style={{'--c':floor?ROOMS[focus].color:STATIONS[focus][3]}}>
      <div className="factory-top"><button onClick={()=>move(-1)} disabled={!focus} aria-label="Previous station"><ChevronLeft size={24}/></button><button className="factory-title" onClick={()=>{setMode('floor');setWide(false);setOpen({type:floor?'room':'station',index:focus})}}><b key={floor+':'+focus+wide+mode} className="arrive">{mode==='board'?'Board':wide?'The whole building':floor?ROOMS[focus].title:title}</b><small>{error||(data?(floor&&!wide&&mode==='floor'?called(ROOMS[focus])+', '+(data.desk?.[ROOMS[focus].key]?.doing||'tap to visit').toLowerCase():mode==='board'||wide?data.episodes.filter(e=>e.approval!=='rejected').length+(wide&&mode==='floor'?' on the line. Drag to look around':' on the line'):(key==='research'&&data.bank?.length?data.bank.length+' ideas ready':here.length+' here')+', tap for work'):'Loading…')}</small></button><button onClick={()=>move(1)} disabled={focus===STATIONS.length-1} aria-label="Next station"><ChevronRight size={24}/></button></div>
      <nav className="factory-line" aria-label="Map of the line">{STATIONS.map(([k,t,,c],i)=>{const Icon=ICONS[i],n=floor&&mode==='floor'&&!wide?crew?.agents?.find(a=>a.name===ROOMS[i].key)?.level||1:(data?.episodes.filter(e=>e.station===k&&e.approval!=='rejected').length||0)+(k==='research'?data?.bank?.length||0:0);return <button key={k} style={{'--c':c}} className={(i===focus&&!wide&&mode==='floor'?'on':'')+(n?' has':'')} aria-label={floor&&!wide?ROOMS[i].title+', level '+n:t+', '+n+(k==='research'?(n===1?' idea':' ideas'):n===1?' video':' videos')} aria-current={i===focus?'step':undefined} onClick={()=>{setOpen(null);go(i)}}><i><Icon size={18} strokeWidth={2.2}/></i>{n&&!(floor&&mode==='floor'&&!wide)?<em>{n}</em>:null}</button>})}</nav>
    </div>}
    {data&&!(data.worker_last_seen_seconds<120&&data.worker_last_seen_seconds!=null)&&<div className="factory-pc">{PC(data.worker_last_seen_seconds)}</div>}
    {!walking&&tower==null&&!open&&<button className="walk-start" onClick={()=>setWalking(true)}><Footprints size={20}/>Walk around</button>}
    <div className="factory-tools"><button className={mine.length?'yours':''} aria-expanded={list} onClick={()=>{setMore(false);setList(l=>!l)}}><Sparkles size={17}/>Your move{mine.length?<b>{mine.length}</b>:null}</button>
      <button aria-pressed={mode==='board'} onClick={()=>{setOpen(null);setList(false);setMore(false);setMode(m=>m==='board'?'floor':'board')}}>{mode==='board'?<Plant size={17}/>:<LayoutGrid size={17}/>}{mode==='board'?'Factory':'Board'}</button>
      <button aria-expanded={more} onClick={()=>{setList(false);setMore(m=>!m)}}><SlidersHorizontal size={17}/>Options</button></div>
    {more&&<div className="your-move factory-more">
      <button className="btn outline wide" onClick={()=>{setOpen(null);setMore(false);setMode('floor');setTower(null);setWide(w=>mode==='board'||tower!=null?true:!w)}}>{wide&&tower==null&&mode==='floor'?'Go back to close up':'See the whole building'}</button>
      <button className="btn outline wide" onClick={()=>{setMore(false);setOpen({type:'idea'})}}>Add an idea</button>
      <button className="btn outline wide" onClick={()=>{setMore(false);setOpen({type:'kit'})}}>Cast and sets</button>
      <p className="muted">{data?PC(data.worker_last_seen_seconds):''}</p></div>}
    {list&&<div className="your-move">{mine.length?<><button className="btn primary wide" onClick={()=>next(mine[0])}>Your next step: {mine[0].say.toLowerCase()}</button>{mine.map(m=>{const e=data.episodes.find(x=>x.id===m.id);return <button key={m.id} className="factory-card" onClick={()=>next(m)}><span className="factory-thumb"><Thumb e={e}/></span><span className="factory-words"><small>{m.say}</small><b>{short(e.title)}</b></span></button>})}</>:<p>Nothing needs you. The agents are getting on with it.</p>}</div>}
    {!open&&!list&&!more&&mode==='floor'&&tower===1&&data&&(()=>{const l=films(data),e=l.length?l[(reel%l.length+l.length)%l.length]:null;if(!e)return null;const wait=!e.approval&&!e.notes_working;
      return <div className="factory-card room-card film-card" style={{'--c':'#ff3d9a'}}><button className="round" onClick={()=>setReel(n=>n-1)} aria-label="Film before"><ChevronLeft size={20}/></button><span className="factory-words"><small>{status(e)}</small><b>{short(e.title)}</b></span><button className="round" onClick={()=>setPlaying(v=>!v)} aria-label={playing?'Pause':'Play'}>{playing?<Pause size={19}/>:<Play size={19}/>}</button><button className="round" onClick={()=>setLoud(v=>!v)} aria-label={loud?'Mute':'Sound on'}>{loud?<Volume2 size={19}/>:<VolumeX size={19}/>}</button><button className="round" onClick={()=>setReel(n=>n+1)} aria-label="Next film"><ChevronRight size={20}/></button>
        <button className={'btn '+(wait?'primary':'outline')} onClick={()=>{setPlaying(false);wait?setEditor(e.id):setOpen({type:'episode',id:e.id})}}>{wait?'Decide':'Open'}</button></div>})()}
    {!open&&!list&&!more&&mode==='floor'&&tower===2&&kit&&(()=>{const w=kit.filter(i=>i.status!=='approved'&&i.status!=='rejected');return w.length?<button className="factory-card room-card" style={{'--c':'#7cf29a'}} onClick={()=>setOpen({type:'kitItem',id:w[0].id})}><Ring part={1-w.length/kit.length} size={60}>{w.length}</Ring><span className="factory-words"><small>Waiting for your yes</small><b>{w[0].name}</b></span><ChevronRight size={20} className="go"/></button>:null})()}
    {!open&&!list&&!more&&mode==='floor'&&tower==null&&!wide&&floor===1&&(()=>{const r=ROOMS[focus],a=crew?.agents?.find(x=>x.name===r.key),live=data?.worker_last_seen_seconds!=null&&data.worker_last_seen_seconds<120&&data.desk?.[r.key]?.seconds<120?data.desk[r.key].doing:null,run=r.key==='renderer'&&filmingNow.find(x=>x.render_job?.work_active===true),job=run&&run.render_job,part=job?.frames_total?(job.frames_rendered||0)/job.frames_total:null;
      return <button key={'room'+focus} className="factory-card room-card" style={{'--c':r.color}} onClick={()=>setOpen({type:'room',index:focus})}>
        {part!=null?<Ring part={part} size={72}>{Math.round(part*100)}<small>%</small></Ring>:<Ring part={(a?.level_xp||0)/100} size={72}>{a?.level||1}</Ring>}
        <span className="factory-words"><small className={live||run?'live':''}>{called(r)}{live||run?', working now':', level '+(a?.level||1)}</small><b>{run?'Filming '+short(run.title):live||(data&&doing(data,key))||ABOUT[key]}</b><small>{run?(job.stage||'Waiting for your PC'):(100-(a?.level_xp||0))+' XP to level '+((a?.level||1)+1)}</small></span><ChevronRight size={20} className="go"/></button>})()}
    {!open&&!list&&!more&&mode==='floor'&&tower==null&&!wide&&!floor&&strip.length>0&&<div key={focus} className="factory-strip" role="list" aria-label={'Videos at '+title}>{strip.map(e=>{const j=e.render_job,run=j?.status==='running';
      return <button key={e.id} role="listitem" className={'factory-card'+(run?' on':'')} onClick={()=>visit(e)}>
        <span className="factory-thumb"><Thumb e={e}/></span>
        <span className="factory-words"><small>{status(e)}</small><b>{short(e.title)}</b>{run&&<small>{j.stage||'Waiting for your PC'}</small>}</span>{run&&j.frames_total?<Ring part={(j.frames_rendered||0)/j.frames_total} size={52}>{Math.round((j.frames_rendered||0)/j.frames_total*100)}</Ring>:<ChevronRight size={20} className="go"/>}</button>})}</div>}
    {open&&<div className="factory-drawer"><button className="factory-close" onClick={()=>setOpen(null)} aria-label="Close">✕</button>
      {open.type==='kit'?<Kit/>:open.type==='kitItem'?<KitItem id={open.id} items={kit} onChange={loadKit}/>:open.type==='idea'?<NewIdea onMade={id=>{load();setOpen({type:'episode',id})}}/>:episode?<Episode key={episode.id+(episode.approval||'')} e={episode} onDecide={decide} onEdit={setEditor} onReopen={async(id,then)=>{if(then==='bin')return decide(id,'rejected');await load();if(then==='edit'){setOpen(null);setEditor(id)}}}/>:open.type==='room'&&data?<Room key={open.index} index={open.index} data={data} crew={crew} onLine={()=>{setOpen(null);ride(0)}}/>:open.type==='station'&&data?<Station key={open.index} index={open.index} data={data} onOpen={visit} onChange={id=>{load();if(id)setOpen({type:'episode',id})}}/>:null}
    </div>}
    <JarvisBar data={data} onPlace={enter} episodeId={episode?.id} onDone={id=>{load();if(id)setOpen({type:'episode',id})}}/>
    {editor&&createPortal(<Editor key={editor} id={editor} floor={data} onClose={()=>{setEditor(null);load()}} onDecide={decide} onChanged={load}/>,document.body)}
  </div>;
}

export {Episode,Kit,NewIdea,PostDay,Ring,STATIONS,Thumb,poster,send,short,status,total};
