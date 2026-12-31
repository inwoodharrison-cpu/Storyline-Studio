import React,{useEffect,useRef,useState} from 'react';
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import './studioJarvis.js';
import './factory.css';

const PC=seen=>seen==null?'Your PC has not connected yet, so nothing can be filmed.':seen<120?'Your PC is connected.':'Your PC was last seen '+Math.round(seen/60)+' min ago.';
const time=v=>v?new Date(v).toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}):'';

function Step({title,done,busy,children}){
  return <details className="assignment" open={busy}><summary><b>{done?'✓ ':busy?'▶ ':'○ '}{title}</b></summary><div>{children}</div></details>;
}

function Episode({e,onDecide}){
  const job=e.render_job,running=job?.status==='running';
  return <section className="panel">
    <h2>#{e.id} {e.title}</h2><p className="muted">{e.premise}</p>
    <Step title={'Research · '+e.sources.length+' sources'} done={e.sources.length>0}>{e.sources.map((s,i)=><p key={i}><a href={s.url} target="_blank" rel="noreferrer">{s.title}</a><br/><small>{s.notes}</small></p>)}</Step>
    <Step title="Idea" done={!!e.premise}><p>{e.premise}</p></Step>
    <Step title="Script" done={!!e.script}><p>{e.script}</p></Step>
    <Step title={'Storyboard · '+e.scenes.length+' scenes'} done={e.scenes.length>0}>{e.scenes.map((s,i)=><p key={i}><b>{i+1}. {s.title}</b> ({s.seconds}s, {s.location})<br/>{s.narration}<br/><small>{s.visual}</small></p>)}</Step>
    <Step title="Quality check" done={e.checks.length>0&&e.checks.every(c=>c.passed)}>{e.checks.map((c,i)=><p key={i}>{c.passed?'✓':'✗'} {c.name}</p>)}</Step>
    <Step title="Render" done={e.video} busy={running}>{running?(job.frames_total?<><progress value={job.frames_rendered||0} max={job.frames_total} style={{width:'100%'}}/><p>{job.frames_rendered||0} of {job.frames_total} frames</p></>:<p>Queued for your PC: preparing voice and lip-sync.</p>):job?.status==='failed'?<p>{job.error}</p>:<p>{e.video?'Video finished.':'Waiting for its turn.'}</p>}</Step>
    {e.video&&<video className="reel-video" src={'/api/episodes/'+e.id+'/video'} controls playsInline preload="metadata"/>}
    {e.video&&!e.approval&&<div className="actions"><button className="btn primary" onClick={()=>onDecide(e.id,'approved')}>Approve</button><button className="btn outline" onClick={()=>onDecide(e.id,'rejected')}>Reject</button></div>}
    {e.approval&&<p>You {e.approval} this video.</p>}
    <Step title="Full activity log">{e.events.map((v,i)=><p key={i}><small>{time(v.created_at)} · {v.agent} · {v.action.replaceAll('_',' ')} · {v.status}{v.message?' · '+v.message:''}</small></p>)}</Step>
  </section>;
}

const STATIONS=[['research','Research','research','#7fb4c9'],['script','Script','writer','#d0a06c'],['storyboard','Storyboard','storyboard','#d8c28d'],['review','Quality check','reviewer','#c97a62'],['render','Filming','renderer','#e0935a'],['approval','Your approval','scheduler','#8fc79b'],['publish','Publish','publisher','#cbb6a0'],['results','Results','analytics','#8fb7c4']];
const GAP=5.2;

function label(text,sub,color){
  const c=document.createElement('canvas');c.width=512;c.height=160;const g=c.getContext('2d');
  g.fillStyle='#1b1d20';g.fillRect(0,0,512,160);g.fillStyle=color;g.fillRect(0,0,512,12);
  g.fillStyle='#fff';g.textAlign='center';g.font='bold 52px sans-serif';g.fillText(text.slice(0,18),256,82);
  g.font='34px sans-serif';g.fillStyle='#c9c4bd';g.fillText((sub||'').slice(0,28),256,132);
  const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t;
}
const box=(w,h,d,color,x,y,z,parent,extra={})=>{const m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),new THREE.MeshStandardMaterial({color,roughness:.7,...extra}));m.position.set(x,y,z);m.castShadow=true;m.receiveShadow=true;parent.add(m);return m};

