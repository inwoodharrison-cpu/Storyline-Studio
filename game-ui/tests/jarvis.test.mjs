import test from 'node:test';import assert from 'node:assert/strict';
import {parseCommands,answerStatus} from '../src/jarvisCommands.js';
test('Hazway-style speech normalization and chained navigation',()=>{
 assert.deepEqual(parseCommands('Hey Jarvis, take me to the writers room then open storyboard'),[{kind:'room',room:'writer',label:"writers' room"},{kind:'nav',page:'editor',label:'storyboard'}]);
 assert.deepEqual(parseCommands('open research and show me analytics').map(x=>x.page),['research','analytics']);
 assert.equal(parseCommands('pull up the rendering form')[0].room,'renderer');
});
test('Writes distinct from status queries and protected actions',()=>{
 assert.deepEqual(parseCommands('start full render'),[{kind:'write',action:'render',preview:false}]);
 assert.deepEqual(parseCommands('render progress'),[{kind:'status',topic:'episode'}]);
 assert.equal(parseCommands("don't render this episode")[0].kind,'blocked');
 assert.equal(parseCommands('publish this video')[0].kind,'blocked');
 assert.equal(parseCommands('approve the cut')[0].kind,'blocked');
 assert.equal(parseCommands('open publishing calendar')[0].page,'schedule');
 assert.equal(parseCommands('confirm')[0].kind,'confirm');
});
test('Snapshot and audience answers do not invent data',()=>{
 const data={agents:[{is_working:true,label:'Writer'}],progression:{studio:{xp:490,level:5,title:'Producer'},audience:{available:false}},verified_publications:0};
 assert.match(answerStatus('studio',{data}),/^Recorded snapshot: Level 5/);
 assert.match(answerStatus('workers',{data,live:true}),/1 active: Writer/);
 assert.match(answerStatus('audience',{data}),/Authenticated audience metrics unavailable/);
 assert.match(answerStatus('episode',{data,live:true}),/No episode/);
});

test('safe episode resolution, independent worker assignment, and curated ideas',async()=>{
 const {resolveEpisode}=await import('../src/jarvisCommands.js');
 const episodes=[{id:4,title:'Six points on my clubcard'},{id:7,title:'Six points on my licence'}];
 assert.equal(resolveEpisode('4',episodes).episode.id,4);
 assert.equal(resolveEpisode('clubcard',episodes).episode.id,4);
 assert.match(resolveEpisode('six points',episodes).error,/More than one/);
 assert.match(resolveEpisode('no match',episodes).error,/No matching/);
 assert.deepEqual(parseCommands('open episode 4 then assign the writer'),[{kind:'episode',query:'4'},{kind:'write',action:'stage',stage:'script'}]);
 assert.deepEqual(parseCommands('find three funny video ideas'),[{kind:'write',action:'ideas'}]);
 assert.deepEqual(parseCommands('create idea two'),[{kind:'write',action:'draftIdea',index:2}]);
 assert.equal(parseCommands('open episode 4 then approve the cut')[0].kind,'blocked');
 assert.equal(parseCommands('open episode 4 and confirm')[0].kind,'blocked');
 assert.match(answerStatus('queue',{data:{episodes}}),/Recorded snapshot: 2 episodes/);
 assert.match(answerStatus('brief',{episode:{...episodes[0],review:{passed:true}},live:true}),/not creative approval/);
});

test('production recommendations follow actual workflow and not simulated activity',async()=>{
 const {nextProductionTask}=await import('../src/jarvisCommands.js');
 assert.match(nextProductionTask({status:'draft'}).label,/research/);
 assert.match(nextProductionTask({status:'researched'}).label,/writer/);
 assert.equal(nextProductionTask({review:{passed:false}}).page,'editor');
 assert.match(nextProductionTask({render_job:{status:'running'}}).label,/active render/);
 assert.match(nextProductionTask({approval:{decision:'approved'}}).label,/schedule/);
});

test('V1.2 factory and casting are protected local writes',()=>{
 assert.equal(parseCommands('run the content factory')[0].action,'factory');
 assert.equal(parseCommands('cast this episode')[0].action,'cast');
 assert.equal(parseCommands('open character library')[0].page,'characters');
 assert.equal(parseCommands('open admin')[0].page,'admin');
});
