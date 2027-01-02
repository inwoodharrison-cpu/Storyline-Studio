import React,{useCallback,useEffect,useMemo,useRef,useState} from 'react';
import {createPortal} from 'react-dom';
import {Award,CalendarDays,Check,ChevronLeft,ChevronRight,Link2,Lock,Pencil,Play,Plus,RefreshCw,Search,X} from 'lucide-react';
import {Episode,FilmIt,Kit,NewIdea,PostDay,Ring,STATIONS,Thumb,moves,poster,send,short,status,total} from './Factory.jsx';
import Editor from './Editor.jsx';
import WorldStoryboard from './WorldStoryboard.jsx';
import Voice from './Voice.jsx';
import {ROOMS,called} from './studioFloor.js';
import {goal} from './goals.js';

const FACES=import.meta.glob('./faces/*.webp',{eager:true,query:'?url',import:'default'});
export const face=key=>FACES['./faces/'+key+'.webp'];
export const num=n=>Number(n||0).toLocaleString('en-GB');
const day=v=>v?new Date(v).toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'}):'';
const iso=d=>d.toLocaleDateString('en-CA');
// Records in everyday words.
const DONE={source_recorded:'Studied something new',trend_search:'Looked at what is popular',research:'Finished the research',script:'Wrote a script',script_polish:'Wrote a script',storyboard:'Drew the storyboard',review:'Checked a script',render_handoff:'Sent it to be filmed',render_recorded:'Finished filming',render:'Filming',approval:'Made a decision',schedule:'Planned a post',posted_by_owner:'Posted a video',episode_created:'Started a new video',episode_revised:'Changed a script',idea_received:'Added an idea',change_requested:'Asked for a change',production_queue:'Queued a video'};
export const deed=a=>DONE[a]||sentence(a);
const colour=key=>ROOMS.find(r=>r.key===key)?.color||'#aeb9dc';
const sentence=s=>String(s||'').replaceAll('_',' ').replace(/^./,c=>c.toUpperCase());

/** The same live record the factory shows, shared by every page that lists videos. */
export function useVideos(){
  const [data,setData]=useState(null),[error,setError]=useState('');
  const active=useRef(false),controller=useRef(null),generation=useRef(0);
  const load=useCallback(async()=>{if(!active.current)return;controller.current?.abort();const c=new AbortController(),n=++generation.current;controller.current=c;
    try{const r=await fetch('/api/factory?all=1',{credentials:'same-origin',cache:'no-store',signal:c.signal});if(!r.ok)throw new Error();const d=await r.json();if(!Array.isArray(d.episodes))throw new Error();if(active.current&&n===generation.current&&!c.signal.aborted){setData(d);setError('')}}
    catch(e){if(active.current&&n===generation.current&&!c.signal.aborted)setError('The studio is not answering. Trying again every few seconds.')}},[]);
  useEffect(()=>{active.current=true;load();const t=setInterval(load,5000);return()=>{active.current=false;generation.current++;clearInterval(t);controller.current?.abort()}},[load]);
  return {data,error,load};
}

export function Head({title,sub,children}){return <header className="page-head"><div><h1>{title}</h1>{sub&&<p>{sub}</p>}</div>{children&&<div className="page-acts">{children}</div>}</header>}
export function Face({who,size=56}){const src=face(who);return <span className="face" style={{'--c':colour(who),width:size,height:size}}>{src?<img src={src} alt="" loading="lazy"/>:<b>{who==='studio'?'You':sentence(who)[0]}</b>}</span>}
function Bar({value,max=100}){return <span className="bar" role="progressbar" aria-valuenow={value||0} aria-valuemax={max}><i style={{width:Math.min(100,(value||0)/Math.max(1,max)*100)+'%'}}/></span>}
function Empty({title,children}){return <div className="empty"><b>{title}</b><p>{children}</p></div>}
function Loading({error}){return <div className="empty" role="status"><p>{error||'Loading…'}</p></div>}

