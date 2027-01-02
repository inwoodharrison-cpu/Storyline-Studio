import React,{useEffect,useRef,useState} from 'react';
import {ShieldCheck,RefreshCw} from 'lucide-react';

const gb=n=>Number.isFinite(n)?(n/1024**3).toLocaleString('en-GB',{maximumFractionDigits:2})+' GB':'Unknown';
const age=n=>!Number.isFinite(n)?'No successful receipt':n<60?Math.round(n)+' seconds ago':Math.round(n/60)+' minutes ago';
const time=n=>Number.isFinite(n)?Math.floor(n/60)+' min '+Math.round(n%60)+' sec':'Not enough measured films';
export default function ProductionHealth({live}){
  const [data,setData]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),controller=useRef(null);
  useEffect(()=>()=>controller.current?.abort(),[]);
  async function check(){
    controller.current?.abort();const c=new AbortController();controller.current=c;setBusy(true);setError('');
    try{const r=await fetch('/api/world-story/diagnostics',{credentials:'same-origin',cache:'no-store',signal:c.signal});if(!r.ok)throw Error('Studio returned '+r.status);const d=await r.json();if(!Array.isArray(d.checks)||!d.storage||!d.throughput)throw Error('Incomplete health receipt');if(!c.signal.aborted)setData(d)}catch(e){if(!c.signal.aborted)setError(e.message)}finally{if(!c.signal.aborted)setBusy(false)}
  }
  return <section className="panel ws-health">
    <div className="ws-section-head"><div><div className="ws-kicker"><ShieldCheck size={16}/> REAL SYSTEM CHECKS</div><h2>Studio diagnostics</h2></div><button className="btn outline" onClick={check} disabled={!live||busy}><RefreshCw size={16}/>{busy?'Checking…':data?'Refresh checks':'Check system'}</button></div>
    <p className="muted">Actual background-job receipts, available storage and measured rendering history. Not a simulated status dashboard.</p>
    {error&&<p className="ws-error" role="alert">{error} {data?'Previous report below.':''}</p>}
    {data&&<><div className="ws-metrics"><div><strong>{data.scheduler_running?'Running':'Stopped'}</strong><span>Scheduler</span></div><div><strong>{gb(data.storage.free_bytes)}</strong><span>Available storage</span></div><div><strong>{data.publishing_locked?'Locked':'Enabled'}</strong><span>Publishing</span></div><div><strong>{data.throughput.samples}</strong><span>Measured full films</span></div></div>
      {data.storage.low&&<p className="ws-error" role="alert">Storage is low. Avoid recording more footage until you back up and free space.</p>}
      <p>Median historical full-film time: <b>{time(data.throughput.median_seconds)}</b></p><small>{data.throughput.scope}</small>
      <ul className="ws-history">{data.checks.map(c=><li key={c.id}><div className="ws-section-head"><strong>{c.label}</strong><span className={'ws-state '+(!error&&c.state==='ok'?'ready':'')}>{c.state==='ok'?'Checked':c.state==='error'?'Failure':c.state==='running'?'Running':'Not run'}</span></div><small>{age(c.age)} · {c.failures||0} consecutive failures</small>{c.note&&<p className="muted">{c.note}</p>}{c.error&&<p className="ws-error">{c.error}</p>}</li>)}</ul></>}
  </section>
}
