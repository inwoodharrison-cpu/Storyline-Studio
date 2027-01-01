// The film studio's front desk: pick a script, watch it being filmed, then keep it or bin it.
import React,{useCallback,useEffect,useRef,useState} from 'react';
import {Check,Clapperboard,Film,Trash2,X} from 'lucide-react';
import {studioQueue} from './walkStudio.js';

const post=async(url,body)=>{const r=await fetch(url,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(body||{})});const d=await r.json().catch(()=>({}));if(!r.ok)throw Error(d.error||d.detail||'The studio did not take that.');return d};
const AUTO=5;

export default function StudioPanel({studio,auto,onAuto,onClose,onNote}){
  const [list,setList]=useState(null),[stage,setStage]=useState(null),[done,setDone]=useState(null),[error,setError]=useState(''),[count,setCount]=useState(null);
  const view=useRef(),alive=useRef(true),held=useRef(null),skipped=useRef(false);
  const refresh=useCallback(()=>studioQueue().then(l=>alive.current&&setList(l)).catch(e=>alive.current&&(setError(e.message),setList([]))),[]);
  useEffect(()=>{alive.current=true;refresh();return()=>{alive.current=false;studio.stop()}},[refresh,studio]);
  const busy=!!stage;

  const film=useCallback(async script=>{
    if(studio.rolling||held.current)return;held.current=script;setCount(null);setError('');setDone(null);setStage({stage:'Setting up',detail:script.title});
    let lock=null;try{lock=await navigator.wakeLock?.request('screen')}catch{}
    const away=()=>{if(document.hidden){studio.stop();setError('Filming stopped because the screen was left. Keep the game open while the cameras roll.')}};
    document.addEventListener('visibilitychange',away);
    try{
      if(!script.approved)await post('/api/episodes/'+script.id+'/film');
      const take=await studio.play(script,{progress:p=>alive.current&&setStage(s=>({...s,...p}))});
      if(take&&alive.current){setStage({stage:'Editing',detail:'The editor is cutting it together'});await studio.send(script.id,take);onNote?.(script);setDone({...script,at:Date.now()})}
    }catch(e){if(alive.current)setError(e.message)}
    finally{document.removeEventListener('visibilitychange',away);lock?.release().catch(()=>{});held.current=null;if(alive.current){setStage(null);refresh()}}
  },[studio,refresh,onNote]);

  // Scripts you have already said yes to are filmed by themselves, after a moment to stop it.
  const next=list?.find(s=>s.approved);
  useEffect(()=>{if(!auto||!next||busy||done||error||skipped.current){setCount(null);return}
    let n=AUTO;setCount(n);const t=setInterval(()=>{if(--n<=0){clearInterval(t);film(next)}else setCount(n)},1000);return()=>clearInterval(t)},[auto,next?.id,busy,!!done,error,film]);

  // The picture the camera is taking, shown live.
  useEffect(()=>{const host=view.current;if(!host||!stage?.preview)return;host.appendChild(stage.preview);return()=>stage.preview.remove()},[stage?.preview]);

  const decide=async decision=>{try{await post('/api/episodes/'+done.id+'/approve',{decision});setDone(null)}catch(e){setError(e.message)}};
  const clock=s=>Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0');

  return <div className="g-veil st-veil" role="dialog" aria-label="Film studio">
    <div className={'g-card st-card'+(stage?.preview||done?' tall':'')}>
      <header><h2><Clapperboard size={22}/>Film studio</h2><button className="g-x" onClick={onClose} aria-label="Leave the studio"><X size={20}/></button></header>
      {error&&<p className="st-error" role="alert">{error}</p>}
      {busy?<div className="st-live">
          {stage.preview&&<div className="st-view" ref={view}/>}
          <div className="st-say" aria-live="polite"><b>{stage.preview&&<i className="st-rec"/>}{stage.stage}</b><span>{stage.detail}</span>
            {stage.total>0&&<><progress max={stage.total} value={stage.at||0}/><small>{clock(stage.at||0)} of {clock(stage.total)}. Keep this screen open.</small></>}</div>
          {stage.stage!=='Editing'&&<button onClick={()=>{skipped.current=true;studio.stop()}}>Cut</button>}
        </div>
      :done?<div className="st-done">
          <video src={'/api/episodes/'+done.id+'/video?v='+done.at} controls playsInline autoPlay/>
          <b>{done.title}</b>
          <div className="st-row">
            <button className="st-go" onClick={()=>decide('approve')}><Check size={18}/>Keep it</button>
            <button onClick={()=>decide('reject')}><Trash2 size={18}/>Bin it</button>
            <button onClick={()=>{skipped.current=true;setDone(null)}}>Decide later</button>
          </div>
        </div>
      :<>
        <label className="st-auto"><input type="checkbox" checked={auto} onChange={e=>{skipped.current=false;onAuto(e.target.checked)}}/>Film scripts I have said yes to without asking</label>
        {count!=null&&next&&<p className="st-count" role="status">Rolling on “{next.title}” in {count}. <button onClick={()=>{skipped.current=true;setCount(null);setList(l=>[...l])}}>Not yet</button></p>}
        {!list?<p className="st-empty">Fetching the scripts</p>:!list.length?<p className="st-empty"><Film size={34}/>No scripts are waiting. When Wren finishes one it lands here.</p>:
          <ul className="st-list">{list.map(s=><li key={s.id}>
            <details><summary><b>{s.title}</b><small>{s.approved?'You said yes':'Waiting for your yes'}, {s.scenes.length} scenes</small></summary>
              <ol>{s.scenes.map((c,i)=><li key={i}>{c.narration}</li>)}</ol></details>
            <button className={s.approved?'st-go':''} onClick={()=>{skipped.current=false;film(s)}}>{s.approved?<><Clapperboard size={18}/>Film it</>:<><Check size={18}/>Say yes and film</>}</button>
          </li>)}</ul>}
      </>}
    </div>
  </div>;
}