/** A video, or a form, opened over the page. */
function Sheet({onClose,label,children}){
  const box=useRef(null);
  useEffect(()=>{const back=document.activeElement,key=e=>{if(e.key==='Escape')onClose();if(e.key==='Tab'&&box.current){const f=[...box.current.querySelectorAll('button:not(:disabled),a[href],input,textarea,select,video,summary')];if(!f.length)return;const a=f[0],z=f[f.length-1];if(e.shiftKey&&document.activeElement===a){z.focus();e.preventDefault()}else if(!e.shiftKey&&document.activeElement===z){a.focus();e.preventDefault()}}};
    document.addEventListener('keydown',key);document.body.classList.add('sheet-open');box.current?.querySelector('.sheet-x')?.focus();
    return()=>{document.removeEventListener('keydown',key);document.body.classList.remove('sheet-open');back?.focus?.()}},[]);
  return createPortal(<div className="sheet-wrap" onMouseDown={e=>{if(e.target===e.currentTarget)onClose()}}><aside ref={box} className="sheet" role="dialog" aria-modal="true" aria-label={label}><button className="sheet-x" onClick={onClose} aria-label="Close"><X size={20}/></button>{children}</aside></div>,document.body);
}
/** Opens videos from any page: finished ones waiting for you go to the editor, the rest to their record. */
function useOpener(videos,onDecide){
  const [open,setOpen]=useState(null),[editor,setEditor]=useState(null),{data,load}=videos,e=data?.episodes.find(x=>x.id===open);
  const decide=async(id,d)=>{setEditor(null);await onDecide(id,d);await load();setOpen(d==='approved'?id:null)};
  const view=<>{e&&<Sheet label={short(e.title)} onClose={()=>setOpen(null)}><Episode key={e.id+(e.approval||'')} e={e} onDecide={decide} onEdit={id=>{setOpen(null);setEditor(id)}} onReopen={async(id,then)=>{if(then==='bin')return decide(id,'rejected');await load();if(then==='edit'){setOpen(null);setEditor(id)}}}/></Sheet>}
    {editor&&createPortal(<Editor key={editor} id={editor} floor={data} onClose={()=>{setEditor(null);load()}} onDecide={decide} onChanged={load}/>,document.body)}</>;
  return {view,show:v=>v.video&&!v.approval?setEditor(v.id):setOpen(v.id),record:id=>setOpen(id)};
}
const VideoCard=({e,onOpen})=>{const at=STATIONS.find(s=>s[0]===e.station),j=e.render_job,run=j?.status==='running',wait=(e.video||e.needs_ok)&&!e.approval&&!e.notes_working;
  return <button className={'video-card'+(wait?' wait':'')+(e.approval==='rejected'?' binned':'')} style={{'--c':at?.[3]||'#aeb9dc'}} onClick={()=>onOpen(e)}>
    <span className="video-pic">{e.video?<img src={poster(e)} alt="" loading="lazy"/>:<Thumb e={e}/>}{e.video&&<i><Play size={17} fill="currentColor"/></i>}{run&&j.frames_total?<Ring part={(j.frames_rendered||0)/j.frames_total} size={46}>{Math.round((j.frames_rendered||0)/j.frames_total*100)}</Ring>:null}</span>
    <span className="video-words"><small>{e.approval==='rejected'?'Binned':status(e)}</small><b>{short(e.title)}</b></span></button>};

