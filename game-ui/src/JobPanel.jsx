// Your level and today's jobs, in the same glass as the menu.
import React,{useState} from 'react';
import {Check,ChevronDown,Send} from 'lucide-react';
import {PICKS} from './CharacterSelect.jsx';
import {NAMES} from './cast.js';
import {JOBS} from './walkJobs.js';

export default function JobPanel({who,state,counts,active,onTrack,canType,onIdea}){
  const [open,setOpen]=useState(()=>!matchMedia('(max-width:759px), (max-height:620px)').matches),[idea,setIdea]=useState(''),[sending,setSending]=useState(false),[said,setSaid]=useState('');
  const xp=state?.xp,done=state?.done||[],level=xp!=null?Math.floor(xp/100)+1:null,jobs=JOBS[who];
  const now=jobs.find(j=>j.id===active&&!done.includes(j.id))||jobs.find(j=>!done.includes(j.id));
  const send=async e=>{e.preventDefault();if(sending)return;setSending(true);setSaid('');const why=await onIdea(idea);setSending(false);if(why)setSaid(why);else setIdea('')};
  return <section className="jobs" style={{'--c':PICKS[who].color}} aria-label={NAMES[who]+', today’s jobs'}>
    <button className="jobs-head" onClick={()=>setOpen(o=>!o)} aria-expanded={open}>
      <img src={PICKS[who].face} alt="" draggable="false"/>
      <span><b>{level?'Level '+level:'Level'}</b><small>{xp==null?'Fetching your XP':xp%100+' of 100 XP'}</small><i><i style={{width:(xp||0)%100+'%'}}/></i></span>
      <ChevronDown size={18}/>
    </button>
    {!open&&<p className="jobs-one">{now?now.say:'All done for today'}</p>}
    {open&&<ul>{jobs.map(j=>{const ok=done.includes(j.id),n=ok?j.need:Math.min(j.need,counts[j.id]||0);
      return <li key={j.id} className={ok?'ok':now?.id===j.id?'now':''}>
        <button onClick={()=>onTrack(j.id)} disabled={ok}><span className="jobs-tick">{ok?<Check size={14} strokeWidth={4}/>:n+'/'+j.need}</span><span><b>{j.say}</b>{now?.id===j.id&&<small>{j.how}</small>}</span><em>{j.xp} XP</em></button>
      </li>})}</ul>}
    {canType&&!done.includes('idea')&&<form className="jobs-idea" onSubmit={send}>
      <input value={idea} onChange={e=>setIdea(e.target.value)} placeholder="If you… and it…" aria-label="Your idea for a video" maxLength={600}/>
      <button aria-label="Send to Research" disabled={sending||idea.trim().length<8}><Send size={18}/></button>
      {said&&<small role="alert">{said}</small>}
    </form>}
  </section>;
}
