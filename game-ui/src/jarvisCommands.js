/**
 * Local Storyline command adapter.
 * Adapted from the conservative normalization, host-dispatch and scoped
 * command design of the owner's Hazway Jarvis; no trading actions retained.
 * No network, provider calls, or hidden side effects in this module.
 */
const pages = [
 ['studio','studio floor','studio|studio floor|game|campus|home|world'],
 ['missions','missions','missions?|objectives?|mission board'],
 ['agents','agent roster','agents?|agent roster|team|staff|workers?|leaderboard'],
 ['workshop','reel workshop','reels?|workshop|reel workshop|production|video workshop'],
 ['editor','storyboard','storyboards?|editor|scene plan|scenes'],
 ['campaign','campaigns','campaigns?|campaign progress'],
 ['research','research library','research|research library|references?|reference library|source library'],
 ['schedule','publishing calendar','calendar|publishing calendar|release schedule|publishing|schedule'],
 ['analytics','analytics centre','analytics|analytics centre|analytics center|audience|performance'],
 ['upgrades','upgrades and achievements','upgrades?|achievements?|milestones?'],
 ['characters','character library','characters?|character library|cast library|character designer'],
 ['admin','studio admin','admin|studio admin|operations'],
 ['settings','settings','settings|preferences|graphics settings'],
];
const rooms = [
 ['research','research lab','research lab|research room'],
 ['writer',"writers' room","writers? room|writing room|writer's room"],
 ['storyboard','storyboard workshop','storyboard workshop|storyboard room'],
 ['reviewer','review cinema','review cinema|screening room|review room|cinema|theatre|theater'],
 ['renderer','render farm','render farm|render room|rendering room'],
 ['scheduler','scheduling office','scheduling office|schedule room'],
 ['publisher','publishing studio','publishing studio|publishing office'],
 ['analytics','analytics centre','analytics room|analytics office'],
];
export function normaliseCommand(input){
 return String(input||'').toLowerCase().trim().replace(/[’‘]/g,"'").replace(/\s+/g,' ')
  .replace(/^(?:(?:hey|hi|okay|ok|yo)[, ]+)?(?:jarvis|jervis|jar vis)[, ]*/,'')
  .replace(/^(?:right|okay|ok|yeah|so|um|er|uh)[, ]+/,'')
  .replace(/^(?:please|now|then)\s+/,'')
  .replace(/^(?:(?:can|could|will|would) you(?: please)?|i want you to|i'd like you to)\s+/,'')
  .replace(/^(?:take me|bring me|send me|switch me)(?: over)? to\s+/,'open ')
  .replace(/^let(?:'s| us) (?:look at|go to|switch to)\s+/,'open ')
  .replace(/^(?:pull up|open up|bring up|go to|switch to|look at|show me)\s+/,'open ')
  .replace(/\b(?:story board|story bored)\b/g,'storyboard')
  .replace(/\b(?:rendering farm|rendering form)\b/g,'render farm')
  .replace(/\b(?:real workshop|reel work shop)\b/g,'reel workshop')
  .replace(/\b(?:x p|ex pee)\b/g,'xp')
  .replace(/\s+please[.!?]*$/,'').replace(/[.!?]+$/,'').trim();
}
const blocked=q=>/\b(?:don't|do not|never|instead of|rather than|without)\s+(?:open|show|run|plan|render|start|approve|publish|delete|send|schedule)\b/.test(q)
 || (/^(?:publish|post|upload|approve|reject|delete|reset|remove|cancel|schedule|change settings|enable posting)\b/.test(q)&&!/^(?:cancel confirmation|cancel action)$/.test(q)) 
 || /\b(?:post|publish|upload)\s+(?:this|the|now|it|my|all)\b/.test(q);
const named=(q,rows)=>rows.find(([, , aliases])=>new RegExp('^(?:open|show|view|focus(?: on)?|visit)\\s+(?:the |my )?(?:'+aliases+')$').test(q)||new RegExp('^(?:the )?(?:'+aliases+')$').test(q));
function parseOne(input){
 const q=normaliseCommand(input);
 if(!q||q.length>220) return {kind:'help'};
 if(blocked(q)) return {kind:'blocked'};
 if(/^(?:stop listening|end (?:call|session)|goodbye|standby|stop call)$/.test(q))return {kind:'stop'};
 if(/^(?:confirm|confirm (?:planning|plan|render|preview|full render)|yes confirm)$/.test(q))return {kind:'confirm'};
 if(/^(?:cancel confirmation|no thanks|cancel action)$/.test(q))return {kind:'cancel'};
 if(/^(?:status|studio status|studio update|how(?:'s| is) (?:the )?studio|what(?:'s| is) happening|give me (?:an |a )?update|what(?:'s| is) the studio status)$/.test(q))return {kind:'status',topic:'studio'};
 if(/^(?:who(?:'s| is) working|which (?:agents|workers) are (?:active|working)|active workers|workers status|worker activity|how many (?:workers|agents) (?:are )?(?:working|active))$/.test(q))return {kind:'status',topic:'workers'};
 if(/^(?:what(?:'s| is) (?:the |my )?next (?:mission|objective|step)|next (?:mission|objective)|mission progress|campaign progress|how are (?:the )?missions (?:going|doing)|what should i do next)$/.test(q))return {kind:'status',topic:'mission'};
 if(/^(?:how many (?:references|sources)|reference count|research status)$/.test(q))return {kind:'status',topic:'research'};
 if(/^(?:what(?:'s| is) (?:the |my )?(?:studio )?(?:rank|level|xp)|how much xp|studio rank|studio level|studio xp)$/.test(q))return {kind:'status',topic:'studio'};
 if(/^(?:episode status|current episode|what(?:'s| is) (?:the |my )?(?:current|active|selected) episode|how(?:'s| is) (?:the |my )?episode|render (?:status|progress)|how(?:'s| is) (?:the )?render (?:going|doing))$/.test(q))return {kind:'status',topic:'episode'};
 if(/^(?:audience status|how many (?:views|posts|published videos)|any verified views|verified views|publishing status|how(?:'s| is) (?:the )?(?:content|analytics) (?:performing|doing))$/.test(q))return {kind:'status',topic:'audience'};
 if(/^(?:run (?:the |today's )?(?:content factory|daily factory|daily production)|start (?:the )?daily production)$/.test(q))return {kind:'write',action:'factory'};
 if(/^(?:cast (?:this|the|my|current|selected) episode|assign (?:the )?character designer|choose (?:a |the )?character)$/.test(q))return {kind:'write',action:'cast'};
 if(/^(?:plan (?:this|the|my|selected|current) episode|plan episode|start planning|run planning|run (?:the )?episode planning)$/.test(q))return {kind:'write',action:'plan'};
 if(/^(?:start |run )?(?:a |the )?(?:preview render|render (?:a |the )?preview|render (?:this|the|my|current|selected) episode preview)$/.test(q))return {kind:'write',action:'render',preview:true};
 if(/^(?:start |run )?(?:a |the )?(?:full(?: quality)? render|render (?:the )?full(?: quality)?(?: episode| cut| video)?|render (?:this|the|my|current|selected) episode full(?: quality)?)$/.test(q))return {kind:'write',action:'render',preview:false};
 const room=named(q,rooms); if(room)return {kind:'room',room:room[0],label:room[1]};
 const page=named(q,pages); if(page)return {kind:'nav',page:page[0],label:page[1]};
 if(/^(?:next (?:job|production task|production action)|what should (?:we|i) (?:produce|work on) next|what(?:'s| is) the next job)$/.test(q))return {kind:'status',topic:'nextJob'};
 if(/^(?:give me |show |open |list )?(?:the )?(?:production queue|episode queue|episodes|episode list)$/.test(q))return {kind:'status',topic:'queue'};
 if(/^(?:give me |show |open |read )?(?:the )?(?:episode brief|story brief|storyboard summary|review summary|review status|quality check)$/.test(q))return {kind:'status',topic:'brief'};
 if(/^(?:give me |show |open |list )?(?:the )?(?:daily missions|daily objectives|today's missions)$/.test(q))return {kind:'status',topic:'daily'};
 const select=q.match(/^(?:open|select|choose|switch to|focus on) (?:episode|reel) (.+)$/);
 if(select)return {kind:'episode',query:select[1]};
 const assignment=q.match(/^(?:(?:assign|ask|tell) (?:the )?(researcher|writer|storyboard artist|reviewer)(?: (?:to |on )?(?:work|start|review|write|research|plan)(?: (?:this|the|current) episode)?)?|(?:run|start) (research|script|storyboard|review)(?: stage)?|(?:write|research|review) (?:this|the|current) episode|(?:write|create) (?:the )?script|(?:create|build) (?:the )?storyboard)$/);
 if(assignment){const stage=({'researcher':'research','writer':'script','storyboard artist':'storyboard','reviewer':'review'})[assignment[1]]||assignment[2]||(q.startsWith('write')||q.includes('script')?'script':q.includes('storyboard')?'storyboard':q.startsWith('research')?'research':'review');return {kind:'write',action:'stage',stage};}
 if(/^(?:(?:find|generate|give me|suggest|develop) (?:three|3|some|new|original|funny|video|story|episode|comedy| )*ideas|(?:find|generate|suggest) (?:three|3) (?:funny )?(?:video )?ideas)$/.test(q))return {kind:'write',action:'ideas'};
 const idea=q.match(/^(?:create|draft|use|select) idea (\d{1,2}|one|two|three)$/);
 if(idea)return {kind:'write',action:'draftIdea',index:Number(idea[1])||({one:1,two:2,three:3})[idea[1]]};
 if(/^(?:help|what can you do|commands|hello|hi|jarvis)$/.test(q))return {kind:'help'};
 return {kind:'unknown'};
}
export function parseCommands(input){
 const whole=normaliseCommand(input);
 if(whole.length>600)return [{kind:'help'}];
 // A negated or irreversible action anywhere invalidates the chain rather
 // than inadvertently dispatching the affirmative fragment.
 if(blocked(whole))return [{kind:'blocked'}];
 const intents=whole.split(/\s+(?:and then|then|and (?=(?:open|select|show|view|go to|focus|what|who|how|run|start|plan|render|assign|write|review|find|confirm|publish|approve|delete|cancel)\b))\s*/i).filter(Boolean).map(parseOne);
 if(intents.length>5)return [{kind:'help'}];
 if(intents.some(i=>i.kind==='blocked')||(intents.length>1&&intents.some(i=>i.kind==='confirm')))return [{kind:'blocked'}];
 return intents;
}
// A title must resolve uniquely. Never infer an episode for an ambiguous request.
const titleKey=s=>String(s||'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
export function resolveEpisode(query,episodes=[]){
 const q=titleKey(query);if(!q)return {error:'Name an episode or give its exact episode number.'};
 const numeric=q.match(/^(?:number |ep )?(\d+)$/);if(numeric){const e=episodes.find(e=>Number(e.id)===Number(numeric[1]));return e?{episode:e}:{error:'No episode with that number.'};}
 const exact=episodes.filter(e=>titleKey(e.title)===q);
 const matches=exact.length?exact:episodes.filter(e=>titleKey(e.title).includes(q));
 return matches.length===1?{episode:matches[0]}:{error:matches.length?'More than one episode matches: '+matches.map(e=>e.title).slice(0,4).join('; ')+'. Give an exact title or number.':'No matching episode. Ask for the production queue.'};
}
export function nextProductionTask(e){
 if(!e)return {label:'Create an original draft',page:'workshop'};
 if(e.render_job?.status==='running')return {label:'Monitor the active render',page:'workshop'};
 if(e.approval?.decision==='rejected')return {label:'Revise the rejected cut in the original editor',page:'editor'};
 if(e.approval?.decision==='approved')return {label:e.schedule?'Inspect the recorded release schedule':'Set an owner-approved release schedule',page:'schedule'};
 if(e.render?.available)return {label:e.render.quality==='full'?'Watch and review the full cut':'Inspect the preview and prepare a full render',page:'workshop'};
 if(e.review?.passed===false||e.status==='review_failed')return {label:'Revise storyboard after failed planning review',page:'editor'};
 if(e.review?.passed===true)return {label:'Prepare or retry the local render',page:'workshop'};
 if(e.storyboard?.scenes?.length)return {label:'Assign the planning reviewer',page:'editor'};
 if(e.status==='scripted')return {label:'Assign the storyboard artist',page:'editor'};
 if(e.status==='researched')return {label:'Assign the writer',page:'workshop'};
 return {label:'Complete the research stage',page:'workshop'};
}
export const helpText='Ask for the production queue, daily missions or episode brief. Say “open episode 4”, “find three funny video ideas”, “assign the writer”, “plan this episode” or “start preview render”, “cast this episode” or “run the content factory”. Local jobs require confirmation.';
const count=v=>Number.isInteger(v)&&v>=0?v:null;
const number=v=>count(v)?.toLocaleString('en-GB')??'unavailable';
const readable=s=>String(s||'not recorded').replaceAll('_',' ');
export function answerStatus(topic,{data={},live=false,episode}={}){
 const prefix=live?'':'Recorded snapshot: ';
 const p=data.progression||{},studio=p.studio||{},workers=Array.isArray(data.agents)?data.agents:[];
 switch(topic){
 case 'workers':{
  const active=workers.filter(w=>w.is_working===true);
  return prefix+(active.length?active.length+' active: '+active.map(w=>w.label||w.name).join(', ')+'.':workers.length?workers.length+' workers, none recorded active.':'No worker state available.');
 }
 case 'mission':{
  const q=p.next_objective;
  return prefix+(q?q.label+'. '+number(q.progress)+' of '+number(q.target)+' complete.':p.campaign?.length?'Campaign objectives complete.':'No campaign data available.');
 }
 case 'research':return prefix+number(data.source_count)+' distinct retained references. Reference count is not an audience metric.';
 case 'episode':{
  if(!episode)return prefix+'No episode is selected.';
  const job=episode.render_job;
  return prefix+episode.title+'. '+readable(episode.status)+'. '+(job?.status==='running'?'Render: '+number(job.frames_rendered)+' of '+number(job.frames_total)+' frames.':job?.status?'Render '+readable(job.status)+'.':episode.render?.available?'Registered '+readable(episode.render.quality)+' video available.':'No available registered video.');
 }
 case 'queue':{
  const episodes=Array.isArray(data.episodes)?data.episodes:[];
  return prefix+(episodes.length?episodes.length+' episodes. '+episodes.slice(0,8).map(e=>'EP '+e.id+': '+e.title+' ('+readable(e.status)+')').join('; ')+'.':'No episodes recorded.');
 }
 case 'daily':return prefix+((p.daily||[]).length?p.daily.map(m=>m.label+': '+number(m.progress)+' of '+number(m.target)).join('; ')+'.':'No daily missions available.');
 case 'nextJob':return prefix+(episode?episode.title+': ':'')+nextProductionTask(episode).label+'.';
 case 'brief':{
  if(!episode)return prefix+'No episode selected.';
  const scenes=episode.storyboard?.scenes||[];
  return prefix+episode.title+'. '+(episode.premise||'No premise recorded.')+' '+scenes.length+' storyboard scenes. '+(episode.review?.passed===true?'Planning review passed. This is not creative approval.':episode.review?.passed===false?'Planning review failed.':'Planning review not recorded.')+' '+(episode.approval?.decision?'Owner decision: '+episode.approval.decision+'.':'No owner approval recorded.');
 }
 case 'audience':{
  const a=p.audience;
  return prefix+number(data.verified_publications)+' verified public uploads. '+(a?.available&&count(a.highest_verified_views)!==null?'Highest verified views: '+number(a.highest_verified_views)+'.':'Authenticated audience metrics unavailable.');
 }
 default:return prefix+(count(studio.level)!==null?'Level '+studio.level+', '+(studio.title||'studio')+'. '+number(studio.xp)+' earned XP. ':'Studio rank unavailable. ')+(workers.length?workers.filter(w=>w.is_working===true).length+' of '+workers.length+' workers active.':'No worker status available.');
 }
}
