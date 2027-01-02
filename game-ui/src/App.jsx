import Factory from './Factory.jsx';
import WorldStoryPanel from './WorldStoryPanel.jsx';
import PushControls from './PushControls.jsx';
import React,{useEffect,useRef,useState} from 'react';
import {Award,Bell,CalendarDays,Globe,ChartNoAxesCombined,Factory as Plant,Film,Lightbulb,Menu,ScrollText,Settings,Target,Users,VenetianMask,Wrench,X} from 'lucide-react';
import {ROOMS,called} from './studioFloor.js';
import Jarvis from './Jarvis.jsx';
import {Agents,Awards,Backstage,Calendar,Cast,Face,Missions,Research,Results,Scripts,SettingsPage,Videos,deed,num} from './Pages.jsx';
import SNAPSHOT from './snapshot.json';

// Four short groups instead of one long list. Each place keeps its own colour everywhere it appears.
const NAV=[['',[['factory','Factory',Plant,'#37d6ff']]],
 ['Make',[...(/\/smackops\/?$/.test(location.pathname)?[]:[['world-story','World Story',Globe,'#37d6ff']]),['workshop','Videos',Film,'#ff7a45'],['editor','Scripts',ScrollText,'#ff3d9a'],['research','Research',Lightbulb,'#37d6ff'],['characters','Cast and sets',VenetianMask,'#b085ff']]],
 ['Post',[['schedule','Calendar',CalendarDays,'#5f9bff'],['analytics','Results',ChartNoAxesCombined,'#48e0c2']]],
 ['Team',[['agents','Agents',Users,'#ffc24b'],['missions','Missions',Target,'#7cf29a'],['upgrades','Awards',Award,'#ffc24b']]],
 ['Studio',[['admin','Backstage',Wrench,'#aeb9dc'],['settings','Settings',Settings,'#aeb9dc']]]];