function Scene({data,focus,onPick}){
  const host=useRef(null),live=useRef({data,focus,onPick}),api=useRef(null);
  live.current={data,focus,onPick};
  useEffect(()=>{
    const el=host.current;let renderer;
    try{renderer=new THREE.WebGLRenderer({antialias:true})}catch{el.textContent='3D is not available in this browser.';return}
    renderer.setPixelRatio(Math.min(devicePixelRatio,1.75));renderer.shadowMap.enabled=true;el.appendChild(renderer.domElement);
    const scene=new THREE.Scene();scene.background=new THREE.Color('#171a1e');scene.fog=new THREE.Fog('#171a1e',18,48);
    const camera=new THREE.PerspectiveCamera(52,1,.1,120);
    scene.add(new THREE.HemisphereLight('#fff3e0','#40444c',1.5));
    const sun=new THREE.DirectionalLight('#ffe9cc',1.8);sun.position.set(6,14,10);sun.castShadow=true;sun.shadow.mapSize.set(1024,1024);Object.assign(sun.shadow.camera,{left:-30,right:50,top:20,bottom:-20});scene.add(sun);
    const end=GAP*(STATIONS.length-1),pick=[],robots=[];
    box(end+24,.2,18,'#2b2f34',end/2,-.1,0,scene);
    for(let x=-8;x<end+9;x+=2.6){box(.25,6,.25,'#454b52',x,3,-6,scene);box(.12,.12,11,'#454b52',x,6,-.5,scene);box(1.1,.06,.3,'#fff1d0',x,5.9,-1,scene,{emissive:'#ffd9a0',emissiveIntensity:.8})}
    box(end+22,3.4,.2,'#23272c',end/2,1.7,-6.2,scene);
    box(end+4,.35,1.3,'#3a3f45',end/2,.75,.9,scene);box(end+4,.06,1.1,'#17181a',end/2,.95,.9,scene);
    for(let x=-1.5;x<end+2;x+=1.3){box(.12,.75,1,'#565d66',x,.37,.9,scene)}
    const slats=[];for(let x=-1.8;x<end+1.8;x+=.55)slats.push(box(.08,.02,1.05,'#3d4249',x,.99,.9,scene));
    STATIONS.forEach(([key,title,agent,color],i)=>{
      const g=new THREE.Group();g.position.x=i*GAP;scene.add(g);
      box(3.6,.08,3.2,color,0,.04,-1.6,g,{transparent:true,opacity:.35});
      box(2,.12,.8,'#8a6a4c',0,1.05,-.9,g);box(.12,1,.7,'#54585f',-.9,.5,-.9,g);box(.12,1,.7,'#54585f',.9,.5,-.9,g);
      box(.9,.55,.06,'#101216',.45,1.48,-1.05,g);box(.8,.45,.02,color,.45,1.48,-1.01,g,{emissive:color,emissiveIntensity:.45});
      box(.3,.9,.3,'#7a828c',-1.5,2.1,.1,g);box(1.3,.16,.16,'#7a828c',-.9,2.55,.45,g);
      const sign=new THREE.Mesh(new THREE.PlaneGeometry(2.6,.82),new THREE.MeshBasicMaterial({map:label(title,'',color),toneMapped:false}));sign.position.set(0,3.35,-2.2);g.add(sign);
      const robot=new THREE.Group();robot.position.set(-.45,0,-1.75);g.add(robot);robots[i]=robot;
      const zone=new THREE.Mesh(new THREE.BoxGeometry(2.4,2.6,1.4),new THREE.MeshBasicMaterial({visible:false}));zone.position.set(0,1.3,-1.6);zone.userData={type:'station',index:i};g.add(zone);pick.push(zone);
    });
    new GLTFLoader().load(new URL('./studio-workers.glb',import.meta.url).href,gltf=>{
      STATIONS.forEach(([,,agent],i)=>{const f=gltf.scene.getObjectByName('worker_'+agent);if(!f)return;f.position.set(0,0,0);f.rotation.set(0,0,0);f.scale.multiplyScalar(1.45);f.traverse(o=>{if(o.isMesh)o.castShadow=true});robots[i].add(f)});
    });
    const screen=new THREE.Group();screen.position.set(5*GAP+1.55,0,-2.6);screen.rotation.y=-.18;scene.add(screen);
    box(1.9,3.3,.14,'#0c0d0f',0,2.1,0,screen);
    const video=document.createElement('video');video.muted=true;video.loop=true;video.playsInline=true;video.crossOrigin='use-credentials';
    const videoTexture=new THREE.VideoTexture(video);videoTexture.colorSpace=THREE.SRGBColorSpace;
    const idle=label('NO VIDEO YET','filming comes first','#8fc79b');
    const panel=new THREE.Mesh(new THREE.PlaneGeometry(1.7,3.02),new THREE.MeshBasicMaterial({map:idle,toneMapped:false}));panel.position.set(0,2.1,.08);screen.add(panel);
    const crates=new THREE.Group();scene.add(crates);let signature='',screenId=null;
    const rebuild=()=>{
      const d=live.current.data;if(!d)return;
      const sig=d.episodes.map(e=>e.id+e.station+e.title).join('|');if(sig===signature)return;signature=sig;
      for(const c of [...crates.children]){pick.splice(pick.indexOf(c.children[0]),1);c.traverse(o=>{o.geometry?.dispose();o.material?.map?.dispose();o.material?.dispose?.()});crates.remove(c)}
      const count={};
      d.episodes.filter(e=>e.station!=='done'&&e.approval!=='rejected').forEach(e=>{
        const i=STATIONS.findIndex(s=>s[0]===e.station);if(i<0)return;const n=count[i]=(count[i]||0)+1;if(n>3)return;
        const g=new THREE.Group();g.position.set(i*GAP+(n-2)*1.05+.0,1.35,.9);crates.add(g);
        const crate=box(.8,.65,.75,'#c9924f',0,0,0,g);crate.userData={type:'episode',id:e.id};pick.push(crate);
        const tag=new THREE.Mesh(new THREE.PlaneGeometry(1,.31),new THREE.MeshBasicMaterial({map:label('#'+e.id,e.title,STATIONS[i][3]),toneMapped:false}));tag.position.set(0,.55+(n%2)*.34,.1);g.add(tag);
      });
      const done=d.episodes.find(e=>e.video&&!e.approval)||d.episodes.find(e=>e.video);
      if(done&&done.id!==screenId){screenId=done.id;video.src='/api/episodes/'+done.id+'/video';video.play().catch(()=>{});panel.material.map=videoTexture;panel.material.needsUpdate=true;panel.userData={type:'episode',id:done.id};if(!pick.includes(panel))pick.push(panel)}
    };
    const size=()=>{const w=el.clientWidth,h=el.clientHeight;renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix()};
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
    const at=new THREE.Vector3(live.current.focus*GAP,1.4,-.4);let raf,t=0,last=performance.now();
    const frame=now=>{
      raf=requestAnimationFrame(frame);const dt=Math.min(.05,(now-last)/1000);last=now;t+=dt;rebuild();
      const narrow=camera.aspect<1,x=live.current.focus*GAP,k=1-Math.exp(-dt*4);
      at.x+=(x-at.x)*k;camera.position.set(at.x+(narrow?1.3:2),narrow?4.4:3.7,narrow?8.2:6.2);camera.lookAt(at);
      const d=live.current.data;
      robots.forEach((r,i)=>{const busy=d?.episodes.some(e=>e.station===STATIONS[i][0]&&(i!==4||e.render_job?.status==='running'));r.position.y=busy?Math.abs(Math.sin(t*3+i))*.07:0;r.rotation.y=busy?Math.sin(t*1.5+i)*.3:0});
      if(d?.episodes.some(e=>e.render_job?.status==='running'))slats.forEach(s=>{s.position.x+=dt*.4;if(s.position.x>end+1.8)s.position.x=-1.8});
      renderer.render(scene,camera);
    };
    raf=requestAnimationFrame(frame);
    return()=>{cancelAnimationFrame(raf);observer.disconnect();video.pause();video.removeAttribute('src');renderer.dispose();renderer.domElement.remove()};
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
  const episode=open?.type==='episode'?data?.episodes.find(e=>e.id===open.id):null;
  return <div className="factory3d">
    <Scene data={data} focus={focus} onPick={pick}/>
    <div className="factory-top"><button onClick={()=>move(-1)} disabled={!focus} aria-label="Previous station">‹</button><button className="factory-title" onClick={()=>setOpen({type:'station',index:focus})}><b>{title}</b><small>{error||(data?here.length+' here · tap for work':'Loading…')}</small></button><button onClick={()=>move(1)} disabled={focus===STATIONS.length-1} aria-label="Next station">›</button></div>
    <div className="factory-pc">{data?PC(data.worker_last_seen_seconds):''}</div>
    {open&&<div className="factory-drawer"><button className="factory-close" onClick={()=>setOpen(null)} aria-label="Close">✕</button>
      {episode?<Episode e={episode} onDecide={async(id,d)=>{await onDecide(id,d);load()}}/>:
       <section className="panel"><h2>{title}</h2>{here.length?here.map(e=><button key={e.id} className="btn outline wide" onClick={()=>setOpen({type:'episode',id:e.id})}>#{e.id} {e.title}</button>):<p className="muted">Nothing at this station right now.</p>}<h3>All videos</h3>{data?.episodes.map(e=><button key={e.id} className="btn outline wide" onClick={()=>setOpen({type:'episode',id:e.id})}>#{e.id} {e.title} · {e.approval||e.station}</button>)}</section>}
    </div>}
    <JarvisBar episodeId={episode?.id} onDone={id=>{load();if(id)setOpen({type:'episode',id})}}/>
  </div>;
}
