import React,{useEffect,useState} from 'react';

const PC=seen=>seen==null?'Your PC has not connected yet, so nothing can be filmed.':seen<120?'Your PC is connected.':'Your PC was last seen '+Math.round(seen/60)+' min ago.';
const time=v=>v?new Date(v).toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}):'';

function Step({title,done,busy,children}){
  return <details className="assignment" open={busy}><summary><b>{done?'✓ ':busy?'▶ ':'○ '}{title}</b></summary><div>{children}</div></details>;
}

function Episode({e,onDecide}){
  const job=e.render_job,running=job?.status==='running';
  return <section className="panel">
    <h2>#{e.id} {e.title}</h2><p className="muted">{e.premise}</p>
    <Step title={'Research · '+e.sources.length+' sources'} done={e.sources.length>0}>{e.sources.map((s,i)=><p key={i}><a href={s.url} target="_blank" rel="noreferrer">{s.title}</a><br/><small>{s.notes}</small></p>)}</Step>
    <Step title="Idea" done={!!e.premise}><p>{e.premise}</p></Step>
    <Step title="Script" done={!!e.script}><p>{e.script}</p></Step>
    <Step title={'Storyboard · '+e.scenes.length+' scenes'} done={e.scenes.length>0}>{e.scenes.map((s,i)=><p key={i}><b>{i+1}. {s.title}</b> ({s.seconds}s, {s.location})<br/>{s.narration}<br/><small>{s.visual}</small></p>)}</Step>
    <Step title="Quality check" done={e.checks.length>0&&e.checks.every(c=>c.passed)}>{e.checks.map((c,i)=><p key={i}>{c.passed?'✓':'✗'} {c.name}</p>)}</Step>
    <Step title="Render" done={e.video} busy={running}>{running?(job.frames_total?<><progress value={job.frames_rendered||0} max={job.frames_total} style={{width:'100%'}}/><p>{job.frames_rendered||0} of {job.frames_total} frames</p></>:<p>Queued for your PC: preparing voice and lip-sync.</p>):job?.status==='failed'?<p>{job.error}</p>:<p>{e.video?'Video finished.':'Waiting for its turn.'}</p>}</Step>
    {e.video&&<video className="reel-video" src={'/api/episodes/'+e.id+'/video'} controls playsInline preload="metadata"/>}
    {e.video&&!e.approval&&<div className="actions"><button className="btn primary" onClick={()=>onDecide(e.id,'approved')}>Approve</button><button className="btn outline" onClick={()=>onDecide(e.id,'rejected')}>Reject</button></div>}
    {e.approval&&<p>You {e.approval} this video.</p>}
    <Step title="Full activity log">{e.events.map((v,i)=><p key={i}><small>{time(v.created_at)} · {v.agent} · {v.action.replaceAll('_',' ')} · {v.status}{v.message?' · '+v.message:''}</small></p>)}</Step>
  </section>;
}

export default function Factory({onDecide}){
  const [data,setData]=useState(null),[error,setError]=useState('');
  const load=async()=>{try{const r=await fetch('/api/factory',{credentials:'same-origin',cache:'no-store'});if(!r.ok)throw new Error('The studio returned '+r.status);setData(await r.json());setError('')}catch(x){setError(x.message)}};
  useEffect(()=>{load();const t=setInterval(load,5000);return()=>clearInterval(t)},[]);
  if(!data)return <p className="notice">{error||'Loading the factory floor…'}</p>;
  return <>
    <div className="sectiontitle"><div><div className="eyebrow">PRODUCTION LINE</div><h1>Factory floor</h1><p>{PC(data.worker_last_seen_seconds)} Updates every 5 seconds.</p></div></div>
    {error&&<p className="notice">{error}</p>}
    <section className="panel"><div className="factory-flow">{data.stations.map((s,i)=><div key={s.key}><span>{s.waiting.length}</span><b>{s.label}</b></div>)}</div></section>
    {data.episodes.map(e=><Episode key={e.id} e={e} onDecide={async(id,d)=>{await onDecide(id,d);load()}}/>)}
  </>;
}
