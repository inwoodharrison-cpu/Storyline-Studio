import React,{useCallback,useEffect,useRef,useState} from 'react';
import './editor.css';

const send=async(url,body)=>{const r=await fetch(url,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(body||{})});const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||j.detail||'That did not work.');return j};
const clock=t=>{t=Math.max(0,t||0);return Math.floor(t/60)+':'+(t%60).toFixed(1).padStart(4,'0')};
const SPEEDS=[1,1.5,2,.5,.25];
const film=id=>'/api/episodes/'+id+'/video';
const KINDS=[['staging','What happens'],['view','Camera'],['who','Other person'],['location','Place'],['thing','The thing']];

// Freehand marks, kept as fractions of the picture so they fit any size.
function paint(c,marks){if(!c)return;const r=c.getBoundingClientRect(),k=devicePixelRatio||1;c.width=r.width*k;c.height=r.height*k;const g=c.getContext('2d');g.lineWidth=5*k;g.lineCap=g.lineJoin='round';g.strokeStyle='#ffd21f';g.shadowColor='#000';g.shadowBlur=4*k;
  for(const s of marks){g.beginPath();s.forEach(([x,y],i)=>g[i?'lineTo':'moveTo'](x*c.width,y*c.height));g.stroke()}}

function Timeline({d,id,t,pins,range,onSeek}){
  const box=useRef(null),drag=useRef(false),total=d.duration||1,pct=v=>Math.min(100,Math.max(0,v/total*100))+'%';
  const at=e=>{const r=box.current.getBoundingClientRect();onSeek(Math.min(total,Math.max(0,(e.clientX-r.left)/r.width*total)))};
  const key=e=>{const by={ArrowLeft:-1/d.fps,ArrowRight:1/d.fps,PageUp:-1,PageDown:1,Home:-1e9,End:1e9}[e.key];if(by){e.preventDefault();e.stopPropagation();onSeek(Math.min(total,Math.max(0,t+by)))}};
  return <div className="ed-time">
    <div className="ed-pins">{pins.map((n,i)=><button key={n.id} style={{left:pct(n.show)}} className={n.status} onClick={()=>onSeek(n.show,n)} aria-label={'Note '+(i+1)+' at '+clock(n.show)}>{i+1}</button>)}</div>
    <div className="ed-track" ref={box} role="slider" tabIndex="0" aria-label="Position in the video" aria-valuemin="0" aria-valuemax={Math.round(total*10)/10} aria-valuenow={Math.round(t*10)/10} aria-valuetext={clock(t)} onKeyDown={key}
      onPointerDown={e=>{drag.current=true;e.currentTarget.setPointerCapture(e.pointerId);at(e)}} onPointerMove={e=>drag.current&&at(e)} onPointerUp={()=>{drag.current=false}} onPointerCancel={()=>{drag.current=false}}>
      <div className="ed-scenes">{d.scenes.map((s,i)=><span key={i} style={{width:pct(s.seconds)}} className={t>=s.start&&t<s.start+s.seconds?'on':''}>Line {i+1}</span>)}</div>
      <img className="ed-film" src={'/api/episodes/'+id+'/strip.jpg'} alt="" draggable="false"/>
      <img className="ed-wave" src={'/api/episodes/'+id+'/wave.png'} alt="" draggable="false"/>
      {range&&<i className="ed-range" style={{left:pct(Math.min(range[0],range[1])),width:pct(Math.abs(range[1]-range[0]))}}/>}
      <i className="ed-head" style={{left:pct(t)}}/>
    </div></div>;
}

// Old on the left, new on the right, both looping over the line that was changed.
function Compare({note,d,onClose}){
  const a=useRef(null),b=useRef(null),[playing,setPlaying]=useState(true),[sound,setSound]=useState(false);
  const name=id=>'v'+(d.versions.find(v=>v.id===id)?.n||'?');
  useEffect(()=>{const parts=[[a.current,note.from],[b.current,note.to]].filter(([v,c])=>v&&c);
    const restart=()=>parts.forEach(([v,c])=>{v.currentTime=c.start+.02;if(playing)v.play().catch(()=>{})});
    restart();const t=setInterval(()=>{if(playing&&parts.every(([v,c])=>v.currentTime>=c.start+c.seconds-.06||v.ended))restart();else parts.forEach(([v,c])=>{if(v.currentTime>=c.start+c.seconds-.05)v.pause()})},60);
    return()=>{clearInterval(t);parts.forEach(([v])=>v.pause())}},[note.id,playing]);
  return <div className="ed-compare">{[[a,note.episode_id,note.from,true],[b,note.fixed_in,note.to,!sound]].map(([r,id,cut,muted],i)=><figure key={i}><video ref={r} src={film(id)} muted={muted} playsInline preload="auto"/><figcaption>{name(id)} at {clock(cut?.start)}</figcaption></figure>)}
    <div className="ed-row"><button onClick={()=>setPlaying(p=>!p)}>{playing?'Pause':'Play'}</button><button onClick={()=>setSound(s=>!s)}>{sound?'Mute':'Sound'}</button><button onClick={onClose}>Back to the video</button></div></div>;
}

