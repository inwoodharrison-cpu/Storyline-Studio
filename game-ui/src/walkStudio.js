// The film studio. A take is one unbroken shot: the camera glides to whatever is being said, each thing
// appears on its word, each verb is acted out, and the place changes around the narrator (the floor rolls up
// like a rug and the next one unrolls). No cuts. Recorded with its voice, one-word captions and sound.
import * as THREE from 'three';
import {animate} from './walkAnim.js';
import {loadProps} from './walkAssets.js';
import {prepare} from './walkKit.js';
import {buildPlace,FLOOR,PLACES,makeProp,isBig,SET_PROPS} from './walkSets.js';
import {piece} from './walkKit.js';
import {performVerb,setCardMaker,VERB_SOUND} from './walkVerbs.js';

const AT=new THREE.Vector3(0,0,320),FPS=30;
const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v)),ease=k=>k*k*(3-2*k),back=k=>1+2.7*(k-1)**3+1.7*(k-1)**2;
const STRIPS=24;
const json=async url=>{const r=await fetch(url,{cache:'no-store'});if(!r.ok)throw Error((await r.json().catch(()=>({}))).error||'The studio could not be reached.');return r.json()};
export const studioQueue=()=>json('/api/studio/queue').then(d=>d.scripts);

// Who plays whom. The boss tells the story; the rest of the cast take the named parts.
const PART={dex:2,pip:1,milo:5,captain:3,clerk:4,barry:2,merv:5};
const NAMES=['The Director','Big Ears','Ginger Man','Wide Head','Pineapple Man','Tiny Grandad'];
export const leadFor=script=>1+(script.id*7)%5;

// 16-bit WAV, which every editor can read.
function wav(buffer){
  const n=buffer.length,ch=buffer.numberOfChannels,data=new DataView(new ArrayBuffer(44+n*ch*2)),word=(at,s)=>[...s].forEach((c,i)=>data.setUint8(at+i,c.charCodeAt(0)));
  word(0,'RIFF');data.setUint32(4,36+n*ch*2,true);word(8,'WAVE');word(12,'fmt ');data.setUint32(16,16,true);data.setUint16(20,1,true);data.setUint16(22,ch,true);data.setUint32(24,buffer.sampleRate,true);data.setUint32(28,buffer.sampleRate*ch*2,true);data.setUint16(32,ch*2,true);data.setUint16(34,16,true);word(36,'data');data.setUint32(40,n*ch*2,true);
  const list=[...Array(ch)].map((_,c)=>buffer.getChannelData(c));for(let i=0,at=44;i<n;i++)for(let c=0;c<ch;c++,at+=2)data.setInt16(at,Math.max(-1,Math.min(1,list[c][i]))*32767,true);
  return new Blob([data.buffer],{type:'audio/wav'});
}

// ---- sound made here, so nothing needs a licence ----
function foley(ac,out){
  const tone=(at,f0,f1,len,type='sine',gain=.18)=>{const o=ac.createOscillator(),g=ac.createGain();o.type=type;o.frequency.setValueAtTime(f0,at);o.frequency.exponentialRampToValueAtTime(Math.max(30,f1),at+len);
    g.gain.setValueAtTime(0,at);g.gain.linearRampToValueAtTime(gain,at+.012);g.gain.exponentialRampToValueAtTime(.001,at+len);o.connect(g).connect(out);o.start(at);o.stop(at+len+.05)};
  const hiss=(at,len,freq,gain=.16,sweep=1)=>{const n=ac.sampleRate*len|0,b=ac.createBuffer(1,n,ac.sampleRate),d=b.getChannelData(0);for(let i=0;i<n;i++)d[i]=(Math.random()*2-1)*(1-i/n);
    const s=ac.createBufferSource(),f=ac.createBiquadFilter(),g=ac.createGain();s.buffer=b;f.type='bandpass';f.frequency.setValueAtTime(freq,at);f.frequency.exponentialRampToValueAtTime(freq*sweep,at+len);g.gain.value=gain;s.connect(f).connect(g).connect(out);s.start(at)};
  return{
    whoosh:at=>hiss(at,.28,500,.2,5),
    pop:at=>tone(at,320,760,.12,'triangle',.2),
    boing:at=>{tone(at,180,520,.16,'sine',.22);tone(at+.14,520,240,.2,'sine',.16)},
    thud:at=>{tone(at,140,48,.24,'sine',.3);hiss(at,.1,220,.14)},
    coins:at=>{for(let i=0;i<5;i++)tone(at+i*.07+Math.random()*.03,2100+i*170,2000+i*150,.18,'triangle',.07)},
    splash:at=>{hiss(at,.5,900,.18,.35);tone(at,300,90,.2,'sine',.1)},
    knock:at=>{for(let i=0;i<3;i++){tone(at+i*.16,190,80,.08,'square',.12);hiss(at+i*.16,.04,500,.1)}},
    buzz:at=>{for(let i=0;i<7;i++)tone(at+i*.07,i%2?880:940,i%2?870:930,.05,'square',.06)},
    rustle:at=>{hiss(at,.6,1400,.1,.3);hiss(at+.15,.5,600,.08,2)},
    ding:at=>{tone(at,1320,1310,.7,'sine',.13);tone(at,1980,1970,.5,'sine',.07)},
    steps:(at,len)=>{for(let t=0;t<len;t+=.3)hiss(at+t,.07,300,.11)},
    // A light, quiet tune under the whole thing: a plucked bass and an off-beat chime.
    music:(at,len)=>{const notes=[110,110,146.8,130.8];for(let i=0,t=0;t<len;i++,t+=.5){tone(at+t,notes[(i>>2)%4],notes[(i>>2)%4]*.99,.3,'triangle',.07);if(i%2)tone(at+t+.25,notes[(i>>2)%4]*4,notes[(i>>2)%4]*4,.14,'sine',.022)}}
  };
}