const KINDS=[['yours','Needs you',e=>!e.approval&&!e.notes_working&&(e.video||e.needs_ok)],['making','Being made',e=>!e.approval&&(e.notes_working>0||(!e.video&&!e.needs_ok))],['approved','Approved',e=>e.approval==='approved'&&e.station!=='done'],['posted','Posted',e=>e.station==='done'&&e.approval==='approved'],['binned','Binned',e=>e.approval==='rejected'&&!e.replaced]];
export function Videos({onDecide,initialId=null}){
  const videos=useVideos(),{data,error,load}=videos,opener=useOpener(videos,onDecide),[kind,setKind]=useState(''),[idea,setIdea]=useState(false),[openedId,setOpenedId]=useState(null);
  const requested=initialId==null?null:data?.episodes.find(e=>String(e.id)===String(initialId));
  useEffect(()=>{if(!requested||openedId===initialId)return;setOpenedId(initialId);opener.show(requested)},[requested,initialId,openedId]);
  const groups=useMemo(()=>KINDS.map(([k,t,f])=>[k,t,(data?.episodes||[]).filter(f).sort((a,b)=>k==='yours'?!!b.video-!!a.video:0)]),[data]),on=kind||groups.find(g=>g[2].length)?.[0]||'yours',list=groups.find(g=>g[0]===on)[2];
  return <><Head title="Videos" sub="Everything your agents have made or are making."><button className="btn primary" onClick={()=>setIdea(true)}><Plus size={18}/>Add an idea</button></Head>
    {initialId!=null&&openedId!==initialId&&data&&!requested&&<p className="say" role="status">The requested video #{initialId} is not in the studio's current records. No other video was opened.</p>}
    {error&&data&&<p className="say" role="status">{error} Last reported records shown.</p>}
    <div className="chips" role="tablist" aria-label="Which videos">{groups.map(([k,t,l])=><button key={k} role="tab" aria-selected={on===k} onClick={()=>setKind(k)}>{t}<b>{l.length}</b></button>)}</div>
    {!data?<Loading error={error}/>:list.length?<div className="video-grid">{list.map(e=><VideoCard key={e.id} e={e} onOpen={opener.show}/>)}</div>:<Empty title={{yours:'Nothing is waiting for you',making:'Nothing is being made',approved:'No approved videos yet',posted:'Nothing posted yet',binned:'The bin is empty'}[on]}>{{yours:'New scripts to read and finished videos to watch land here.',making:'Add an idea, or leave the agents to come up with the next one.',approved:'Videos you approve wait here until you post them.',posted:'Once you post a video, mark it as posted and it moves here.',binned:'Videos you turn down go here. You can bring them back.'}[on]}</Empty>}
    {idea&&<Sheet label="Add an idea" onClose={()=>setIdea(false)}><div className="sheet-pad"><NewIdea onMade={id=>{setIdea(false);load().then(()=>opener.record(id))}}/></div></Sheet>}{opener.view}</>;
}

/** Every line of a script beside what you see. Words can be changed until filming starts. */
export function Scripts({state,live,busy,onSave,initialId=null}){
  const videos=useVideos(),{data,error,load}=videos,rows=(data?.episodes||[]).filter(e=>e.scenes.length&&e.approval!=='rejected'),[id,setId]=useState(initialId),e=rows.find(x=>x.id===id)||(id==null?rows[0]:null),[draft,setDraft]=useState(null),[note,setNote]=useState(''),[worldRequest,setWorldRequest]=useState(null),[sendingRevision,setSendingRevision]=useState(false);
  const full=state.episodes.find(x=>x.id===e?.id)?.storyboard?.scenes||[],open=e&&!e.video&&!e.approval&&e.render_job?.status!=='running'&&!e.writing&&full.length>0;
  const sendWorld=async()=>{if(!worldRequest?.trim()||sendingRevision||!live||error||e?.approval||['running','queued'].includes(e?.render_job?.status))return;setSendingRevision(true);try{const r=await fetch('/api/world-story/'+e.id+'/revise',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:worldRequest})});const b=await r.json();if(!r.ok)throw Error(b.error||b.detail||'Revision request rejected');setNote(b.say);setWorldRequest(null);await load()}catch(x){setNote(x.message)}finally{setSendingRevision(false)}};
  const set=(i,k,v)=>setDraft(d=>d.map((s,n)=>n===i?{...s,[k]:v}:s));
  const save=async()=>{setNote('');try{const r=await onSave(e.id,draft);setDraft(null);await load();setNote(r?.review?.passed===false?'Saved, but Quinn sent it back. Open the video to see why.':'Saved. Quinn has checked it and it is ready to film.')}catch(x){setNote(x.message)}};
  const lines=draft||e?.scenes||[],length=lines.reduce((n,s)=>n+(+s.seconds||0),0);
  return <><Head title="Scripts" sub="Every line, and what you see while it is said."/>{e?.format==='world'?<p className="hint">World Story · Right, get this. · British narration · clean · approve before filming.</p>:<Voice/>}
    {!data?<Loading error={error}/>:!rows.length?<Empty title="No scripts yet">When Wren finishes a script it shows up here, line by line.</Empty>:!e?<><Empty title="Script not available yet">It may still be in the writing queue. Choose another script or wait for the studio to finish.</Empty><button className="btn outline" onClick={()=>setId(null)}>Show available scripts</button></>:<div className="two">
      <nav className="pick" aria-label="Choose a script">{rows.map(x=><button key={x.id} aria-pressed={x.id===e.id} onClick={()=>{setId(x.id);setDraft(null);setWorldRequest(null);setNote('')}}><b>{short(x.title)}</b><small>{x.format==='world'?'World Story · ':x.format==='clay'?'Clay · ':''}{status(x)}</small></button>)}</nav>
      <section className="panel script"><header><div><h2>{e.title}</h2><p>{e.format==='world'?'World Story · ':e.format==='clay'?'Clay · ':''}{lines.length} lines{length?', about '+Math.round(length)+' seconds':''}</p></div>{e.format==='world'&&!e.approval&&!['running','queued'].includes(e.render_job?.status)&&worldRequest===null?<button className="btn outline" disabled={!live||!!error} onClick={()=>setWorldRequest('')}><Pencil size={16}/>Request a revision</button>:open&&!draft&&e.format!=='world'&&<button className="btn outline" disabled={!live} onClick={()=>setDraft(full.map(s=>({...s})))}><Pencil size={16}/>Change the words</button>}</header>
        {e.needs_ok&&!draft&&worldRequest===null&&<div className="row">{live&&!error?<FilmIt id={e.id} onDone={load}/>:<button className="btn outline" disabled>Film unavailable offline</button>}<p className="hint">Your PC only films it once you say so.</p></div>}
        {note&&<p className="say" role="status">{note}</p>}
        {worldRequest!==null&&<div className="sheet-pad form"><label>What should the writer change?<textarea rows="3" value={worldRequest} maxLength={1200} onChange={x=>setWorldRequest(x.target.value)}/></label><div className="row"><button className="btn primary" disabled={sendingRevision||!live||!!error||!worldRequest.trim()} onClick={sendWorld}>{sendingRevision?'Sending…':'Send for revision'}</button><button className="btn outline" onClick={()=>setWorldRequest(null)}>Cancel</button></div><small>The original is preserved. You approve the revised script before filming.</small></div>}
        {e.format==='world'&&<WorldStoryboard key={e.id} episode={e} live={live&&!error} locked={worldRequest!==null||sendingRevision} onRevision={load}/>}
        <ol className="lines">{lines.map((s,i)=><li key={i}>{draft?<><label>Said<textarea rows="2" value={s.narration||''} onChange={v=>set(i,'narration',v.target.value)}/></label><label>Seen<textarea rows="2" value={s.visual||''} onChange={v=>set(i,'visual',v.target.value)}/></label></>:<><p>{s.narration}</p><small>{[s.visual,s.seconds&&Math.round(s.seconds)+' seconds'].filter(Boolean).join(' ')}</small></>}</li>)}</ol>
        {draft?<div className="row"><button className="btn primary" disabled={busy||!live} onClick={save}>{busy?'Saving…':'Save and check'}</button><button className="btn outline" onClick={()=>setDraft(null)}>Cancel</button></div>:!open&&<p className="hint">{e.video?'This one is filmed. To change it, open the video and leave a note.':'This one is being worked on right now.'}</p>}</section></div>}</>;
}

