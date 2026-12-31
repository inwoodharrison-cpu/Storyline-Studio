import React,{useEffect,useState} from 'react';

const send=async(url,body)=>{const r=await fetch(url,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||j.detail||'That did not work.');return j};
const LEVELS=[['clean','Clean','No swearing'],['cheeky','Cheeky','Bloody, arse, sod it'],['sweary','Sweary','Proper swearing, once or twice, when it lands']];

/** How every video starts, and how rude the scripts may be. The agents write the lines; you choose. */
export default function Voice(){
  const [v,setV]=useState(null),[own,setOwn]=useState(null),[note,setNote]=useState(''),[busy,setBusy]=useState(false),[all,setAll]=useState(false),[open,setOpen]=useState(false);
  const load=()=>fetch('/api/style',{credentials:'same-origin',cache:'no-store'}).then(r=>r.ok?r.json():Promise.reject()).then(setV).catch(()=>setNote('Could not load this. Check your connection.'));
  useEffect(()=>{load();const t=setInterval(load,15000);return()=>clearInterval(t)},[]);
  const save=async(body,said)=>{setBusy(true);setNote('');try{setV(await send('/api/style',body));setOwn(null);setNote(said)}catch(x){setNote(x.message)}finally{setBusy(false)}};
  if(!v)return <section className="panel voice"><p className="hint">{note||'Loading…'}</p></section>;
  const shown=all?v.options:v.options.slice(0,4);
  const about=!v.options.length?'Robin is hunting for a line that is only yours. It shows up here while your PC is on.':v.picked?(v.opener?'You picked this one. Every new video starts with it.':'You chose to go without one.'):'Quinn’s favourite so far. It is used until you pick.';
  const level=LEVELS.find(l=>l[0]===v.language)?.[1]||'',choose=!v.picked&&v.options.length>0;
  return <section className={'panel voice'+(open?' open':'')}><button className="voice-top" aria-expanded={open} onClick={()=>setOpen(o=>!o)}><span><b>{v.opener?'“'+v.opener.replace(/[,\s]+$/,'')+', if you…”':'Opening line and language'}</b><small>{choose?v.options.length+' opening lines for you to choose from':[v.opener?'':'No opening line yet',level,v.ask?'Asks before filming':'Films by itself'].filter(Boolean).join(', ')}</small></span><i>{open?'Close':choose?'Choose':'Change'}</i></button>
    {open&&<><h2>How every video starts</h2>
    <p className="voice-line">{v.opener?<><b>{v.opener.replace(/[,\s]+$/,'')},</b> if you slam the fridge door and it starts crying…</>:'If you slam the fridge door and it starts crying…'}</p>
    <p className="hint">{about}{v.wanted&&v.options.length?' Robin is looking for more.':''}</p>
    {shown.length>0&&<div className="voice-pick" role="group" aria-label="Opening lines">{shown.map(o=><button key={o.text} disabled={busy} aria-pressed={v.opener===o.text} onClick={()=>save({opener:o.text},'Every new video now starts with “'+o.text+'”')}><b>{o.text}</b><small>{Math.round(o.mark)}/10</small></button>)}</div>}
    <div className="row">
      {v.options.length>4&&<button className="btn outline" onClick={()=>setAll(a=>!a)}>{all?'Show fewer':'Show all '+v.options.length}</button>}
      {v.options.length>0&&<button className="btn outline" disabled={busy||v.wanted} onClick={()=>save({more:true},'Robin will find some more.')}>Find more</button>}
      <button className="btn outline" onClick={()=>setOwn(own==null?'':null)}>{own==null?'Write my own':'Cancel'}</button>
      {v.opener&&<button className="btn outline" disabled={busy} onClick={()=>save({opener:''},'New videos go straight into the story.')}>Go without</button>}</div>
    {own!=null&&<form className="row" onSubmit={e=>{e.preventDefault();save({opener:own},'Saved. Every new video starts with it.')}}><input value={own} onChange={e=>setOwn(e.target.value)} maxLength="40" placeholder="Two to five words" aria-label="Your opening line" autoFocus/><button className="btn primary" disabled={busy||!own.trim()}>Use this</button></form>}
    <h2>How they talk</h2>
    <div className="voice-pick" role="group" aria-label="Language">{LEVELS.map(([k,t,d])=><button key={k} disabled={busy} aria-pressed={v.language===k} onClick={()=>save({language:k},'Wren will write like that from the next script.')}><b>{t}</b><small>{d}</small></button>)}</div>
    <h2>Before filming</h2>
    <div className="voice-pick" role="group" aria-label="Before filming">{[[true,'Ask me first','You read each script and press Film this one'],[false,'Just film them','Your PC films every script that passes']].map(([k,t,d])=><button key={t} disabled={busy} aria-pressed={v.ask===k} onClick={()=>save({ask:k},k?'Nothing new is filmed until you say so.':'Your PC will film them as they are ready.')}><b>{t}</b><small>{d}</small></button>)}</div>
    </>}{note&&<p className="say" role="status">{note}</p>}</section>;
}
