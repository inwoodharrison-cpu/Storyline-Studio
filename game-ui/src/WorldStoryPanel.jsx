import React,{useEffect,useState,useRef} from 'react';
import {Globe,RefreshCw,ScrollText} from 'lucide-react';
import './worldStory.css';

const labels={queued:'Queued',awaiting_approval:'Needs script approval',rendering:'Rendering',completed:'Complete'};
const label=s=>labels[s]||String(s||'Unknown').replaceAll('_',' ');
const count=n=>Number.isInteger(n)&&n>=0?n.toLocaleString('en-GB'):'—';
async function request(path,opts={}){
  const r=await fetch(path,{credentials:'same-origin',cache:'no-store',headers:{Accept:'application/json',...(opts.body?{'Content-Type':'application/json'}:{})},...opts});
  if(!r.ok)throw Error('Studio returned '+r.status+'. Please try again.');
  return r.json();
}
const valid=d=>d&&typeof d.enabled==='boolean'&&['world','clay'].includes(d.format)&&typeof d.ready==='boolean'&&Array.isArray(d.recent)&&d.worker&&Array.isArray(d.blockers);
export default function WorldStoryPanel({onRead}){
  const [data,setData]=useState(null),[error,setError]=useState(''),[busy,setBusy]=useState(false);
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
    return()=>{alive.current=false;generation.current++;clearInterval(timer);controller.current?.abort()}},[]);
  const toggle=async enabled=>{
    if(saving.current||error||!data)return;
    saving.current=true;setBusy(true);controller.current?.abort();generation.current++;
    try{
      await request('/api/world-story/settings',{method:'POST',body:JSON.stringify({enabled})});
      saving.current=false;await load();
    }catch(e){if(alive.current)setError(e.message||'Could not save format settings.')}
    finally{saving.current=false;if(alive.current)setBusy(false)}
  };
  const available=data&&!error;
  const worker=data?.worker;
  return <div className="ws-page">
    <header className="page-head"><div><h1>World Story</h1><p>Rule-based cinematic episodes, separate from the clay studio and Smack Ops.</p></div>
      <button className="btn outline" onClick={load} disabled={busy}><RefreshCw size={17}/> Refresh</button></header>
    {error&&<p className="ws-error" role="alert">{error} {data?'Last reported information below; controls are paused.':''}</p>}
    {!data&&!error&&<section className="panel" role="status">Checking the production line…</section>}
    {data&&<>
      <section className="panel ws-control"><div><div className="ws-kicker"><Globe size={16}/> PRODUCTION FORMAT</div><h2>{data.format==='world'?'World Story':'Original clay'}</h2>
        <p>{data.enabled?'New production uses World Story. Existing episodes retain their own format.':'World Story is disabled. New production uses the original clay format.'}</p>
        <span className={'ws-state '+(available&&data.ready?'ready':'')}>{!available?'Status unavailable':data.ready?'Production ready':'Not ready'}</span></div>
        <div className="ws-switch"><button type="button" className="btn primary" role="switch" aria-checked={data.enabled} disabled={!available||busy} onClick={()=>toggle(!data.enabled)}>{busy?'Saving…':data.enabled?'Switch to clay':'Enable World Story'}</button>
          <small>Scripts must be approved individually before filming. Nothing is posted automatically.</small></div>
      </section>
      <section className="panel"><h2>Production line</h2><p className="muted">Daily script target: {count(data.target?.min)}–{count(data.target?.max)}. Counts from the studio, not estimates.</p>
        <div className="ws-metrics">{[['Queued scripts',data.queued_scripts],['Needs approval',data.awaiting_approval],['In render',data.in_render],['Completed',data.completed]].map(([name,value])=><div key={name}><strong>{count(value)}</strong><span>{name}</span></div>)}</div>
        <div className="ws-workers">{[['PC worker',worker.online],['Writer',worker.writer],['Renderer',worker.renderer]].map(([name,v])=><span key={name}><i className={available&&v===true?'ready':''}/>{name} · {!available?'Unknown':v===true?'Ready':v===false?'Not ready':'Unknown'}</span>)}</div>
        {data.blockers.length>0&&<div className="ws-blockers"><h3>What is blocking production</h3><ul>{data.blockers.map((s,i)=><li key={i}>{String(s)}</li>)}</ul></div>}
      </section>
      <section className="panel"><h2>Recent World Story episodes</h2><p className="muted">Read each script in the original editor to inspect the scenes and decide whether to film it.</p>
        {data.recent.length===0?<p className="muted">No World Story records yet.</p>:<ul className="ws-episodes">{data.recent.map(e=><li key={e.episode_id}><div><small className="ws-format">WORLD STORY · {label(e.status)}</small><h3>{e.title||'Untitled episode'}</h3>
          <small>{count(e.shots)} shots · {count(e.words)} words · {e.render_available?'Render available':'No render yet'}</small>
          <small>{e.script_approved?'Script approved':'Script approval pending'}</small></div>
          <button className="btn outline" onClick={()=>onRead(e.episode_id)} disabled={!Number.isInteger(Number(e.episode_id))}><ScrollText size={16}/>Read script</button></li>)}</ul>}
      </section>
    </>}
  </div>
}
