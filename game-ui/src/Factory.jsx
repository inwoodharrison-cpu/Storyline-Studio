import React,{useEffect,useRef,useState} from 'react';
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {UnrealBloomPass} from 'three/addons/postprocessing/UnrealBloomPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';
import {Reflector} from 'three/addons/objects/Reflector.js';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import '@fontsource/chakra-petch/600.css';
import '@fontsource/barlow/400.css';
import '@fontsource/barlow/600.css';
import {createFx,motionBlurPass} from './factoryFx.js';
import{createBin}from'./binFx.js';
import './studioJarvis.js';
import './factory.css';

const PC=seen=>seen==null?'Your PC has not connected yet, so nothing can be filmed.':seen<120?'Your PC is connected.':'Your PC was last seen '+Math.round(seen/60)+' min ago.';
const time=v=>v?new Date(v).toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}):'';

function Step({title,done,busy,children}){
  return <details className="assignment" open={busy}><summary><b>{done?'✓ ':busy?'▶ ':'○ '}{title}</b></summary><div>{children}</div></details>;
}

const send=async(url,body)=>{const r=await fetch(url,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(body||{})});const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||j.detail||'That did not work.');return j};
const APPS={tiktok:'TikTok',instagram_reels:'Instagram',youtube_shorts:'YouTube'};