export function Cast(){return <><Head title="Cast and sets" sub="Videos only use the characters and places you approve."/><div className="cast-page"><Kit/></div></>}

export function Research({state,live,busy,onSave}){
  const {data}=useVideos(),[find,setFind]=useState(''),[most,setMost]=useState(12),[form,setForm]=useState(false),[v,setV]=useState({url:'',title:'',notes:''});
  const all=state.references||[],rows=all.filter(r=>r.title?.toLowerCase().includes(find.toLowerCase())),bank=data?.bank||[];
  return <><Head title="Research" sub="What Robin has found, and the ideas that came out of it."><button className="btn primary" onClick={()=>setForm(true)}><Link2 size={18}/>Add a link</button></Head>
    <div className="halves"><section className="panel"><h2>Ideas in the bank</h2>{bank.length?<ol className="ideas">{bank.map(b=><li key={b.idea}><span className={'mark'+(b.mark==null?' none':b.mark>=8?' good':'')}>{b.mark==null?'–':Math.round(b.mark)}</span><p>{b.idea.split('. ')[0].replace(/^what to do if\s+/i,'').replace(/^./,c=>c.toUpperCase())}</p></li>)}</ol>:<p className="hint">The bank is empty. Robin fills it while your PC is on.</p>}{bank.length>0&&<p className="hint">Quinn marks each idea out of 10.</p>}</section>
    <section className="panel"><h2>{num(state.source_count)} things studied</h2><label className="find"><Search size={18}/><input value={find} onChange={e=>{setFind(e.target.value);setMost(12)}} placeholder="Search" aria-label="Search research"/></label>
      <ul className="plain">{rows.slice(0,most).map(r=><li key={r.id}><b>{r.title}</b><small>{day(r.observed_at)}</small></li>)}</ul>{!rows.length&&<p className="hint">Nothing matches that.</p>}{rows.length>most&&<button className="btn outline" onClick={()=>setMost(m=>m+24)}>Show more</button>}</section></div>
    {form&&<Sheet label="Add a link" onClose={()=>setForm(false)}><form className="sheet-pad form" onSubmit={async e=>{e.preventDefault();if(await onSave(v)){setV({url:'',title:'',notes:''});setForm(false)}}}><h2>Add a link</h2><p className="hint">Robin and Wren use your note when they come up with ideas.</p>
      <label>Link<input type="url" required placeholder="https://" value={v.url} onChange={e=>setV({...v,url:e.target.value})}/></label><label>Name<input required maxLength={300} value={v.title} onChange={e=>setV({...v,title:e.target.value})}/></label><label>What is good about it?<textarea rows="4" required maxLength={4000} value={v.notes} onChange={e=>setV({...v,notes:e.target.value})}/></label><button className="btn primary" disabled={!live||busy}>Save link</button></form></Sheet>}</>;
}

