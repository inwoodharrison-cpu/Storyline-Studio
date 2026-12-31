// Storyline Tower: four rooms you can go into. The rooms come from Blender (tools/tower.py) with their light painted in;
// this file puts the living things in them: your trophies, your films, your cast and the studio's own numbers.
import * as THREE from 'three';
import {goal as named} from './goals.js';

export const STEP=8,DOOR=new THREE.Vector3(-24.3,0,-3);
export const TOWER=[{key:'hall',title:'Welcome hall',color:'#ffc24b'},{key:'cinema',title:'Screening room',color:'#ff3d9a'},{key:'cast',title:'Cast gallery',color:'#b085ff'},{key:'deck',title:'Sky deck',color:'#37d6ff'}];
const HEAD="'Mona Sans Variable', sans-serif",GAP=5.2,CENTRE=18.2,RISE_IN=6; // where the rooms sit under the evening sky
const at=(a,r,y=0)=>new THREE.Vector3(Math.cos(a*Math.PI/180)*r,y,-Math.sin(a*Math.PI/180)*r);
const cut=(g,s,w)=>{s=String(s||'');if(g.measureText(s).width<=w)return s;while(s&&g.measureText(s+'…').width>w)s=s.slice(0,-1);return s+'…'};
const wrap=(g,s,w,most)=>{const out=[];let line='';for(const word of String(s||'').split(' ')){const n=line?line+' '+word:word;if(g.measureText(n).width>w&&line){out.push(line);line=word}else line=n}out.push(line);if(out.length>most){out.length=most;out[most-1]=cut(g,out[most-1]+'…',w)}return out};
const short=t=>String(t||'').replace(/^what to do if\s+/i,'').replace(/^./,c=>c.toUpperCase());
const views=e=>(e.posted||[]).reduce((n,p)=>n+(p.views||0),0);
export const films=d=>(d?.episodes||[]).filter(e=>e.video&&e.approval!=='rejected');

function panel(w,h,px=230){
  const c=document.createElement('canvas');c.width=Math.round(w*px);c.height=Math.round(h*px);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;
  const mesh=new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({map:t,transparent:true,toneMapped:false}));
  let last;return{mesh,g:c.getContext('2d'),w:c.width,h:c.height,t,say(key,draw){if(key===last)return;last=key;const g=this.g;g.clearRect(0,0,c.width,c.height);draw(g,c.width,c.height);t.needsUpdate=true},stale(){last=undefined}};
}
const facing=(mesh,a,r,y,lean=0)=>{mesh.position.copy(at(a,r,y));mesh.rotation.set(lean,(a-90)*Math.PI/180,0,'YXZ')};