function PostIt({e}){
  const [info,setInfo]=useState(null),[text,setText]=useState(''),[note,setNote]=useState(''),[app,setApp]=useState('tiktok'),[url,setUrl]=useState(''),[views,setViews]=useState('');
  useEffect(()=>{fetch('/api/episodes/'+e.id+'/post',{credentials:'same-origin'}).then(r=>r.json()).then(j=>{setInfo(j);setText(j.caption||'')}).catch(()=>setNote('Could not load the caption.'))},[e.id]);
  const file=useRef(null);
  // Fetched ahead so sharing still counts as a tap.
  useEffect(()=>{fetch('/api/episodes/'+e.id+'/video',{credentials:'same-origin'}).then(r=>r.ok?r.blob():null).then(b=>{if(b)file.current=new File([b],'video-'+e.id+'.mp4',{type:'video/mp4'})}).catch(()=>{})},[e.id]);
  const share=async()=>{
    navigator.clipboard?.writeText(text).catch(()=>{});
    if(file.current&&navigator.canShare?.({files:[file.current]})){try{await navigator.share({files:[file.current],text});setNote('Caption copied too.')}catch{}}
    else{const a=document.createElement('a');a.href='/api/episodes/'+e.id+'/video';a.download='video-'+e.id+'.mp4';a.click();setNote('Video downloading. Caption copied.')}
  };
  const record=async ev=>{ev.preventDefault();try{setInfo(await send('/api/episodes/'+e.id+'/posted',{platform:app,url,views}));setUrl('');setViews('');setNote('Saved.')}catch(x){setNote(x.message)}};
  return <div className="post-it"><h3>Post it</h3>
    <textarea rows="5" value={text} onChange={v=>setText(v.target.value)} aria-label="Caption"/>
    <p className="muted">The voice is computer made. If the app offers an AI label, switch it on before you post.</p>
    <button className="btn primary wide" onClick={share}>Share video and copy caption</button>
    {info?.posted?.map(p=><p key={p.platform}>Posted on {APPS[p.platform]}{p.views!=null?', '+p.views+' views':''} {p.url&&<a href={p.url} target="_blank" rel="noreferrer">open</a>}</p>)}
    <form onSubmit={record}><select value={app} onChange={v=>setApp(v.target.value)} aria-label="App">{Object.entries(APPS).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select>
      <input value={url} onChange={v=>setUrl(v.target.value)} placeholder="Link to the post" aria-label="Link to the post"/>
      <input value={views} onChange={v=>setViews(v.target.value)} placeholder="Views" inputMode="numeric" aria-label="Views"/>
      <button className="btn outline">Mark as posted</button></form>
    {note&&<p role="status">{note}</p>}
  </div>;
}

function Kit(){
  const [items,setItems]=useState(null);
  const load=()=>fetch('/api/kit',{credentials:'same-origin'}).then(r=>r.json()).then(j=>setItems(j.items)).catch(()=>setItems([]));
  useEffect(()=>{load();const t=setInterval(load,8000);return()=>clearInterval(t)},[]);
  const decide=async(id,status)=>{await send('/api/kit/'+id,{status}).catch(()=>{});load()};
  return <section className="panel"><h2>Cast and sets</h2><p className="muted">Videos only use what you approve. The scene maker keeps adding sets.</p>
    {['cast','set'].map(kind=><div key={kind}><h3>{kind==='cast'?'Characters':'Sets'}</h3><div className="kit-grid">{items?.filter(i=>i.kind===kind&&i.status!=='rejected').map(i=><figure key={i.id}>
      {i.has_preview?<img src={'/api/kit/'+i.id+'/preview.png'} alt={i.name} loading="lazy"/>:<div className="kit-wait">Your PC will picture this</div>}
      <figcaption>{i.name}</figcaption>
      {i.status==='approved'?<small>Approved</small>:<button className="btn primary" onClick={()=>decide(i.id,'approved')}>Approve</button>}
      <button className="btn outline" onClick={()=>decide(i.id,'rejected')}>Remove</button></figure>)}</div></div>)}
  </section>;
}

function NewIdea({onMade}){
  const [idea,setIdea]=useState(''),[note,setNote]=useState('');
  const go=async e=>{e.preventDefault();try{const j=await send('/api/ideas/own',{idea});setIdea('');onMade(j.episode_id)}catch(x){setNote(x.message)}};
  return <section className="panel"><h2>Your idea</h2><form className="post-it" onSubmit={go}><textarea rows="3" value={idea} onChange={e=>setIdea(e.target.value)} placeholder="A parking meter that will only accept compliments" aria-label="Describe your idea"/><button className="btn primary wide">Put it on the line</button></form>{note&&<p role="status">{note}</p>}</section>;
}

// What the PC is doing right now, with the newest frame it has filmed.
function Filming({e}){
  const job=e.render_job,total=job.frames_total,done=job.frames_rendered||0;
  return <div role="status"><p><b>{job.stage||'Waiting for your PC to pick this up'}</b></p>
    {total?<><progress value={done} max={total} style={{width:'100%'}}/><p>{Math.round(done/total*100)}% filmed, {done} of {total} frames</p></>:null}
    {e.render_job.pictures>0?<div className="filming-now"><Thumb e={e}/></div>:null}</div>;
}

function Episode({e,onDecide}){
  const job=e.render_job,running=job?.status==='running';
  return <section className="panel episode">
    <small className="episode-status">Video {e.id}, {status(e).toLowerCase()}</small><h2>{e.title}</h2>
    {e.video&&<video className="reel-video" src={'/api/episodes/'+e.id+'/video'} poster={'/api/episodes/'+e.id+'/poster.jpg'} controls playsInline preload="metadata"/>}
    {e.video&&!e.approval&&<div className="actions decide"><button className="btn primary" onClick={()=>onDecide(e.id,'approved')}>Approve video</button><button className="btn outline" onClick={()=>onDecide(e.id,'rejected')}>Bin it</button><button className="btn outline" onClick={()=>document.querySelector('.jarvis-bar input')?.focus()}>Make changes</button></div>}
    {running&&<Filming e={e}/>}
    {job?.status==='failed'&&!e.video&&<p>{job.error} <button className="btn outline" onClick={()=>send('/api/episodes/'+e.id+'/retry').catch(()=>{})}>Try again</button></p>}
    {e.approval==='approved'&&<PostIt e={e}/>}
    {e.writing?<><h3>The idea</h3><p>{e.premise}</p><p className="muted">The writer is turning this into a script.</p></>:e.scenes.length>0&&<><h3>The script</h3><ol className="script-lines">{e.scenes.map((s,i)=><li key={i}>{s.narration}<small>{s.location}</small></li>)}</ol></>}
    {!e.video&&!e.approval&&!running&&['script','render'].includes(e.station)&&<div className="actions"><button className="btn outline" onClick={()=>onDecide(e.id,'rejected')}>Bin this idea</button></div>}
    <h3>How it was made</h3>
    <Step title={'Research · '+e.sources.length+' sources'} done={e.sources.length>0}>{e.sources.map((s,i)=><p key={i}><a href={s.url} target="_blank" rel="noreferrer">{s.title}</a><br/><small>{s.notes}</small></p>)}</Step>
    <Step title="Idea" done={!!e.premise}><p>{e.premise}</p></Step>
    <Step title="Quality check" done={!e.writing&&e.checks.length>0&&e.checks.every(c=>c.passed)}>{e.checks.map((c,i)=><p key={i}>{c.passed?'✓':'✗'} {c.name}</p>)}</Step>
    <Step title="Full activity log">{e.events.map((v,i)=><p key={i}><small>{time(v.created_at)} · {v.agent} · {v.action.replaceAll('_',' ')} · {v.status}{v.message?' · '+v.message:''}</small></p>)}</Step>
  </section>;
}

const STATIONS=[['research','Research','research','#37d6ff'],['script','Script','writer','#ff3d9a'],['storyboard','Storyboard','storyboard','#ffc24b'],['review','Quality check','reviewer','#b085ff'],['render','Filming','renderer','#ff7a45'],['approval','Your approval','scheduler','#7cf29a'],['publish','Publish','publisher','#5f9bff'],['results','Results','analytics','#48e0c2']];
const GAP=5.2;

function label(text,sub,color){
  const c=document.createElement('canvas');c.width=512;c.height=160;const g=c.getContext('2d');
  g.fillStyle='#0d1230';g.fillRect(0,0,512,160);g.fillStyle=color;g.fillRect(0,0,512,12);
  g.fillStyle='#fff';g.textAlign='center';g.font='bold 52px sans-serif';g.fillText(text.slice(0,18),256,82);
  g.font='34px sans-serif';g.fillStyle='#c9c4bd';g.fillText((sub||'').slice(0,28),256,132);
  const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t;
}
// One plain sentence about where a video is up to.
const status=e=>{const j=e.render_job;
  if(e.approval==='approved')return e.station==='done'?'Posted':'Approved';
  if(j?.status==='running')return j.frames_total?'Filming '+Math.round((j.frames_rendered||0)/j.frames_total*100)+'%':'Starting to film';
  if(j?.status==='failed')return 'Needs another try';
  if(e.video)return 'Ready to watch';
  if(e.writing)return 'Being written';
  return e.station==='render'?'Next to film':'In progress'};
const poster=e=>'/api/episodes/'+e.id+'/poster.jpg';
// Pictures filmed so far, loaded once each and played back as a rough cut.
const reels=new Map();
function rough(e){
  const n=e.render_job?.status==='running'?e.render_job.pictures||0:0;if(!n)return null;
  let r=reels.get(e.id);if(!r||r.n>n){r={n:0,shots:[]};reels.set(e.id,r)}
  for(let i=Math.max(r.n,n-48);i<n;i++){const img=new Image();img.onload=()=>{r.shots.push({i,img});r.shots.sort((x,y)=>x.i-y.i);if(r.shots.length>48)r.shots.shift()};img.src='/api/episodes/'+e.id+'/live.jpg?n='+i+'&t='+n}
  r.n=n;return r.shots.length?r.shots[Math.floor(performance.now()/280)%r.shots.length].img:null;
}
const calm=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
// The thumbnail is the video itself: the finished one, or what has been filmed so far.
function Thumb({e}){
  const box=useRef(null),now=useRef(e);now.current=e;
  useEffect(()=>{if(e.video)return;const t=setInterval(()=>{const img=rough(now.current),c=box.current;if(!img||!c)return;c.width=img.width;c.height=img.height;c.getContext('2d').drawImage(img,0,0);c.style.visibility='visible'},280);return()=>clearInterval(t)},[e.video]);
  if(e.video)return <video src={'/api/episodes/'+e.id+'/clip.mp4'} poster={poster(e)} muted loop autoPlay={!calm()} playsInline preload="metadata" aria-hidden="true"/>;
  return <><b>{e.id}</b><canvas ref={box} style={{visibility:'hidden'}} aria-hidden="true"/></>;
}
const short=t=>String(t||'').replace(/^what to do if\s+/i,'').replace(/^./,c=>c.toUpperCase());
// Each phone on the belt is a real video screen: the picture, its progress and what to do next.
function drawPhone(g,e,stationIndex,photo){
  const W=360,H=640,color=STATIONS[stationIndex][3],face="'Chakra Petch', sans-serif",text='Barlow, sans-serif';
  const round=(x,y,w,h,r)=>{g.beginPath();g.roundRect(x,y,w,h,r)};
  g.clearRect(0,0,W,H);g.save();round(0,0,W,H,38);g.clip();
  const pw=photo&&(photo.videoWidth||photo.width),ph=photo&&(photo.videoHeight||photo.height);
  if(photo&&pw){const k=Math.max(W/pw,H/ph),w=pw*k,h=ph*k;g.drawImage(photo,(W-w)/2,(H-h)/2,w,h)}
  else{g.fillStyle='#151d45';g.fillRect(0,0,W,H);const glow=g.createRadialGradient(W*.5,H*.36,10,W*.5,H*.36,H*.55);glow.addColorStop(0,color);glow.addColorStop(1,'#151d4500');g.globalAlpha=.75;g.fillStyle=glow;g.fillRect(0,0,W,H);g.globalAlpha=1;
    g.fillStyle='#ffffff';g.textAlign='center';g.font='600 190px '+face;g.fillText(String(e.id),W/2,H*.44)}
  const shade=g.createLinearGradient(0,H*.45,0,H);shade.addColorStop(0,'#080c2000');shade.addColorStop(.5,'#080c20d9');shade.addColorStop(1,'#080c20');g.fillStyle=shade;g.fillRect(0,H*.45,W,H*.55);
  // Story bars: one per stop on the line, filled as far as it has got.
  for(let i=0;i<8;i++){g.fillStyle=i<=stationIndex?color:'#ffffff55';round(20+i*40.6,20,35,7,4);g.fill()}
  g.textAlign='left';g.font='600 27px '+text;const said=status(e),wide=g.measureText(said).width+36;g.fillStyle='#080c20d0';round(18,42,wide,46,23);g.fill();g.fillStyle='#fff';g.fillText(said,36,74);
  if(e.video&&!e.approval){g.fillStyle='#ffffffee';g.beginPath();g.arc(W/2,H*.42,50,0,7);g.fill();g.fillStyle='#0a0f26';g.beginPath();g.moveTo(W/2-15,H*.42-24);g.lineTo(W/2+27,H*.42);g.lineTo(W/2-15,H*.42+24);g.fill()}
  g.font='600 39px '+face;const lines=[];let line='';for(const w of short(e.title).split(' ')){const next=line?line+' '+w:w;if(g.measureText(next).width>W-44&&line){lines.push(line);line=w}else line=next}lines.push(line);
  const shown=lines.slice(0,4);if(lines.length>4)shown[3]+='…';
  g.fillStyle='#fff';shown.forEach((l,i)=>g.fillText(l,22,H-66-(shown.length-1-i)*43));
  const j=e.render_job;
  if(j?.status==='running'&&j.frames_total){g.fillStyle='#ffffff40';round(22,H-42,W-44,14,7);g.fill();g.fillStyle=color;round(22,H-42,Math.max(14,(W-44)*(j.frames_rendered||0)/j.frames_total),14,7);g.fill()}
  else{g.font='400 25px '+text;g.fillStyle='#c9d3f7';g.fillText('Video '+e.id+(e.video&&!e.approval?', tap to watch':', tap to open'),22,H-26)}
  g.restore();
}

const FLOW={
  uniforms:{time:{value:0},speed:{value:0}},
  vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  // Two-phase flow map: the lanes swirl gently while they travel down the line.
  fragmentShader:`uniform float time;uniform float speed;varying vec2 vUv;
    void main(){vec2 flow=vec2(1.,.18*sin(vUv.x*38.));float a=fract(time*.22),b=fract(time*.22+.5),m=abs(1.-2.*a);
      vec2 p=vec2(vUv.x*42.,vUv.y*3.);
      float s1=smoothstep(.9,1.,sin(6.283*(p.x-flow.x*a*2.*speed)+2.*sin(p.y*3.+flow.y*a)));
      float s2=smoothstep(.9,1.,sin(6.283*(p.x-flow.x*b*2.*speed)+2.*sin(p.y*3.+flow.y*b)));
      float line=mix(s1,s2,m);float edge=smoothstep(.42,.5,abs(vUv.y-.5));
      gl_FragColor=vec4(vec3(.03,.045,.09)+vec3(.1,.55,.9)*line*.5+vec3(.9,.15,.55)*edge,1.);}`
};

function Scene({data,focus,onPick}){
  const host=useRef(null),live=useRef({data,focus,onPick});
  live.current={data,focus,onPick};
  useEffect(()=>{
    const el=host.current;let renderer;
    try{renderer=new THREE.WebGLRenderer({antialias:true,powerPreference:'high-performance'})}catch{el.textContent='3D is not available in this browser.';return}
    const phoneSized=Math.min(screen.width,screen.height)<800;
    // Wide screens have millions of pixels, so cap how many get drawn rather than the ratio alone.
    const pixelRatio=(w,h,budget)=>Math.min(devicePixelRatio,1.5,Math.sqrt(budget/Math.max(1,w*h)));
    renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFShadowMap;renderer.shadowMap.autoUpdate=false;
    renderer.toneMapping=THREE.NeutralToneMapping;renderer.toneMappingExposure=1;
    el.appendChild(renderer.domElement);
    const scene=new THREE.Scene();scene.background=new THREE.Color('#5fb0ea');scene.fog=new THREE.Fog('#5fb0ea',24,58);
    const pmrem=new THREE.PMREMGenerator(renderer);scene.environment=pmrem.fromScene(new RoomEnvironment(),.04).texture;scene.environmentIntensity=.55;
    const camera=new THREE.PerspectiveCamera(52,1,.1,120);
    scene.add(new THREE.HemisphereLight('#f4f9ff','#c99a70',1.25));
    const end=GAP*(STATIONS.length-1),pick=[],robots=[];
    const sun=new THREE.DirectionalLight('#fff0d8',2.1);sun.position.set(-4,12,9);sun.castShadow=true;sun.shadow.mapSize.set(1024,1024);sun.shadow.radius=4;
    Object.assign(sun.shadow.camera,{left:-10,right:10,top:10,bottom:-10});scene.add(sun,sun.target);
    const accent=new THREE.PointLight('#ff3d9a',3,9,1.6),accent2=new THREE.PointLight('#37d6ff',3,9,1.6);scene.add(accent,accent2);

    // Wet-look floor: a planar mirror under the Blender floor, seen through it.
    const mirror=new Reflector(new THREE.PlaneGeometry(end+18,13.4),{textureWidth:phoneSized?384:768,textureHeight:phoneSized?384:768,color:'#9aa4b4'});
    mirror.rotation.x=-Math.PI/2;mirror.position.set(end/2,-.012,.3);scene.add(mirror);

    const loader=new GLTFLoader();let floor=null;
    loader.load(new URL('./factory-world.glb',import.meta.url).href,gltf=>{
      gltf.scene.traverse(o=>{if(!o.isMesh)return;const m=o.material,name=m.name;o.receiveShadow=true;o.castShadow=!/floor|glass|glow|lamp|hazard|plate|brick/.test(name);
        if(name==='floor'){floor=m;m.transparent=true;m.opacity=.82;m.roughness=.25}
        if(name==='fence'){m.alphaTest=.5;m.transparent=false;m.side=THREE.DoubleSide}
        if(/glow/.test(name))m.emissiveIntensity=1.3;if(name==='lamp')m.emissiveIntensity=1.4;if(name==='glass')m.emissiveIntensity=.35;if(!/glow|lamp|glass|screen/.test(name)&&m.color&&!m.userData.toy){m.userData.toy=true;m.metalness=Math.min(m.metalness,.15);m.roughness=Math.max(m.roughness,.45);const hsl={};m.color.getHSL(hsl);m.color.setHSL(hsl.h,Math.min(1,hsl.s*1.25),Math.min(.82,hsl.l*1.7+.12))}});
      scene.add(gltf.scene);
    });

    const beltMaterial=new THREE.ShaderMaterial({uniforms:THREE.UniformsUtils.clone(FLOW.uniforms),vertexShader:FLOW.vertexShader,fragmentShader:FLOW.fragmentShader});
    const belt=new THREE.Mesh(new THREE.PlaneGeometry(end+4.4,1.04),beltMaterial);belt.rotation.x=-Math.PI/2;belt.position.set(end/2,.975,.9);scene.add(belt);

    // Light shafts under the hanging lamps, and dust drifting through them.
    const beam=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,
      vertexShader:'varying float h;varying vec3 n;varying vec3 v;void main(){h=uv.y;vec4 p=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);v=-p.xyz;gl_Position=projectionMatrix*p;}',
      fragmentShader:'varying float h;varying vec3 n;varying vec3 v;void main(){float f=pow(abs(dot(normalize(n),normalize(v))),2.);gl_FragColor=vec4(1.,.95,.85,f*h*h*.02);}'});
    const cone=new THREE.ConeGeometry(1.25,4.3,24,1,true);
    for(let i=0;i<STATIONS.length;i++)for(const dx of[-1.1,1.3]){const m=new THREE.Mesh(cone,beam);m.position.set(i*GAP+dx,2.3,-1.7);scene.add(m)}
    const dust=new Float32Array(600*3);for(let i=0;i<600;i++)dust.set([Math.random()*(end+8)-4,Math.random()*5,Math.random()*7-4],i*3);
    const dustGeometry=new THREE.BufferGeometry();dustGeometry.setAttribute('position',new THREE.BufferAttribute(dust,3));
    const motes=new THREE.Points(dustGeometry,new THREE.PointsMaterial({color:'#ffffff',size:.016,transparent:true,opacity:.35,depthWrite:false}));scene.add(motes);

    STATIONS.forEach(([,,,color],i)=>{
      const robot=new THREE.Group();robot.position.set(i*GAP-.45,0,-.2-1.55);scene.add(robot);robots[i]=robot;
      const ring=new THREE.Mesh(new THREE.RingGeometry(.55,.64,40),new THREE.MeshBasicMaterial({color}));ring.rotation.x=-Math.PI/2;ring.position.set(i*GAP-.45,.025,-1.75);scene.add(ring);
      const zone=new THREE.Mesh(new THREE.BoxGeometry(2.4,2.4,1.4),new THREE.MeshBasicMaterial({visible:false}));zone.position.set(i*GAP,1.6,-1.7);zone.userData={type:'station',index:i};scene.add(zone);pick.push(zone);
    });
    const crew=[];
    loader.load(new URL('./studio-workers.glb',import.meta.url).href,gltf=>{
      STATIONS.forEach(([,,agent],i)=>{const f=gltf.scene.getObjectByName('worker_'+agent);if(!f)return;f.position.set(0,0,0);f.rotation.set(0,0,0);f.scale.setScalar(1.45);f.traverse(o=>{if(o.isMesh)o.castShadow=true});robots[i].add(f);
        const part=n=>f.getObjectByName(agent+'_'+n);
        crew[i]={head:part('head'),armL:part('arm_L'),armR:part('arm_R'),lids:[part('lid_L'),part('lid_R')].filter(Boolean).map(o=>({o,y:o.position.y}))}});
    });

    const screenGroup=new THREE.Group();screenGroup.position.set(5*GAP+1.55,0,-2.6);screenGroup.rotation.y=-.18;scene.add(screenGroup);
    screenGroup.add(new THREE.Mesh(new THREE.BoxGeometry(1.9,3.3,.14),new THREE.MeshStandardMaterial({color:'#05060c',metalness:.6,roughness:.3})));
    screenGroup.children[0].position.set(0,2.1,0);
    const video=document.createElement('video');video.muted=true;video.loop=true;video.playsInline=true;video.crossOrigin='use-credentials';
    const videoTexture=new THREE.VideoTexture(video);videoTexture.colorSpace=THREE.SRGBColorSpace;
    const panel=new THREE.Mesh(new THREE.PlaneGeometry(1.7,3.02),new THREE.MeshBasicMaterial({map:label('No video yet','filming comes first','#7cf29a'),toneMapped:false}));panel.position.set(0,2.1,.08);screenGroup.add(panel);

    const fx=createFx(scene,{stations:STATIONS.length,gap:GAP,colors:STATIONS.map(s=>s[3])}),binned=new Set(),approved=new Set(),bin=createBin(scene,at=>fx.burst(at));let first=true;

    // One phone per video, riding the belt.
    const phones=new Map();let signature='',screenId=null;
    const body=new RoundedBoxGeometry(.8,1.38,.1,5,.05),face=new THREE.PlaneGeometry(.73,1.298);
    const makePhone=id=>{
      const g=new THREE.Group();const c=document.createElement('canvas');c.width=360;c.height=640;
      const texture=new THREE.CanvasTexture(c);texture.colorSpace=THREE.SRGBColorSpace;texture.anisotropy=renderer.capabilities.getMaxAnisotropy();
      const shell=new THREE.Mesh(body,new THREE.MeshStandardMaterial({color:'#11162b',metalness:.7,roughness:.25}));shell.castShadow=true;shell.userData={type:'episode',id};
      const front=new THREE.Mesh(face,new THREE.MeshBasicMaterial({map:texture,transparent:true,toneMapped:false,color:'#e4e4e4'}));front.position.z=.052;front.userData={type:'episode',id};
      g.add(shell,front);g.rotation.x=-.12;scene.add(g);pick.push(shell,front);
      return{g,c,texture,shell,front,x:null,drawn:'',src:'',photo:null};
    };
    const drop=(id,p)=>{for(const m of[p.shell,p.front]){pick.splice(pick.indexOf(m),1);m.material.dispose()}p.film?.pause();p.film?.removeAttribute('src');p.texture.dispose();scene.remove(p.g);if(phones.get(id)===p)phones.delete(id)};
    const rebuild=()=>{
      const d=live.current.data;if(!d||d===signature)return;signature=d;
      const count={},seen=new Set();
      // An idea you bin is thrown away in front of the crew.
      d.episodes.forEach(e=>{if(e.approval!=='rejected'||binned.has(e.id))return;binned.add(e.id);const p=phones.get(e.id);
        if(!p||first||still||e.replaced)return;phones.delete(e.id);bin.add(p.g,'−5 XP',()=>drop(e.id,p))});
      d.episodes.forEach(e=>{if(e.approval!=='approved'||approved.has(e.id))return;approved.add(e.id);const p=phones.get(e.id);if(p&&!first&&!still)bin.cheer(p.g.position,'+10 XP')});first=false;
      [...d.episodes].sort((a,b)=>(b.render_job?.status==='running')-(a.render_job?.status==='running')).filter(e=>e.station!=='done'&&e.approval!=='rejected').forEach(e=>{
        const i=STATIONS.findIndex(s=>s[0]===e.station);if(i<0)return;const n=count[i]=(count[i]||0)+1;if(n>3)return;
        seen.add(e.id);let p=phones.get(e.id);if(!p){p=makePhone(e.id);phones.set(e.id,p);p.x=i*GAP-GAP}
        p.target=i*GAP+(n-1)*.9-(Math.min(3,d.episodes.filter(x=>x.station===e.station&&x.approval!=='rejected').length)-1)*.45;p.busy=e.render_job?.status==='running';
        const state=[e.station,e.title,e.render_job?.status,e.render_job?.frames_rendered,!!e.video,e.approval,e.scenes.length].join('|');
        p.paint=()=>{drawPhone(p.c.getContext('2d'),e,i,p.photo);p.texture.needsUpdate=true};p.e=e;
        if(state!==p.drawn){p.drawn=state;p.paint()}
        if(e.video&&!p.film){const v=p.film=document.createElement('video');v.muted=true;v.loop=true;v.playsInline=true;v.preload='none';v.poster=poster(e);v.src='/api/episodes/'+e.id+'/clip.mp4';
          const img=new Image();img.onload=()=>{if(!p.photo){p.photo=img;p.paint()}};img.src=poster(e)}
      });
      for(const[id,p] of phones)if(!seen.has(id))drop(id,p);
      const done=d.episodes.find(e=>e.video&&!e.approval)||d.episodes.find(e=>e.video);
      if(done&&done.id!==screenId){screenId=done.id;video.src='/api/episodes/'+done.id+'/video';video.play().catch(()=>{});panel.material.map=videoTexture;panel.material.needsUpdate=true;panel.userData={type:'episode',id:done.id};if(!pick.includes(panel))pick.push(panel)}
    };

    const composer=new EffectComposer(renderer,new THREE.WebGLRenderTarget(256,256,{type:THREE.HalfFloatType,samples:4}));composer.addPass(new RenderPass(scene,camera));
    composer.addPass(new UnrealBloomPass(new THREE.Vector2(256,256),.12,.3,.95));composer.addPass(new OutputPass());const blur=motionBlurPass();composer.addPass(blur);
    // Quality steps down by itself until the factory moves smoothly on this machine.
    // 0 everything, 1 no floor reflection, 2 no glow or blur, 3 fewer pixels and no shadow refresh.
    let level=el.clientWidth*el.clientHeight*Math.min(devicePixelRatio,1.5)**2>2.5e6?1:0,frames=0,spent=0;
    const size=()=>{const w=el.clientWidth,h=el.clientHeight;if(!w||!h)return;renderer.setPixelRatio(pixelRatio(w,h,level<3?2.2e6:1.1e6));renderer.setSize(w,h);composer.setPixelRatio(renderer.getPixelRatio());composer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix();renderer.shadowMap.needsUpdate=true};
    const pace=ms=>{
      if(document.hidden||ms>5000||level>=3){frames=0;spent=0;return} // a hidden tab is not a slow PC
      frames++;if(frames<=5)return;spent+=ms;
      if(spent<2500)return; // judge by a few seconds of movement, however slow the frames
      if(spent/(frames-5)>26){level++;size()}
      frames=0;spent=0;
    };
    const observer=new ResizeObserver(size);observer.observe(el);size();
    const ray=new THREE.Raycaster(),point=new THREE.Vector2();let down=null;
    const press=e=>{down={x:e.clientX,y:e.clientY}};
    const release=e=>{
      if(!down)return;const dx=e.clientX-down.x,dy=e.clientY-down.y;down=null;
      if(Math.abs(dx)>45&&Math.abs(dx)>Math.abs(dy)){live.current.onPick({type:'move',by:dx<0?1:-1});return}
      if(Math.hypot(dx,dy)>8)return;
      const r=renderer.domElement.getBoundingClientRect();point.set((e.clientX-r.left)/r.width*2-1,-(e.clientY-r.top)/r.height*2+1);ray.setFromCamera(point,camera);
      const hit=ray.intersectObjects(pick,false)[0];if(hit)live.current.onPick(hit.object.userData);
    };
    renderer.domElement.addEventListener('pointerdown',press);renderer.domElement.addEventListener('pointerup',release);
    const still=matchMedia('(prefers-reduced-motion: reduce)').matches;
    const at=new THREE.Vector3(live.current.focus*GAP,1.4,-.4);let raf,t=0,beat=0,last=performance.now();
    const frame=now=>{
      raf=requestAnimationFrame(frame);pace(now-last);const dt=Math.min(.05,(now-last)/1000);last=now;if(!still)t+=dt;rebuild();
      const narrow=camera.aspect<1,x=live.current.focus*GAP,k=1-Math.exp(-dt*4);
      const before=at.x;at.x+=(x-at.x)*k;blur.uniforms.smear.value=still?0:THREE.MathUtils.clamp((at.x-before)/Math.max(dt,.001)*.0022,-.035,.035);blur.enabled=Math.abs(blur.uniforms.smear.value)>.0015;camera.position.set(at.x+(narrow?1.1:2.2),narrow?4.0:3.6,narrow?8.6:6.4);camera.lookAt(at.x,narrow?1.25:1.4,-.6);
      sun.position.x=at.x-4;sun.target.position.set(at.x,0,0);accent.position.set(at.x-2.6,2.6,1.6);accent2.position.set(at.x+2.8,2.4,-2.6);
      const d=live.current.data,filming=d?.episodes.some(e=>e.render_job?.status==='running');
      beltMaterial.uniforms.time.value=t;beltMaterial.uniforms.speed.value=filming?1:.35;
      robots.forEach((r,i)=>{const busy=d?.episodes.some(e=>e.station===STATIONS[i][0]&&e.approval!=='rejected'&&(i!==4||e.render_job?.status==='running'));
        r.position.y=busy?Math.abs(Math.sin(t*3+i))*.05:Math.sin(t*1.6+i)*.008;r.rotation.y=Math.sin(t*(busy?1.4:.5)+i)*(busy?.28:.12);
        const c=crew[i];if(!c)return;
        if(c.head)c.head.rotation.set(busy?Math.sin(t*3+i)*.07:0,Math.sin(t*.8+i*2)*.25,0);
        if(c.armR)c.armR.rotation.x=busy?-.7-Math.sin(t*7+i)*.35:0;if(c.armL)c.armL.rotation.x=busy?-.7+Math.sin(t*7+i)*.35:0;
        if(bin.sad>=0&&c.head)c.head.rotation.set(.5*Math.min(1,bin.sad*4),Math.sin(t*5)*.12,0);
        if(bin.glad>=0&&bin.glad<2.4){r.position.y=Math.abs(Math.sin(bin.glad*7+i))*.22;if(c.armR)c.armR.rotation.x=-2.6;if(c.armL)c.armL.rotation.x=-2.6}
        const blink=(t+i*.73)%3.4<.14;c.lids.forEach(l=>{l.o.position.y=l.y-(blink?.045:0);l.o.scale.y=blink?3.4:1})});
      for(const p of phones.values()){p.x+=(p.target-p.x)*(1-Math.exp(-dt*1.6));p.g.position.set(p.x,1.68+(p.busy?Math.sin(t*4)*.04:0),.9);p.g.rotation.y=Math.sin(t*.7+p.target)*.14;
        // Only the phones in front of you play, a few pictures a second.
        const near=Math.abs(p.x-at.x)<3.2;if(p.film&&!still){if(near&&p.film.paused&&!p.asked){p.asked=true;p.film.play().catch(()=>{}).finally(()=>{p.asked=false})}else if(!near&&!p.film.paused)p.film.pause()}
        if(near&&p.paint&&now-(p.last||0)>(level<2?110:200)){const view=p.film?(p.film.readyState>1?p.film:null):rough(p.e);if(view&&(view===p.film||view!==p.photo)){p.last=now;p.photo=view;p.paint()}}}
      bin.update(still?0:dt);
      motes.position.y=Math.sin(t*.25)*.25;motes.position.x=Math.sin(t*.11)*.4;
      fx.update({t,dt:still?0:dt,focusX:at.x,filming:!!filming&&!still,phones:[...phones.values()],busy:STATIONS.map(s=>!!d?.episodes.some(e=>e.station===s[0]&&e.approval!=='rejected'))});
      mirror.visible=level<1;
      if(floor&&floor.transparent!==mirror.visible){floor.transparent=mirror.visible;floor.opacity=mirror.visible?.82:1;floor.needsUpdate=true}
      // Shadows are refreshed a few times a second; things that cast them barely move.
      beat++;if(beat<120||(level<3&&beat%8===0))renderer.shadowMap.needsUpdate=true;
      el.dataset.quality=level;
      if(level<2)composer.render();else renderer.render(scene,camera);
    };
    raf=requestAnimationFrame(frame);
    return()=>{cancelAnimationFrame(raf);observer.disconnect();video.pause();video.removeAttribute('src');composer.dispose();bin.dispose();fx.dispose();mirror.dispose();pmrem.dispose();renderer.dispose();renderer.domElement.remove()};
  },[]);
  return <div className="factory-canvas" ref={host}/>;
}