export function Calendar({onDecide}){
  const videos=useVideos(),{data,error,load}=videos,opener=useOpener(videos,onDecide),now=new Date(),[at,setAt]=useState(()=>new Date(now.getFullYear(),now.getMonth(),1));
  const list=(data?.episodes||[]).filter(e=>e.approval==='approved'),ready=list.filter(e=>e.station==='publish'),loose=ready.filter(e=>!e.post_day),planned=ready.filter(e=>e.post_day).sort((a,b)=>a.post_day.localeCompare(b.post_day));
  const events=useMemo(()=>{const m={};for(const e of planned)(m[e.post_day]=m[e.post_day]||[]).push([e,'plan']);for(const e of list)if(e.posted?.length){const k=iso(new Date(e.posted[0].created_at));(m[k]=m[k]||[]).push([e,'done'])}return m},[data]);
  const lead=(at.getDay()+6)%7,days=new Date(at.getFullYear(),at.getMonth()+1,0).getDate(),cells=Array.from({length:Math.ceil((lead+days)/7)*7},(_,i)=>i<lead||i>=lead+days?null:new Date(at.getFullYear(),at.getMonth(),i-lead+1)),step=n=>setAt(new Date(at.getFullYear(),at.getMonth()+n,1));
  return <><Head title="Calendar" sub="Plan which day each approved video goes out. You post them yourself."/>
    {!data?<Loading error={error}/>:<div className="cal-wrap"><section className="panel cal"><header><h2>{at.toLocaleDateString('en-GB',{month:'long',year:'numeric'})}</h2><div className="row"><button className="round" onClick={()=>step(-1)} aria-label="Month before"><ChevronLeft size={20}/></button><button className="round" onClick={()=>step(1)} aria-label="Month after"><ChevronRight size={20}/></button></div></header>
      <div className="cal-grid">{['Mon','Tue','Wed','Thu','Fri','Sat','Sun'].map(d=><span key={d} className="cal-day">{d}</span>)}{cells.map((d,i)=>{const k=d&&iso(d),here=events[k]||[];return <div key={i} className={'cal-cell'+(d?'':' out')+(k===iso(now)?' is-now':'')}>{d&&<b>{d.getDate()}</b>}{here.map(([e,t])=><button key={e.id+t} className={'cal-chip '+t} onClick={()=>opener.record(e.id)} aria-label={short(e.title)+(t==='done'?', posted':', planned')}>{t==='done'&&<Check size={13}/>}<span>{short(e.title)}</span></button>)}</div>})}</div></section>
      <section className="panel"><h2>Needs a day</h2>{loose.length?loose.map(e=><div className="cal-row" key={e.id}><button onClick={()=>opener.record(e.id)}><img src={poster(e)} alt=""/><b>{short(e.title)}</b></button><PostDay e={e} onChange={load}/></div>):<p className="hint">{ready.length?'Every approved video has a day.':'Approve a video and it will wait here for a day.'}</p>}
        {planned.length>0&&<><h2>Coming up</h2>{planned.map(e=><div className="cal-row" key={e.id}><button onClick={()=>opener.record(e.id)}><img src={poster(e)} alt=""/><b>{short(e.title)}</b></button><PostDay e={e} onChange={load}/></div>)}</>}</section></div>}{opener.view}</>;
}

