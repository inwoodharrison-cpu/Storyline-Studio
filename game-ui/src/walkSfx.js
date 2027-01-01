// The film's sound, from the Earshot library (rendered into ./sfx). Every sound is tied to something you can see:
// the times below are the same ones walkVerbs.js and walkStudio.js use to move things.
const FILES=import.meta.glob(['./sfx/*.ogg','!./sfx/boost_*.ogg'],{eager:true,query:'?url',import:'default'});

export async function loadSfx(ac){
  const out={};
  await Promise.all(Object.entries(FILES).map(async([path,url])=>{
    const name=path.slice(6,-4),r=await fetch(url);if(!r.ok)throw Error('A sound did not load: '+name);
    const buf=await ac.decodeAudioData(await r.arrayBuffer());
    // Where the sound really starts, so that a hit lands on the frame of the hit.
    const d=buf.getChannelData(0);let top=0;for(let i=0;i<d.length;i+=4)top=Math.max(top,Math.abs(d[i]));
    let from=0;while(from<d.length&&Math.abs(d[from])<top*.2)from++;
    out[name]={buf,onset:Math.min(from/buf.sampleRate,.6)};
  }));
  return out;
}

const FLOORS={tile:'step_tile',pave:'step_stone',asphalt:'step_stone',plank:'step_wood',parquet:'step_wood',deck:'step_wood',knit:'step_soft',velvet:'step_soft',grass:'step_grass',metal:'step_metal'};
const AMBIENCE={kitchen:['amb_fridge','amb_room'],street:['amb_town'],shop:['amb_shop'],bedroom:['amb_night'],field:['amb_field'],parking:['amb_town'],station:['amb_works'],portrait:['amb_room'],laundry:['washer'],aircraft_cabin:['amb_cabin'],cockpit:['amb_cabin'],runway:['amb_cabin','amb_town'],terminal:['amb_shop'],baggage_claim:['amb_works']};
// The noise a thing makes once it has landed.
const OWN={duck:'duck',bell:'bell',clock:'tick',alarm:'timer',checkout:'till',cash:'till',coin:'coins',note:'note',bank_card:'paper',phone:'phone',kettle:'whistle',bus:'horn',car:'horn',bike:'bell',storm_cloud:'amb_rain',toaster:'timer',receipt:'paper',letter:'paper',clipboard:'paper',price_tag:'paper',keys:'coin',trolley:'wheels',umbrella:'flap',crisps:'unroll',shopping_bag:'unroll',parcel:'wood',bin:'wood',door:'door',vending_machine:'till',cinecam:'camera'};
const CUPS=['mug','jug','teaset','milk','soup'];
// How fast each walking moment walks, as set in walkVerbs.js.
const PACE={carry:2.2,run:5,follow:2.2,legs:2.2,chase:7,ride:0,steal:6,push:1.3,call:1.6};

// For each kind of moment: [sound, seconds from its start, loudness, longest it may play].
function moment(name,d,beat){
  const S=[],add=(s,at,gain=.7,len)=>S.push([s,at,gain,len]);
  const card=()=>{add('whoosh_soft',0,.5);add('wood',.3,.7)};
  const pops=(n,gap,from=.1)=>{for(let i=0;i<n;i++)add('pop',from+i*gap,.5)};
  ({
    says:card,wants:card,note:()=>{card();add('paper',.05,.6)},number:card,day:card,
    show:()=>add('whoosh_soft',0,.5),hold:()=>add('whoosh_soft',0,.4),
    pay:()=>{add('note',.1,.7);add('note',.55,.6);for(let i=0;i<5;i++)add('coin',.7+i*.24,.55,.4)},
    feed:()=>{add('bite',.7,.8);add('bite',1.15,.7);add('pop',d*.6,.5)},
    grow:()=>add('grow',Math.max(0,d*.75-1.47),.6),
    giant:()=>add('thud',0,.8),
    shrink:()=>{add('shrink',0,.5,d*.8);add('pop',d*.75,.6)},
    multiply:()=>pops(7,.14),swarm:()=>pops(8,.14),
    pile:()=>{for(let i=0;i<12;i+=2)add('set',.35+i*.09,.8)},
    crowd:()=>add('cheer',.1,.4,d),
    help:()=>add('set',d*.5,.8),
    slam:()=>{add('slam',.35,.9);add('thud',.37,.7)},hit:()=>{add('slam',.35,.9);add('thud',.37,.7)},
    throw:()=>{add('whoosh',.3,.8);add('thud',.3+d*.6,.9)},
    drop:()=>{add('whoosh_soft',.15,.5);add('thud',.5,1);add('box',.52,.35)},
    shout:()=>add('whoosh_soft',.1,.6),
    bark:()=>{add('dog',.15,.8);add('dog',.75,.7)},
    sneeze:()=>{add('gasp',Math.max(0,d*.35-.6),.6,.6);add('sneeze',d*.35,.9);add('splash_small',d*.35+.25,.4)},
    boom:()=>{add('bubble',.05,.5,d*.35);add('boom',d*.35,.9);add('burst',d*.35,.5)},
    boil:()=>add('boil',0,.5,d),
    rain:()=>add('amb_rain',0,.7,d),
    flood:()=>{add('pour',.1,.7,d);add('splash_small',.6,.5);add('splash',d*.6,.6)},
    cry:()=>{add('pour',.1,.7,d);add('splash_small',.6,.5)},
    spill:()=>beat.with&&beat.with!=='coin'?add('pour',.2,.7,d):add('coins',.5,.8,d),
    sit:()=>{add('set',.3,.8);add('creak',.35,.35,1.2)},
    push:()=>add('wheels',0,.5,d),
    dance:()=>{add('clap',.2,.25,Math.min(2,d));add('cheer',.4,.25,Math.min(2,d))},
    hug:()=>add('sparkle',0,.3,Math.min(2,d)),
    hide:()=>{add('wood',.15,.7);add('flap',.2,.5)},
    floor:()=>{add('unroll',0,.7);add('set',.35,.8)},
    bed:()=>{add('unroll',.25,.6);add('snore',.8,.5,d-.8)},
    call:()=>add('phone',.05,.6,Math.min(1.6,d)),
    door:()=>{add('set',.3,.7);add('knock',.35,.8);add('door',d*.4,.7,1.6)},
    knock:()=>{add('knock',.1,.9);add('door',d*.4,.7,1.6)},
    wear:()=>{add('set',.45,.7);add('whoosh_soft',.6,.5)},
    wait:()=>{for(let t=.1;t<d;t+=.5)add('tick',t,.35,.2)},
    ride:()=>add('roll',0,.6,d),
    steal:()=>{add('coins',.1,.4,1);add('coin',.8,.4,.4)},
  })[name]?.();
  return S;
}

