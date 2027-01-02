// The studio, upstairs in the factory: a live board in every room, and the lift between the floors.
import * as THREE from 'three';
import {fuse} from './fuse.js';
import {VERBS} from './floorSigns.js';

export const RISE=7.4;
export const ROOMS=[
  {key:'research',title:'Research Lab',name:'Robin',job:'Researcher',color:'#37d6ff'},
  {key:'writer',title:'Writers’ Room',name:'Wren',job:'Writer',color:'#ff3d9a'},
  {key:'storyboard',title:'Storyboard Workshop',name:'Sketch',job:'Storyboard artist',color:'#ffc24b'},
  {key:'reviewer',title:'Review Cinema',name:'Quinn',job:'Reviewer',color:'#b085ff'},
  {key:'renderer',title:'Render Farm',name:'',job:'Render agent',color:'#ff7a45'},
  {key:'scheduler',title:'Scheduling Office',name:'',job:'Scheduler',color:'#7cf29a'},
  {key:'publisher',title:'Publishing Studio',name:'',job:'Publisher',color:'#5f9bff'},
  {key:'analytics',title:'Analytics Centre',name:'',job:'Analytics agent',color:'#48e0c2'}];
export const called=r=>r.name||r.job;

const HEAD="'Mona Sans Variable', sans-serif",BODY="'Mona Sans Variable', sans-serif",W=960,H=560;
const cut=(g,s,w)=>{s=String(s||'');if(g.measureText(s).width<=w)return s;while(s&&g.measureText(s+'…').width>w)s=s.slice(0,-1);return s+'…'};
const wrap=(g,s,w,most)=>{const out=[];let line='';for(const word of String(s||'').split(' ')){const next=line?line+' '+word:word;if(g.measureText(next).width>w&&line){out.push(line);line=word}else line=next}out.push(line);if(out.length>most){out.length=most;out[most-1]=cut(g,out[most-1]+' …',w)}return out};
const short=t=>String(t||'').replace(/^what to do if\s+/i,'').replace(/^./,c=>c.toUpperCase());
const bar=(g,x,y,w,h,part,color)=>{g.fillStyle='#26326a';g.beginPath();g.roundRect(x,y,w,h,h/2);g.fill();if(part>0){g.fillStyle=color;g.beginPath();g.roundRect(x,y,Math.max(h,w*Math.min(1,part)),h,h/2);g.fill()}};
const day=v=>new Date(v+'T12:00').toLocaleDateString('en-GB',{weekday:'short',day:'numeric',month:'short'});

// What is on each room's board. Everything here is read from the studio's own records.
const lines={
  research:d=>(d.latest||[]).filter(e=>e.agent==='research').slice(0,4).map(e=>e.message||VERBS[e.action]||e.action.replaceAll('_',' ')),
  writer:d=>{const e=d.episodes.find(x=>!x.writing&&x.scenes.length&&x.approval!=='rejected');return e?e.scenes.slice(0,4).map(s=>s.narration):[]},
  storyboard:d=>{const e=d.episodes.find(x=>!x.writing&&x.scenes.length&&x.approval!=='rejected');return e?e.scenes.slice(0,5).map((s,i)=>'Shot '+(i+1)+': '+String(s.location||'').replaceAll('_',' ')+(s.staging?', '+s.staging.replaceAll('_',' '):'')):[]},
  reviewer:d=>d.episodes.filter(e=>!e.writing&&e.checks.length).slice(0,4).map(e=>e.checks.filter(c=>c.passed).length+' of '+e.checks.length+' passed: '+short(e.title)),
  renderer:d=>d.episodes.filter(e=>e.render_job&&e.approval!=='rejected').slice(0,4).map(e=>{const j=e.render_job;return 'Video '+e.id+': '+(j.status==='running'?(j.work_active!==true?j.waiting_reason||'waiting':j.frames_total?Math.round((j.frames_rendered||0)/j.frames_total*100)+'% filmed':'starting'):e.video?'filmed':j.status)}),
  scheduler:d=>d.episodes.filter(e=>e.post_day&&!e.posted?.length).sort((a,b)=>a.post_day.localeCompare(b.post_day)).slice(0,4).map(e=>day(e.post_day)+': '+short(e.title)),
  publisher:d=>d.episodes.filter(e=>e.station==='publish'&&e.approval!=='rejected').slice(0,4).map(e=>'Ready to post: '+short(e.title)),
  analytics:d=>d.episodes.filter(e=>e.posted?.some(p=>p.views!=null)).map(e=>[e.posted.reduce((n,p)=>n+(p.views||0),0),e]).sort((a,b)=>b[0]-a[0]).slice(0,4).map(([n,e])=>n.toLocaleString('en-GB')+' views: '+short(e.title))};