const APPS={tiktok:'TikTok',instagram_reels:'Instagram',youtube_shorts:'YouTube'};
export function Results({state,go,onDecide}){
  const videos=useVideos(),{data,error}=videos,opener=useOpener(videos,onDecide),rows=(data?.episodes||[]).filter(e=>e.posted?.length).sort((a,b)=>total(b)-total(a)),views=rows.reduce((n,e)=>n+total(e),0),best=Math.max(1,...rows.map(total)),apps=Object.entries(APPS).map(([k,t])=>[t,rows.reduce((n,e)=>n+e.posted.filter(p=>p.platform===k).reduce((x,p)=>x+(p.views||0),0),0),rows.some(e=>e.posted.some(p=>p.platform===k)),rows.some(e=>e.posted.some(p=>p.platform===k&&p.views!=null))]).filter(a=>a[2]);
  const blank=rows.filter(e=>e.posted.some(p=>p.views==null)).length;
  return <><Head title="Results" sub="How your posted videos are doing."/>
    {!data?<Loading error={error}/>:!rows.length?<section className="panel"><Empty title="Nothing posted yet">Post an approved video, mark it as posted and add its views. Wren uses the numbers to write the next ones.</Empty><button className="btn primary" onClick={()=>go('workshop')}>See approved videos</button></section>:<>
      <div className="facts"><section className="panel"><b>{num(views)}</b><span>views in total</span></section><section className="panel"><b>{rows.length}</b><span>{rows.length===1?'video posted':'videos posted'}</span></section>{apps.map(([t,n,,known])=><section className="panel" key={t}><b>{known?num(n):'–'}</b><span>{known?'views on '+t:'no '+t+' views added yet'}</span></section>)}</div>
      <section className="panel"><h2>Best first</h2><ol className="ranks">{rows.map(e=><li key={e.id}><button onClick={()=>opener.record(e.id)}><img src={poster(e)} alt=""/><span><b>{short(e.title)}</b><Bar value={total(e)} max={best}/></span><strong>{e.posted.every(p=>p.views==null)?'Add views':num(total(e))}</strong></button></li>)}</ol>{blank>0&&<p className="hint">{blank===1?'One video has':blank+' videos have'} no views added yet. Open it and put in the number from the app.</p>}</section></>}
    <section className="panel milestones"><h2>Milestones</h2><p className="hint">These unlock from views the apps confirm themselves, so they stay locked until your accounts are connected.</p><div>{state.progression.audience.milestones.map(m=><span key={m.id} className={m.unlocked?'got':''}>{m.unlocked?<Award size={20}/>:<Lock size={18}/>}{goal(m)}</span>)}</div></section>{opener.view}</>;
}

export function Agents({state,onVisit}){
  const {data}=useVideos(),ranked=state.progression.workers,any=ranked.some(w=>w.xp>0),missions=state.missions||[];
  return <><Head title="Agents" sub={any?'Your team, best score first. Pick one to visit their room.':'Your team. Pick one to visit their room.'}/>
    <div className="agent-grid">{ranked.map(w=>{const i=ROOMS.findIndex(r=>r.key===w.name);if(i<0)return null;const r=ROOMS[i],desk=data?.desk?.[w.name],m=missions.find(x=>x.agent===w.name);
      return <button key={w.name} className="agent-card" style={{'--c':r.color}} onClick={()=>onVisit(i)}><span className="agent-pic">{face(w.name)&&<img src={face(w.name)} alt="" loading="lazy"/>}{any&&w.xp>0&&<em>{w.rank===1?'Top score':'Number '+w.rank}</em>}</span>
        <span className="agent-words"><b>{called(r)}</b><small>{r.name?r.job:r.title}</small><span className={desk||w.is_working?'live':'calm'}>{desk?desk.doing:w.is_working?'Working now':m?.blocker?m.blocker.replace(/\.$/,''):'On shift'}</span>
          <span className="agent-xp"><Ring part={(w.level_xp||0)/100} size={50}>{w.level}</Ring><span><b>{num(w.xp)} XP</b><small>{100-(w.level_xp||0)} to level {w.level+1}</small></span></span></span></button>})}</div></>;
}

