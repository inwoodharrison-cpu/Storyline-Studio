import React,{useEffect,useState,useRef} from 'react';
import {Archive,Download,Globe,RefreshCw,ScrollText} from 'lucide-react';
import './worldStory.css';

const labels={queued:'Ready to queue',queued_pc:'Waiting for PC pickup',waiting_worker:'PC offline',paused:'Filming paused',preview_ready:'Preview ready, full render pending',worker_update:'Worker update needed',missing_video:'Video missing',failed:'Failed',rejected:'Binned',unverified_quality:'Quality receipt unavailable',awaiting_approval:'Needs script approval',rendering:'Rendering',completed:'Full video ready'};
const label=s=>labels[s]||String(s||'Unknown').replaceAll('_',' ');
const count=n=>Number.isInteger(n)&&n>=0?n.toLocaleString('en-GB'):'—';
const finite=n=>typeof n==='number'&&Number.isFinite(n)&&n>=0;
const duration=n=>finite(n)?(n>=3600?Math.round(n/60)+' min':n>=60?Math.round(n/60)+' min '+Math.round(n%60)+' s':Math.round(n)+' s'):'—';
const bytes=n=>finite(n)?(n>=1024**3?(n/1024**3).toFixed(1)+' GB':n>=1024**2?(n/1024**2).toFixed(1)+' MB':n>=1024?(n/1024).toFixed(1)+' KB':n+' B'):'—';
const mark=n=>finite(n)?n.toLocaleString('en-GB',{maximumFractionDigits:2}):'—';
const when=v=>{if(!v)return 'Time unavailable';const t=new Date(v);return Number.isFinite(+t)?t.toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}):'Time unavailable'};

