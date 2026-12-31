// Things on the floor that carry live words: wall boards, the posting calendar, robot signs and "needs you" markers.
import * as THREE from 'three';

const canvas=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c};
const face=c=>{const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;return t};
const HEAD="'Mona Sans Variable', sans-serif",BODY="'Mona Sans Variable', sans-serif";
const fit=(g,s,w)=>{s=String(s||'');if(g.measureText(s).width<=w)return s;while(s&&g.measureText(s+'…').width>w)s=s.slice(0,-1);return s+'…'};

export const VERBS={idea_approved:'approved',idea_binned:'binned',script_polish:'script written',render_recorded:'filmed',posted_by_owner:'posted',change_requested:'sent back',owner_instruction:'new instruction',idea_received:'new idea',trend_search:'looked at trends',idea_check:'checked ideas',approval:'decided',retry_requested:'trying again',daily_bonus:'daily bonus',storyboard:'storyboarded',review:'checked',research:'researched'};

function drawBoard(g,W,H,d,stations,count,next){
  const back=g.createLinearGradient(0,0,W,H);back.addColorStop(0,'#111a40');back.addColorStop(1,'#070b1d');g.fillStyle=back;g.fillRect(0,0,W,H);
  const now=new Date(),L=52,split=430;g.textAlign='left';
  g.fillStyle='#fff';g.font='750 expanded 132px '+HEAD;g.fillText(now.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}),L-6,150);
  g.font='400 34px '+BODY;g.fillStyle='#aeb9dc';g.fillText(now.toLocaleDateString('en-GB',{weekday:'long',day:'numeric',month:'long'}),L,204);
  // the line itself: eight stops joined up, lit where there is work
  const x0=split+70,step=(W-L-x0-20)/7,y=112;g.fillStyle='#ffffff22';g.fillRect(x0,y-2,step*7,4);
  stations.forEach(([,name,,color],i)=>{const x=x0+i*step,n=count[i];g.fillStyle=n?color:'#1c2650';g.beginPath();g.arc(x,y,n?41:28,0,7);g.fill();g.textAlign='center';
    if(n){g.fillStyle='#0a0f26';g.font='750 expanded 46px '+HEAD;g.fillText(n,x,y+16)}g.fillStyle=n?'#fff':'#8f9bc8';g.font='600 22px '+BODY;g.fillText(fit(g,name.replace('Your approval','You').replace('Quality check','Checks'),step-4),x,y+84)});
  g.textAlign='left';g.fillStyle='#ffffff1c';g.fillRect(L,244,W-L*2,2);
  g.fillStyle='#aeb9dc';g.font='400 30px '+BODY;g.fillText('Next post',L,302);g.fillStyle=next?'#ffd21f':'#fff';g.font='600 38px '+BODY;
  const words=String(next||'Nothing planned yet').replace(/^Next post:\s*/i,'').split(' ');let row='',rows=[];for(const w of words){const t=row?row+' '+w:w;if(g.measureText(t).width>split-L-20&&row){rows.push(row);row=w}else row=t}rows.push(row);rows.slice(0,3).forEach((t,i)=>g.fillText(t.replace(/^./,c=>c.toUpperCase()),L,350+i*46));
  (d.latest||[]).slice(0,4).forEach((v,i)=>{const yy=304+i*66,x=split+30;const e=d.episodes.find(q=>q.id===v.episode_id),verb=(v.episode_id?'Video '+v.episode_id+' ':'')+(VERBS[v.action]||v.action.replaceAll('_',' '));
    g.font='400 30px '+BODY;g.fillStyle='#8f9bc8';g.fillText(new Date(v.created_at).toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}),x,yy);g.fillStyle='#fff';g.font='600 30px '+BODY;g.fillText(verb.replace(/^./,c=>c.toUpperCase()),x+104,yy);const at=x+104+g.measureText(verb).width+20;
    g.fillStyle='#aeb9dc';g.font='400 30px '+BODY;if(W-L-at>90)g.fillText(fit(g,e?e.title.replace(/^what to do if\s+/i,''):v.message,W-L-at),at,yy);if(i<3){g.fillStyle='#ffffff14';g.fillRect(x,yy+23,W-L-x,2)}});
}