export function createStudio({scene,toy,camera,renderer,look,frameSize,restore,quality=()=>'high'}){
  let W=1080,H=1920;
  const stage=new THREE.Group();stage.position.copy(AT);stage.visible=false;scene.add(stage);
  const actors=new Map(),places=new Map(),pools=new Map();
  // A soft key and a coloured rim, so faces read on a small screen.
  const key=new THREE.PointLight('#fff1da',14,16,1.8);key.position.set(-2.5,3.4,3.5);const rim=new THREE.PointLight('#8fb6ff',10,14,1.8);rim.position.set(3.4,3,-2);stage.add(key,rim);
  // The studio's seamless backdrop: two colours that melt into the next place's colours.
  const top=new THREE.Color('#cfe8ff'),low=new THREE.Color('#fff3dc');
  const dome=new THREE.Mesh(new THREE.SphereGeometry(45,48,24),new THREE.ShaderMaterial({side:THREE.BackSide,fog:false,uniforms:{top:{value:top},low:{value:low}},
    vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:'uniform vec3 top,low;varying vec3 d;float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}void main(){vec3 n=normalize(d);vec3 c=mix(low,top,smoothstep(-.02,.42,n.y));c*=1.+.12*exp(-40.*n.y*n.y)+(h(gl_FragCoord.xy)-.5)*.015;gl_FragColor=vec4(c,1.);}'}));
  dome.renderOrder=-9;stage.add(dome);
  const ground=new THREE.Mesh(new THREE.CircleGeometry(44,64),new THREE.MeshStandardMaterial({roughness:.92}));ground.rotation.x=-Math.PI/2;ground.position.y=-.07;ground.receiveShadow=true;stage.add(ground);
  // Shafts of light falling across the set.
  const shaft=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,uniforms:{t:{value:0}},
    vertexShader:'varying vec2 u;varying vec3 n,v;void main(){u=uv;vec4 p=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);v=-p.xyz;gl_Position=projectionMatrix*p;}',
    fragmentShader:'uniform float t;varying vec2 u;varying vec3 n,v;void main(){float edge=pow(abs(dot(normalize(n),normalize(v))),2.5);float dust=.8+.2*sin(u.y*23.+t*.7+u.x*31.);gl_FragColor=vec4(vec3(1.,.93,.78),edge*dust*.085*smoothstep(0.,.35,u.y)*smoothstep(1.,.6,u.y));}'});
  for(const[x,z,r]of[[-2.4,-2.2,.55],[-1.2,-3,.4],[2.9,-2.8,.45]]){const c=new THREE.Mesh(new THREE.CylinderGeometry(r*.35,r*1.5,7,32,1,true),shaft);c.position.set(x,2.9,z);c.rotation.z=-.36*Math.sign(-x||1);stage.add(c)}
  // Rising water, for floods.
  const water=new THREE.Mesh(new THREE.BoxGeometry(FLOOR.w,1,FLOOR.d),new THREE.MeshPhysicalMaterial({color:'#3fb6ea',transparent:true,opacity:.55,roughness:.06,metalness:.1,clearcoat:1,depthWrite:false}));water.visible=false;stage.add(water);
  let take=null,shot=null;

  const actor=who=>{if(!actors.has(who)){const a=toy(who);a.g.removeFromParent();stage.add(a.g);actors.set(who,{...a,who,wave:0,phase:0,face:0})}return actors.get(who)};

  // ---- places: a floor that rolls out and pieces that spring up ----
  function place(name){
    if(places.has(name))return places.get(name);
    const built=buildPlace(name),group=new THREE.Group(),[tex,colour]=built.floor,strips=[];
    for(let i=0;i<STRIPS;i++){const d=FLOOR.d/STRIPS,g=piece(k=>k.with({tex,rough:.62}).box(colour,FLOOR.w,.08,d+.012,0,-.04,-FLOOR.d/2+d*(i+.5),0,0));strips.push(g);group.add(g)}
    const roll=piece(k=>{k.with({tex,rough:.6}).cyl(colour,.5,.5,FLOOR.w,0,0,0,0,Math.PI/2,40);k.cyl('#f4ead8',.22,.22,FLOOR.w+.06,0,0,0,0,Math.PI/2,32)});group.add(roll);
    for(const b of built.bits)group.add(b.g);
    stage.add(group);group.visible=false;const p={group,strips,roll,bits:built.bits,sky:built.sky.map(c=>new THREE.Color(c)),name};places.set(name,p);return p;
  }
  // Where everything about the place stands at time t. Segments are [{at,end,place}] in order.
  function scenery(segments,t){
    const state=new Map();
    segments.forEach((sg,n)=>{
      const first=n===0,last=n===segments.length-1,enter=first?1:clamp((t-sg.at+.12)/.75),leave=last?0:clamp((t-sg.end+.5)/.55),front=Math.min(enter,1-leave);
      const live=(first||t>sg.at-.12)&&(last||t<sg.end+.35);if(!live)return;
      const p=sg.place,was=state.get(p.name);if(was&&was.front>front)return;
      state.set(p.name,{p,front,n,sg,first,last});
    });
    for(const p of places.values())p.group.visible=state.has(p.name);
    for(const{p,front,n,sg,first,last}of state.values()){
      p.group.position.y=(n%2)*.006;
      p.strips.forEach((g,i)=>g.visible=i/STRIPS<front-.001);
      const r=.09+.3*(1-front);p.roll.visible=front>.01&&front<.99;p.roll.position.set(0,r*.9,-FLOOR.d/2+FLOOR.d*front);p.roll.scale.set(1,r*2,r*2);p.roll.rotation.x=front*34;
      p.bits.forEach((b,i)=>{
        const in_=first?1:clamp((t-sg.at-.05-i*.08)/.5),out=last?0:clamp((t-sg.end+.55-i*.04)/.4),s=Math.max(.001,(in_<1?back(in_):1)*(1-out*out));
        b.g.visible=in_>0&&out<1;b.g.scale.set(s,Math.max(.001,s*(1+Math.sin(in_*Math.PI)*.18)),s);b.g.position.set(b.x,b.y-out*.6,b.z);b.g.rotation.y=b.turn+out*(i%2?1.4:-1.4);
      });
    }
    // The backdrop melts from one pair of colours to the next.
    let i=0;while(i<segments.length-1&&t>=segments[i+1].at-.25)i++;
    const k=i?clamp((t-segments[i].at+.25)/.7):1,a=segments[Math.max(0,i-1)].place.sky,b=segments[i].place.sky;
    top.copy(a[0]).lerp(b[0],k);low.copy(a[1]).lerp(b[1],k);ground.material.color.copy(low).multiplyScalar(.86);
  }

  // ---- little things that fly: coins, drops, puffs ----
  const pool={used:new Map(),
    reset(){this.used.clear()},
    get(name){if(!pools.has(name))pools.set(name,{one:null,all:[]});const p=pools.get(name),n=this.used.get(name)||0;this.used.set(name,n+1);
      if(!p.all[n]){p.one??=makeProp(name);const g=p.all.length?p.one.clone(true):p.one;stage.add(g);p.all.push(g)}
      const g=p.all[n];g.visible=true;g.scale.setScalar(1);g.rotation.set(0,0,0);g.position.set(0,0,0);return g},
    sweep(){for(const[name,p]of pools)p.all.forEach((g,i)=>{if(i>=(this.used.get(name)||0))g.visible=false})}
  };

  // A card with real words on it, painted once and kept.
  const cards=new Map();
  function makeCard(words,colour='#23264a',use){
    const id=words+colour;if(!cards.has(id)){
      const c=document.createElement('canvas');c.width=768;c.height=384;const x=c.getContext('2d');x.fillStyle='#fff6e4';x.fillRect(0,0,768,384);x.fillStyle=colour;x.fillRect(0,0,768,62);
      for(let i=0;i<2600;i++){x.fillStyle='rgba(120,90,50,'+Math.random()*.08+')';x.fillRect(Math.random()*768,62+Math.random()*322,2,2)}
      x.fillStyle=colour;x.textAlign='center';x.textBaseline='middle';
      let size=130,lines=[];for(;size>40;size-=6){x.font='900 '+size+'px "Mona Sans Variable","Arial Black",sans-serif';lines=[''];for(const w of words.toUpperCase().split(/\s+/)){const next=(lines.at(-1)+' '+w).trim();if(x.measureText(next).width>700&&lines.at(-1))lines.push(w);else lines[lines.length-1]=next}if(lines.length*size*1.05<290&&lines.every(l=>x.measureText(l).width<=700))break}
      lines.forEach((l,i)=>x.fillText(l,384,223+(i-(lines.length-1)/2)*size*1.05));
      const map=new THREE.CanvasTexture(c);map.colorSpace=THREE.SRGBColorSpace;map.anisotropy=8;
      const g=new THREE.Group(),face=new THREE.Mesh(new THREE.PlaneGeometry(1.5,.75),new THREE.MeshStandardMaterial({map,roughness:.8}));face.position.z=.032;
      g.add(piece(k=>{k.with({tex:'plank',rough:.5}).box('#8a5a34',1.6,.85,.06,0,0,0,0,.03);for(const s of[-.6,.6])k.with({tex:'knit',rough:1}).cyl('#c9b08a',.012,.012,2.4,s,1.6,0)}),face);g.visible=false;stage.add(g);cards.set(id,g);
    }
    return cards.get(id);
  }
  setCardMaker((words,colour)=>{const g=makeCard(words,colour);g.visible=true;return g});

  // ---- the words: one at a time ----
  function captions(ctx,t){
    let i=-1;for(let n=0;n<shot.words.length;n++){if(shot.words[n].at<=t+.04)i=n;else break}
    if(i<0)i=0;const w=shot.words[i];
    const text=w.text.replace(/^["'‘“]+|["'’”]+$/g,''),pop=back(clamp((t-w.at+.04)/.16));
    ctx.save();ctx.scale(W/720,H/1280);ctx.textAlign='center';ctx.textBaseline='middle';ctx.lineJoin='round';ctx.font='800 74px "Mona Sans Variable","Arial Black",sans-serif';
    const fit=Math.min(1,620/ctx.measureText(text).width);ctx.translate(360,845);const s=fit*(.75+.25*pop);ctx.scale(s,s);
    ctx.lineWidth=14;ctx.strokeStyle='#0c0a12';ctx.strokeText(text,0,0);ctx.fillStyle='#fff';ctx.fillText(text,0,0);ctx.restore();
  }

  // Word start times: from the voice itself where it told us, shared out by length where it did not.
  function timeWords(text,heard,talk){
    const list=text.trim().split(/\s+/);let acc=0;
    const est=list.map(w=>{const at=acc;acc+=w.replace(/[^\w]/g,'').length+1.5+(/[.!?]$/.test(w)?3:/[,;:]$/.test(w)?1.5:0);return at}).map(a=>a/acc*talk);
    return list.map((w,i)=>({text:w,at:heard?.[i]??est[i]}));
  }

  // One script becomes one timeline.
  function timeline(scenes){
    const words=[],beats=[],names=[],segments=[];let at=0;
    for(const[n,s]of scenes.entries()){
      s.start=at;const ws=timeWords(s.narration,s.times,s.talk);for(const w of ws)words.push({text:w.text,at:at+.1+w.at});
      const when=i=>at+.1+(ws[Math.min(i,ws.length-1)]?.at||0);
      for(const[k,b]of(s.beats?.length?s.beats:[{from:0,staging:'act'}]).entries()){
        const t0=k?when(b.from):at,location=PLACES[b.location]?b.location:PLACES[s.location]?s.location:'station';
        beats.push({at:t0,staging:b.staging,with:b.with,quote:b.quote,location,scene:n,kind:s.kind,action:s.action,words:s.narration.split(/\s+/).slice(b.from,s.beats?.[k+1]?.from).join(' ')});
      }
      for(const[i,name]of s.things||[])names.push({at:when(i)-.12,name});
      for(const name of s.props||[])if(!names.some(x=>x.name===name))names.push({at:at+.15,name});
      at+=s.len;
    }
    beats.forEach((b,i)=>b.end=beats[i+1]?.at??at);
    for(const b of beats){const last=segments.at(-1);if(last&&(last.name===b.location||b.at-last.at<1.6))continue;segments.push({name:b.location,at:b.at})}
    segments.forEach((s,i)=>s.end=segments[i+1]?.at??at+1);
    names.sort((a,b)=>a.at-b.at);
    return{words,beats,names,segments,total:at};
  }

  // The thing each word brings in. Small ones stand beside the narrator, big ones behind.
  function stock(){
    const cast=new Map();
    for(const e of shot.names){
      if(cast.has(e.name))continue;
      const big=isBig(e.name),g=new THREE.Group(),model=makeProp(e.name);g.add(model);stage.add(g);g.visible=false;
      const n=[...cast.values()].filter(x=>x.big===big).length;
      const slot=big?[[1.15,0,-.7],[-1.35,0,-1],[2.1,0,-1.6]][n%3]:[[.72,.62,.75],[-.95,.62,.55],[1.25,.62,.1]][n%3];
      let stand=null;if(!big){stand=makeProp('stand');stand.scale.setScalar(1);stage.add(stand);stand.visible=false}
      model.updateWorldMatrix(true,true);const box=new THREE.Box3().setFromObject(model),size=box.getSize(new THREE.Vector3());
      cast.set(e.name,{name:e.name,g,big,slot,stand,at:e.at,n,high:Math.max(.25,size.y),wide:Math.max(.25,size.x),mid:Math.max(.12,box.getCenter(new THREE.Vector3()).y-g.position.y-AT.y)});
    }
    return cast;
  }

  const want={eye:new THREE.Vector3(),look:new THREE.Vector3()},eye=new THREE.Vector3(),aimAt=new THREE.Vector3(),speed={eye:new THREE.Vector3(),look:new THREE.Vector3()},tmp=new THREE.Vector3();
  // A critically damped spring: the camera always arrives, never jumps and never overshoots.
  function glide(value,goal,velocity,w,dt){tmp.copy(value).sub(goal);const e=Math.exp(-w*dt),c=velocity.clone().addScaledVector(tmp,w);value.copy(goal).add(tmp.clone().addScaledVector(c,dt).multiplyScalar(e));velocity.addScaledVector(c,-w*dt).multiplyScalar(e)}

  // Everything as it stands at time t.
  function frame(t,dt,snap){
    const{beats,segments}=shot;let bi=0;while(bi<beats.length-1&&t>=beats[bi+1].at)bi++;
    const beat=beats[bi],b=Math.max(0,t-beat.at),dur=Math.max(.5,beat.end-beat.at),lead=shot.lead,h=lead.t.info.height;
    scenery(segments,t);pool.reset();water.visible=false;for(const g of cards.values())g.visible=false;
    // Which thing this moment is about: what the beat names, else the latest one named, else the first.
    const here=[...shot.things.values()].filter(x=>t>=x.at);
    const named=here.filter(x=>t-x.at<1.15).at(-1);
    const star=shot.things.get(beat.with)||here.at(-1)||[...shot.things.values()][0]||null;
    for(const x of shot.things.values()){
      const age=t-x.at,on=age>=0&&(x===star||age<1.5||here.slice(-3).includes(x));
      x.g.visible=on;if(x.stand)x.stand.visible=on;if(!on)continue;
      // It drops in, lands and squashes.
      const fall=clamp(age/.32),land=age>.32?Math.sin(clamp((age-.32)/.28)*Math.PI):0,rise=back(clamp(age/.28));
      x.pos={x:x.slot[0],y:x.slot[1]+(1-fall*fall)*2.6,z:x.slot[2]};x.size=Math.max(.001,rise);x.rx=0;x.rz=0;x.ry=-.3*Math.sign(x.slot[0])+Math.sin(t*.8+x.n)*.1;x.squash=land*.2;x.loose=false;
      if(x.stand){x.stand.position.set(x.slot[0],0,x.slot[2]);x.stand.scale.setScalar(Math.max(.001,rise))}
    }
    // The narrator: talking, looking at us, turning to the thing now and then.
    const me={x:-.3,y:0,z:.35,face:.1,speed:0,air:0,vy:0,pose:null,poseK:0,wave:0,cheer:0,lean:0,lie:0};
    const ctx={t,b,k:clamp(b/dur),dur,beat,bi,star,me,h,pool,water,actor,extras:[],camera,shot};
    if(star?.pos)performVerb(beat.staging,ctx);
    // People the line calls for.
    for(const a of actors.values())a.g.visible=false;
    lead.g.visible=true;
    for(const x of[{a:lead,...me,lead:true},...ctx.extras]){
      const a=x.a,speaking=x.lead&&shot.words.some(w=>t>=w.at&&t<w.at+.24);a.g.visible=true;
      a.g.position.set(x.x,x.y,x.z);
      a.face=snap?x.face:a.face+Math.atan2(Math.sin(x.face-a.face),Math.cos(x.face-a.face))*(1-Math.exp(-9*dt));a.g.rotation.set(-x.lie*1.45,a.face,0);
      a.phase+=x.speed*dt*2.15*Math.min(1,1.9/a.t.info.height+.15);a.wave+=(x.wave-a.wave)*(1-Math.exp(-8*dt));
      a.t.root.userData.clock=t;a.t.root.userData.talk=speaking?(t+.12)*1000:0;
      animate(a.t,{t:t+a.who*1.7,p:a.phase,speed:x.speed,vy:x.vy,air:x.air,wave:a.wave,squash:0,cheer:x.cheer,pose:x.pose,poseK:x.poseK,head:x.lead?Math.sin(t*5)*.05:0});
    }
    // Every other change of place, the thing itself sweeps past the lens and the new place is there behind it.
    for(let n=1;n<segments.length;n+=2){const d=t-segments[n].at;if(star?.pos&&Math.abs(d)<.42){const k=1-Math.abs(d)/.42,q=ease(k);tmp.copy(camera.position).sub(AT);const f=new THREE.Vector3();camera.getWorldDirection(f);tmp.addScaledVector(f,1.15);
      star.pos={x:star.pos.x+(tmp.x-star.pos.x)*q,y:star.pos.y+(tmp.y-star.mid-star.pos.y)*q,z:star.pos.z+(tmp.z-star.pos.z)*q};star.ry+=q*d*7;star.size*=1+q*.25;star.loose=true}}
    for(const x of shot.things.values())if(x.g.visible&&x.pos){x.g.position.set(x.pos.x,x.pos.y,x.pos.z);x.g.rotation.set(x.rx,x.ry,x.rz);x.g.scale.set(x.size*(1+x.squash*.6),x.size*(1-x.squash),x.size*(1+x.squash*.6));if(x.stand&&x.loose)x.stand.visible=false}
    pool.sweep();

    // ---- the camera ----
    // A framing is chosen and then held, so every move has time to be seen before the next one starts.
    const wideVerb=['grow','giant','multiply','swarm','queue','crowd','flood','cry','rain','dance','chase','follow','run','floor','bed'].includes(beat.staging);
    const newPlace=segments.some((s,i)=>i&&t>=s.at-.15&&t<s.at+.75);
    // It changes when what is happening changes, not on every noun. Distance stays steady unless the moment calls for a
    // close-up or a wide, and each new shot moves in its own way, so it never settles into in, out, in, out.
    if(snap||!shot.cam)shot.cam={kind:'open',target:null,since:t,side:1,count:0,beat:bi,closeAt:-9,move:'still'};
    const cam=shot.cam,held=t-cam.since,MOVES=['arc','track','still','low','arc','rise','track'];
    const to=(kind,target=null)=>{cam.beat=bi;if(kind===cam.kind&&target===cam.target)return;cam.kind=kind;cam.target=target;cam.since=t;cam.side=cam.count%3===2?cam.side:-cam.side;cam.move=MOVES[cam.count++%MOVES.length]};
    const talky=beat.quote||['says','wants','wait'].includes(beat.staging);
    if(newPlace&&held>1.2&&cam.kind!=='place')to('place');
    else if(held>(cam.kind==='open'?1.8:2.8)&&cam.beat!==bi){
      const hero=star?.pos&&named===star&&t-cam.closeAt>9;
      if(wideVerb)to('wide');else if(hero){cam.closeAt=t;to('thing',star)}else if(talky||!star?.pos)to('me');else to('both',star);
    }
    else if(named?.pos&&!named.loose&&held>2&&cam.target!==named&&cam.kind!=='wide')to('both',named);
    else if(held>5.5){cam.since=t;cam.side=-cam.side;cam.move=MOVES[cam.count++%MOVES.length]} // same framing, new move
    const side=cam.side,push=1,face=h*.7,gone=ease(clamp((t-cam.since)/4.5));
    const onMe=()=>{want.look.set(me.x,face,me.z);want.eye.set(me.x+side*.7,face+.22,me.z+h*2.3*push)};
    const onThing=x=>{const s=x.size,cy=x.pos.y+x.mid*s,far=Math.max(1.6,Math.max(x.high*s*1.9,x.wide*s*3));want.look.set(x.pos.x,cy,x.pos.z);want.eye.set(x.pos.x+side*far*.26,cy+far*.17,x.pos.z+far*push)};
    const both=x=>{const cy=x.pos.y+x.mid*x.size,lx=(me.x+x.pos.x)/2,ly=(face+cy)/2,lz=(me.z+x.pos.z)/2,span=Math.abs(me.x-x.pos.x)+x.wide*x.size*.7+.7,tall=Math.max(h,cy+x.high*x.size*.6);
      const far=Math.max(h*2.5,span*2.35,tall*1.75)*push;want.look.set(lx,ly,lz);want.eye.set(lx+side*far*.2,ly+far*.1,lz+far)};
    const tg=cam.target?.pos&&!cam.target.loose?cam.target:null;
    if(cam.kind==='open'){want.look.set(me.x,face*.95,me.z);want.eye.set(me.x+.15,face+.05,me.z+h*1.5*push)}
    else if(cam.kind==='place'){want.look.set(0,1.05,-.5);want.eye.set(side*1.5,2.25,6.6*push)}
    else if(cam.kind==='wide'){want.look.set(me.x*.5+.2,h*.62,-.1);want.eye.set(side*1.3,h*1.25,me.z+h*3.7*push)}
    else if(cam.kind==='thing'&&tg)onThing(tg);
    else if(cam.kind==='both'&&tg)both(tg);
    else onMe();
    if(cam.kind!=='open'){
      if(cam.move==='arc'){const turn=side*(gone-.5)*.75,ox=want.eye.x-want.look.x,oz=want.eye.z-want.look.z,c=Math.cos(turn),sn=Math.sin(turn);want.eye.x=want.look.x+ox*c+oz*sn;want.eye.z=want.look.z-ox*sn+oz*c}
      else if(cam.move==='track'){const slide=side*(gone-.5)*.9;want.eye.x+=slide;want.look.x+=slide*.6}
      else if(cam.move==='low'){want.eye.y=Math.max(.35,want.look.y-.55);want.look.y+=.12}
      else if(cam.move==='rise'){want.eye.y+=gone*.9-.2}
    }
    // A slow drift so the picture is never dead still.
    want.eye.x+=Math.sin(t*.55)*.14;want.eye.y+=Math.sin(t*.4)*.05;
    if(snap){eye.copy(want.eye);aimAt.copy(want.look);speed.eye.set(0,0,0);speed.look.set(0,0,0)}else{glide(eye,want.eye,speed.eye,3.1,dt);glide(aimAt,want.look,speed.look,3.8,dt)}
    camera.position.copy(eye).add(AT);tmp.copy(aimAt).add(AT);camera.lookAt(tmp);
    if(ctx.shake){camera.position.x+=Math.sin(t*61)*ctx.shake;camera.position.y+=Math.cos(t*47)*ctx.shake}
    dome.position.copy(camera.position).sub(AT);shaft.uniforms.t.value=t;
    return beat;
  }

  async function play(script,{record=true,progress=()=>{}}={}){
    if(take)throw Error('The cameras are already rolling.');
    const ac=new(window.AudioContext||window.webkitAudioContext)();
    const me=take={cancel:false};
    try{
      progress({stage:'Setting up',detail:'Carpenters are building the set'});
      await loadProps(SET_PROPS,prepare);await document.fonts.load('900 60px "Mona Sans Variable"').catch(()=>{});
      // One narrator from start to finish: the named part if the script has one.
      const lead=PART[script.scenes.find(s=>s.character in PART)?.character]??leadFor(script);const scenes=[];
      for(const[i,s]of script.scenes.entries()){
        progress({stage:'Voice booth',detail:'Recording line '+(i+1)+' of '+script.scenes.length});
        const r=await fetch('/api/studio/voice/'+script.id+'/'+i);if(!r.ok)throw Error('The voice booth could not record line '+(i+1)+'. Try again in a minute.');
        const times=JSON.parse(r.headers.get('X-Word-Times')||'[]');const voice=await ac.decodeAudioData(await r.arrayBuffer());
        const sc={...s,voice,times,talk:voice.duration,len:Math.max(1.6,voice.duration+.18)};scenes.push(sc);
        if(me.cancel)return null;
      }
      shot=timeline(scenes);const total=shot.total,low=quality()==='low';W=low?720:1080;H=low?1280:1920;
      if(window.__filmSize)[W,H]=window.__filmSize; // the test rig films small, so a take takes minutes less
      for(const s of shot.segments)s.place=place(s.name);
      shot.lead=actor(lead);shot.lead.face=.1;shot.things=stock();
      const out=document.createElement('canvas');out.width=W;out.height=H;const ctx=out.getContext('2d');
      stage.visible=true;frameSize(W,H);camera.fov=42;camera.aspect=W/H;camera.clearViewOffset();camera.updateProjectionMatrix();
      look.mood({photo:'breakfast',at:[.55,0,-.85],light:2.5,lamp:'#ffe4c0',haze:'#e8d8c4',near:60,far:170,env:1,fill:.28,down:'#d9c3a5'});
      progress({stage:'Sound desk',detail:'Mixing voices, effects and music'});
      const audio=record?await soundtrack(scenes,total):null;
      // A few quiet frames first, so lights, textures and shadows have arrived before the camera rolls.
      for(const sg of shot.segments){frame(sg.at+1,.05,true);look.follow(AT.x,AT.z);renderer.compile(scene,camera);look.render(.016);await new Promise(r=>setTimeout(r,60))}
      for(const x of shot.things.values())x.g.visible=true;renderer.compile(scene,camera);look.render(.016);
      const draw=(t,dt,snap)=>{frame(t,dt,snap);look.follow(AT.x,AT.z);look.render(dt);ctx.drawImage(renderer.domElement,0,0,W,H);captions(ctx,t)};
      // Shot frame by frame, not in real time: a slow computer takes longer but the film is just as smooth.
      const frames=Math.ceil((total+.25)*FPS),token=[...crypto.getRandomValues(new Uint8Array(8))].map(v=>v.toString(16).padStart(2,'0')).join('');
      let batch=[],part=0;me.preview=out;progress({stage:'Rolling',detail:script.title,preview:out,total,at:0});
      draw(0,1/FPS,true);
      for(let f=0;f<frames;f++){
        if(me.cancel)return null;
        const t=f/FPS;draw(t,1/FPS,false);
        batch.push(await new Promise((ok,no)=>out.toBlob(b=>b?ok(b):no(Error('The camera could not save a frame.')),'image/jpeg',.9)));
        if(record&&(batch.length===45||f===frames-1)){await upload('/api/studio/frames/'+script.id+'/'+token+'/'+part++,new Blob(batch),'image/jpeg');batch=[]}
        if(!record)batch=[];
        if(f%10===0){const i=Math.max(0,scenes.findLastIndex(s=>t>=s.start));progress({stage:'Rolling',detail:'Line '+(i+1)+' of '+scenes.length+': '+scenes[i].title,preview:out,at:t,total});await new Promise(r=>setTimeout(r,0))}
      }
      return{audio,token,seconds:total};
    }finally{
      if(shot?.things)for(const x of shot.things.values()){stage.remove(x.g);if(x.stand)stage.remove(x.stand)}
      for(const p of pools.values())for(const g of p.all)g.visible=false;
      for(const g of cards.values())stage.remove(g);cards.clear();
      for(const a of actors.values()){delete a.t.root.userData.clock;a.t.root.userData.talk=0}
      shot=null;take=null;stage.visible=false;ac.close().catch(()=>{});restore();
    }
  }

  // The whole soundtrack, mixed in one go.
  async function soundtrack(scenes,total){
    const off=new OfflineAudioContext(2,Math.ceil((total+.25)*48000),48000),mix=off.createDynamicsCompressor();mix.connect(off.destination);
    const sfx=foley(off,mix);sfx.music(0,total);
    for(const s of scenes){const src=off.createBufferSource();src.buffer=s.voice;src.connect(mix);src.start(s.start+.1)}
    shot.segments.forEach((s,i)=>{if(i){sfx.rustle(Math.max(0,s.at-.35));sfx.whoosh(Math.max(0,s.at-.2));sfx.pop(s.at+.15)}});
    for(const x of shot.things.values()){const at=Math.max(0,x.at);sfx.whoosh(at);sfx.thud(at+.3)}
    for(const b of shot.beats)for(const[name,f]of VERB_SOUND[b.staging]||[])sfx[name](b.at+f*(b.end-b.at),b.end-b.at);
    sfx.ding(total-.45);
    return wav(await off.startRendering());
  }

  async function upload(url,body,type){
    const r=await fetch(url,{method:'POST',headers:{'Content-Type':type},body});
    const d=await r.json().catch(()=>({}));if(!r.ok)throw Error(d.error||d.detail||'The edit did not save.');return d;
  }
  // The editor takes it from here: the server joins the frames to the sound and files it for you to watch.
  const send=(id,done)=>upload('/api/studio/take/'+id+'?token='+done.token,done.audio,'audio/wav');

  return{play,send,stop(){if(take)take.cancel=true},get rolling(){return!!take},NAMES,stage};
}
