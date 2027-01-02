// Most sounds are made on the spot; the board's boost is recorded (Earshot library). Each world has its own tune.
import boostGo from './sfx/boost_go.ogg?url';
import boostLoop from './sfx/boost_loop.ogg?url';
import stepStone from './sfx/step_stone.ogg?url';
import stepSoft from './sfx/step_soft.ogg?url';
import whooshSoft from './sfx/whoosh_soft.ogg?url';
import thud from './sfx/thud.ogg?url';
const TUNES={
  backlot:{bpm:104,root:48,scale:[0,2,4,7,9],wave:'triangle',chords:[0,-3,5,7]},breakfast:{bpm:118,root:53,scale:[0,2,4,7,9],wave:'triangle',chords:[0,5,-3,7]},garden:{bpm:96,root:50,scale:[0,2,4,7,9],wave:'sine',chords:[0,-3,-5,2]},
  pillows:{bpm:78,root:55,scale:[0,2,4,7,11],wave:'sine',chords:[0,-4,-7,-2]},laundry:{bpm:126,root:48,scale:[0,2,5,7,9],wave:'square',chords:[0,5,0,7]},neon:{bpm:112,root:45,scale:[0,3,5,7,10],wave:'sawtooth',chords:[0,-4,3,-2]},boss:{bpm:148,root:40,scale:[0,1,3,7,8],wave:'sawtooth',chords:[0,0,1,-2]}};
