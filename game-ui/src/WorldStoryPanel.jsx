import ProductionHealth from './ProductionHealth.jsx';
import React,{useEffect,useState,useRef} from 'react';
import {Archive,Download,Globe,RefreshCw,ScrollText,Film,Search} from 'lucide-react';
import './worldStory.css';

const labels={queued:'Ready to queue',queued_pc:'Waiting for PC pickup',waiting_worker:'PC offline',paused:'Filming paused',preview_ready:'Preview ready, full render pending',worker_update:'Worker update needed',missing_video:'Video missing',failed:'Failed',interrupted:'Interrupted',rejected:'Binned',unverified_quality:'Quality receipt unavailable',awaiting_approval:'Needs script approval',rendering:'Rendering',completed:'Full video ready'};
const label=s=>labels[s]||String(s||'Unknown').replaceAll('_',' ');
const count=n=>Number.isInteger(n)&&n>=0?n.toLocaleString('en-GB'):'—';
const finite=n=>typeof n==='number'&&Number.isFinite(n)&&n>=0;
const duration=n=>finite(n)?(n>=3600?Math.round(n/60)+' min':n>=60?Math.round(n/60)+' min '+Math.round(n%60)+' s':Math.round(n)+' s'):'—';
const bytes=n=>finite(n)?(n>=1024**3?(n/1024**3).toFixed(1)+' GB':n>=1024**2?(n/1024**2).toFixed(1)+' MB':n>=1024?(n/1024).toFixed(1)+' KB':n+' B'):'—';
const mark=n=>finite(n)?n.toLocaleString('en-GB',{maximumFractionDigits:2}):'—';
const when=v=>{if(!v)return 'Time unavailable';const t=new Date(v);return Number.isFinite(+t)?t.toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}):'Time unavailable'};