export function Missions({state,go,onVisit}){
  const {data}=useVideos(),P=state.progression,next=P.next_objective,rows=state.missions||[],today=rows.find(m=>m.agent==='studio'),team=rows.filter(m=>m.agent!=='studio'),mine=moves(data),done=P.campaign.filter(q=>q.complete).length;
  const to={research:'research',production:'workshop',review:'workshop',publishing:'schedule',analytics:'analytics'};
  return <><Head title="Missions" sub="Finish real work to earn XP. Nothing counts until it is done."/>
    <div className="mission-top">{today&&<section className="panel today" style={{'--c':'#7cf29a'}}><Ring part={today.progress/today.target} size={104}>{today.progress}<small>of {today.target}</small></Ring><div><h2>Approve {today.target} videos today</h2><p>{today.target>5?'Reach ten for 50 extra XP.':mine.length?(mine.length===1?'One thing is':mine.length+' things are')+' waiting for you.':'Finished videos appear as the agents film them.'}</p><button className="btn primary" onClick={()=>go('workshop')}>Watch videos</button></div></section>}
      <section className="panel steps"><h2>Getting started<span>{done} of {P.campaign.length}</span></h2><ol>{P.campaign.map(q=><li key={q.id} className={q.complete?'done':q.id===next?.id?'now':''}><button onClick={()=>go(to[q.section]||'missions')}><i>{q.complete&&<Check size={15} strokeWidth={3}/>}</i><b>{goal(q)}</b>{!q.complete&&q.target>1&&<small>{q.progress??0} of {q.target}</small>}</button></li>)}</ol></section></div>
    <section className="panel"><h2>Team missions</h2><div className="team">{team.map(m=>{const i=ROOMS.findIndex(r=>r.key===m.agent);return <button key={m.agent} style={{'--c':colour(m.agent)}} onClick={()=>i>=0&&onVisit(i)}><Face who={m.agent}/><span><b>{m.label}</b><Bar value={m.progress} max={m.target}/><small>{m.blocker||m.progress+' of '+m.target+' done'}</small></span></button>})}</div></section></>;
}

export function Awards({state,go}){
  const rows=state.progression.achievements,got=rows.filter(r=>r.unlocked).length,to={research:'research',production:'workshop',review:'workshop',publishing:'schedule',analytics:'analytics'};
  return <><Head title="Awards" sub={got?got+' of '+rows.length+' won so far.':'Win these by finishing real work.'}/><div className="award-grid">{rows.map(m=><button key={m.id} className={'panel award'+(m.unlocked?' got':'')} onClick={()=>go(to[m.section]||'missions')}><Ring part={m.unlocked?1:(m.progress||0)/(m.target||1)} size={84}>{m.unlocked?<Award size={34}/>:<Lock size={26}/>}</Ring><b>{goal(m)}</b><small>{m.unlocked?'Won':m.progress==null?'Needs a connected account':num(m.progress)+' of '+num(m.target)}</small></button>)}</div></>;
}

const seen=s=>s==null?['off','Not connected yet']:s<120?['on','Connected']:['off','Last seen '+(s<5400?Math.round(s/60)+' minutes':s<172800?Math.round(s/3600)+' hours':Math.round(s/86400)+' days')+' ago'];
export function Backstage({live,state}){
  const [data,setData]=useState(null),[error,setError]=useState(''),[tab,setTab]=useState('jobs');
  const load=async()=>{try{const r=await fetch('/api/admin/health',{credentials:'same-origin'});if(!r.ok)throw Error((await r.json().catch(()=>({}))).detail||'This page is not answering.');setData(await r.json());setError('')}catch(e){setError(e.message)}};
  useEffect(()=>{if(!live)return;load();const t=setInterval(load,5000);return()=>clearInterval(t)},[live]);
  const away=state.capabilities?.pc_worker_last_seen_seconds!==undefined,pc=seen(state.capabilities?.pc_worker_last_seen_seconds),tone=s=>/fail|error|block|miss|unavail/.test(s||'')?'bad':/complete|ready|connected|configured|available|running|published|active/.test(s||'')&&!/not_|un/.test(s||'')?'good':'';
  const Row=({t,d,s})=><li><span><b>{t}</b>{d&&<small>{d}</small>}</span>{s&&<em className={tone(s)}>{sentence(s)}</em>}</li>;
  return <><Head title="Backstage" sub="The machinery: your PC, the jobs and what each part is doing."><button className="btn outline" onClick={load} disabled={!live}><RefreshCw size={17}/>Refresh</button></Head>
    <div className="facts"><section className={'panel pc '+pc[0]}><b>{pc[1]}</b><span>your PC, which does the filming</span></section>{data&&<><section className="panel"><b>{data.counts.render_running}</b><span>being filmed now</span></section><section className="panel"><b>{data.counts.episodes}</b><span>videos and ideas made</span></section><section className="panel"><b>{data.counts.active_workers}</b><span>agents on a job</span></section></>}</div>
    {error&&<p className="say" role="alert">{error}</p>}
    {data&&<><div className="chips" role="tablist">{[['jobs','Filming'],['team','Agents'],['tools',away?'Accounts':'Tools'],['log','Log']].map(([k,t])=><button key={k} role="tab" aria-selected={tab===k} onClick={()=>setTab(k)}>{t}</button>)}</div>
      <section className="panel"><ul className="rows">
        {tab==='jobs'&&<>{data.jobs.render.map((j,i)=><Row key={i} t={'Video '+j.episode_id} d={(j.quality==='preview'?'Quick preview':'Full quality')+(j.frames_total?', '+num(j.frames_rendered)+' of '+num(j.frames_total)+' frames':'')} s={j.status}/>)}{data.jobs.publishing.map((j,i)=><Row key={'p'+i} t={'Post video '+j.episode_id+' to '+sentence(j.platform)} s={j.status}/>)}{!data.jobs.render.length&&!data.jobs.publishing.length&&<li>No jobs yet.</li>}</>}
        {tab==='team'&&data.workers.map(w=><Row key={w.id} t={w.label} d={num(w.recorded_events)+' jobs recorded'+(w.error_or_blocked_events?', '+num(w.error_or_blocked_events)+' stopped':'')+(w.last_action?'. Last one: '+deed(w.last_action).toLowerCase():'')} s={w.status}/>)}
        {tab==='tools'&&[...(away?[]:data.tools),...data.providers].map(t=><Row key={t.id} t={t.label} d={t.detail} s={t.status}/>)}
        {tab==='log'&&data.recent_events.map(e=><Row key={e.id} t={deed(e.action)} d={sentence(e.agent)+', '+new Date(e.created_at).toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})} s={e.status}/>)}
      </ul></section></>}</>;
}