function JarvisBar({episodeId,onDone}){
  const [text,setText]=useState(''),[reply,setReply]=useState(''),context=useRef({});
  context.current={episodeId,onDone};
  const send=async words=>{
    setReply('Working on it…');
    try{const r=await fetch('/api/jarvis/command',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:words,episode_id:context.current.episodeId})});
      const j=await r.json();const say=j.say||j.error||'Something went wrong.';setReply(say);context.current.onDone(j.episode_id);return say;
    }catch{setReply('I could not reach the studio.');return 'I could not reach the studio.'}
  };
  const jarvis=useRef(null);
  useEffect(()=>{
    jarvis.current=window.StudioJarvis.mount({
      ready:()=>true,
      // HazView's call speaks whatever this returns.
      handleIntent:intent=>send(intent.q),
    });
    window.studioSay=async say=>{try{const r=await fetch('/api/jarvis/tts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:say})});if(!r.ok)throw 0;const a=new Audio(URL.createObjectURL(await r.blob()));await a.play()}catch{try{speechSynthesis.speak(new SpeechSynthesisUtterance(say))}catch{}}};
    return()=>{jarvis.current?.disarm();delete window.studioSay};
  },[]);
  return <div className="jarvis-bar">
    <div id="talk" hidden><span id="tkS"/> · <span id="tkQ"/><br/><span id="tkA"/>
      <span hidden><button id="tkToggle"/><span id="tkDetails"/><button id="tkTap"/></span>
      <button id="tkMute" className="btn outline">Sound on</button><button id="tkEnd" className="btn outline">End call</button></div>
    {reply&&<p role="status">{reply}</p>}
    <form onSubmit={e=>{e.preventDefault();if(text.trim()){send(text.trim()).then(s=>window.studioSay?.(s));setText('')}}}>
      <button type="button" id="hTalk" className="btn primary"><span>Call Jarvis</span></button>
      <input value={text} onChange={e=>setText(e.target.value)} placeholder={episodeId?'Change video '+episodeId+'…':'Tell Jarvis what to change…'} aria-label="Tell Jarvis what to change"/>
      <button className="btn outline">Send</button>
    </form>
  </div>;
}

export default function Factory({onDecide}){
  const [data,setData]=useState(null),[error,setError]=useState(''),[focus,setFocus]=useState(0),[open,setOpen]=useState(null);
  const load=async()=>{try{const r=await fetch('/api/factory',{credentials:'same-origin',cache:'no-store'});if(!r.ok)throw new Error('The studio returned '+r.status);setData(await r.json());setError('')}catch(x){setError(x.message)}};
  useEffect(()=>{load();const t=setInterval(load,5000);return()=>clearInterval(t)},[]);
  const move=by=>{setOpen(null);setFocus(f=>Math.max(0,Math.min(STATIONS.length-1,f+by)))};
  const pick=p=>{
    if(p.type==='move')return move(p.by);
    if(p.type==='station'){if(p.index===focus)setOpen({type:'station',index:p.index});else{setOpen(null);setFocus(p.index)}return}
    const e=data?.episodes.find(x=>x.id===p.id);if(!e)return;const i=STATIONS.findIndex(s=>s[0]===e.station);if(i>=0)setFocus(i);setOpen({type:'episode',id:p.id});
  };
  const [key,title]=STATIONS[focus],here=data?.episodes.filter(e=>e.station===key&&e.approval!=='rejected')||[];
  // Everything at this stop first, then whatever is being filmed right now.
  const filmingNow=data?.episodes.filter(e=>e.render_job?.status==='running')||[],strip=[...here.filter(e=>filmingNow.includes(e)),...here.filter(e=>!filmingNow.includes(e)),...filmingNow.filter(e=>!here.includes(e))];
  const episode=open?.type==='episode'?data?.episodes.find(e=>e.id===open.id):null;
  return <div className="factory3d">
    <Scene data={data} focus={focus} onPick={pick}/>
    <div className="factory-top"><button onClick={()=>move(-1)} disabled={!focus} aria-label="Previous station">‹</button><button className="factory-title" onClick={()=>setOpen({type:'station',index:focus})}><b>{title}</b><small>{error||(data?here.length+' here · tap for work':'Loading…')}</small></button><button onClick={()=>move(1)} disabled={focus===STATIONS.length-1} aria-label="Next station">›</button></div>
    <nav className="factory-line" aria-label="Production line">{STATIONS.map(([k,t,,c],i)=><button key={k} style={{'--c':c}} className={i===focus?'on':''} aria-label={t} aria-current={i===focus?'step':undefined} onClick={()=>{setOpen(null);setFocus(i)}}><i/>{data?.episodes.some(e=>e.station===k&&e.approval!=='rejected')&&<b/>}</button>)}</nav>
    <div className="factory-pc">{data?PC(data.worker_last_seen_seconds):''}</div>
    <div className="factory-tools"><button onClick={()=>setOpen({type:'idea'})}>Add an idea</button><button onClick={()=>setOpen({type:'kit'})}>Cast and sets</button></div>
    {!open&&strip.length>0&&<div key={focus} className="factory-strip" role="list" aria-label={'Videos at '+title}>{strip.map(e=>{const j=e.render_job,run=j?.status==='running';
      return <button key={e.id} role="listitem" className={'factory-card'+(run?' on':'')} onClick={()=>pick({type:'episode',id:e.id})}>
        <span className="factory-thumb"><Thumb e={e}/></span>
        <span className="factory-words"><small>{status(e)}</small><b>{short(e.title)}</b>{run&&<><small>{j.stage||'Waiting for your PC'}</small>{j.frames_total?<progress value={j.frames_rendered||0} max={j.frames_total}/>:null}</>}</span></button>})}</div>}
    {open&&<div className="factory-drawer"><button className="factory-close" onClick={()=>setOpen(null)} aria-label="Close">✕</button>
      {open.type==='kit'?<Kit/>:open.type==='idea'?<NewIdea onMade={id=>{load();setOpen({type:'episode',id})}}/>:episode?<Episode key={episode.id} e={episode} onDecide={async(id,d)=>{const i=STATIONS.findIndex(s=>s[0]===episode.station);if(i>=0)setFocus(i);setOpen(null);await onDecide(id,d);await load();if(d==='approved')setTimeout(()=>setOpen(o=>o||{type:'episode',id}),3200)}}/>:
       <section className="panel"><h2>{title}</h2>{here.length?here.map(e=><button key={e.id} className="btn outline wide" onClick={()=>setOpen({type:'episode',id:e.id})}>#{e.id} {e.title}</button>):<p className="muted">Nothing at this station right now.</p>}<h3>All videos</h3>{data?.episodes.map(e=><button key={e.id} className="btn outline wide" onClick={()=>setOpen({type:'episode',id:e.id})}>#{e.id} {e.title} · {e.approval||e.station}</button>)}</section>}
    </div>}
    <JarvisBar episodeId={episode?.id} onDone={id=>{load();if(id)setOpen({type:'episode',id})}}/>
  </div>;
}