const hz=n=>440*Math.pow(2,(n-69)/12);
export function noises(on,music){
  let hummer=null,ctx=null,noise=null,bed=null,out=null,band=null,tune=null,stepAt=0,stepN=0,clankIn=4;
  const ready=()=>{if(!on())return null;if(!ctx){const A=window.AudioContext||window.webkitAudioContext;if(!A)return null;ctx=new A();out=ctx.createDynamicsCompressor();out.threshold.value=-14;out.connect(ctx.destination);band=ctx.createGain();band.gain.value=.5;band.connect(out);noise=ctx.createBuffer(1,ctx.sampleRate,ctx.sampleRate);const d=noise.getChannelData(0);for(let i=0;i<d.length;i++)d[i]=Math.random()*2-1}if(ctx.state==='suspended')ctx.resume();return ctx};
  const tone=(from,to,len,vol,type='sine',wait=0,into)=>{const c=ready();if(!c)return;const o=c.createOscillator(),g=c.createGain(),at=c.currentTime+wait;o.type=type;o.frequency.setValueAtTime(from,at);o.frequency.exponentialRampToValueAtTime(Math.max(20,to),at+len);g.gain.setValueAtTime(.0001,at);g.gain.linearRampToValueAtTime(vol,at+.006);g.gain.exponentialRampToValueAtTime(.0006,at+len);o.connect(g).connect(into||out);o.start(at);o.stop(at+len+.02)};
  const puff=(freq,len,vol,{to,q=.7,type='lowpass',wait=0,into}={})=>{const c=ready();if(!c)return;const s=c.createBufferSource(),f=c.createBiquadFilter(),g=c.createGain(),at=c.currentTime+wait;s.buffer=noise;f.type=type;f.Q.value=q;f.frequency.setValueAtTime(freq,at);if(to)f.frequency.exponentialRampToValueAtTime(to,at+len);g.gain.setValueAtTime(vol,at);g.gain.exponentialRampToValueAtTime(.0006,at+len);s.connect(f).connect(g).connect(into||out);s.start(at,Math.random()*.4);s.stop(at+len+.02)};
  const quiet=()=>{bed?.stop();bed=null};
  const clips={};let jet=null,jetOn=false;
  const clip=(name,url)=>{if(!(name in clips)){clips[name]=null;fetch(url).then(r=>r.arrayBuffer()).then(b=>ctx.decodeAudioData(b)).then(b=>clips[name]=b).catch(()=>delete clips[name])}return clips[name]};
  // The thruster: a kick as it lights, a steady roar while it burns, and it dies away when you let go.
  function thrust(on_){
    const c=ready();if(!c){jet?.src.stop();jet=null;jetOn=false;return}
    const go=clip('go',boostGo),loop=clip('loop',boostLoop),at=c.currentTime;
    if(on_&&!jetOn&&go){const s=c.createBufferSource(),g=c.createGain();s.buffer=go;g.gain.value=.55;s.connect(g).connect(out);s.start()}
    jetOn=on_;
    if(on_&&!jet&&loop){const src=c.createBufferSource(),g=c.createGain();src.buffer=loop;src.loop=true;g.gain.setValueAtTime(0,at);g.gain.linearRampToValueAtTime(.5,at+.18);src.connect(g).connect(out);src.start();jet={src,g}}
    else if(!on_&&jet){const old=jet;jet=null;old.g.gain.cancelScheduledValues(at);old.g.gain.setValueAtTime(old.g.gain.value,at);old.g.gain.linearRampToValueAtTime(0,at+.3);old.src.stop(at+.35)}
  }
  // Moving about uses recordings, never the same pitch twice, so running does not tick like a clock.
  const FEET={stone:stepStone,soft:stepSoft,whoosh:whooshSoft,thud};
  const hear=(name,vol,rate=1,low=0)=>{const c=ready();if(!c)return false;const b=clip(name,FEET[name]);if(!b)return false;const s=c.createBufferSource(),g=c.createGain();s.buffer=b;s.playbackRate.value=rate*(.92+Math.random()*.16);g.gain.value=vol;
    if(low){const f=c.createBiquadFilter();f.type='lowpass';f.frequency.value=low;s.connect(f).connect(g)}else s.connect(g);g.connect(out);s.start();return true};
  let foot=0;
  let lastCoin=0,coinRun=0;
  return{wake:()=>{const c=ready();if(c)for(const[n,u]of Object.entries(FEET))clip(n,u);return c},
    step:run=>{foot^=1;hear(foot?'soft':'stone',run?.2:.12,foot?.95:.82,run?2600:1800)},
    jump:()=>{hear('whoosh',.22,1.15,3200);hear('soft',.22,.8,1400)},flip:()=>{hear('whoosh',.3,1.5);tone(520,700,.16,.025)},land:()=>{hear('thud',.3,.8,1200);hear('soft',.2,.75,1600)},
    // A slide is one long skid of boot on floor, fading as you slow.
    slide:()=>{hear('whoosh',.25,.7,2400);puff(1500,.75,.2,{to:280,type:'bandpass',q:.9});puff(420,.6,.14,{to:120})},
    reel:()=>[660,880,1320].forEach((f,i)=>tone(f,f,.18,.1,'sine',i*.07)),open:()=>tone(420,700,.12,.09,'triangle'),hi:()=>{tone(520,780,.14,.1,'square');tone(780,620,.16,.08,'square',.13)},horn:()=>{tone(311,300,.5,.13,'sawtooth');tone(392,380,.5,.1,'sawtooth')},
    // Coins in a row climb the scale.
    coin(){const n=performance.now();coinRun=n-lastCoin<900?Math.min(coinRun+1,11):0;lastCoin=n;const f=hz(76+[0,2,4,5,7,9,11,12,14,16,17,19][coinRun]);tone(f,f,.1,.09,'square');tone(f*1.5,f*1.5,.16,.07,'square',.05)},
    pop:()=>{tone(700,120,.16,.16,'square');puff(2200,.14,.25,{to:400})},ouch:()=>{tone(300,90,.28,.2,'sawtooth');puff(700,.2,.3)},boing:()=>{tone(160,620,.3,.2,'sine');tone(320,900,.25,.07,'triangle',.03)},
    shout:()=>{tone(260,180,.34,.2,'sawtooth');tone(390,270,.34,.14,'square');puff(1500,.35,.35,{to:300,type:'bandpass'})},clap:()=>{puff(2600,.06,.7,{type:'highpass'});puff(900,.1,.5);tone(900,60,1.1,.1,'sine',.06)},flap:()=>{for(let i=0;i<5;i++)puff(700,.11,.3,{to:1700,wait:i*.1,type:'bandpass'})},ping:()=>{[0,.22,.44,.66].forEach(w=>tone(1200,1190,.5,.09,'sine',w))},
    dash:()=>{puff(500,.45,.5,{to:3600,type:'bandpass'});tone(120,520,.3,.14,'sawtooth')},grow:()=>tone(140,560,.45,.15,'triangle'),shrink:()=>tone(560,160,.35,.13,'triangle'),slam:()=>{tone(130,34,.5,.5,'sine');puff(420,.4,.7,{to:80})},copter:()=>{for(let i=0;i<30;i++)puff(360,.08,.2,{wait:i*.095,type:'bandpass'})},
    toss:()=>puff(800,.2,.25,{to:2200,type:'bandpass'}),tick:()=>tone(420,300,.07,.12,'triangle'),boom:()=>{tone(170,30,.7,.55,'sine');puff(2400,.6,.7,{to:120})},whirl:()=>{for(let i=0;i<9;i++)puff(500,.2,.3,{to:1500,wait:i*.19,type:'bandpass'})},ribbit:()=>{tone(150,260,.12,.2,'sawtooth');tone(190,330,.16,.2,'sawtooth',.12)},
    bell:()=>{[1,2.4,3.9,5.1].forEach((k,i)=>tone(620*k,615*k,.9/(i+1),.13/(i+1)))},whoosh:()=>puff(300,.7,.5,{to:2600,type:'bandpass'}),splash:()=>{puff(1800,.7,.55,{to:300});tone(260,60,.4,.15)},kick:()=>{tone(180,60,.14,.35);puff(900,.06,.3)},no:()=>{tone(210,200,.13,.12,'square');tone(170,160,.2,.12,'square',.14)},
    check:()=>[60,64,67,72].forEach((n,i)=>tone(hz(n+12),hz(n+12),.22,.11,'triangle',i*.07)),start:()=>[60,67,72].forEach((n,i)=>tone(hz(n),hz(n),.2,.13,'square',i*.09)),win:()=>[60,64,67,72,76,79].forEach((n,i)=>{tone(hz(n+12),hz(n+12),.45,.11,'square',i*.08);tone(hz(n),hz(n),.5,.1,'triangle',i*.08)}),
    // The pods under your feet: a low drone that climbs with speed and roars when you boost. Zero switches it off.
    thrust,
    hum(k,boost){if(!k)thrust(false);const c=ready();if(!c||!k){if(hummer){hummer.stop();hummer=null}return}
      clip('go',boostGo);clip('loop',boostLoop);thrust(!!boost);boost=false;
      if(!hummer){const g=c.createGain(),o=c.createOscillator(),o2=c.createOscillator(),n=c.createBufferSource(),f=c.createBiquadFilter(),ng=c.createGain();g.gain.value=0;o.type='sawtooth';o2.type='sine';n.buffer=noise;n.loop=true;f.type='bandpass';f.Q.value=.9;const lp=c.createBiquadFilter();lp.type='lowpass';lp.frequency.value=420;o.connect(lp).connect(g);o2.connect(g);n.connect(f).connect(ng).connect(g);g.connect(out);o.start();o2.start();n.start();hummer={g,o,o2,f,ng,stop:()=>{o.stop();o2.stop();n.stop();g.disconnect()}}}
      const at=c.currentTime;hummer.o.frequency.setTargetAtTime(52+k*70+(boost?34:0),at,.08);hummer.o2.frequency.setTargetAtTime(104+k*140+(boost?68:0),at,.08);hummer.f.frequency.setTargetAtTime(300+k*1500+(boost?1400:0),at,.1);hummer.ng.gain.setTargetAtTime(.1+k*.3+(boost?.4:0),at,.1);hummer.g.gain.setTargetAtTime(.035+k*.05+(boost?.03:0),at,.1)},
    trick:()=>{puff(900,.22,.3,{to:3400,type:'bandpass'});tone(420,880,.16,.1,'triangle',.04)},landed:n=>{puff(260,.18,.4);[0,4,7,12].slice(0,Math.min(4,n+1)).forEach((s,i)=>tone(hz(76+s),hz(76+s),.22,.09,'square',i*.06))},
    shutter:()=>{puff(3000,.04,.5,{type:'highpass'});puff(2000,.05,.4,{wait:.09,type:'highpass'})},
    clank:()=>{const f=380+Math.random()*500;tone(f,f*.92,.22,.018,'square');tone(f*2.7,f*2.6,.12,.01,'sine',.01)},
    // Called every frame with the place you are in: factory rumble, or that world's tune.
    play(place,dt){
      const c=ready();if(!c){quiet();return}
      if(place==='factory'){tune=null;if(!bed){const g=c.createGain(),n=c.createBufferSource(),f=c.createBiquadFilter(),o=c.createOscillator(),h=c.createGain();g.gain.value=0;g.gain.linearRampToValueAtTime(1,c.currentTime+2);n.buffer=noise;n.loop=true;f.type='lowpass';f.frequency.value=170;const ng=c.createGain();ng.gain.value=.09;n.connect(f).connect(ng).connect(g);o.type='triangle';o.frequency.value=58;h.gain.value=.018;o.connect(h).connect(g);g.connect(out);n.start();o.start();bed={stop:()=>{n.stop();o.stop();g.disconnect()}}}
        if((clankIn-=dt)<0){clankIn=3+Math.random()*7;this.clank()}return}
      quiet();const T=TUNES[place];if(!T||!music()||c.state!=='running')return;if(tune!==place){tune=place;stepN=0;stepAt=c.currentTime+.4}
      const beat=60/T.bpm/2;if(stepAt<c.currentTime-.5)stepAt=c.currentTime+.05;
      while(stepAt<c.currentTime+.18){const w=Math.max(0,stepAt-c.currentTime),bar=Math.floor(stepN/16)%4,i=stepN%16,root=T.root+T.chords[bar],seed=(stepN*7+bar*13+place.length*5)%11;
        if(i%4===0)tone(hz(root-12),hz(root-12),beat*2.6,.17,'triangle',w,band);if(i%8===6)tone(hz(root),hz(root),beat*1.2,.1,'triangle',w,band);
        if([0,3,4,6,8,10,11,14].includes(i)&&seed!==4){const n=root+24+T.scale[(seed+i)%5];tone(hz(n),hz(n),beat*1.5,T.wave==='sawtooth'?.035:T.wave==='square'?.03:.07,T.wave,w,band)}
        if(i%2===0&&place!=='pillows')puff(7000,.03,i%4===2?.07:.035,{type:'highpass',wait:w,into:band});if(i%8===4)puff(1700,.1,place==='pillows'?.05:.14,{type:'bandpass',wait:w,into:band});if(i%8===0)tone(120,42,.16,.26,'sine',w,band);
        stepN++;stepAt+=beat}},
    close:()=>{jet?.src.stop();jet=null;hummer?.stop();hummer=null;quiet();ctx?.close()}};
}
