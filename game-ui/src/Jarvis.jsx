import React,{useEffect,useRef,useState} from 'react';
import {Mic,MicOff,X,Send,Volume2,VolumeX,Square,Check} from 'lucide-react';
import {answerStatus,helpText,parseCommands,normaliseCommand,resolveEpisode} from './jarvisCommands.js';
import {question} from './ask.js';
import './jarvis.css';

/**
 * Hazway-style continuous voice session, adapted to Storyline's own host.
 * Props: {data, live, busy, episode, go(page), onFocusRoom(workerKey),
 * onPlan(), onRender(preview)}. All writes require a pending confirmation,
 * current live state, same episode, available capability, and host callback.
 */
export default function Jarvis(props){
 const [open,setOpen]=useState(false),[mode,setMode]=useState('idle'),[heard,setHeard]=useState(''),[reply,setReply]=useState(''),[typed,setTyped]=useState(''),[muted,setMuted]=useState(false),[pending,setPending]=useState(null);
 const host=useRef(props);host.current=props;
 const voice=useRef({armed:false,rec:null,restart:null,speakTimer:null,speaking:false,processing:false,generation:0,last:'',lastAt:0,muted:false});
 const pendingRef=useRef(null),runRef=useRef(null),ideasRef=useRef([]);
 const available=typeof window!=='undefined'&&!!(window.SpeechRecognition||window.webkitSpeechRecognition);
 const clearPending=()=>{pendingRef.current=null;setPending(null)};
 function stopRecognizer(){
  const v=voice.current,r=v.rec;v.rec=null;
  if(r){try{r.onresult=r.onerror=r.onend=null;r.abort()}catch{}}
 }
 function stopSpeech(){
  const v=voice.current;v.speaking=false;clearTimeout(v.speakTimer);
  if(window.speechSynthesis){try{window.speechSynthesis.cancel()}catch{}}
 }
 function endSession(message,quiet=false){
  const v=voice.current;v.armed=false;v.generation++;v.processing=false;
  clearTimeout(v.restart);stopRecognizer();stopSpeech();setMode('idle');
  if(message)setReply(old=>quiet&&old&&!old.startsWith('Listening.')?old:message);
 }
 function queueListen(delay=180){
  const v=voice.current;clearTimeout(v.restart);
  if(v.armed&&!v.processing&&!v.speaking&&!document.hidden)v.restart=setTimeout(()=>listen(),delay);
 }
 function listen(){
  const v=voice.current;if(!v.armed||v.rec||v.speaking||v.processing||document.hidden)return;
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SR){endSession('Voice recognition is not supported here. Type a command below.');return;}
  const r=new SR();v.rec=r;r.lang='en-GB';r.continuous=true;r.interimResults=true;r.maxAlternatives=1;
  const generation=v.generation;
  r.onstart=()=>{if(v.generation===generation&&v.armed)setMode('listening')};
  r.onresult=e=>{
   if(v.generation!==generation||v.speaking||v.processing||!v.armed)return;
   let final='',interim='';
   for(let i=e.resultIndex;i<e.results.length;i++){const result=e.results[i];if(result.isFinal)final+=' '+result[0].transcript;else interim+=' '+result[0].transcript}
   if(final.trim()){const phrase=final.trim(),norm=normaliseCommand(phrase),now=Date.now();if(norm!==v.last||now-v.lastAt>2200){v.last=norm;v.lastAt=now;runRef.current?.(phrase,true)}}
   else if(interim.trim())setHeard(interim.trim());
  };
  r.onerror=e=>{
   if(v.generation!==generation)return;
   if(['not-allowed','service-not-allowed','audio-capture','network'].includes(e.error)){endSession('The microphone is not available. You can still type.',true);}
  };
  r.onend=()=>{if(v.rec===r)v.rec=null;if(v.generation===generation&&v.armed)queueListen(180)};
  try{r.start();setMode('listening')}catch{v.rec=null;queueListen(350)}
 }
 function say(text,spoken){
  setReply(text);
  const v=voice.current;
  if(!spoken||!v.armed||v.muted||!window.speechSynthesis||!window.SpeechSynthesisUtterance){v.processing=false;setMode(v.armed?'listening':'idle');queueListen();return}
  stopRecognizer();stopSpeech();v.speaking=true;v.processing=false;setMode('speaking');
  const generation=v.generation;
  const finish=()=>{if(generation!==v.generation||!v.speaking)return;v.speaking=false;clearTimeout(v.speakTimer);setMode(v.armed?'listening':'idle');queueListen(260)};
  try{
   const utterance=new SpeechSynthesisUtterance(text.slice(0,450));utterance.lang='en-GB';utterance.rate=1.03;utterance.pitch=.96;
   const choices=window.speechSynthesis.getVoices().filter(x=>x.lang?.toLowerCase().startsWith('en-gb'));
   const pick=choices.find(x=>/natural|enhanced|premium/i.test(x.name))||choices.find(x=>x.localService)||choices[0];
   if(pick)utterance.voice=pick;
   utterance.onend=finish;utterance.onerror=finish;v.speakTimer=setTimeout(finish,18000);window.speechSynthesis.speak(utterance);
  }catch{finish()}
 }
 function startVoice(){
  setOpen(true);
  if(!available){setReply('Voice recognition is unavailable in this browser. Use the typed command field.');return}
  const v=voice.current;
  if(v.armed&&v.speaking){stopSpeech();setMode('listening');queueListen(100);return}
  if(v.armed){endSession('Voice session ended.');return}
  v.generation++;v.armed=true;v.last='';v.lastAt=0;setMode('listening');setReply('Listening. Ask for a studio update or open a room.');listen();
 }
 function eligible(intent,h){
  if(!h.live)return 'This is a recorded preview. Local job controls are locked.';
  if(h.busy)return 'The studio is busy. Try again when this action finishes.';
  if(intent.action==='ideas')return typeof h.onIdeas==='function'?null:'Story Room unavailable.';
  if(intent.action==='draftIdea')return typeof h.onDraftIdea==='function'&&intent.idea?null:'Request ideas first, then choose an idea number.';
  if(intent.action==='factory')return typeof h.onFactory==='function'?null:'Daily factory unavailable.';
  if(!h.episode?.id)return 'Select an actual episode first.';
  if(intent.action==='cast'&&typeof h.onCast!=='function')return 'Character Designer unavailable.';
  if(intent.action==='stage'&&typeof h.onStage!=='function')return 'Worker assignment is unavailable here.';
  if(intent.action==='plan'&&typeof h.onPlan!=='function')return 'Planning is unavailable here.';
  if(intent.action==='render'){
   if(typeof h.onRender!=='function'||!h.data?.capabilities?.[intent.preview?'render_preview':'render_full'])return 'The selected local render capability is not configured.';
   if(h.episode.render_job?.status==='running')return 'A render is already running.';
  }
  return null;
 }
 async function confirm(spoken=false){
  const v=voice.current,p=pendingRef.current,h=host.current;
  clearPending();
  if(!p){say('No action is awaiting confirmation.',spoken);return}
  const reason=eligible(p,h);
  if(reason||(p.episodeId!=null&&h.episode?.id!==p.episodeId)){say(reason||'The selected episode changed. Request the job again.',spoken);return}
  v.processing=true;stopRecognizer();setMode('processing');
  try{
   const result=p.action==='plan'?await h.onPlan():p.action==='stage'?await h.onStage(p.stage):p.action==='ideas'?await h.onIdeas():p.action==='draftIdea'?await h.onDraftIdea(p.idea):p.action==='factory'?await h.onFactory():p.action==='cast'?await h.onCast():await h.onRender(!!p.preview);
   if(p.action==='factory'){say(result?.status?'Factory result: '+result.status+(result.preview_blocker?' — '+result.preview_blocker:'')+'.':'No factory result confirmed.',spoken);return;}
   if(p.action==='cast'){say(result?.character_id?'Pinned approved cast '+result.character_id+' to this episode.':'No cast was confirmed.',spoken);return;}
   if(p.action==='ideas'){
    ideasRef.current=Array.isArray(result?.ideas)?result.ideas:[];
    say(ideasRef.current.length?'Original curated Story Room ideas (not live trend research): '+ideasRef.current.map((i,n)=>(n+1)+'. '+i.title+' — '+i.premise).join(' ')+' Say “create idea 1” to request a draft.':'No new ideas returned by the local Story Room.',spoken);return;
   }
   if(p.action==='draftIdea'&&result?.id){say('Draft '+result.id+' created: '+result.title+'. Open the storyboard or assign the writer next.',spoken);return;}
   if(p.action==='stage'&&result?.id){
    const value=result[p.stage];
    say(value?p.stage+' returned a recorded result for '+result.title+'. '+(p.stage==='review'?(value.passed?'Planning review passed; owner approval still required.':'Planning review failed; revise the episode.'):'Inspect the episode to review the result.'):'No stage result was confirmed. Check the workflow log.',spoken);return;
   }
   if(p.action==='plan'&&result?.id)say('Planning returned a real episode record. Open the storyboard to inspect it.',spoken);
   else if(p.action==='render'&&result?.status==='running')say('Render job started. Monitor the Render Farm.',spoken);
   else say('No new completion was confirmed by the local workspace. Check the workflow status.',spoken);
  }catch(error){say('Local action blocked: '+String(error?.message||'Check the studio workflow status.').slice(0,180),spoken)}
 }
 async function run(text,spoken=false){
  const v=voice.current;if(v.processing)return;
  const intents=parseCommands(text);setHeard(text);setTyped('');
  v.processing=true;stopRecognizer();stopSpeech();setMode('processing');
  const messages=[];let selectedEpisode;
  if(!intents.some(i=>i.kind==='confirm'))clearPending();
  if(intents.length&&intents.every(i=>i.kind==='unknown'||i.kind==='status')){let said;try{said=await question(text,setReply)}catch{said='I could not reach the studio.'}say(said,spoken);if(!v.armed)v.processing=false;return}
  for(const intent of intents){
   const h={...host.current,episode:selectedEpisode||host.current.episode};
   if(intent.kind==='stop'){clearPending();endSession('Standing by.');return}
   if(intent.kind==='confirm'){v.processing=false;await confirm(spoken);return}
   if(intent.kind==='cancel'){clearPending();messages.push('Pending action cancelled.');continue}
   if(intent.kind==='nav'){if(typeof h.go==='function'){h.go(intent.page);messages.push('Opened '+intent.label+'.')}else messages.push('Navigation unavailable.');continue}
   if(intent.kind==='room'){if(typeof h.onFocusRoom==='function'){h.onFocusRoom(intent.room);messages.push('Focused '+intent.label+'.')}else messages.push('Room focus unavailable.');continue}
   if(intent.kind==='episode'){
    const result=resolveEpisode(intent.query,h.data?.episodes||[]);
    if(result.error||typeof h.onSelectEpisode!=='function'){messages.push(result.error||'Episode selection unavailable.');break}
    selectedEpisode=result.episode;h.onSelectEpisode(selectedEpisode.id);h.go?.('workshop');
    messages.push('Selected EP '+selectedEpisode.id+': '+selectedEpisode.title+'.');continue;
   }
   if(intent.kind==='status'){messages.push(answerStatus(intent.topic,h));continue}
   if(intent.kind==='write'){
    if(intent.action==='draftIdea')intent.idea=ideasRef.current[intent.index-1];
    const reason=eligible(intent,h);
    if(reason){messages.push(reason);continue}
    const actionLabel=intent.action==='plan'?'Plan episode':intent.action==='stage'?'Run '+intent.stage+' worker':intent.action==='ideas'?'Find original Story Room ideas':intent.action==='draftIdea'?'Create draft: '+intent.idea.title:intent.action==='factory'?'Run today’s content factory':intent.action==='cast'?'Assign approved character':intent.preview?'Start preview render':'Start full-quality render';
    const episodeScoped=!['ideas','draftIdea','factory'].includes(intent.action);
    const request={...intent,episodeId:episodeScoped?h.episode.id:null,label:actionLabel};
    pendingRef.current=request;setPending(request);
    messages.push(actionLabel+(episodeScoped?' for “'+h.episode.title+'”':'')+'? Confirm below or say “confirm”.');break;
   }
   if(intent.kind==='blocked'){messages.push('I cannot approve, publish, delete or execute negated instructions. Use the protected workspace controls.');continue}
   messages.push(helpText);
  }
  say(messages.join(' ')||helpText,spoken);
 }
 runRef.current=run;
 useEffect(()=>{
  const onVisibility=()=>{if(document.hidden){stopRecognizer();clearTimeout(voice.current.restart)}else queueListen()};
  document.addEventListener('visibilitychange',onVisibility);
  return()=>{document.removeEventListener('visibilitychange',onVisibility);endSession()};
 },[]);
 const close=()=>{clearPending();endSession();setOpen(false)};
 const toggleMute=()=>{let next=!muted;setMuted(next);voice.current.muted=next;if(next&&voice.current.speaking){stopSpeech();setMode(voice.current.armed?'listening':'idle');queueListen()}};
 const active=mode==='listening'||mode==='speaking'||mode==='processing';
 return <div className="story-jarvis"><button className={'jarvis-launch '+(active?'jarvis-active':'')} onClick={()=>{if(open){close()}else startVoice()}} aria-label={open?'Close Jarvis':'Open Jarvis voice assistant'} aria-expanded={open}><Mic size={17}/><span>Jarvis</span><i/></button>
 {open&&<section className="jarvis-panel" role="region" aria-label="Jarvis studio assistant"><header><div className="jarvis-name"><span className={'jarvis-signal '+(active?'on':'')}/><div><b>Jarvis</b><small>{mode==='listening'?'Listening':mode==='speaking'?'Talking':mode==='processing'?'Working on it':'Ready'}</small></div></div><button className="jarvis-icon" title={muted?'Enable voice replies':'Mute voice replies'} aria-label={muted?'Enable voice replies':'Mute voice replies'} onClick={toggleMute}>{muted?<VolumeX size={17}/>:<Volume2 size={17}/>}</button><button className="jarvis-icon" aria-label="Close Jarvis" onClick={close}><X size={17}/></button></header>
 <div className="jarvis-dialog" aria-live="polite">{heard&&<p className="jarvis-heard">{heard}</p>}<p>{reply||'Ask what is happening, open a page, or say what to do next.'}</p></div>
 {pending&&<div className="jarvis-confirm"><b>{pending.label}</b><div><button onClick={()=>confirm(voice.current.armed)} disabled={!props.live||props.busy}><Check size={14}/> Confirm</button><button onClick={()=>{clearPending();say('Pending action cancelled.',false)}}>Cancel</button></div></div>}
 <form onSubmit={e=>{e.preventDefault();if(typed.trim())run(typed,false)}}><input value={typed} onChange={e=>setTyped(e.target.value)} placeholder="Ask Jarvis" aria-label="Typed Jarvis command"/><button className="jarvis-send" type="submit" disabled={!typed.trim()||mode==='processing'} aria-label="Send command"><Send size={16}/></button></form>
 {available&&<button className="jarvis-session" onClick={startVoice}>{mode==='speaking'?<><Mic size={16}/> Stop talking and listen</>:voice.current.armed?<><Square size={14}/> Stop listening</>:<><Mic size={16}/> Talk to Jarvis</>}</button>}
 <small className="jarvis-note">Your browser turns speech into words. Jarvis never approves or posts a video.</small>
 </section>}</div>
}