export function score(sfx,ac,out,{shot,total,height,places,floorOf}){
  let seed=7;const vary=()=>.94+((seed=(seed*16807)%2147483647)/2147483647)*.12;
  function play(name,at,gain=.7,len,{rate=1,align=true,loop=false,fade=.08}={}){
    const s=sfx[name];if(!s||at>=total)return;
    const src=ac.createBufferSource(),g=ac.createGain();src.buffer=s.buf;src.playbackRate.value=rate;src.loop=loop;
    const start=Math.max(0,at-(align?s.onset/rate:0)),length=Math.min(len??(loop?total-start:s.buf.duration/rate),total-start);if(length<=.02)return;
    const edge=Math.min(fade,length/3);g.gain.setValueAtTime(loop?0:gain,start);if(loop)g.gain.linearRampToValueAtTime(gain,start+edge);
    g.gain.setValueAtTime(gain,start+length-edge);g.gain.linearRampToValueAtTime(0,start+length);
    src.connect(g).connect(out);src.start(start);src.stop(start+length+.02);
  }
  play('music',0,.1,total,{loop:true,fade:.4,align:false});
  shot.segments.forEach((sg,i)=>{
    const from=Math.max(0,sg.at-.1),to=i<shot.segments.length-1?shot.segments[i+1].at+.25:total;
    for(const a of AMBIENCE[sg.name]||['amb_room'])play(a,from,a==='washer'?.12:.22,to-from,{loop:true,fade:.35,align:false});
    if(i){play('unroll',sg.at-.12,.9,1.5,{rate:1.4});play('whoosh',sg.at,.45);for(let n=0;n<3;n++)play('pop',sg.at+.1+n*.16,.22,.25,{rate:vary()})}
    if(i%2)play('whoosh',sg.at-.15,.7,undefined,{rate:.85});
  });
  // Each thing whistles down, lands at .32 seconds and then makes its own noise.
  for(const x of shot.things.values()){const at=Math.max(0,x.at);
    play('whoosh_soft',at,.4);play(x.big?'thud':CUPS.includes(x.name)?'cup':'set',at+.32,x.big?.85:.9);
    if(OWN[x.name])play(OWN[x.name],at+.5,.5,1.5,{fade:.25});
  }
  for(const b of shot.beats){
    const d=b.end-b.at;
    for(const[name,at,gain,len]of moment(b.staging,d,b))if(at>=0&&at<d+.3)play(name,b.at+at,gain,len,{rate:name==='coin'||name==='pop'||name==='set'?vary():1});
    // Footsteps, one for every footfall of the walk.
    const pace=PACE[b.staging];if(pace){const every=Math.PI/(pace*2.15*Math.min(1,1.9/height+.15)),step=FLOORS[floorOf(b.at)]||'step_wood';for(let t=.08;t<d;t+=every)play(step,b.at+t,.5,Math.min(.3,every),{rate:vary()})}
  }
}
