// Music and battlefield noise for Smack Ops, all written here and played live, so there is nothing to download or license.
const hz=m=>440*Math.pow(2,(m-69)/12),rand=(a,b)=>a+Math.random()*(b-a);
const CHORDS=[[45,57,60,64],[41,53,57,60],[38,50,53,57],[40,52,56,59]];

export function createScore(rig,where){
  const{ac,music,noise,fire,burst,tone}=rig;
  let mode='off',next=0,step=0,wind=null,gunAt=0,boomAt=0,beatAt=0;
  const level=ac.createGain();level.gain.value=0;level.connect(music);
  const voice=(type,f,t,dur,vol,{cut=0,attack=.005,detune=0,to=f}={})=>{const o=ac.createOscillator(),g=ac.createGain();o.type=type;o.detune.value=detune;o.frequency.setValueAtTime(f,t);if(to!==f)o.frequency.exponentialRampToValueAtTime(to,t+dur);
    g.gain.setValueAtTime(.0001,t);g.gain.linearRampToValueAtTime(vol,t+attack);g.gain.exponentialRampToValueAtTime(.0001,t+dur);let n=o;if(cut){const l=ac.createBiquadFilter();l.type='lowpass';l.frequency.value=cut;o.connect(l);n=l}n.connect(g).connect(level);o.start(t);o.stop(t+dur+.05)};
  const hiss=(t,dur,f,vol,type='highpass')=>{const s=ac.createBufferSource(),l=ac.createBiquadFilter(),g=ac.createGain();s.buffer=noise;l.type=type;l.frequency.value=f;g.gain.setValueAtTime(vol,t);g.gain.exponentialRampToValueAtTime(.0001,t+dur);s.connect(l).connect(g).connect(level);s.start(t,Math.random()*.5,dur+.02)};
  const kick=(t,v)=>voice('sine',130,t,.28,v,{to:42});
  const snare=(t,v)=>{hiss(t,.16,1800,v);voice('triangle',190,t,.1,v*.7,{to:120})};
  // Lobby: war drums, a walking bass, a dark string bed and a brass call every other time round.
  function lobby(i,t,len){const bar=Math.floor(i/16),s=i%16,c=CHORDS[bar%4];
    if(!s){for(const n of c.slice(1))for(const d of[-9,8])voice('sawtooth',hz(n),t,len*17,.028,{cut:950,attack:len*5,detune:d});voice('sine',hz(c[0]-12),t,len*15,.16,{attack:.08})}
    if(s===0||s===8||s===10)kick(t,.5);if(s===4||s===12)snare(t,.16);if(!(s%2))hiss(t,.035,7000,s%4?.025:.05);
    if(bar%4===3&&s>11)snare(t,.05+(s-11)*.025);
    if([0,3,6,8,11,14].includes(s))voice('sawtooth',hz(c[0]+(s===14?7:0)),t,len*2.4,.09,{cut:520});
    if(bar%8>3&&(s===0||s===3)&&!(bar%2))for(const n of c.slice(1))voice('sawtooth',hz(n+12),t,len*(s?7:2.6),.032,{cut:2100,attack:.04})}
  // In a match it drops to a low pulse, so footsteps and shots stay clear.
  function match(i,t,len){const bar=Math.floor(i/16),s=i%16,c=CHORDS[Math.floor(bar/2)%4];
    if(!(s%2))voice('sawtooth',hz(c[0]-(s%8?0:12)),t,len*1.6,s%4?.035:.06,{cut:330});
    if(!s&&!(bar%2)){kick(t,.22);for(const n of c.slice(1,3))voice('sawtooth',hz(n),t,len*30,.012,{cut:700,attack:len*10})}
    if(bar%4===3&&(s===10||s===12||s===14))voice('sine',150-s*5,t,.22,.14,{to:60})}
  function windOn(on){if(on&&!wind){const s=ac.createBufferSource(),f=ac.createBiquadFilter(),g=ac.createGain(),o=ac.createOscillator(),depth=ac.createGain();s.buffer=noise;s.loop=true;f.type='bandpass';f.frequency.value=380;f.Q.value=.6;g.gain.value=.09;o.frequency.value=.11;depth.gain.value=170;o.connect(depth).connect(f.frequency);s.connect(f).connect(g).connect(rig.air);s.start();o.start();wind={s,o,g}}
    else if(!on&&wind){wind.s.stop();wind.o.stop();wind.g.disconnect();wind=null}}
  function tick(){
    if(ac.state!=='running')return;const now=ac.currentTime,w=where(),m=w.mode;
    if(m!==mode){mode=m;step=0;next=now+.1;level.gain.cancelScheduledValues(now);level.gain.setValueAtTime(0,now);if(m!=='off')level.gain.linearRampToValueAtTime(m==='match'?.55:1,now+1.2);windOn(m==='match');gunAt=now+rand(1,3);boomAt=now+rand(5,12)}
    if(m==='off')return;
    const len=60/(m==='match'?104:92)/4;if(next<now)next=now+.05;
    while(next<now+.35){(m==='match'?match:lobby)(step,next,len);step++;next+=len}
    if(m!=='match')return;
    // Fighting going on somewhere else, and your own heart when you are nearly down.
    if(now>gunAt){const kind=['rifle','smg','marksman','shotgun'][Math.floor(Math.random()*4)],n=kind==='marksman'||kind==='shotgun'?1:3+Math.floor(Math.random()*5),pan=rand(-.9,.9);for(let i=0;i<n;i++)fire(kind,rand(.04,.09),pan,i*.085,true);gunAt=now+rand(1.4,5)}
    if(now>boomAt){burst(1.6,420,.22,{to:50,dest:rig.air});tone(70,1.1,.16,{to:28});boomAt=now+rand(9,20)}
    if(w.alive&&w.hp<40&&now>beatAt){for(const at of[0,.17])tone(62,.13,at?.3:.45,{to:40,at});beatAt=now+(w.hp<20?.62:.9)}
  }
  const timer=setInterval(tick,90);
  return{stop(){clearInterval(timer);windOn(false);level.disconnect()}};
}