async function request(path,opts={}){
  const r=await fetch(path,{credentials:'same-origin',cache:'no-store',headers:{Accept:'application/json',...(opts.body?{'Content-Type':'application/json'}:{})},...opts});
  if(!r.ok)throw Error('Studio returned '+r.status+'. Please try again.');
  return r.json();
}
const valid=d=>d&&typeof d.enabled==='boolean'&&['world','clay'].includes(d.format)&&typeof d.ready==='boolean'&&Array.isArray(d.recent)&&d.worker&&Array.isArray(d.blockers);
export default function WorldStoryPanel({onRead}){
  const [data,setData]=useState(null),[error,setError]=useState(''),[busy,setBusy]=useState(false);
  const [targetDraft,setTargetDraft]=useState(''),[manifest,setManifest]=useState(null),[backupError,setBackupError]=useState(''),[backupBusy,setBackupBusy]=useState(false);
  const backupController=useRef(null);
  const generation=useRef(0),alive=useRef(false),saving=useRef(false),controller=useRef(null);
  const load=async()=>{
    if(saving.current)return;
    controller.current?.abort();
    const signalController=new AbortController();controller.current=signalController;
    const n=++generation.current;
    try{
      const d=await request('/api/world-story/status',{signal:signalController.signal});
      if(!valid(d))throw Error('Studio returned an invalid status.');
      if(alive.current&&n===generation.current){setData(d);setError('')}
    }catch(e){if(alive.current&&n===generation.current&&e.name!=='AbortError')setError(e.message||'Could not connect to the studio.')}
  };
  useEffect(()=>{alive.current=true;load();const timer=setInterval(load,8000);
    return()=>{alive.current=false;generation.current++;clearInterval(timer);controller.current?.abort();backupController.current?.abort()}},[]);
  const settings=async values=>{
    if(saving.current||error||!data)return;
    saving.current=true;setBusy(true);controller.current?.abort();generation.current++;
    try{
      await request('/api/world-story/settings',{method:'POST',body:JSON.stringify(values)});
      saving.current=false;await load();if(alive.current&&Object.hasOwn(values,'target'))setTargetDraft('');
    }catch(e){if(alive.current)setError(e.message||'Could not save production settings.')}
    finally{saving.current=false;if(alive.current)setBusy(false)}
  };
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
  const worker=data?.worker, daily=data?.daily, batch=data?.batch, history=data?.writer_history;
  const target=daily?.target;
  const targetKnown=Number.isInteger(target)&&target>=5&&target<=10;
  const draft=targetDraft||String(target||'');
  const progress=targetKnown&&Number.isInteger(daily.approved)&&daily.approved>=0?Math.min(daily.approved,target):null;

  return <div className="ws-page">
    <header className="page-head"><div><h1>World Story</h1><p>Rule-based cinematic episodes, separate from the clay studio and Smack Ops.</p></div>
      <button className="btn outline" onClick={load} disabled={busy}><RefreshCw size={17}/> Refresh</button></header>
    {error&&<p className="ws-error" role="alert">{error} {data?'Last reported information below; controls are paused.':''}</p>}
    {!data&&!error&&<section className="panel" role="status">Checking the production line…</section>}
    {data&&<>
      <section className="panel ws-control"><div><div className="ws-kicker"><Globe size={16}/> PRODUCTION FORMAT</div><h2>{data.format==='world'?'World Story':'Original clay'}</h2>
        <p>{data.enabled?'New production uses World Story. Existing episodes retain their own format.':'World Story is disabled. New production uses the original clay format.'}</p>
        <span className={'ws-state '+(available&&data.ready?'ready':'')}>{!available?'Status unavailable':data.ready?'Production ready':'Not ready'}</span></div>
        <div className="ws-switch"><button type="button" className="btn primary" role="switch" aria-checked={data.enabled} disabled={!available||busy} onClick={()=>settings({enabled:!data.enabled})}>{busy?'Saving…':data.enabled?'Switch to clay':'Enable World Story'}</button>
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
            <label htmlFor="ws-target">Daily approved-video target</label><select id="ws-target" value={draft} onChange={e=>setTargetDraft(e.target.value)} disabled={!available||busy}>{[5,6,7,8,9,10].map(n=><option key={n} value={n}>{n} videos</option>)}</select>
            <button className="btn primary" disabled={!available||busy||Number(draft)===target}>Save target</button>
          </form>}
        </>:<p className="muted">Daily batch records have not been reported by this studio yet.</p>}
        {batch&&<div className="ws-batch"><h3>Current batch</h3><div className="ws-summary-line"><span>Batch status <b>{!available?'Unknown':batch.running===true?'Running':batch.running===false?'Not running':'Unknown'}</b></span><span>Requested <b>{count(batch.requested)}</b></span><span>Target <b>{count(batch.target)}</b></span><span>Remaining <b>{count(batch.remaining)}</b></span></div></div>}
      </section>
      <section className="panel"><h2>Production line</h2><p className="muted">Current World Story records. Counts from the studio, not estimates.</p>
        <div className="ws-metrics">{[['Queued scripts',data.queued_scripts],['Needs approval',data.awaiting_approval],['In render',data.in_render],['Full videos',data.completed],['Awaiting final review',data.awaiting_video_review],['Paused',data.paused],['Failed',data.failed],['Missing files',data.missing_artifacts]].map(([name,value])=><div key={name}><strong>{count(value)}</strong><span>{name}</span></div>)}</div>
        <div className="ws-workers">{[['PC worker',worker.online],['Writer',worker.writer],['Renderer',worker.renderer],['Wardrobe / studio set renderer',worker.wardrobe]].map(([name,v])=><span key={name}><i className={available&&v===true?'ready':''}/>{name} · {!available?'Unknown':v===true?'Ready':v===false?'Not ready':'Unknown'}</span>)}</div>
        {data.blockers.length>0&&<div className="ws-blockers"><h3>What is blocking production</h3><ul>{data.blockers.map((s,i)=><li key={i}>{String(s)}</li>)}</ul></div>}
      </section>
      <section className="panel ws-writer"><div className="ws-section-head"><div><div className="ws-kicker">QUALITY CONTROL</div><h2>Writer review history</h2></div></div>
        <p className="muted">Internal marks for coherence, visual coverage and payoff, not predicted views or publishing results.</p>
        {!Array.isArray(history)?<p className="muted">Candidate history is not available on this studio yet.</p>:history.length===0?<p className="muted">No candidate reviews recorded yet.</p>:<ul className="ws-history">{history.map((h,i)=><li key={String(h.at)+'-'+i}>
          <div className="ws-section-head"><div><small className="ws-format">{label(h.status)}</small><h3>{h.title||'Untitled candidate'}</h3></div><small>{when(h.at)}</small></div>
          {h.scores?<div className="ws-scores">{[['Coherence',h.scores.coherence],['Visual coverage',h.scores.visual_coverage],['Payoff',h.scores.payoff]].map(([name,value])=><div key={name}><span>{name}</span><b>{mark(value)}</b></div>)}</div>:<p className="muted">No review scores recorded.</p>}
          {h.reason&&<p className="ws-reason">{String(h.reason)}</p>}
        </li>)}</ul>}
      </section>
      <section className="panel"><h2>Recent World Story episodes</h2><p className="muted">Read each script in the original editor to inspect the scenes and decide whether to film it.</p>
        {data.recent.length===0?<p className="muted">No World Story records yet.</p>:<ul className="ws-episodes">{data.recent.map(e=><li key={e.episode_id}><div><small className="ws-format">WORLD STORY · {label(e.status)}</small><h3>{e.title||'Untitled episode'}</h3>
          <small>{count(e.shots)} shots · {count(e.words)} words · {e.render_available?'Render available':'No render yet'}</small>
          <small>{e.script_approved?'Script approved':'Script approval pending'}</small></div>
          <button className="btn outline" onClick={()=>onRead(e.episode_id)} disabled={!Number.isInteger(Number(e.episode_id))}><ScrollText size={16}/>Read script</button></li>)}</ul>}
      </section>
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