// The big light behind each page. Yellows and oranges go brown when they are dimmed, so those pages glow pink or red instead.
const GLOW={'world-story':'#0084dc',factory:'#0084dc',workshop:'#ff1f5a',editor:'#ff1aa3',research:'#0084dc',characters:'#a02bff',schedule:'#2f6bff',analytics:'#00958a',agents:'#ff2476',missions:'#009a72',upgrades:'#ff2b8f',admin:'#5a4bff',settings:'#5a4bff'};
const PLACES=Object.fromEntries(NAV.flatMap(g=>g[1]).map(x=>[x[0],x]));
const say=s=>String(s||'').replaceAll('_',' ').replace(/^./,c=>c.toUpperCase());
const ago=v=>{const m=Math.max(0,Math.round((Date.now()-new Date(v))/6e4));return m<1?'just now':m<60?m+' min ago':m<1440?Math.round(m/60)+' h ago':new Date(v).toLocaleDateString('en-GB',{day:'numeric',month:'short'})};
const who=k=>{const r=ROOMS.find(x=>x.key===k);return r?called(r):k==='owner'?'You':say(k)};
function App(){
 const [data,setData]=useState(SNAPSHOT),[live,setLive]=useState(false),[stale,setStale]=useState(false),[page,setPage]=useState(()=>location.hash==='#world-story'?'world-story':'factory'),[reading,setReading]=useState(null),[reviewing,setReviewing]=useState(null),[asked,setAsked]=useState(null),[epID,setEpID]=useState(SNAPSHOT.episodes[0]?.id),[menu,setMenu]=useState(false),[notice,setNotice]=useState(''),[busy,setBusy]=useState(false),[events,setEvents]=useState(false);
 const hasLive=useRef(false),main=useRef(),latestAlert=useRef(null);
 const readSaved=()=>{try{const n=Number(localStorage.getItem('storyline-alert-seen-v1'));return Number.isSafeInteger(n)&&n>=0?n:0}catch{return 0}};
 const [alertSeen,setAlertSeen]=useState(readSaved);
 const productionAlerts=live&&Array.isArray(data.production_alerts)?data.production_alerts.filter(a=>Number.isSafeInteger(a.id)&&a.id>0&&typeof a.title==='string'):[];
 const newestAlert=productionAlerts.reduce((n,a)=>Math.max(n,a.id),0),unread=productionAlerts.filter(a=>a.id>alertSeen).length;
 const markAlerts=()=>{if(!live)return;const n=Math.max(alertSeen,newestAlert);setAlertSeen(n);try{localStorage.setItem('storyline-alert-seen-v1',String(n))}catch{}};
 useEffect(()=>{if(!live)return;if(latestAlert.current!==null&&newestAlert>latestAlert.current){const a=productionAlerts.find(x=>x.id===newestAlert);if(a)setNotice(a.title+'. '+a.body)}latestAlert.current=Math.max(latestAlert.current||0,newestAlert);},[live,newestAlert]);
 const refresh=async signal=>{try{const r=await fetch('/api/game-state',{signal,credentials:'same-origin',cache:'no-store',headers:{Accept:'application/json'}});if(r.status===401){location.reload();return}if(!r.ok||!r.headers.get('content-type')?.includes('application/json'))throw Error('Local API unavailable');let s=await r.json();if(s.source!=='local_store'||!s.progression?.studio||!Array.isArray(s.agents))throw Error('Invalid workspace');setData(s);setLive(true);setStale(false);hasLive.current=true}catch(e){if(e.name!=='AbortError'&&hasLive.current){setStale(true);setLive(false)}}};
 useEffect(()=>{if(!/\/(game|smackops)\/?$/.test(location.pathname))return;let c=new AbortController();refresh(c.signal);const interval=setInterval(()=>{c.abort();c=new AbortController();refresh(c.signal)},3000);return()=>{clearInterval(interval);c.abort()}},[]);
 useEffect(()=>{if(!notice)return;const t=setTimeout(()=>setNotice(''),4500);return()=>clearTimeout(t)},[notice]);
 const P=data.progression,studio=P.studio,ep=data.episodes.find(e=>e.id===epID)||data.episodes[0];
 const go=(p,keepReview=false)=>{if(!keepReview)setReviewing(null);if(p==='campaign')p='missions';if(p==='studio'){p='factory';setAsked({floor:1,room:-1,n:Date.now()})}setPage(p);if(p==='world-story')history.replaceState(null,'',location.pathname+location.search+'#world-story');else if(location.hash==='#world-story')history.replaceState(null,'',location.pathname+location.search);setEvents(false);setMenu(false);setNotice('');window.scrollTo(0,0)};
 const selectEpisode=id=>setEpID(id);
 const choose=i=>{setPage('factory');setMenu(false);setAsked({floor:1,room:i,n:Date.now()})};
 const action=async(path,payload={},msg='Saved.',throwError=false)=>{if(!live||busy)return;setBusy(true);setNotice('');try{const r=await fetch(path,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});const response=await r.json();if(!r.ok)throw Error(response.error||response.detail||'Request failed');await refresh();setNotice(msg);return response}catch(e){setNotice(String(e.message||'Request failed').slice(0,250));if(throwError)throw e}finally{setBusy(false)}};
 const localVoices=data.capabilities?.narration_providers||((data.capabilities?.render_full)?['pocket']:[]);
 // The same voice and look the agents use, so a video you start by hand matches theirs.
 const voiceProvider=['kokoro','pocket'].find(v=>localVoices.includes(v))||localVoices[0],renderStyle='low_poly',renderReady=live&&!!voiceProvider;
 const plan=()=>ep&&action('/api/episodes/'+ep.id+'/plan',{},'Planned and checked.');
 const render=preview=>ep&&action('/api/episodes/'+ep.id+'/render',{preview,voice_provider:voiceProvider,style_profile:renderStyle},'Filming started. Watch it in the Render Farm.');
 const stage=which=>ep&&['research','script','storyboard','review'].includes(which)&&action('/api/episodes/'+ep.id+'/advance',{stage:which},'Done.',true);
 const ideas=()=>action('/api/ideas',{source_ids:[],limit:3},'Here are the ideas.',true);
 const draftIdea=async idea=>{const r=await action('/api/episodes',{title:idea.title,premise:idea.premise,source_ids:idea.source_ids||[],idempotency_key:'jarvis-story-room:'+idea.id},'Added to the line.',true);if(r?.id){selectEpisode(r.id);go('workshop')}return r};
 const saveScript=async(id,scenes)=>{await action('/api/episodes/'+id+'/revise',{storyboard:{scenes},script:{scenes}},'',true);return action('/api/episodes/'+id+'/plan',{},'',true)};
 const saveLink=v=>action('/api/sources',{...v,observed_at:new Date().toISOString()},'Link saved.');
 const decide=(id,decision)=>action('/api/episodes/'+id+'/approve',{decision},'',true);
 useEffect(()=>{const off=e=>{if(e.key==='Escape'){setMenu(false);setEvents(false)}};addEventListener('keydown',off);return()=>removeEventListener('keydown',off)},[]);
 const Item=([id,label,Icon,c])=><button key={id} style={{'--c':c}} onClick={()=>go(id)} aria-current={page===id?'page':undefined}><i><Icon size={18} strokeWidth={2.1}/></i>{label}</button>;
 return <div className={'app site on-'+page} style={{'--c':PLACES[page]?.[3],'--glow':GLOW[page]}}>
 <header className="topbar"><button className="brand" onClick={()=>go('factory')} aria-label="Storyline, go to the factory"><img className="brand-word" src="/wordmark.png" alt=""/></button>
  <button className="top-level" onClick={()=>go('missions')} aria-label={'Level '+studio.level+', '+studio.next_level_xp+' XP to go. Open missions'}><span className="hud-ring" style={{'--p':(studio.level_xp||0)/100,width:44,height:44}}><b>{studio.level}</b></span><span><b>{studio.title}</b><small>{num(studio.next_level_xp)} XP to level {studio.level+1}</small></span></button>
  <div className="top-status"><Jarvis data={{...data,capabilities:{...data.capabilities,render_preview:renderReady,render_full:renderReady}}} live={live} busy={busy} episode={ep} go={go} onFocusRoom={key=>choose(ROOMS.findIndex(r=>r.key===key))} onPlan={plan} onRender={render} onSelectEpisode={selectEpisode} onStage={stage} onIdeas={ideas} onDraftIdea={draftIdea} onFactory={()=>action("/api/run-daily",{},"Done.",true)} onCast={()=>action("/api/episodes/"+ep.id+"/cast/recommend",{},"Cast chosen.",true)}/>
   <span className={'state '+(live?'on':stale?'lost':'')} role="status"><i/>{live?'Live':stale?'Reconnecting':'Not connected'}</span>
   <button className="round alert-bell" aria-label={unread?unread+' unread production alerts':'What just happened'} aria-expanded={events} onClick={()=>{if(!events)markAlerts();setEvents(v=>!v)}}><Bell size={19}/>{unread>0&&<span className="alert-count" aria-hidden="true">{Math.min(unread,99)}</span>}</button></div></header>
 {events&&<><button className="events-back" onClick={()=>setEvents(false)} aria-label="Close"/><section className="events" aria-label="What just happened"><header><h2>What just happened</h2><button className="round" onClick={()=>setEvents(false)} aria-label="Close"><X size={18}/></button></header>{!location.pathname.startsWith('/smackops')&&<PushControls live={live}/>}<div className="production-alerts"><h3>Production alerts</h3>{!live?<p className="hint">Reconnect to check alerts.</p>:productionAlerts.length?<ul>{productionAlerts.map(a=><li key={a.id}><button className="production-alert" onClick={()=>{if(a.kind==='batch')go('world-story');else if(a.episode_id){setReviewing(Number(a.episode_id));go('workshop',true)}else go('workshop')}}><b>{a.title}</b><span>{a.body}</span><small>{ago(a.at)}</small></button></li>)}</ul>:<p className="hint">No production alerts yet.</p>}</div><h3 className="events-history">Activity history</h3><ul>{data.events.slice(0,12).map(e=><li key={e.id}><Face who={e.agent} size={38}/><span><b>{deed(e.action)}</b><small>{who(e.agent)}{e.episode_id?', video '+e.episode_id:''}, {ago(e.created_at)}</small></span></li>)}</ul>{!data.events.length&&<p className="hint">Nothing yet.</p>}</section></>}
 <div className="shell"><nav className={'sidenav '+(menu?'open':'')} aria-label="Pages">{NAV.map(([t,items])=><div key={t} className="nav-group">{t&&<span>{t}</span>}{items.map(Item)}</div>)}</nav>{menu&&<button className="backdrop" onClick={()=>setMenu(false)} aria-label="Close menu"/>}
 <main ref={main} className="main" key={page}>
 {!live&&page!=='factory'&&<p className="say">{stale?'The studio stopped answering. This is the last thing it said, and it reconnects by itself.':'Connecting to your studio…'}</p>}
 {page==='factory'&&<Factory crew={data} visit={asked} onDecide={decide} onGo={go}/>}
 {page==='workshop'&&<Videos onDecide={decide} initialId={reviewing}/>}
 {page==='world-story'&&<WorldStoryPanel onRead={id=>{setReading(Number(id));go('editor')}} onReview={id=>{setReviewing(Number(id));go('workshop',true)}}/>}
 {page==='editor'&&<Scripts state={data} live={live} busy={busy} onSave={saveScript} initialId={reading}/>}
 {page==='research'&&<Research state={data} live={live} busy={busy} onSave={saveLink}/>}
 {page==='characters'&&<Cast/>}
 {page==='schedule'&&<Calendar onDecide={decide}/>}
 {page==='analytics'&&<Results state={data} go={go} onDecide={decide}/>}
 {page==='agents'&&<Agents state={data} onVisit={choose}/>}
 {page==='missions'&&<Missions state={data} go={go} onVisit={choose}/>}
 {page==='upgrades'&&<Awards state={data} go={go}/>}
 {page==='admin'&&<Backstage live={live} state={data}/>}
 {page==='settings'&&<SettingsPage live={live} go={go}/>}
 </main></div>
 {notice&&<div className="toast" role="status"><span>{notice}</span><button aria-label="Dismiss" onClick={()=>setNotice('')}><X size={17}/></button></div>}
 <nav className="mobile-nav" aria-label="Main pages">{['factory','workshop','schedule','agents'].map(id=>Item(PLACES[id]))}<button aria-expanded={menu} className={menu||!['factory','workshop','schedule','agents'].includes(page)?'here':''} onClick={()=>{setEvents(false);setMenu(!menu)}}><i><Menu size={19}/></i>More</button></nav>
 </div>
}
export default App;