const EMPTY={research:'No research logged yet',writer:'No finished script yet',storyboard:'No shots planned yet',reviewer:'Nothing checked yet',renderer:'Nothing filmed yet',scheduler:'No posting days picked yet',publisher:'Nothing waiting to post',analytics:'No views added yet'};

// One big fact per screen, readable from across the room. All of it comes from the studio's records.
const HERO={
  research:d=>[(d.bank||[]).length,'ideas in the bank'],
  writer:d=>[d.episodes.filter(x=>!x.writing&&x.scenes.length&&x.approval!=='rejected').length,'scripts written'],
  storyboard:d=>{const e=d.episodes.find(x=>!x.writing&&x.scenes.length&&x.approval!=='rejected');return[e?e.scenes.length:0,e?'shots planned for video '+e.id:'shots planned']},
  reviewer:d=>{const e=d.episodes.find(x=>!x.writing&&x.checks.length),n=e?.checks.filter(c=>c.passed).length||0;return[e?n+'/'+e.checks.length:0,e?'checks passed on video '+e.id:'scripts checked',e?n/e.checks.length:null]},
  renderer:d=>{const e=d.episodes.find(x=>x.render_job?.work_active===true),j=e?.render_job;if(e&&j.frames_total){const p=(j.frames_rendered||0)/j.frames_total;return[Math.round(p*100)+'%','of video '+e.id+' filmed',p]}return[d.episodes.filter(x=>x.video&&x.approval!=='rejected').length,'videos filmed']},
  scheduler:d=>[d.episodes.filter(e=>e.post_day&&!e.posted?.length).length,'posts planned'],
  publisher:d=>[d.episodes.filter(e=>e.station==='publish'&&e.approval!=='rejected').length,'ready to post'],
  analytics:d=>[d.episodes.reduce((n,e)=>n+(e.posted||[]).reduce((m,p)=>m+(p.views||0),0),0).toLocaleString('en-GB'),'views so far']};
export function screen(g,W,H,color){
  const back=g.createLinearGradient(0,0,W,H);back.addColorStop(0,'#101739');back.addColorStop(1,'#070b1d');g.fillStyle=back;g.fillRect(0,0,W,H);
  const glow=g.createRadialGradient(0,0,0,0,0,W*.75);glow.addColorStop(0,color+'3a');glow.addColorStop(1,color+'00');g.fillStyle=glow;g.fillRect(0,0,W,H);
}
function drawRoom(g,room,d,crew){
  const a=crew?.agents?.find(x=>x.name===room.key),m=crew?.missions?.find(x=>x.agent===room.key),[big,what,part]=HERO[room.key](d),live=d.desk?.[room.key]?.doing,L=48,mid=392;
  screen(g,W,H,room.color);g.textAlign='left';
  g.fillStyle='#fff';g.font='750 expanded 42px '+HEAD;g.fillText(cut(g,room.title,W-330),L,78);
  g.textAlign='right';g.fillStyle='#aeb9dc';g.font='400 29px '+BODY;g.fillText(called(room)+', level '+(a?.level||1),W-L,76);g.textAlign='left';
  g.fillStyle='#ffffff1c';g.fillRect(L,108,W-L*2,2);
  // left: the number
  if(part!=null){g.lineWidth=20;g.lineCap='round';g.strokeStyle='#ffffff1f';g.beginPath();g.arc(L+118,256,104,0,7);g.stroke();g.strokeStyle=room.color;g.beginPath();g.arc(L+118,256,104,-Math.PI/2,-Math.PI/2+Math.max(.02,part)*Math.PI*2);g.stroke();
    g.fillStyle='#fff';g.textAlign='center';g.font='750 expanded '+(String(big).length>3?50:62)+'px '+HEAD;g.fillText(String(big),L+118,277);g.textAlign='left'}
  else{let size=190;g.fillStyle=room.color;do{g.font='750 expanded '+size+'px '+HEAD;size-=10}while(g.measureText(String(big)).width>mid-L-30&&size>60);g.fillText(String(big),L-6,300)}
  g.fillStyle='#fff';g.font='400 31px '+BODY;wrap(g,what,mid-L-24,2).forEach((t,i)=>g.fillText(t,L,(part!=null?414:356)+i*36));
  // right: what is behind it
  const list=lines[room.key](d).slice(0,4),x=mid+28,w=W-L-x;
  if(!list.length){g.fillStyle='#aeb9dc';g.font='400 32px '+BODY;wrap(g,EMPTY[room.key],w,3).forEach((t,i)=>g.fillText(t,x,176+i*42))}
  list.forEach((t,i)=>{const y=176+i*68;g.fillStyle=i?'#c9d2ee':'#fff';g.font=(i?'400':'600')+' 31px '+BODY;g.fillText(cut(g,t,w),x,y);if(i<list.length-1){g.fillStyle='#ffffff17';g.fillRect(x,y+24,w,2)}});
  // foot: doing now, or the mission
  g.fillStyle='#ffffff0d';g.fillRect(0,H-92,W,92);
  if(live){g.fillStyle='#7cf29a';g.beginPath();g.arc(L+9,H-46,9,0,7);g.fill();g.fillStyle='#fff';g.font='600 31px '+BODY;g.fillText(cut(g,live,W-L*2-40),L+36,H-35)}
  else if(m){g.fillStyle='#fff';g.font='400 29px '+BODY;g.fillText(cut(g,m.label,W-L*2-300),L,H-36);bar(g,W-L-250,H-54,170,14,m.progress/Math.max(1,m.target),room.color);g.textAlign='right';g.fillStyle='#fff';g.font='600 29px '+BODY;g.fillText(m.progress+'/'+m.target,W-L,H-36);g.textAlign='left'}
}