export function createTower(scene,{loader}){
  const group=new THREE.Group();group.position.set(CENTRE,RISE_IN,0);group.visible=false;scene.add(group);
  const rooms=TOWER.map((_,i)=>{const g=new THREE.Group();g.position.y=i*STEP;group.add(g);return g}),picks=[],panels=[],bin=[];
  const own=(room,w,h,act,px)=>{const p=panel(w,h,px);if(act){p.mesh.userData={type:'tower',...act};picks.push(p.mesh)}rooms[room].add(p.mesh);panels.push(p);return p};
  const basic=(color,o={})=>{const m=new THREE.MeshBasicMaterial({color,toneMapped:false,...o});bin.push(m);return m};

  // --- welcome hall: today's goal turning over the table, and a trophy for every award
  const goal=own(0,2.5,1.9,{act:'missions'});goal.mesh.position.set(0,2.25,0);
  const cupLine=[[0,0],[.13,0],[.13,.03],[.04,.07],[.035,.17],[.09,.23],[.17,.38],[.185,.52],[.165,.52],[.15,.4],[0,.27]].map(p=>new THREE.Vector2(...p)),cupShape=new THREE.LatheGeometry(cupLine,28),ear=new THREE.TorusGeometry(.075,.018,8,18,Math.PI*1.2);
  const gold=new THREE.MeshStandardMaterial({color:'#ffc94d',metalness:.95,roughness:.22,emissive:'#7a4a00',emissiveIntensity:.35}),ghost=new THREE.MeshBasicMaterial({color:'#8f7bff',transparent:true,opacity:.2,wireframe:true});bin.push(gold,ghost);
  const cups=Array.from({length:8},(_,q)=>{const a=34+q*16,h=1.02+.16*(1-Math.abs(q-3.5)/3.5),g=new THREE.Group();g.position.copy(at(a,5,h+.05));g.scale.setScalar(1.55);
    const cup=new THREE.Mesh(cupShape,ghost),l=new THREE.Mesh(ear,ghost),r=new THREE.Mesh(ear,ghost);l.position.set(-.17,.42,0);l.rotation.z=1.2;r.position.set(.17,.42,0);r.rotation.z=-1.9;g.add(cup,l,r);rooms[0].add(g);
    const zone=new THREE.Mesh(new THREE.BoxGeometry(.9,2.4,.9),basic('#fff',{visible:false}));zone.position.copy(at(a,5,1.1));zone.userData={type:'tower',act:'awards',index:q};rooms[0].add(zone);picks.push(zone);
    const tag=own(0,1.02,.4,null,260);facing(tag.mesh,a,4.62,.55);return{g,parts:[cup,l,r],tag}});

  // --- screening room: whatever film you pick, on the big screen
  const video=document.createElement('video');video.loop=true;video.playsInline=true;video.muted=true;video.preload='metadata';
  const moving=new THREE.VideoTexture(video);moving.colorSpace=THREE.SRGBColorSpace;const blank=panel(3.06,5.3,150);panels.push(blank);
  const screen=new THREE.Mesh(new THREE.PlaneGeometry(3.0,5.33),basic('#fff',{map:blank.t}));screen.position.set(0,3.2,-6.27);screen.userData={type:'tower',act:'play'};rooms[1].add(screen);picks.push(screen);
  const beam=new THREE.Mesh(new THREE.ConeGeometry(2.4,14,4,1,true),new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,blending:THREE.AdditiveBlending,uniforms:{on:{value:0}},vertexShader:'varying float h;void main(){h=uv.y;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying float h;uniform float on;void main(){gl_FragColor=vec4(1.,.86,.95,.035*h*on);}'}));
  beam.position.set(0,4.4,.6);beam.rotation.x=Math.PI/2+.17;beam.rotation.y=Math.PI/4;rooms[1].add(beam);
  let shown=null,posterFor=null;const textures=new Map(),load=(url,done)=>{let e=textures.get(url);if(!e){e={t:null,wait:[]};textures.set(url,e);new THREE.TextureLoader().load(url,t=>{t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;e.t=t;e.wait.forEach(f=>f(t));e.wait=[]},undefined,()=>{textures.delete(url)})}if(e.t)done(e.t);else e.wait.push(done)};
  const put=m=>{screen.material.map=m;screen.material.needsUpdate=true};
  const film=e=>{const id=e?.id??null;if(shown===id)return;shown=id;video.pause();video.removeAttribute('src');video.load();put(blank.t);if(!e)return;posterFor=id;load('/api/episodes/'+id+'/poster.jpg',t=>{if(posterFor===id&&screen.material.map===blank.t)put(t)});video.src='/api/episodes/'+id+'/video';video.onplaying=()=>{if(shown===id)put(moving)}};

  // --- cast gallery: a portrait floating in every tube, sets framed along the wall
  const tubes=Array.from({length:7},(_,q)=>{const a=36+q*18,m=new THREE.Mesh(new THREE.PlaneGeometry(1.0,1.5),basic('#fff',{transparent:true,opacity:0,side:THREE.DoubleSide}));m.position.copy(at(a,4.7,1.78));m.renderOrder=3;m.userData={type:'tower',act:'kit'};rooms[2].add(m);picks.push(m);m.material.depthTest=true;const tag=own(2,1.5,.42,null,240);facing(tag.mesh,a,3.98,.31);return{m,tag,a}});
  const walls=Array.from({length:5},(_,q)=>{const a=48+q*21,m=new THREE.Mesh(new THREE.PlaneGeometry(1.7,1.06),basic('#fff',{transparent:true,opacity:0}));facing(m,a,7.36,4.55,.12);m.userData={type:'tower',act:'kit'};rooms[2].add(m);picks.push(m);return{m}});
  const crop=(t,w,h)=>{const i=t.image.width/t.image.height,f=w/h,c=t.clone();c.needsUpdate=true;if(i>f){c.repeat.set(f/i,1);c.offset.set((1-f/i)/2,0)}else{c.repeat.set(1,i/f);c.offset.set(0,(1-i/f)*.62)}return c};
  const hang=(s,item,w,h)=>{const id=item?.id||'';if(s.id===id)return;s.id=id;s.m.userData={type:'tower',act:'kit',id};s.m.material.opacity=0;s.m.visible=!!item?.has_preview;if(item?.has_preview)load('/api/kit/'+id+'/preview.png',t=>{if(s.id!==id)return;s.m.material.map?.dispose();s.m.material.map=crop(t,w,h);s.m.material.opacity=1;s.m.material.needsUpdate=true})};

  // --- sky deck: five screens of the studio's own numbers
  const wall=[[90,4.35,3.5,2.0,'line'],[123,4.2,2.3,1.5,'pc'],[57,4.2,2.3,1.5,'next'],[149,3.95,1.9,1.3,'today'],[31,3.95,1.9,1.3,'results']].map(([a,y,w,h,act])=>{const p=own(3,w,h,{act},act==='line'?210:240);facing(p.mesh,a,5.42,y,.16);return{p,act}});
  const orb=new THREE.Mesh(new THREE.IcosahedronGeometry(.34,3),new THREE.MeshNormalMaterial({transparent:true,opacity:.92}));orb.position.copy(at(90,2.7,1.62));orb.userData={type:'tower',act:'jarvis'};rooms[3].add(orb);picks.push(orb);
  const halo=new THREE.Mesh(new THREE.TorusGeometry(.5,.012,8,48),basic('#37d6ff'));halo.position.copy(orb.position);rooms[3].add(halo);

  // --- the four robots who look after it all
  const JOBS=[{room:0,stops:[[217,3.0],[250,3.3],[150,3.9]],moves:['wave','present','nod','type','salute','point']},{room:1,stops:[[27,5.2],[14,3.6]],moves:['stir','hand_over','look_around','proud','wave']},{room:2,stops:[[54,3.5],[90,3.4],[126,3.5]],moves:['inspect','wipe','explain','count','think']},{room:3,stops:[[140,1.75],[165,3.9],[40,1.75]],moves:['type','push_button','point_up','inspect','listen']}];
  const staff=JOBS.map((j,i)=>{const g=new THREE.Group();g.position.copy(at(...j.stops[0]));rooms[j.room].add(g);return{...j,g,key:'bot'+(8+i),stop:0,left:4,to:null,turn:0,acts:{},clip:''}});
  const play=(r,name)=>{if(!r.mixer||r.clip===name||!r.clips[name])return;const next=r.acts[name]||(r.acts[name]=r.mixer.clipAction(r.clips[name])),old=r.acts[r.clip];r.clip=name;next.reset().fadeIn(.25).play();old?.fadeOut(.25)};
  const hire=(machines,moves,glow)=>staff.forEach(r=>{const rig=machines.scene.getObjectByName('rig_'+r.key);if(!rig)return;rig.position.set(0,0,0);rig.scale.setScalar(1.45);rig.traverse(o=>{if(o.isMesh){o.frustumCulled=false;if(o.material.name==='bot_glow')o.material=glow}});r.g.add(rig);r.mixer=new THREE.AnimationMixer(rig);r.clips={};for(const c of moves)r.clips[c.name]=new THREE.AnimationClip(c.name,c.duration,c.tracks.map(t=>{const k=t.clone();k.name=k.name.replace(/^[a-z]+_/,r.key+'_');return k}));r.eyes=['lid_L','lid_R'].map(n=>rig.getObjectByName(r.key+'_'+n)).filter(Boolean);play(r,r.moves[0])});

  const row=(g,x,y,w,a,b,color='#fff')=>{g.fillStyle='#c9c4ee';g.font='500 30px '+HEAD;g.textAlign='left';g.fillText(cut(g,a,w*.66),x,y);g.fillStyle=color;g.font='700 30px '+HEAD;g.textAlign='right';g.fillText(b,x+w,y);g.textAlign='left'};
  const glass=(g,w,h,color,title)=>{const f=g.createLinearGradient(0,0,w,h);f.addColorStop(0,'#1d1258');f.addColorStop(1,'#0d0830');g.fillStyle=f;g.beginPath();g.roundRect(0,0,w,h,28);g.fill();g.fillStyle=color;g.fillRect(0,0,w,7);g.fillStyle='#fff';g.font='750 expanded 36px '+HEAD;g.textAlign='left';g.fillText(title,34,66)};
  const draw={
    line(p,d,s){const n=s.stations.map(([k])=>d.episodes.filter(e=>e.station===k&&e.approval!=='rejected').length);p.say('l'+n,(g,w,h)=>{glass(g,w,h,'#37d6ff','The line right now');const step=(w-68)/n.length;n.forEach((v,i)=>{const c=s.stations[i][3],x=34+step*i,H=190,y=h-78,t=Math.min(H,v*34+8);g.fillStyle='#ffffff14';g.beginPath();g.roundRect(x+10,y-H,step-20,H,12);g.fill();g.fillStyle=c;g.beginPath();g.roundRect(x+10,y-t,step-20,t,12);g.fill();g.fillStyle='#fff';g.textAlign='center';g.font='750 expanded 38px '+HEAD;g.fillText(v,x+step/2,y-H-14>84?y-H-14:y-H+40);g.fillStyle='#c9c4ee';g.font='500 19px '+HEAD;g.fillText(cut(g,s.stations[i][1].replace('Your approval','You').replace('Quality check','Checks'),step),x+step/2,h-40)})})},
    pc(p,d){const run=d.episodes.find(e=>e.render_job?.status==='running'),j=run?.render_job,on=d.worker_last_seen_seconds!=null&&d.worker_last_seen_seconds<120,part=j?.frames_total?(j.frames_rendered||0)/j.frames_total:0;p.say('p'+on+run?.id+Math.round(part*200)+j?.stage,(g,w,h)=>{glass(g,w,h,'#ff7a45','Filming');g.fillStyle=on?'#7cf29a':'#ffc98a';g.font='600 27px '+HEAD;g.textAlign='right';g.fillText(on?'PC on':'PC off',w-34,64);g.textAlign='left';if(!run){g.fillStyle='#fff';g.font='600 32px '+HEAD;g.fillText('The camera is free',34,170);return}g.fillStyle='#fff';g.font='750 expanded 88px '+HEAD;g.fillText(Math.round(part*100)+'%',30,190);g.fillStyle='#ffffff20';g.beginPath();g.roundRect(34,218,w-68,16,8);g.fill();g.fillStyle='#ff7a45';g.beginPath();g.roundRect(34,218,Math.max(16,(w-68)*part),16,8);g.fill();g.fillStyle='#fff';g.font='600 28px '+HEAD;g.fillText(cut(g,short(run.title),w-68),34,280);g.fillStyle='#c9c4ee';g.font='500 25px '+HEAD;g.fillText(cut(g,j.stage||'Waiting for your PC',w-68),34,318)})},
    next(p,d){const l=d.episodes.filter(e=>e.station==='publish'&&e.approval==='approved'),plan=l.filter(e=>e.post_day).sort((a,b)=>a.post_day.localeCompare(b.post_day));p.say('n'+l.map(e=>e.id+(e.post_day||'')),(g,w,h)=>{glass(g,w,h,'#5f9bff','Going out');if(!l.length){g.fillStyle='#c9c4ee';g.font='500 29px '+HEAD;wrap(g,'Approve a video and it shows up here.',w-68,3).forEach((t,i)=>g.fillText(t,34,130+i*40));return}plan.slice(0,4).forEach((e,i)=>row(g,34,130+i*54,w-68,short(e.title),new Date(e.post_day+'T12:00').toLocaleDateString('en-GB',{weekday:'short',day:'numeric'}),'#9fc0ff'));const loose=l.length-plan.length;if(loose&&plan.length<4){g.fillStyle='#fff';g.font='600 28px '+HEAD;g.fillText(loose+' still '+(loose===1?'needs':'need')+' a day',34,130+plan.length*54)}})},
    today(p,d,s){const m=s.crew?.missions?.find(x=>x.agent==='studio'),n=m?.progress||0,t=m?.target||5;p.say('t'+n+'/'+t,(g,w,h)=>{glass(g,w,h,'#7cf29a','Approved today');g.fillStyle='#fff';g.font='750 expanded 118px '+HEAD;g.fillText(n,30,208);const x=34+g.measureText(String(n)).width+18;g.fillStyle='#c9c4ee';g.font='600 34px '+HEAD;g.fillText('of '+t,x,206);for(let i=0;i<t;i++){const s=(w-68)/t;g.fillStyle=i<n?'#7cf29a':'#ffffff22';g.beginPath();g.roundRect(34+i*s,244,s-8,18,9);g.fill()}})},
    results(p,d){const l=d.episodes.filter(e=>e.posted?.length).sort((a,b)=>views(b)-views(a)),n=l.reduce((x,e)=>x+views(e),0);p.say('r'+n+'|'+l.length,(g,w,h)=>{glass(g,w,h,'#48e0c2','Views');g.fillStyle='#fff';let z=92;do{g.font='750 expanded '+z+'px '+HEAD;z-=6}while(g.measureText(n.toLocaleString('en-GB')).width>w-68);g.fillText(n.toLocaleString('en-GB'),32,184);g.fillStyle='#c9c4ee';g.font='500 27px '+HEAD;g.fillText(l.length?(l.length===1?'1 video posted':l.length+' videos posted'):'Nothing posted yet',34,232);if(l[0]&&views(l[0]))g.fillText(cut(g,'Best: '+short(l[0].title),w-68),34,272)})}};

  const shells=[];let ready=false,job=null,dead=false;
  return{group,picks,video,get ready(){return ready},
    // The rooms are only fetched the first time you head for the tower, or when the page has nothing better to do.
    open(clothe){return job||(job=loader(new URL('./tower.glb',import.meta.url).href).then(gltf=>{if(dead)return;clothe(gltf.scene);group.add(gltf.scene);gltf.scene.traverse(o=>{const n=/_([1-4])$/.exec(o.name);if(o.isMesh&&n)shells.push([+n[1]-1,o])});ready=true}).catch(e=>{job=null;throw e}))},
    hire,film,
    update({t,dt,room,data:d,crew,kit,playing,loud,stations}){
      rooms.forEach((g,i)=>{g.visible=Math.abs(i-room)<.98});shells.forEach(([i,o])=>{o.visible=Math.abs(i-room)<.98});if(!d)return;const here=Math.round(room);
      if(here===0){const m=crew?.missions?.find(x=>x.agent==='studio'),n=m?.progress||0,of=m?.target||5,won=crew?.progression?.achievements||[];
        goal.say('g'+n+'/'+of,(g,w,h)=>{const x=w/2,y=h/2+8;g.fillStyle='#170b45e0';g.beginPath();g.arc(x,y,186,0,7);g.fill();g.lineWidth=26;g.lineCap='round';g.strokeStyle='#ffffff26';g.beginPath();g.arc(x,y,170,0,7);g.stroke();g.strokeStyle='#ffc24b';if(n){g.beginPath();g.arc(x,y,170,-Math.PI/2,-Math.PI/2+Math.PI*2*Math.min(1,n/of));g.stroke()}g.fillStyle='#fff';g.textAlign='center';g.font='750 expanded 128px '+HEAD;g.fillText(n,x,y+22);g.fillStyle='#ffe3a6';g.font='650 34px '+HEAD;g.fillText('of '+of+' approved',x,y+78)});
        goal.mesh.position.y=2.3+Math.sin(t*.9)*.06;goal.mesh.rotation.y=Math.sin(t*.4)*.28;
        cups.forEach((c,i)=>{const q=won[i];c.g.visible=!!q;c.tag.mesh.visible=!!q;if(!q)return;const got=!!q.unlocked;if(c.got!==got){c.got=got;c.parts.forEach(p=>p.material=got?gold:ghost)}c.g.rotation.y=t*(got?.7:.25)+i;c.tag.say(got+q.id+q.progress,(g,w,h)=>{g.fillStyle=got?'#ffc24b':'#191046dd';g.beginPath();g.roundRect(0,0,w,h,20);g.fill();g.fillStyle=got?'#2b1500':'#d9d3ff';g.textAlign='center';g.font='650 27px '+HEAD;const l=wrap(g,named(q),w-26,2);l.forEach((s,k)=>g.fillText(s,w/2,h/2+(l.length>1?-6:9)+k*32))})})}
      if(here===1){const list=films(d);blank.say('b'+list.length,(g,w,h)=>{g.fillStyle='#0b0626';g.fillRect(0,0,w,h);g.fillStyle='#fff';g.textAlign='center';g.font='750 expanded 40px '+HEAD;wrap(g,list.length?'Opening your film':'No films yet',w-60,2).forEach((s,i)=>g.fillText(s,w/2,h/2-20+i*48));if(!list.length){g.fillStyle='#c9c4ee';g.font='500 25px '+HEAD;wrap(g,'The first finished video plays here.',w-70,3).forEach((s,i)=>g.fillText(s,w/2,h/2+40+i*34))}});
        video.muted=!loud;if(playing&&shown!=null&&video.paused&&!video.asked&&video.src){video.asked=true;video.play().catch(()=>{video.muted=true;return video.play().catch(()=>{})}).finally(()=>{video.asked=false})}else if(!playing&&!video.paused)video.pause();
        beam.material.uniforms.on.value+=((video.paused?.25:1+.18*Math.sin(t*17)*Math.sin(t*7))-beam.material.uniforms.on.value)*Math.min(1,dt*6)}
      else if(!video.paused)video.pause();
      if(here===2&&kit){const live=kit.filter(i=>i.status!=='rejected'),wait=i=>i.status==='approved'?1:0,cast=live.filter(i=>i.kind==='cast').sort((a,b)=>wait(a)-wait(b)),sets=live.filter(i=>i.kind==='set').sort((a,b)=>wait(a)-wait(b));
        const turn=Math.floor(t/14);tubes.forEach((s,i)=>{const item=cast.length>7?cast[(i+turn*7)%cast.length]:cast[i];hang(s,item,1,1.5);s.m.position.y=1.8+Math.sin(t*1.1+i*1.7)*.05;s.m.rotation.y=(s.a-90)*Math.PI/180+Math.sin(t*.5+i)*.16;s.tag.mesh.visible=!!item;if(item)s.tag.say(item.id+item.status,(g,w,h)=>{const ok=item.status==='approved';g.fillStyle=ok?'#191046e6':'#7cf29a';g.beginPath();g.roundRect(0,0,w,h,24);g.fill();g.fillStyle=ok?'#fff':'#06210f';g.textAlign='center';g.font='700 38px '+HEAD;g.fillText(cut(g,ok?item.name:item.name+': approve?',w-30),w/2,h/2+13)})});
        walls.forEach((s,i)=>{const item=sets.length>5?sets[(i+turn*5)%sets.length]:sets[i];hang(s,item,1.7,1.06)})}
      if(here===3){for(const s of wall)draw[s.act](s.p,d,{crew,stations});orb.rotation.set(t*.5,t*.8,0);orb.scale.setScalar(1+Math.sin(t*2)*.05);halo.rotation.set(Math.PI/2+Math.sin(t)*.35,Math.cos(t*.8)*.35,0)}
      for(const r of staff){if(Math.abs(r.room-room)>1.05||!r.mixer)continue;let face;
        if(r.to){const dx=r.to.x-r.g.position.x,dz=r.to.z-r.g.position.z,l=Math.hypot(dx,dz),v=1.1*dt;play(r,'walk');r.mixer.timeScale=1.1/.986;if(l<=v||!dt){if(dt){r.g.position.copy(r.to);r.to=null;r.left=5+Math.random()*5;play(r,r.moves[Math.floor(Math.random()*r.moves.length)])}}else{r.g.position.x+=dx/l*v;r.g.position.z+=dz/l*v}face=Math.atan2(dx,dz)}
        else{r.mixer.timeScale=1;r.left-=dt;face=Math.atan2(2-r.g.position.x,11-r.g.position.z);if(r.left<=0){r.stop=(r.stop+1+Math.floor(Math.random()*(r.stops.length-1)))%r.stops.length;r.to=at(...r.stops[r.stop]);}}
        let q=face-r.turn;q=Math.atan2(Math.sin(q),Math.cos(q));r.turn+=q*Math.min(1,dt*7);r.g.rotation.y=r.turn;r.mixer.update(dt);const shut=(t+r.room)%3.7<.12;r.eyes?.forEach(e=>e.scale.set(1,shut?.12:1,1))}
    },
    redraw(){panels.forEach(p=>p.stale())},
    dispose(){dead=true;video.pause();video.removeAttribute('src');panels.forEach(p=>p.t.dispose());textures.forEach(e=>e.t?.dispose());bin.forEach(m=>m.dispose());staff.forEach(r=>r.mixer?.stopAllAction())}};
}