function drawCalendar(g,W,H,d){
  const now=new Date(),y=now.getFullYear(),m=now.getMonth(),first=(new Date(y,m,1).getDay()+6)%7,days=new Date(y,m+1,0).getDate(),rows=Math.ceil((first+days)/7),cw=W/7,ch=(H-92)/rows;
  g.fillStyle='#f4f6ff';g.fillRect(0,0,W,H);g.fillStyle='#0a0f26';g.fillRect(0,0,W,84);g.fillStyle='#ffd21f';g.font='750 expanded 54px '+HEAD;g.textAlign='left';g.fillText(now.toLocaleDateString('en-GB',{month:'long'}),24,60);
  const iso=k=>y+'-'+String(m+1).padStart(2,'0')+'-'+String(k).padStart(2,'0');
  for(let k=1;k<=days;k++){const i=first+k-1,x=i%7*cw,top=90+Math.floor(i/7)*ch;g.strokeStyle='#c3cbe8';g.strokeRect(x,top,cw,ch);if(k===now.getDate()){g.fillStyle='#dfe6ff';g.fillRect(x+1,top+1,cw-2,ch-2)}
    g.fillStyle='#4a578c';g.font='600 22px '+BODY;g.fillText(k,x+8,top+24);
    const posted=d.episodes.filter(e=>e.posted?.some(p=>p.created_at.slice(0,10)===iso(k))),planned=d.episodes.filter(e=>e.post_day===iso(k)&&!e.posted?.length);
    [...posted.map(e=>[e,'#2fb56a']),...planned.map(e=>[e,'#ff9f1a'])].slice(0,2).forEach(([e,c],n)=>{g.fillStyle=c;g.fillRect(x+6,top+32+n*24,cw-12,20);g.fillStyle='#fff';g.font='600 16px '+BODY;g.fillText('Video '+e.id,x+12,top+48+n*24)})}
}

export function sign(text,color='#0a0f26',ink='#fff'){
  const c=canvas(640,96),g=c.getContext('2d');g.font='600 42px '+BODY;const w=Math.min(630,g.measureText(text).width+48);
  g.fillStyle=color;g.beginPath();g.roundRect((640-w)/2,8,w,80,18);g.fill();g.fillStyle=ink;g.textAlign='center';g.fillText(fit(g,text,w-30),320,62);
  const s=new THREE.Sprite(new THREE.SpriteMaterial({map:face(c),transparent:true,toneMapped:false,depthTest:false}));s.scale.set(2.2,.33,1);s.renderOrder=6;return s;
}
export const wipe=s=>{s.material.map.dispose();s.material.dispose();s.removeFromParent()};

export function createSigns(scene,{stations,gap}){
  const bc=canvas(1280,560),cc=canvas(900,640),bt=face(bc),ct=face(cc),frame=new THREE.MeshStandardMaterial({color:'#11162b',metalness:.6,roughness:.4}),picks=[];
  const hang=(texture,w,h,x,y,z,type)=>{const g=new THREE.Group();const back=new THREE.Mesh(new THREE.BoxGeometry(w+.16,h+.16,.1),frame),front=new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({map:texture,toneMapped:false}));front.position.z=.06;front.userData={type};g.add(back,front);
    for(const dx of[-w*.4,w*.4]){const rod=new THREE.Mesh(new THREE.CylinderGeometry(.02,.02,2,8),frame);rod.position.set(dx,h/2+1,0);g.add(rod)}g.position.set(x,y,z);g.rotation.x=.08;scene.add(g);picks.push(front)};
  for(const i of[0,2,4,6])hang(bt,3.9,1.71,i*gap+(i?.0:.2),3.75,-4.2,'wall');
  hang(ct,2.5,1.78,6*gap+2.75,3.35,-3.7,'calendar');
  const diamond=new THREE.OctahedronGeometry(.13),green=new THREE.MeshBasicMaterial({color:'#7cf29a',toneMapped:false}),robotSigns=stations.map(()=>null),stacks=stations.map(()=>null);
  let last='',minute=-1;
  return{picks,
    // A robot only says what it is really doing.
    say(i,text){const old=robotSigns[i];if((old?.userData.text||'')===(text||''))return;if(old)wipe(old);robotSigns[i]=null;if(!text)return;const s=sign(text);s.userData.text=text;s.position.set(i*gap-.3,3.05,-1.2);scene.add(s);robotSigns[i]=s},
    more(i,n){const old=stacks[i];if((old?.userData.n||0)===n)return;if(old)wipe(old);stacks[i]=null;if(!n)return;const s=sign('+'+n+' more','#26326a');s.userData.n=n;s.scale.multiplyScalar(.72);s.position.set(i*gap+1.75,1.12,1.5);scene.add(s);stacks[i]=s},
    marker(phone,text){if((phone.need||'')===(text||''))return;phone.need=text||'';if(phone.mark){wipe(phone.mark.tag);phone.mark.gem.removeFromParent();phone.mark.edge.removeFromParent();phone.mark.edge.geometry.dispose();phone.mark=null}
      if(!text)return;const tag=sign(text,'#7cf29a','#06210f');tag.scale.multiplyScalar(.52);tag.position.set(0,.92,.05);const gem=new THREE.Mesh(diamond,green);gem.position.set(0,1.2,.05);const edge=new THREE.Mesh(new THREE.BoxGeometry(.88,1.46,.06),green);edge.position.z=-.03;phone.g.add(tag,gem,edge);phone.mark={tag,gem,edge}},
    update(d,counts,next,t){const key=d,now=new Date().getMinutes();if(key!==last||now!==minute){last=key;minute=now;drawBoard(bc.getContext('2d'),1280,560,d,stations,counts,next);bt.needsUpdate=true;drawCalendar(cc.getContext('2d'),900,640,d);ct.needsUpdate=true}},
    dispose(){robotSigns.concat(stacks).forEach(s=>s&&wipe(s));bt.dispose();ct.dispose();diamond.dispose();green.dispose();frame.dispose()}};
}