const episodeFilter=(e,k)=>{
  const state=e.status,final=e.video_approved===true||e.final_approved===true;
  if(k==='all')return true;
  if(k==='queue')return ['queued','queued_pc','waiting_worker','preview_ready','worker_update'].includes(state);
  if(k==='script')return state==='awaiting_approval';
  if(k==='render')return ['rendering','paused'].includes(state);
  if(k==='review')return state==='completed'&&(e.video_approved===false||e.final_approved===false);
  if(k==='approved')return state==='completed'&&final;
  if(k==='failures')return ['failed','interrupted','missing_video','unverified_quality'].includes(state);
  return false;
};
const filters=[['all','All'],['queue','Queued'],['script','Script approval'],['render','In progress'],['review','Final review'],['approved','Approved'],['failures','Issues']];
const validId=id=>Number.isSafeInteger(Number(id))&&Number(id)>0;
async function request(path,opts={}){
  const r=await fetch(path,{credentials:'same-origin',cache:'no-store',headers:{Accept:'application/json',...(opts.body?{'Content-Type':'application/json'}:{})},...opts});
  const j=await r.json().catch(()=>null);
  if(!r.ok)throw Error(typeof j?.detail==='string'?j.detail:typeof j?.error==='string'?j.error:'Studio returned '+r.status+'. Please try again.');
  if(!j)throw Error('Studio returned no data.');
  return j;
}
const valid=d=>d&&typeof d.enabled==='boolean'&&['world','clay'].includes(d.format)&&typeof d.ready==='boolean'&&Array.isArray(d.recent)&&d.worker&&Array.isArray(d.blockers);
export default function WorldStoryPanel({onRead,onReview=onRead}){
  const [data,setData]=useState(null),[error,setError]=useState(''),[busy,setBusy]=useState(false);
  const [episodes,setEpisodes]=useState(null),[episodeError,setEpisodeError]=useState(''),[filter,setFilter]=useState('all'),[search,setSearch]=useState(''),[visible,setVisible]=useState(40);
  const [briefs,setBriefs]=useState(null),[briefError,setBriefError]=useState(''),[brief,setBrief]=useState(''),[action,setAction]=useState(''),[actionNote,setActionNote]=useState(''),[actionError,setActionError]=useState(''),[noticeScope,setNoticeScope]=useState('');
  const requestId=useRef(null),mutating=useRef(false);
  const [targetDraft,setTargetDraft]=useState(''),[manifest,setManifest]=useState(null),[backupError,setBackupError]=useState(''),[backupBusy,setBackupBusy]=useState(false);
  const backupController=useRef(null);
  const generation=useRef(0),alive=useRef(false),saving=useRef(false),controller=useRef(null);
  const load=async()=>{
    if(saving.current||mutating.current)return;
    controller.current?.abort();
    const signalController=new AbortController();controller.current=signalController;
    const n=++generation.current;
    try{
      // These are separate reads: optional feature failures must not hide
      // the verified production status from older deployed builds.
      const [statusResult,epsResult,briefResult]=await Promise.allSettled([
        request('/api/world-story/status',{signal:signalController.signal}),
        request('/api/world-story/episodes',{signal:signalController.signal}),
        request('/api/world-story/briefs',{signal:signalController.signal})]);
      if(!alive.current||n!==generation.current)return;
      if(statusResult.status==='fulfilled'&&valid(statusResult.value)){setData(statusResult.value);setError('')}
      else setError(statusResult.reason?.message||'Studio returned an invalid status.');
      if(epsResult.status==='fulfilled'&&Array.isArray(epsResult.value.episodes)){setEpisodes(epsResult.value.episodes);setEpisodeError('')}
      else setEpisodeError(epsResult.reason?.message||'Episode accountability is unavailable.');
      if(briefResult.status==='fulfilled'&&Array.isArray(briefResult.value.briefs)){setBriefs(briefResult.value);setBriefError('')}
      else setBriefError(briefResult.reason?.message||'Owner brief queue is unavailable.');
    }catch(e){if(alive.current&&n===generation.current&&e.name!=='AbortError')setError(e.message||'Could not connect to the studio.')}
  };
  useEffect(()=>{alive.current=true;load();const timer=setInterval(load,8000);
    return()=>{alive.current=false;generation.current++;clearInterval(timer);controller.current?.abort();backupController.current?.abort()}},[]);
  const settings=async values=>{
    if(saving.current||mutating.current||error||!data)return;
    saving.current=true;setBusy(true);controller.current?.abort();generation.current++;
    try{
      await request('/api/world-story/settings',{method:'POST',body:JSON.stringify(values)});
      saving.current=false;await load();if(alive.current&&Object.hasOwn(values,'target'))setTargetDraft('');
    }catch(e){if(alive.current)setError(e.message||'Could not save production settings.')}
    finally{saving.current=false;if(alive.current)setBusy(false)}
  };
  const perform=async(key,path,body,success)=>{
    if(mutating.current||saving.current||error)return;
    mutating.current=true;setAction(key);setNoticeScope(key.startsWith('render:')?'episode':'brief');setActionNote('');setActionError('');
    controller.current?.abort();generation.current++;
    try{
      const result=await request(path,{method:'POST',body:JSON.stringify(body||{})});
      if(alive.current){success?.(result);setActionNote(typeof result.say==='string'?result.say:'Request accepted. The displayed record will refresh.')}
    }catch(e){if(alive.current)setActionError(e.message||'Request failed. No success was confirmed; refresh before retrying.')}
    finally{mutating.current=false;if(alive.current){setAction('');await load()}}
  };
  const submitBrief=e=>{
    e.preventDefault();if(!brief.trim()||brief.length>1200||briefError)return;
    requestId.current||=globalThis.crypto?.randomUUID?.()||null;
    perform('brief','/api/world-story/brief',{text:brief.trim(),...(requestId.current?{request_id:requestId.current}:{})},()=>{setBrief('');requestId.current=null});
  };
  const changeBrief=e=>{setBrief(e.target.value);requestId.current=null};
  const checkBackup=async()=>{
    backupController.current?.abort();
    const c=new AbortController();backupController.current=c;
    setBackupBusy(true);setBackupError('');setManifest(null);
    try{
      const m=await request('/api/backup/manifest',{signal:c.signal});
      if(!m||!Number.isInteger(m.episodes)||!Number.isInteger(m.rendered_videos)||typeof m.backup_scope!=='string')throw Error('Backup manifest unavailable.');
      if(alive.current)setManifest(m);
    }catch(e){if(alive.current&&e.name!=='AbortError')setBackupError(e.message||'Could not check backup.')}
    finally{if(alive.current&&!c.signal.aborted)setBackupBusy(false)}
  };
  const available=data&&!error;
  const listed=episodes||data?.recent||[],query=search.trim().toLocaleLowerCase('en-GB');
  const matched=listed.filter(e=>episodeFilter(e,filter)&&(!query||String(e.title||'').toLocaleLowerCase('en-GB').includes(query)||String(e.episode_id).includes(query)));
  const actionsLocked=!available||busy||!!action;

  const worker=data?.worker, daily=data?.daily, batch=data?.batch, history=data?.writer_history;
  const target=daily?.target;
  const targetKnown=Number.isInteger(target)&&target>=5&&target<=10;
  const draft=targetDraft||String(target||'');
  const progress=targetKnown&&Number.isInteger(daily.approved)&&daily.approved>=0?Math.min(daily.approved,target):null;

  return <div className="ws-page">
    <header className="page-head"><div><h1>World Story</h1><p>Rule-based cinematic episodes, separate from the clay studio and Smack Ops.</p></div>
      <button className="btn outline" onClick={load} disabled={busy||!!action}><RefreshCw size={17}/> Refresh</button></header>
    {error&&<p className="ws-error" role="alert">{error} {data?'Last reported information below; controls are paused.':''}</p>}
    {!data&&!error&&<section className="panel" role="status">Checking the production line…</section>}
    {data&&<>
      <section className="panel ws-control"><div><div className="ws-kicker"><Globe size={16}/> PRODUCTION FORMAT</div><h2>{data.format==='world'?'World Story':'Original clay'}</h2>
        <p>{data.enabled?'New production uses World Story. Existing episodes retain their own format.':'World Story is disabled. New production uses the original clay format.'}</p>
        <span className={'ws-state '+(available&&data.ready?'ready':'')}>{!available?'Status unavailable':data.ready?'Production ready':'Not ready'}</span></div>
        <div className="ws-switch"><button type="button" className="btn primary" role="switch" aria-checked={data.enabled} disabled={actionsLocked} onClick={()=>settings({enabled:!data.enabled})}>{busy?'Saving…':data.enabled?'Switch to clay':'Enable World Story'}</button>
          <small>Scripts must be approved individually before filming. Nothing is posted automatically.</small></div>
      </section>
      <section className="panel ws-daily">
        <div className="ws-section-head"><div><div className="ws-kicker">DAILY PRODUCTION</div><h2>{daily?.date||'Today'}</h2></div>
          {daily&&typeof daily.goal_met==='boolean'&&<span className={'ws-state '+(available&&daily.goal_met?'ready':'')}>{!available?'Last report':daily.goal_met?'Goal met':'Working towards goal'}</span>}</div>
        {daily?<><p className="muted">Goal: final videos approved today. Scripts and renders alone do not count.</p>
          {progress!==null&&<div className="ws-progress"><b>{count(daily.approved)} / {count(target)} final videos approved</b><progress aria-label="Approved final videos today" value={progress} max={target}/><small>{count(daily.remaining)} remaining</small></div>}
          <div className="ws-metrics">{[['Scripts written',daily.scripted],['Full films',daily.filmed],['Final videos approved',daily.approved],['Rejected',daily.rejected]].map(([name,value])=><div key={name}><strong>{count(value)}</strong><span>{name}</span></div>)}</div>
          <div className="ws-summary-line"><span>Render time <b>{duration(daily.render_seconds)}</b></span><span>Video duration <b>{duration(daily.video_seconds)}</b></span></div>
          {targetKnown&&<form className="ws-target" onSubmit={e=>{e.preventDefault();const n=Number(draft);if(Number.isInteger(n)&&n>=5&&n<=10&&n!==target)settings({target:n})}}>
            <label htmlFor="ws-target">Daily approved-video target</label><select id="ws-target" value={draft} onChange={e=>setTargetDraft(e.target.value)} disabled={actionsLocked}>{[5,6,7,8,9,10].map(n=><option key={n} value={n}>{n} videos</option>)}</select>
            <button className="btn primary" disabled={actionsLocked||Number(draft)===target}>Save target</button>
          </form>}
        </>:<p className="muted">Daily batch records have not been reported by this studio yet.</p>}
        {batch&&<div className="ws-batch"><h3>Current batch</h3><div className="ws-summary-line"><span>Batch status <b>{!available?'Unknown':batch.running===true?'Running':batch.running===false?'Not running':'Unknown'}</b></span><span>Requested <b>{count(batch.requested)}</b></span><span>Target <b>{count(batch.target)}</b></span><span>Remaining <b>{count(batch.remaining)}</b></span></div></div>}
      </section>
      <section className="panel"><h2>Production line</h2><p className="muted">Current World Story records. Counts from the studio, not estimates.</p>
        <div className="ws-metrics">{[['Queued scripts',data.queued_scripts],['Needs approval',data.awaiting_approval],['In render',data.in_render],['Full videos',data.completed],['Awaiting final review',data.awaiting_video_review],['Paused',data.paused],['Failed',data.failed],['Interrupted',data.interrupted],['Missing files',data.missing_artifacts]].map(([name,value])=><div key={name}><strong>{count(value)}</strong><span>{name}</span></div>)}</div>
        <div className="ws-workers">{[['PC worker',worker.online],['Writer',worker.writer],['Renderer',worker.renderer],['Wardrobe / studio set renderer',worker.wardrobe],['Owner brief writer',worker.briefs],['Ten-idea shortlist',worker.topics]].map(([name,v])=><span key={name}><i className={available&&v===true?'ready':''}/>{name} · {!available?'Unknown':v===true?'Ready':v===false?'Not ready':'Unknown'}</span>)}</div>
        {data.blockers.length>0&&<div className="ws-blockers"><h3>What is blocking production</h3><ul>{data.blockers.map((s,i)=><li key={i}>{String(s)}</li>)}</ul></div>}
      </section>
      <section className="panel ws-research"><div className="ws-section-head"><div><div className="ws-kicker">RESEARCH EVIDENCE</div><h2>What the writer is learning from</h2></div><span className={'ws-state '+(available&&data.research?.status==='fresh_receipts'?'ready':'')}>{data.research?.status==='fresh_receipts'?'Fresh metadata':'No fresh receipts'}</span></div>
        <p className="muted">Public source metadata observed within the last {data.research?.freshness_hours||72} hours. Topic counts are creative inspiration, not views or viral predictions.</p>
        {data.research&&<><div className="ws-metrics">{[['Unique videos',data.research.fresh_unique_videos],['Official metadata',data.research.sources?.official_metadata],['PC-observed metadata',data.research.sources?.pc_observed_metadata],['Stale receipts',data.research.stale_receipts]].map(([k,v])=><div key={k}><strong>{count(v)}</strong><span>{k}</span></div>)}</div>
        {data.research.categories?.length?<ul className="ws-history">{data.research.categories.map(x=><li key={x.category}><div className="ws-section-head"><span>{x.category}</span><b>{count(x.matching_receipts)}</b></div></li>)}</ul>:<p className="muted">No qualifying topics; the writer uses original ideas without claiming trend research.</p>}</>}
      </section>
      <section className="panel ws-topics"><div className="ws-section-head"><div><div className="ws-kicker">PHASE 1 · ORIGINAL IDEAS</div><h2>Writer's ten-idea shortlist</h2></div><span className={'ws-state '+(available&&data.topics?.length===10?'ready':'')}>{data.topics?.length===10?'10 actual ideas':'Awaiting writer'}</span></div>
        <p className="muted">The local writer selects an original concept using creativity, visual consequences and story payoff. Selection is advisory, not verified audience data. Your script approval still comes before filming.</p>
        {data.topic_receipt?.selection_reason&&<p className="hint">Selected because: {data.topic_receipt.selection_reason}</p>}
        {data.topics?.length?<ul className="ws-history">{data.topics.map((t,i)=><li key={i}><div className="ws-section-head"><div><small className="ws-format">{t.selected?'Selected by writer':'Candidate '+(i+1)}</small><h3>{t.title}</h3></div>{!t.selected&&<button className="btn outline" disabled={actionsLocked||!!briefError} onClick={()=>{setBrief([t.title,t.rule,'Narrator: '+t.exception,'Climax: '+t.climax].join('\n').slice(0,1200));requestId.current=null;document.getElementById('ws-brief-text')?.scrollIntoView({block:'center',behavior:'smooth'})}}>Use as brief</button>}</div>
        <p>{t.rule}</p><small>Narrator: {t.exception}</small><p className="muted">Climax: {t.climax}</p><small>Hook: {t.hook}</small></li>)}</ul>:<p className="muted">No validated shortlist received yet. The updated PC writer will create it from original ideas.</p>}
      </section>
      <section className="panel ws-writer"><div className="ws-section-head"><div><div className="ws-kicker">QUALITY CONTROL</div><h2>Writer review history</h2></div></div>
        <p className="muted">Internal marks for coherence, visual coverage and payoff, not predicted views or publishing results.</p>
        {!Array.isArray(history)?<p className="muted">Candidate history is not available on this studio yet.</p>:history.length===0?<p className="muted">No candidate reviews recorded yet.</p>:<ul className="ws-history">{history.map((h,i)=><li key={String(h.at)+'-'+i}>
          <div className="ws-section-head"><div><small className="ws-format">{label(h.status)}</small><h3>{h.title||'Untitled candidate'}</h3></div><small>{when(h.at)}</small></div>
          {h.scores?<div className="ws-scores">{[['Coherence',h.scores.coherence],['Visual coverage',h.scores.visual_coverage],['Payoff',h.scores.payoff],['Brief alignment',h.scores.brief_alignment]].filter(([,v])=>finite(v)).map(([name,value])=><div key={name}><span>{name}</span><b>{mark(value)}</b></div>)}</div>:<p className="muted">No review scores recorded.</p>}
          {h.reason&&<p className="ws-reason">{String(h.reason)}</p>}
        </li>)}</ul>}
      </section>
      <section className="panel ws-accountability"><h2>Episode accountability</h2><p className="muted">Find an episode by title or ID and see its actual production stage. Approval and publishing remain separate.</p>
        {episodeError&&<p className="ws-error" role="alert">{episodeError} {episodes?'Last reported episode records shown.':'Only recent status records are available.'}</p>}
        {!episodes&&!episodeError&&<p role="status">Loading all episode records…</p>}
        <label className="ws-search"><Search size={18}/><input value={search} onChange={e=>{setSearch(e.target.value);setVisible(40)}} placeholder="Search title or episode ID" aria-label="Search World Story episodes"/></label>
        <div className="ws-filters" aria-label="Filter episode stage">{filters.map(([k,title])=><button className={'btn outline'+(filter===k?' ws-selected':'')} key={k} aria-pressed={filter===k} onClick={()=>{setFilter(k);setVisible(40)}}>{title} <b>{count(listed.filter(e=>episodeFilter(e,k)).length)}</b></button>)}</div>
        <p className="muted">{matched.length} matching of {listed.length} {episodes?'reported':'recent'} episodes · {Math.min(visible,matched.length)} shown</p>
        {noticeScope==='episode'&&actionNote&&<p className="ws-notice" role="status">{actionNote}</p>}{noticeScope==='episode'&&actionError&&<p className="ws-error" role="alert">{actionError}</p>}
        {matched.length===0?<p className="muted">{listed.length?'No records match this filter.':'No World Story records reported yet.'}</p>:<ul className="ws-episodes">{matched.slice(0,visible).map(e=>{
          const final=e.video_approved===true||e.final_approved===true,pending=e.video_approved===false||e.final_approved===false;
          return <li key={e.episode_id}><div><small className="ws-format">WORLD STORY · #{e.episode_id} · {e.status==='completed'&&final?'Final approved':e.status==='completed'&&pending?'Awaiting final review':label(e.status)}</small><h3>{e.title||'Untitled episode'}</h3>
          <small>{count(e.shots)} shots · {count(e.words)} words · {e.render_available?'Render available':'No render yet'}{e.render_quality?' · '+e.render_quality:''}</small>
          <small>{e.script_approved===true?'Script approved':e.script_approved===false?'Script approval pending':'Script approval unknown'}</small>
          {e.reason&&<small className="ws-reason">{String(e.reason)}</small>}{e.error&&<small className="ws-reason">{String(e.error)}</small>}</div>
          <div className="ws-item-actions"><button className="btn outline" onClick={()=>onRead(e.episode_id)} disabled={!validId(e.episode_id)}><ScrollText size={16}/>Read script</button>
          {e.render_available&&<button className="btn primary" onClick={()=>onReview(e.episode_id)} disabled={!validId(e.episode_id)}><Film size={16}/>{final?'Watch video':'Review video'}</button>}
          {e.script_approved===true&&(e.retryable===true||(e.retryable==null&&e.status==='failed'))&&<button className="btn outline" disabled={actionsLocked||!!episodeError||!validId(e.episode_id)} onClick={()=>perform('render:'+e.episode_id,'/api/world-story/'+e.episode_id+'/retry',{})}>{action==='render:'+e.episode_id?'Requesting…':'Retry render'}</button>}</div></li>})}</ul>}
        {visible<matched.length&&<button className="btn outline" onClick={()=>setVisible(n=>n+40)}>Show more episodes</button>}
      </section>
      <section className="panel ws-brief"><div className="ws-section-head"><div><div className="ws-kicker"><ScrollText size={16}/> OWNER INPUT</div><h2>Creative brief queue</h2></div></div>
        <p className="muted">Give the writer an idea, rule or premise. A brief requests a script only. Your script approval is still required before filming.</p>
        {worker?.online&&worker?.briefs===false&&<p className="ws-note">Your older PC worker can still film existing scripts. Install the latest worker to process queued owner briefs.</p>}
        {briefError&&<p className="ws-error" role="alert">{briefError} {briefs?'Last reported briefs shown.':''}</p>}
        {!briefs&&!briefError&&<p role="status">Loading brief queue…</p>}
        {noticeScope==='brief'&&actionNote&&<p className="ws-notice" role="status">{actionNote}</p>}{noticeScope==='brief'&&actionError&&<p className="ws-error" role="alert">{actionError}</p>}
        {briefs&&<><form className="ws-brief-form" onSubmit={submitBrief}><label htmlFor="ws-brief-text">Your creative brief</label><textarea id="ws-brief-text" rows={4} maxLength={1200} value={brief} onChange={changeBrief} placeholder="e.g. A delivery driver discovers every doorbell changes the time of day. Keep the story funny and make the final twist clear." disabled={actionsLocked||!!briefError}/>
          <div className="ws-section-head"><small>{brief.length} / 1,200 characters</small><button className="btn primary" disabled={actionsLocked||!!briefError||!brief.trim()}>{action==='brief'?'Queuing…':'Queue script brief'}</button></div></form>
          <div className="ws-summary-line">{['queued','writing','complete','failed'].map(k=><span key={k}>{label(k)} <b>{count(briefs.counts?.[k])}</b></span>)}</div>
          {briefs.briefs.length===0?<p className="muted">No owner briefs recorded yet.</p>:<ul className="ws-episodes">{briefs.briefs.map(b=><li key={b.id}><div><small className="ws-format">{label(b.state)} · {when(b.created_at)}</small><p className="ws-brief-text">{b.text}</p><small>{count(b.attempts)} writer attempts</small>{b.error&&<small className="ws-reason">{String(b.error)}</small>}</div>
            <div className="ws-item-actions">{validId(b.episode_id)&&<button className="btn outline" onClick={()=>onRead(b.episode_id)}><ScrollText size={16}/>Read script</button>}
            {b.state==='failed'&&<button className="btn outline" disabled={actionsLocked||!!briefError} onClick={()=>perform('brief:'+b.id,'/api/world-story/briefs/'+encodeURIComponent(b.id)+'/retry',{})}>{action==='brief:'+b.id?'Requesting…':'Retry brief'}</button>}
            {['queued','failed'].includes(b.state)&&<button className="btn outline" disabled={actionsLocked||!!briefError} onClick={()=>perform('cancel:'+b.id,'/api/world-story/briefs/'+encodeURIComponent(b.id)+'/cancel',{})}>{action==='cancel:'+b.id?'Cancelling…':'Cancel brief'}</button>}</div></li>)}</ul>}</>}
      </section>
      <ProductionHealth live={available}/>
      <section className="panel ws-backup"><div className="ws-section-head"><div><div className="ws-kicker"><Archive size={16}/> STUDIO DATA</div><h2>Backup your studio</h2></div><button className="btn outline" onClick={checkBackup} disabled={backupBusy}>{backupBusy?'Checking…':manifest?'Refresh manifest':'Check backup'}</button></div>
        <p className="muted">Download an owner-only data snapshot and manifest. Video files stay in the existing storage; they are not included in the ZIP.</p>
        {backupError&&<p className="ws-error" role="alert">{backupError}</p>}
        {manifest&&<><div className="ws-metrics">{[['Episodes',manifest.episodes],['Rendered video records',manifest.rendered_videos],['Missing videos',manifest.missing_videos]].map(([name,value])=><div key={name}><strong>{count(value)}</strong><span>{name}</span></div>)}<div><strong>{bytes(manifest.video_bytes)}</strong><span>Stored video bytes</span></div></div>
          <p className="muted">{manifest.backup_scope}</p>
          <a className="btn primary ws-download" href="/api/backup/export" download><Download size={17}/> Download data backup ZIP</a></>}
      </section>
    </>}
  </div>
}
