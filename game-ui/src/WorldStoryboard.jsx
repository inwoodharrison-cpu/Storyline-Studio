import React,{useEffect,useRef,useState} from 'react';
import {Clapperboard,Pencil,RefreshCw} from 'lucide-react';
import './worldStoryboard.css';

const CAST={ears:'Big Ears',ginger:'Ginger Man',wide:'Wide Head',pine:'Pineapple Man',grandad:'Tiny Grandad'};
const OUTFITS={ears:['Crochet classic','Snowy day crochet','Strawberry crochet','Bumblebee crochet'],ginger:['Pink suit','White tuxedo','Emerald silk','Velvet showman'],wide:['Rugby stripes','Away kit','Keeper kit','Champions'],pine:['Blue puffer','Solid gold puffer','Tropical puffer','Midnight puffer'],grandad:['Frog onesie','Blueberry frog','Grape frog','Strawberry frog']};
const CAM={ots:'Over the shoulder',aerial:'Aerial',face:'Face close-up',two:'Two-shot',insert:'Object insert',sign:'Sign close-up'};
const phrase=v=>typeof v==='string'&&v.trim()?v.replaceAll('_',' ').replaceAll('-',' '):'';
const friendly=v=>CAST[v]||phrase(v);
const list=v=>Array.isArray(v)?v:typeof v==='string'?[v]:[];
const prop=v=>typeof v==='string'?phrase(v):v&&typeof v==='object'?[phrase(v.thing),typeof v.text==='string'?'“'+v.text+'”':''].filter(Boolean).join(' '):'';
const sec=v=>Number.isFinite(v)&&v>=0?v.toFixed(2)+'s':'';
const placeName=(key,places)=>{const p=places?.[key];return p?[p.name||phrase(key),p.kind&&p.kind!==key?phrase(p.kind):'',p.time?phrase(p.time):''].filter(Boolean).join(' · '):phrase(key)};
const changes=value=>Object.entries(value||{}).flatMap(([id,traits])=>Object.entries(traits||{}).map(([k,v])=>friendly(id)+' · '+phrase(k)+': '+String(v))).join('; ');
const getCut=(line,shot)=>{const words=String(line.say||'').trim().split(/\s+/),i=shot.on??0;return Number.isInteger(i)&&i>=0&&i<words.length&&words[i]?{word:words[i],index:i}:null};
const validTiming=t=>Number.isFinite(t.start)&&Number.isFinite(t.end)&&t.start>=0&&t.end>t.start;
async function api(path,options={}){
  const r=await fetch(path,{credentials:'same-origin',cache:'no-store',...options,headers:{Accept:'application/json',...(options.body?{'Content-Type':'application/json'}:{})}});
  const j=await r.json().catch(()=>null);
  if(!r.ok)throw Error(typeof j?.detail==='string'?j.detail:typeof j?.error==='string'?j.error:'Studio returned '+r.status);
  if(!j)throw Error('The studio returned no plan.');
  return j;
}
export default function WorldStoryboard({episode,live,locked=false,onRevision}){
  const id=episode.id,url='/api/world-story/'+encodeURIComponent(id);
  const [expanded,setExpanded]=useState(false),[data,setData]=useState(null),[loading,setLoading]=useState(false),[error,setError]=useState('');
  const [edit,setEdit]=useState(null),[text,setText]=useState(''),[saving,setSaving]=useState(false),[notice,setNotice]=useState(''),[submitted,setSubmitted]=useState(false);
  const active=useRef(false),request=useRef(null),mutation=useRef(false);
  const load=async()=>{
    request.current?.abort();const ctl=new AbortController();request.current=ctl;setLoading(true);setError('');
    try{
      const j=await api(url+'/plan',{signal:ctl.signal});
      if(String(j.episode_id)!==String(id)||!Array.isArray(j.plan?.lines)||!j.plan.lines.every(l=>typeof l.say==='string'&&Array.isArray(l.shots)))throw Error('The studio returned a different or incomplete shot plan.');
      if(active.current&&!ctl.signal.aborted)setData(j);
    }catch(e){if(active.current&&!ctl.signal.aborted)setError(e.message||'Could not load the shot plan.')}
    finally{if(active.current&&!ctl.signal.aborted)setLoading(false)}
  };
  useEffect(()=>{active.current=true;return()=>{active.current=false;request.current?.abort()}},[]);
  useEffect(()=>{if(expanded)load();else request.current?.abort()},[expanded,episode.render_job?.status,episode.approval]);
  const state=episode.render_job?.status;
  const canEdit=!!(live&&data&&!error&&!loading&&!data.approved&&!episode.approval&&!['running','queued'].includes(state)&&!locked&&!submitted);
  const revise=async e=>{
    e.preventDefault();if(!canEdit||mutation.current||edit===null||!text.trim())return;
    mutation.current=true;setSaving(true);setNotice('');
    try{
      const result=await api(url+'/revise',{method:'POST',body:JSON.stringify({text:text.trim(),shot_idx:edit,visual_only:true})});
      if(active.current){setNotice(typeof result.say==='string'?result.say:'Visual revision request accepted. Review the new version before filming.');setSubmitted(true);setEdit(null);setText('');await onRevision?.()}
    }catch(e){if(active.current)setNotice(e.message||'Revision request failed. Please try again.')}
    finally{mutation.current=false;if(active.current)setSaving(false)}
  };
  const rows=data?.plan.lines||[],total=rows.reduce((n,l)=>n+l.shots.length,0),timing=Array.isArray(data?.shot_timing)?data.shot_timing:[];
  // Receipt index must identify the corresponding authored shot, not a guessed
  // duration. Prefer explicit source index (renderer may split a shot).
  const times=(index,line)=>{
    const candidates=timing.filter(t=>t&&t.line===line+1&&(Number.isInteger(t.source)?t.source===index:t.idx===index)&&validTiming(t));
    return candidates.length===1?candidates[0]:null;
  };
  let index=0;
  return <section className="wsb" aria-label="World Story shot planner">
    <button className="wsb-head" type="button" onClick={()=>setExpanded(v=>!v)} aria-expanded={expanded}><Clapperboard size={20}/><span><b>Shot planner</b><small>{data?total+' authored shots':'Exact word cuts, cast, locations and visuals'}</small></span><span>{expanded?'Hide':'Open'}</span></button>
    {expanded&&<div className="wsb-body">
      <div className="wsb-toolbar"><span>{data?.render_available?'Rendered video available':'Authored visual plan'} · Times appear only with a verified render receipt</span><button className="btn outline" onClick={load} disabled={loading||saving}><RefreshCw size={15}/> Refresh</button></div>
      {loading&&<p role="status">Loading shot plan…</p>}
      {error&&<p className="wsb-error" role="alert">{error}{data?' Last loaded plan shown below.':''}</p>}
      {notice&&<p className="wsb-notice" role="status">{notice}</p>}
      {data&&!canEdit&&!loading&&!error&&!submitted&&<p className="muted">Visual revision is unavailable while offline, rendering, approved, or another revision is open.</p>}
      {data&&!rows.length&&<p className="muted">No authored shots recorded for this episode.</p>}
      {rows.map((line,li)=><article className="wsb-line" key={li}><header><small>LINE {li+1}</small><p>{line.say}</p></header>
        <ol className="wsb-shots">{line.shots.map(shot=>{
          const i=index++,cut=getCut(line,shot),t=times(i,li),props=[prop(shot.thing),prop(shot.hold)&&'Holding '+prop(shot.hold),...list(shot.has).map(prop)].filter(Boolean);
          const detail=[['Cast',list(shot.who).map(k=>friendly(k)+' · '+(OUTFITS[k]?.[data.plan.cast?.[k]?.outfit||0]||'Original')).filter(Boolean).join(', ')],['Location',placeName(shot.place,data.plan.places)],['Camera',CAM[shot.cam]||phrase(shot.cam)],['Action',[phrase(shot.do),...Object.entries(shot.acts||{}).map(([k,v])=>friendly(k)+': '+phrase(v))].filter(Boolean).join(' · ')],['Expression',phrase(shot.face)],['Props',props.join(' · ')],['Traits',changes(shot.set)],['Text',[shot.label,shot.sign].filter(v=>typeof v==='string').join(' · ')]].filter(([,v])=>v);
          return <li key={i} className="wsb-shot">
            <div className="wsb-shot-head"><strong>Shot {i+1}</strong>{cut&&<span className="wsb-cut">Cut at <b>“{cut.word}”</b> <small>word {cut.index+1}</small></span>}{t&&<small className="wsb-time">{sec(t.start)}–{sec(t.end)}</small>}</div>
            <dl>{detail.map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
            {canEdit&&edit!==i&&<button className="btn outline wsb-edit" disabled={saving} onClick={()=>{setEdit(i);setText('');setNotice('')}}><Pencil size={14}/> Revise this visual</button>}
            {edit===i&&<form onSubmit={revise} className="wsb-form"><label htmlFor={'shot-edit-'+id+'-'+i}>What should change in shot {i+1}?</label><textarea id={'shot-edit-'+id+'-'+i} maxLength={1200} rows={2} value={text} onChange={e=>setText(e.target.value)} disabled={!canEdit||saving} placeholder="e.g. A wider camera angle, with Big Ears holding the cup"/>
              <small>Only this shot's visual plan changes. Narration and untouched shots stay the same. The revised version still needs approval.</small>
              <div className="row"><button type="submit" className="btn primary" disabled={!canEdit||saving||!text.trim()}>{saving?'Sending…':'Send visual revision'}</button><button type="button" className="btn outline" disabled={saving} onClick={()=>{setEdit(null);setText('')}}>Cancel</button></div></form>}
          </li>
        })}</ol></article>)}
    </div>}
  </section>
}