export function createStudio(group,{gap}){
  const frame=new THREE.MeshStandardMaterial({color:'#11162b',metalness:.6,roughness:.4}),picks=[],boards=ROOMS.map((room,i)=>{
    const c=document.createElement('canvas');c.width=W;c.height=H;const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;
    const g=new THREE.Group(),front=new THREE.Mesh(new THREE.PlaneGeometry(3.1,1.81),new THREE.MeshBasicMaterial({map:t,toneMapped:false})),back=new THREE.Mesh(new THREE.BoxGeometry(3.26,1.97,.1),frame);
    front.position.z=.06;front.userData={type:'station',index:i};g.add(back,front);
    for(const dx of[-1.2,1.2]){const rod=new THREE.Mesh(new THREE.CylinderGeometry(.02,.02,2.6,8),frame);rod.position.set(dx,2.1,0);g.add(rod)}
    fuse(g,[front]);g.position.set(i*gap,3.38,-4.05);g.rotation.x=.07;group.add(g);picks.push(front);return{c,t,room,said:''}});
  return{picks,
    update(d,crew){for(const b of boards){const a=crew?.agents?.find(x=>x.name===b.room.key),m=crew?.missions?.find(x=>x.agent===b.room.key),said=JSON.stringify([lines[b.room.key](d),HERO[b.room.key](d),d.desk?.[b.room.key]?.doing,a?.level,a?.level_xp,m?.label,m?.progress]);if(said===b.said)continue;b.said=said;drawRoom(b.c.getContext('2d'),b.room,d,crew);b.t.needsUpdate=true}},
    redraw(){boards.forEach(b=>{b.said=''})},
    dispose(){boards.forEach(b=>b.t.dispose());frame.dispose()}};
}

// The lift through both floors: the shaft and cab are modelled in Blender, this adds its signs and moves the cab.
export function createLift(scene,root){
  const x=-3.9,z=-2.6,all=new THREE.Group(),cab=new THREE.Group(),picks=[];all.position.set(x,0,z);scene.add(all);all.add(cab);
  for(const o of[...root.children])(o.name.startsWith('cab')?cab:all).add(o);
  for(const[f,text]of[[0,'Up to the studio'],[1,'Down to the factory']]){
    const c=document.createElement('canvas');c.width=512;c.height=128;const g=c.getContext('2d'),t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;
    const paint=()=>{g.fillStyle='#0a0f26';g.fillRect(0,0,512,128);g.fillStyle='#37d6ff';g.fillRect(0,118,512,10);g.fillStyle='#fff';g.font='750 expanded 50px '+HEAD;g.textAlign='center';g.fillText(text,256,78);t.needsUpdate=true};paint();document.fonts?.ready.then(paint);
    const sign=new THREE.Mesh(new THREE.PlaneGeometry(1.9,.475),new THREE.MeshBasicMaterial({map:t,toneMapped:false}));sign.position.set(0,f*RISE+3.3,1.02);all.add(sign);
    const zone=new THREE.Mesh(new THREE.BoxGeometry(2.2,3.6,2),new THREE.MeshBasicMaterial({visible:false}));zone.position.set(0,f*RISE+1.8,0);zone.userData={type:'floor',to:1-f};all.add(zone);picks.push(zone)}
  return{picks,x,update(y){cab.position.y=y}};
}