const Still=({id,at,label})=><figure><img src={'/api/episodes/'+id+'/still.jpg?at='+(at+.6).toFixed(1)} alt={label+' at '+clock(at)}/><figcaption>{label}</figcaption></figure>;

export default function Editor({id:first,floor,onClose,onDecide,onChanged}){
  const [id,setId]=useState(first),[d,setD]=useState(null),[t,setT]=useState(0),[playing,setPlaying]=useState(false),[speed,setSpeed]=useState(0),[loud,setLoud]=useState(true),[note,setNote]=useState(''),[busy,setBusy]=useState(false);
  const [tab,setTab]=useState('notes'),[filter,setFilter]=useState('open'),[text,setText]=useState(''),[change,setChange]=useState({}),[line,setLine]=useState(null),[range,setRange]=useState(null),[drawing,setDrawing]=useState(false),[marks,setMarks]=useState([]),[shown,setShown]=useState([]),[watch,setWatch]=useState(null),[more,setMore]=useState(false);
  const video=useRef(null),canvas=useRef(null),stroke=useRef(null),root=useRef(null);
  const load=useCallback(async()=>{try{const r=await fetch('/api/episodes/'+id+'/edit',{credentials:'same-origin',cache:'no-store'});const j=await r.json();if(!r.ok)throw new Error(j.error||j.detail);setD(j)}catch(x){setNote(x.message||'Could not open the video.')}},[id]);
  // The floor refreshes every few seconds; reload when this video's notes or versions move on.
  const e=floor?.episodes.find(x=>x.id===id),pulse=(floor?.episodes||[]).filter(x=>d?.versions.some(v=>v.id===x.id)||x.id===id).map(x=>[x.id,x.video,x.approval,x.notes_open,x.notes_working,x.notes_check].join()).join('|')+(floor?.episodes[0]?.id||'');
  useEffect(()=>{load()},[load,pulse]);
  useEffect(()=>{if(d&&d.id===id&&d.notes.some(n=>n.status==='check'&&n.fixed_in===id))setTab('since')},[d?.id]);
  useEffect(()=>{setT(0);setPlaying(false);setWatch(null);setRange(null);setMarks([]);setShown([]);setLine(null);setNote(x=>/^Sent/.test(x)?'':x)},[id]);
  useEffect(()=>{let raf;const go=()=>{raf=requestAnimationFrame(go);const v=video.current;if(v&&!v.paused)setT(v.currentTime)};go();return()=>cancelAnimationFrame(raf)},[]);
  useEffect(()=>{if(video.current)video.current.playbackRate=SPEEDS[speed]},[speed,id,watch]);
  useEffect(()=>{const c=()=>paint(canvas.current,[...shown,...marks]);c();addEventListener('resize',c);return()=>removeEventListener('resize',c)},[shown,marks,d,watch]);
  useEffect(()=>{root.current?.focus()},[]);
  const seek=(v,n)=>{const x=video.current;x?.pause();if(x)x.currentTime=v;setT(v);setShown(n?.marks||[]);if(n){setTab('notes');setFilter('all')}};
  const step=by=>{const f=d.fps;seek(Math.min(d.duration-.01,Math.max(0,(Math.floor(t*f+.01)+by+.5)/f)))};
  const toggle=()=>{const v=video.current;if(!v)return;setShown([]);if(v.paused)v.play().catch(()=>setNote('Tap play again to start the video.'));else v.pause()};
  if(!d||d.id!==id)return <div className="editor" ref={root} tabIndex="-1"><div className="ed-bar"><button onClick={onClose} aria-label="Close the editor">✕</button><b>{note||'Opening the editor…'}</b></div></div>;
  const mine=d.versions.find(v=>v.id===id),newest=d.versions[d.versions.length-1],live=!d.approval,scene=d.scenes.findIndex(s=>t<s.start+s.seconds),at=scene<0?d.scenes.length-1:scene;
  const notes=d.notes.filter(n=>n.episode_id===id),open=notes.filter(n=>n.status==='open'),working=notes.filter(n=>n.status==='working'),checks=d.notes.filter(n=>n.status==='check'&&n.fixed_in===id&&n.from&&n.to);
  const pins=[...notes.map(n=>({...n,show:n.at})),...d.notes.filter(n=>n.fixed_in===id&&n.episode_id!==id&&n.to).map(n=>({...n,show:n.to.start}))].sort((a,b)=>a.show-b.show);
  const label=(k,v)=>d.choices[k]?.[v]||v,picked=c=>Object.entries(c).map(([k,v])=>k==='line'?'New words: “'+v+'”':label(k,v));
  const list=notes.filter(n=>filter==='all'||(filter==='open'?['open','working'].includes(n.status):!['open','working'].includes(n.status)));
  const act=async(f,after)=>{setBusy(true);setNote('');try{const j=await f();after?.(j);await load()}catch(x){setNote(x.message)}finally{setBusy(false)}};
  const save=()=>act(()=>send('/api/episodes/'+id+'/notes',{at:range?Math.min(...range):t,until:range?Math.max(...range):undefined,text,marks,change:{...change,...(line!=null?{line}:{})}}),()=>{setText('');setChange({});setLine(null);setRange(null);setMarks([]);setDrawing(false);setMore(false);setFilter('open');setNote('Note saved.')});
  const sendBack=()=>act(()=>send('/api/episodes/'+id+'/send-back'),j=>{onChanged();if(j.episode_id){setNote('');setId(j.episode_id)}else setNote('Sent. The agents are on it.')});
  const verdict=(n,v)=>act(()=>send('/api/notes/'+n.id+'/check',{verdict:v}),()=>{onChanged();const next=checks.find(c=>c.id!==n.id);if(watch)setWatch(next||null);if(v==='not_yet'&&!next){setTab('notes');setFilter('open')}});
  const down=ev=>{if(!drawing)return;const r=canvas.current.getBoundingClientRect();stroke.current=[[(ev.clientX-r.left)/r.width,(ev.clientY-r.top)/r.height]];canvas.current.setPointerCapture(ev.pointerId)};
  const move=ev=>{if(!stroke.current)return;const r=canvas.current.getBoundingClientRect();stroke.current.push([(ev.clientX-r.left)/r.width,(ev.clientY-r.top)/r.height]);paint(canvas.current,[...marks,stroke.current])};
  const up=()=>{const done=stroke.current;stroke.current=null;if(done?.length>1)setMarks(m=>[...m,done])};
  const keys=ev=>{if(/INPUT|TEXTAREA|SELECT|BUTTON/.test(ev.target.tagName)&&ev.key!=='Escape')return;if(ev.key===' '){ev.preventDefault();toggle()}else if(ev.key==='ArrowLeft')step(-1);else if(ev.key==='ArrowRight')step(1);else if(ev.key==='Escape')onClose()};
  const job=e?.render_job,running=job?.status==='running',mins=s=>s==null?'':s<90?', about a minute left':', about '+Math.round(s/60)+' min left';
  const newer=newest.id!==id?newest:null,newerE=newer&&floor?.episodes.find(x=>x.id===newer.id),newerJob=newerE?.render_job;
  const source=d.video?id:null;
  return <div className="editor" ref={root} tabIndex="-1" onKeyDown={keys} role="dialog" aria-label={'Editing '+d.title}>
    <div className="ed-bar"><button onClick={onClose} aria-label="Close the editor">✕</button><b>{d.title}</b>
      <select value={id} onChange={x=>setId(+x.target.value)} aria-label="Version">{[...d.versions].reverse().map(v=><option key={v.id} value={v.id}>v{v.n} of {d.versions.length}{v.video?'':' (not filmed yet)'}</option>)}</select></div>
    {working.length>0&&<p className="ed-news">The agents are answering your {working.length===1?'note':working.length+' notes'}. A new version will appear here.</p>}
    {newer&&<p className="ed-news">{newer.video?'Version '+newer.n+' is ready. ':'Version '+newer.n+(newerJob?.status==='running'?' is filming'+(newerJob.frames_total?' '+Math.round(newerJob.frames_rendered/newerJob.frames_total*100)+'%':'')+mins(newerJob.seconds_left)+'. ':' is waiting to be filmed. ')}<button onClick={()=>setId(newer.id)}>Open v{newer.n}</button></p>}
    <div className="ed-body"><div className="ed-left">
      {watch?<Compare key={watch.id} note={watch} d={d} onClose={()=>setWatch(null)}/>:source?<>
        <div className="ed-stage"><div className="ed-frame"><video key={id} ref={video} src={film(source)} poster={'/api/episodes/'+id+'/poster.jpg'} playsInline preload="auto" muted={!loud} onPlay={()=>setPlaying(true)} onPause={x=>{setPlaying(false);setT(x.currentTarget.currentTime)}} onClick={toggle}/>
          <canvas ref={canvas} className={drawing?'on':''} onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up}/></div></div>
        <div className="ed-row ed-transport"><button onClick={()=>step(-1)} aria-label="Back one frame">◂|</button><button className="ed-play" onClick={toggle}>{playing?'Pause':'Play'}</button><button onClick={()=>step(1)} aria-label="Forward one frame">|▸</button>
          <span>{clock(t)} / {clock(d.duration)}</span><button onClick={()=>setSpeed(s=>(s+1)%SPEEDS.length)} aria-label="Speed">{SPEEDS[speed]}x</button><button onClick={()=>setLoud(l=>!l)}>{loud?'Mute':'Sound'}</button>
          <button aria-label="Full screen" onClick={()=>{const v=video.current;(v.requestFullscreen?.()||Promise.resolve(v.webkitEnterFullscreen?.())).catch?.(()=>{})}}>⛶</button></div>
        <Timeline d={d} id={id} t={t} pins={pins} range={range} onSeek={seek}/></>
      :<div className="ed-wait"><b>Version {mine.n} {running?'is being filmed':'is waiting for your PC to film it'}</b>{running&&job.frames_total?<><progress value={job.frames_rendered||0} max={job.frames_total}/><span>{Math.round(job.frames_rendered/job.frames_total*100)}%{mins(job.seconds_left)}</span></>:null}<span>Lines you did not change are reused, so this is quicker than a new video.</span>{d.since&&<ul>{d.since.changes.map((c,i)=><li key={i}>Line {c.scene+1}: {c.what}</li>)}</ul>}</div>}
    </div><div className="ed-side">
      <div className="ed-tabs" role="tablist">{[['notes','Notes'+(open.length?' '+open.length:'')],...(d.since?[['since','Since v'+d.since.n+(checks.length?' '+checks.length:'')]]:[]),['versions','Versions '+d.versions.length]].map(([k,l])=><button key={k} role="tab" aria-selected={tab===k} onClick={()=>setTab(k)}>{l}</button>)}</div>
      {note&&<p role="status" className="ed-note">{note}</p>}
      {tab==='notes'&&<>
        {live&&d.video&&!watch&&<div className="ed-new" inert={busy?'':undefined}>
          <label htmlFor="ed-text">{range?'Note from '+clock(Math.min(...range))+' to '+clock(Math.max(...range)):'Note at '+clock(t)+', line '+(at+1)}</label>
          <p className="ed-line">“{d.scenes[at].line}”</p>
          <textarea id="ed-text" rows="2" value={text} onFocus={()=>video.current?.pause()} onChange={x=>setText(x.target.value)} placeholder="Say what to change, in your own words"/>
          <div className="ed-quick"><button className={more?'on':''} aria-expanded={more} onClick={()=>setMore(m=>!m)}>Options{Object.keys(change).length+(line!=null?1:0)?' '+(Object.keys(change).length+(line!=null?1:0)):''}</button>
            <button className={drawing?'on':''} onClick={()=>{video.current?.pause();setDrawing(x=>!x);setShown([])}}>{drawing?'Done drawing':'Draw'}</button>
            <button className={range?'on':''} aria-pressed={!!range} onClick={()=>setRange(r=>r?null:[t,t])}>{range?'One moment':'Range'}</button>{marks.length>0&&<button onClick={()=>setMarks([])}>Rub out</button>}</div>
          {more&&<div className="ed-picks">{KINDS.map(([k,l])=><select key={k} value={change[k]||''} onChange={x=>setChange(c=>{const n={...c};if(x.target.value)n[k]=x.target.value;else delete n[k];return n})} aria-label={l} className={change[k]?'on':''}><option value="">{l}</option>{Object.entries(d.choices[k]).map(([v,w])=><option key={v} value={v}>{w}{d.scenes[at][k]===v?' (now)':''}</option>)}</select>)}
            <button className={line!=null?'on':''} disabled={!!range} onClick={()=>setLine(l=>l==null?d.scenes[at].line:null)}>{line!=null?'Keep the words':'Change the words'}</button></div>}
          {range&&<div className="ed-row"><button onClick={()=>setRange(r=>[t,r[1]])}>Start here</button><button onClick={()=>setRange(r=>[r[0],t])}>End here</button></div>}
          {line!=null&&<textarea rows="2" value={line} onChange={x=>setLine(x.target.value)} aria-label={'New words for line '+(at+1)}/>}
          <button className="ed-main" disabled={busy||!(text.trim()||Object.keys(change).length||(line!=null&&line.trim()!==d.scenes[at].line))} onClick={save}>Save note</button></div>}
        {notes.length>0&&<div className="ed-filter">{[['open','Open'],['done','Done'],['all','All']].map(([k,l])=><button key={k} aria-pressed={filter===k} onClick={()=>setFilter(k)}>{l}</button>)}</div>}
        {list.length?list.map(n=><article key={n.id} className={'ed-card '+n.status}><button className="ed-when" onClick={()=>seek(n.at,n)}>{pins.findIndex(p=>p.id===n.id)+1} at {clock(n.at)}{n.until!=null?' to '+clock(n.until):''}</button>
          {n.text&&<p>{n.text}</p>}{picked(n.change).map((x,i)=><p key={i} className="ed-pick">{x}</p>)}{n.marks.length>0&&<p className="ed-pick">Has a drawing</p>}{n.answer&&<p className="ed-bad">{n.answer}</p>}
          <small>{{open:'Not sent yet',working:'The agents are on it',check:'Changed in the next version',fixed:'Fixed',not_yet:'Sent back again'}[n.status]}</small>
          {n.status==='open'&&<button onClick={()=>act(()=>send('/api/notes/'+n.id+'/remove'),onChanged)}>Remove</button>}</article>):<p className="muted">{live?'No notes here yet. Pause anywhere and say what to change.':'No notes on this version.'}</p>}</>}
      {tab==='since'&&d.since&&<><div className="ed-stats"><span><b>{checks.length}</b>to check</span><span><b>{d.since.changes.length}</b>{d.since.changes.length===1?'change':'changes'}</span><span><b>{Math.abs(d.since.seconds)<.2?'Same':(d.since.seconds>0?'+':'')+d.since.seconds+'s'}</b>length</span></div>
        {d.since.changes.map((c,i)=><p key={i} className="ed-pick">Line {c.scene+1}: {c.what}</p>)}
        {checks.length>1&&d.video&&!watch&&<button className="ed-main" onClick={()=>setWatch(checks[0])}>Check them one by one</button>}
        {checks.map(n=><article key={n.id} className={'ed-card'+(watch?.id===n.id?' now':'')}><p>{n.text||picked(n.change).join(', ')}</p>
          {d.video&&<div className="ed-stills"><Still id={n.episode_id} at={n.from.start} label={'v'+d.versions.find(v=>v.id===n.episode_id)?.n}/><Still id={id} at={n.to.start} label={'v'+mine.n}/></div>}
          {d.video?<div className="ed-row"><button onClick={()=>setWatch(n)}>Watch the fix</button><button className="good" disabled={busy} onClick={()=>verdict(n,'fixed')}>Fixed</button><button disabled={busy||!live} onClick={()=>verdict(n,'not_yet')}>Not yet</button></div>:<small>You can check this once it has been filmed.</small>}</article>)}</>}
      {tab==='versions'&&[...d.versions].reverse().map(v=><article key={v.id} className={'ed-card'+(v.id===id?' now':'')}><p>Version {v.n}{v.id===newest.id?', newest':''}</p><small>{v.approval==='approved'?'Approved':v.video?'Filmed':'Not filmed yet'} · {new Date(v.created_at).toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})}</small>{v.id!==id&&<button onClick={()=>setId(v.id)}>Open</button>}</article>)}
    </div></div>
    {live&&<div className="ed-foot">{open.length>0?<button className="ed-main" disabled={busy||working.length>0} onClick={sendBack}>{busy?'Sending…':'Send '+(open.length===1?'1 note':open.length+' notes')+' to the agents'}</button>
      :d.video&&!working.length&&<button className="ed-main good" disabled={busy} onClick={()=>onDecide(id,'approved')}>Approve v{mine.n}</button>}
      {d.video&&!working.length&&<button disabled={busy} onClick={()=>onDecide(id,'rejected')}>Bin it</button>}</div>}
    {d.approval==='approved'&&<div className="ed-foot"><button className="ed-main" onClick={onClose}>Approved. Go and post it</button></div>}
  </div>;
}
