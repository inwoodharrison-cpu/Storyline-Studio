// Arena sounds, made on the spot: shots, hits, reloads and blasts.
// A real clip, made with an old-style formant synth and bent into a cartoon voice.
import shitOnUrl from './shiton.wav?url';
import {render,VOICE} from './gunAudio.js';
import {createScore} from './soundscape.js';
export function createSfx(where){
  let ac=null,out=null,noise=null,muted=false,master=null,wet=null,music=null,score=null,mix={vol:1,music:true,voice:true},spoken=false;
  const apply=()=>{if(!ac)return;master.gain.value=muted?0:mix.vol;music.gain.value=mix.music?.75:0};
  // One master volume, and a short echo off the buildings for gunfire and blasts.
  const desk=()=>{master=ac.createGain();master.connect(ac.destination);music=ac.createGain();music.connect(master);wet=ac.createGain();wet.gain.value=.24;const conv=ac.createConvolver(),n=Math.floor(ac.sampleRate*1.5),ir=ac.createBuffer(2,n,ac.sampleRate);for(let c=0;c<2;c++){const d=ir.getChannelData(c);for(let i=0;i<n;i++)d[i]=(Math.random()*2-1)*Math.pow(1-i/n,3.2)}conv.buffer=ir;wet.connect(conv).connect(master);apply()};
  const ctx=()=>{if(!ac){ac=new(window.AudioContext||window.webkitAudioContext)();out=ac.createDynamicsCompressor();desk();out.connect(master);noise=ac.createBuffer(1,ac.sampleRate,ac.sampleRate);const d=noise.getChannelData(0);for(let i=0;i<d.length;i++)d[i]=Math.random()*2-1;if(where){score=createScore({ac,music,air:out,noise,fire:(...a)=>fire(...a),burst:(...a)=>burst(...a),tone:(...a)=>tone(...a)},where)}}if(ac.state!=='running'&&ac.state!=='closed')ac.resume()?.catch?.(()=>{});return ac};
  // Phones only let sound start inside a real tap (the finger lifting, a click or a key), so switch it on at the first one and again
  // after the phone has interrupted it. 'playback' keeps an iPhone's silent switch from muting the game.
  const unlock=()=>{if(muted)return;try{if(navigator.audioSession)navigator.audioSession.type='playback';const a=ctx();if(!spoken&&window.speechSynthesis){spoken=true;const u=new SpeechSynthesisUtterance(' ');u.volume=0;speechSynthesis.speak(u)}if(!unlock.done){const s=a.createBufferSource();s.buffer=a.createBuffer(1,1,a.sampleRate);s.connect(a.destination);s.start();unlock.done=true}}catch{}};
  const taps=['touchend','pointerup','mousedown','click','keydown'];for(const t of taps)addEventListener(t,unlock,true);
  const burst=(dur,freq,vol,{type='lowpass',q=.7,to=freq*.25,at=0,dest}={})=>{const a=ctx(),t=a.currentTime+at,s=a.createBufferSource(),f=a.createBiquadFilter(),g=a.createGain();s.buffer=noise;f.type=type;f.Q.value=q;f.frequency.setValueAtTime(freq,t);f.frequency.exponentialRampToValueAtTime(Math.max(40,to),t+dur);g.gain.setValueAtTime(vol,t);g.gain.exponentialRampToValueAtTime(.001,t+dur);s.connect(f).connect(g).connect(dest||out);s.start(t,Math.random()*.4);s.stop(t+dur+.02)};
  const tone=(f,dur,vol,{type='sine',to=f,at=0}={})=>{const a=ctx(),t=a.currentTime+at,o=a.createOscillator(),g=a.createGain();o.type=type;o.frequency.setValueAtTime(f,t);o.frequency.exponentialRampToValueAtTime(Math.max(20,to),t+dur);g.gain.setValueAtTime(vol,t);g.gain.exponentialRampToValueAtTime(.001,t+dur);o.connect(g).connect(out);o.start(t);o.stop(t+dur+.02)};
  const boom=v=>{burst(1.1,1800,1*v,{to:60});burst(1.4,900,.5*v,{to:60,dest:wet});tone(90,.8,.9*v,{to:24})};
  // Four takes of every gun, made ready before the first shot.
  const takes={},last={};
  const bank=kind=>takes[kind]||(takes[kind]=[1,2,3,4].map(seed=>{const a=ctx(),d=render(kind,a.sampleRate,seed),b=a.createBuffer(1,d.length,a.sampleRate);b.getChannelData(0).set(d);return b}));
  const fire=(kind,v,pan=0,at=0,far=false)=>{const a=ctx(),list=bank(kind),s=a.createBufferSource(),g=a.createGain();let i=Math.floor(Math.random()*list.length);if(i===last[kind])i=(i+1)%list.length;last[kind]=i;
    s.buffer=list[i];s.playbackRate.value=.975+Math.random()*.05;g.gain.value=v*(kind==='sniper'?.95:.7);let tail=s.connect(g);if(far){const l=a.createBiquadFilter();l.type='lowpass';l.frequency.value=900;tail=g.connect(l)}
    if(a.createStereoPanner){const p=a.createStereoPanner();p.pan.value=pan;tail=tail.connect(p)}tail.connect(out);tail.connect(wet);s.start(a.currentTime+at)};
  const play=f=>{if(muted)return;try{f()}catch{}};
  let voice=null;const fetchVoice=()=>voice||(voice=fetch(shitOnUrl).then(r=>r.arrayBuffer()).then(b=>ctx().decodeAudioData(b)).catch(()=>{voice=null;return null}));
  return{
    trick:()=>play(()=>{burst(.9,1500,.9,{to:80});for(const[f,at]of[[392,0],[523,.08],[659,.16],[1047,.26]])tone(f,.32,.3,{type:'sawtooth',at});fetchVoice().then(b=>{if(!b||muted)return;const a=ctx(),s=a.createBufferSource(),g=a.createGain();s.buffer=b;g.gain.value=1;s.connect(g).connect(a.destination);s.start(a.currentTime+.22)})}),
    preload:()=>play(()=>{fetchVoice();Object.keys(VOICE).forEach(bank)}),

    wake:()=>play(ctx),set muted(m){if(m!==muted){muted=m;apply()}},mix(v){mix={vol:v.vol??1,music:v.music!==false,voice:v.voice!==false};apply()},
    // The announcer is the voice built into your phone or computer.
    announce:text=>play(()=>{if(!mix.voice||!mix.vol||!window.speechSynthesis)return;const u=new SpeechSynthesisUtterance(text);u.lang='en-GB';u.rate=1.08;u.pitch=.65;u.volume=mix.vol;speechSynthesis.cancel();speechSynthesis.speak(u)}),
    whiz:pan=>play(()=>{burst(.16,7000,.5,{type:'bandpass',q:5,to:900});tone(2300,.12,.07,{to:500})}),
    impact:v=>play(()=>{burst(.07,2600,.35*v,{type:'bandpass',q:1.4,to:500});if(Math.random()<.35)tone(3400,.18,.09*v,{to:1500,at:.01})}),
    shell:()=>play(()=>{for(const[at,f,v]of[[.38,5200,.07],[.5,4600,.045],[.57,5600,.025]])tone(f+Math.random()*300,.05,v,{type:'triangle',at})}),
    die:()=>play(()=>{tone(150,.9,.4,{type:'sawtooth',to:38});burst(.6,700,.4,{to:80})}),
    respawn:()=>play(()=>{tone(300,.35,.16,{type:'triangle',to:900});burst(.3,1200,.16,{type:'bandpass',to:4200})}),
    count:go=>play(()=>{if(go){for(const f of[392,523,659])tone(f,.55,.16,{type:'sawtooth'})}else{tone(660,.09,.2,{type:'square'});burst(.08,300,.3)}}),get state(){return ac?.state||'none'},drop:()=>{score?.stop();for(const t of taps)removeEventListener(t,unlock,true)},
    shot:(kind,v=1,pan=0)=>{if(v>.02)play(()=>fire(kind,Math.min(1,v),pan))},
    boom:(v=1)=>play(()=>boom(v)),
    hit:()=>play(()=>{tone(1750,.045,.3,{type:'square',to:1300});burst(.03,6000,.25,{type:'highpass'})}),
    head:()=>play(()=>{tone(2600,.12,.35,{type:'triangle'});tone(3900,.16,.2)}),
    kill:()=>play(()=>{tone(880,.09,.28,{type:'triangle'});tone(1320,.16,.28,{type:'triangle',at:.07})}),
    medal:()=>play(()=>{[660,880,1320].forEach((f,i)=>tone(f,.18,.2,{type:'triangle',at:i*.07}))}),
    hurt:()=>play(()=>{tone(110,.14,.4,{to:60});burst(.08,900,.3)}),
    empty:()=>play(()=>tone(900,.03,.15,{type:'square'})),
    // Magazine out, magazine in, a slap, and the bolt if the gun ran dry. Returns a stop for a cancelled reload.
    reload:(d,empty)=>{let bus=null;play(()=>{bus=ctx().createGain();bus.connect(out);const c=(dur,f,v,at,q=4)=>burst(dur,f,v,{type:'bandpass',q,at:d*at,dest:bus});
      c(.05,2600,.4,.18,5);c(.09,900,.25,.21,2);c(.06,1700,.45,.62);c(.05,520,.5,.69,1.5);if(empty){c(.07,2100,.5,.8);c(.06,3300,.55,.9,5)}});return()=>{try{bus?.disconnect()}catch{}}},
    flash:d=>play(()=>{burst(.3,5000,.9,{type:'highpass'});tone(3100,d,.14,{to:2900})}),
    hiss:()=>play(()=>burst(2.4,3200,.35,{type:'bandpass',to:900})),
    clink:()=>play(()=>burst(.05,4200,.3,{type:'bandpass',q:9})),
    bolt:()=>play(()=>fire('bolt',.75,0,.32)),
    swap:()=>play(()=>burst(.09,1500,.25,{type:'bandpass',q:2})),
    step:v=>play(()=>burst(.06,420,.16*v)),
    slide:()=>play(()=>burst(.5,1400,.25,{to:300})),
    jump:()=>play(()=>burst(.09,700,.2)),
    pad:()=>play(()=>{tone(180,.45,.35,{type:'sawtooth',to:900});burst(.4,2000,.2,{type:'bandpass',to:4000})}),
    ui:()=>play(()=>tone(520,.05,.15,{type:'triangle',to:760})),
    end:win=>play(()=>{(win?[523,659,784,1046]:[392,330,262,196]).forEach((f,i)=>tone(f,.35,.25,{type:'triangle',at:i*.16}))}),
  };
}