const EFFORTS=[['away','When I’m not using it','Stops within seconds when you touch the PC or play something full screen. Starts again once it has been left for five minutes.'],['gentle','Gently, any time','One camera with breaks between frames. Slower and cooler.'],['full','Flat out','Fastest. The PC will be busy and warm.'],['off','Stop for now','No filming or writing until you change this.']];
/** How hard the owner's PC is allowed to work. */
export function Effort(){
  const [on,setOn]=useState(null),[busy,setBusy]=useState(false),[note,setNote]=useState('');
  useEffect(()=>{fetch('/api/style',{credentials:'same-origin',cache:'no-store'}).then(r=>r.ok?r.json():Promise.reject()).then(s=>setOn(s.effort)).catch(()=>setNote('Could not load this. Check your connection.'))},[]);
  const pick=async k=>{setBusy(true);setNote('');try{const r=await fetch('/api/style',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({effort:k})});const j=await r.json();if(!r.ok)throw new Error(j.error||j.detail||'That did not work.');setOn(j.effort);setNote('Saved. Your PC picks this up within half a minute.')}catch(x){setNote(x.message)}finally{setBusy(false)}};
  return <section className="panel voice open"><h2>How hard your PC works</h2><div className="voice-pick" role="group" aria-label="How hard your PC works">{EFFORTS.map(([k,t,d])=><button key={k} disabled={busy||on==null} aria-pressed={on===k} onClick={()=>pick(k)}><b>{t}</b><small>{d}</small></button>)}</div>{note&&<p className="say" role="status">{note}</p>}</section>;
}

export function SettingsPage({live,go}){
  const [note,setNote]=useState('');
  return <><Head title="Settings"/><Effort/><section className="panel set"><div><h2>Picture sharpness</h2><p>The factory finds the sharpest picture your screen can run smoothly. Changed your screen or graphics card? Let it measure again.</p></div><button className="btn outline" onClick={()=>{try{Object.keys(localStorage).filter(k=>k.startsWith('storyline-sharpness')).forEach(k=>localStorage.removeItem(k));setNote('')}catch{setNote('Your browser blocked that. Try again outside private browsing.');return}location.reload()}}>Measure again</button>{note&&<p role="alert">{note}</p>}</section>
    <section className="panel set"><div><h2>What goes in the videos</h2><p>Approve characters and places, or visit an agent to tell them how to work.</p></div><div className="row"><button className="btn outline" onClick={()=>go('characters')}>Cast and sets</button><button className="btn outline" onClick={()=>go('agents')}>Agents</button></div></section>
    <section className="panel set"><div><h2>Connection</h2><p>{live?'Connected. Everything you see is live.':'Not connected, so this is the last saved picture. It reconnects by itself.'}</p></div>{!live&&<button className="btn outline" onClick={()=>location.reload()}>Reconnect</button>}</section></>;
}
