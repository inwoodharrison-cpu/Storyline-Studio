// The agents on the floor. Bodies, skeletons and all 73 moves come from Blender (studio-workers.glb);
// this file only decides who goes where and which move fits what they are really doing.
import * as THREE from 'three';
import {createBubble} from './talk.js';

// Metres a second at which the feet of each walk stay planted (studio/moves.py, pace).
const PACE={walk:0.986,carry_walk:0.870,jog:1.962};
const DESK=[-.45,-1.75],EDGE=2.02,LANE=-2.1,ease=THREE.MathUtils.lerp;
// What each active role does at its desk. Idle workers remain at their desk.
const WORK=[['type','read','phone_call'],['write','type','think'],['write','count','inspect'],['read','inspect','type'],['film','push_button','type'],['write','phone_call','count'],['phone_call','type','present'],['type','count','inspect']];
const IDLE=['idle','look_around','arms_crossed'];
export const glow=new THREE.MeshBasicMaterial({vertexColors:true,toneMapped:false,color:new THREE.Color(1.5,1.5,1.5)});
const pick=a=>a[Math.floor(Math.random()*a.length)];

// The agents work upstairs and the robots run the factory floor, so nobody is ever in two places.
export function createCrew(scene,{gap,keys,colors,level=0}){
  // A soft patch of shade under each pair of feet: the floor's own light is painted in, so it cannot catch a real shadow.
  const soft=document.createElement('canvas');soft.width=soft.height=64;{const p=soft.getContext('2d'),d=p.createRadialGradient(32,32,4,32,32,31);d.addColorStop(0,'#000c');d.addColorStop(.55,'#0006');d.addColorStop(1,'#0000');p.fillStyle=d;p.fillRect(0,0,64,64)}
  const shade=new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(soft),transparent:true,depthWrite:false,opacity:.75}),blob=new THREE.PlaneGeometry(1.15,.95);
  const team=keys.map((_,i)=>{const g=new THREE.Group();g.position.set(i*gap+DESK[0],0,DESK[1]);scene.add(g);const s=new THREE.Mesh(blob,shade);s.rotation.x=-Math.PI/2;s.position.y=.062;g.add(s);return{g,i,x:DESK[0],z:DESK[1],turn:0,doing:'desk',left:1+i*1.3%5,go:null,carry:null,base:level,clip:'',acts:{}}});
  // Conversations: two neighbours get up, walk to each other, stand face to face and take turns.
  const bubbles=colors.map(c=>createBubble(scene,c)),chats=[],told=new Map();let nextChat=3;
  // Downstairs the belt is in the way, so they talk across the low glass. Upstairs they step out onto the open floor.
  const route=(r,side)=>r.base>1?[[side*1.6,-1.75],[side*1.62,.35],[side*1.98,.85]]:[[side*1.55,-1.95],[side*2.0,-2.15]],home=r=>r.base>1?[[Math.sign(r.x)*1.62,.35],[Math.sign(r.x)*1.6,-1.75],DESK]:[DESK];
  const follow=(r,steps,then)=>{r.steps=steps.slice(1);r.last=then;head(r,steps[0][0],steps[0][1],steps.length>1?'step':then)};
  const sheet=new THREE.BoxGeometry(.3,.4,.03),inner=new THREE.BoxGeometry(.24,.34,.036),white=new THREE.MeshBasicMaterial({color:'#f6f8ff',toneMapped:false}),flying=[],waiting=[];
  const paper=i=>{const m=new THREE.Mesh(sheet,new THREE.MeshBasicMaterial({color:new THREE.Color(colors[i]).multiplyScalar(1.3),toneMapped:false}));m.add(new THREE.Mesh(inner,white));return m};
  const play=(r,name,once)=>{if(!r.mixer)return;
    const requested=name;name=r.clips?.[name]?name:IDLE.find(n=>r.clips?.[n]);
    if(!name){r.acts[r.clip]?.stop();r.clip='';return}
    if(r.clip===name)return;once=!!once&&name===requested;
    const next=r.acts[name]||(r.acts[name]=r.mixer.clipAction(r.clips[name])),old=r.acts[r.clip];r.clip=name;next.reset();next.time=once?0:Math.random()*next.getClip().duration;next.setLoop(once?THREE.LoopOnce:THREE.LoopRepeat,Infinity);next.clampWhenFinished=once;next.fadeIn(.22).play();old?.fadeOut(.22)};
  const head=(r,x,z,then)=>{r.go={x,z,then};r.doing='walk'};
  const arrive=(r,busy)=>{r.doing=r.go.then;r.go=null;if(r.doing==='step'){const n=r.steps.shift();head(r,n[0],n[1],r.steps.length?'step':r.last);return}r.left=6+Math.random()*6;r.act=busy?pick(WORK[r.i]):'idle'};
  const choose=(r,on)=>{if(r.doing!=='desk')return head(r,DESK[0],DESK[1],'desk');r.act=on?pick(WORK[r.i]):'idle';r.left=6+Math.random()*6};
  return{
    team,
    load(gltf,moves=gltf.animations){keys.forEach((key,i)=>{const rig=gltf.scene.getObjectByName('rig_'+key),r=team[i];if(!rig)return;rig.position.set(0,0,0);rig.scale.setScalar(1.45);rig.traverse(o=>{if(o.isMesh)o.frustumCulled=false});r.g.add(rig);r.g.traverse(o=>o.layers.set(1));
      r.mixer=new THREE.AnimationMixer(rig);r.clips={};for(const c of moves)r.clips[c.name]=new THREE.AnimationClip(c.name,c.duration,c.tracks.map(t=>{const k=t.clone();k.name=k.name.replace(/^[a-z]+_/,key+'_');return k}));
      r.g.updateMatrixWorld(true);const q=new THREE.Quaternion(),s=new THREE.Vector3();rig.traverse(o=>{if(o.isMesh&&o.material.name==='bot_glow')o.material=glow});r.robot=/^bot/.test(key);const eyes=['lid_L','lid_R'].map(n=>rig.getObjectByName(key+'_'+n)).filter(Boolean);r.eyes=r.robot?eyes:[];r.lids=(r.robot?[]:eyes).map(o=>{o.parent.getWorldQuaternion(q);o.parent.getWorldScale(s);return{o,home:o.position.clone(),down:new THREE.Vector3(0,-.062/s.y,0).applyQuaternion(q.invert())}});
      play(r,'idle')})},
    // One agent walks over and gives its work to another; they meet between their stations.
    pass(from,to){if(from===to||!team[from]||!team[to]||waiting.length>3||waiting.some(w=>w.from===from&&w.to===to))return;waiting.push({from,to,stage:0,age:0,created:performance.now()})},
    update({t,dt,busy,glad,sad,x:cx,reach,topics=[],far,here=true}){
      // Nobody is watching this floor, so nobody on it needs drawing.
      if(!here){team.forEach(r=>{r.g.visible=false});bubbles.forEach(b=>b.show('',0,0,0,1));return}
      // Pick a pair near where you are looking who have something real to say, the one that has waited longest first.
      nextChat-=dt;if(dt&&nextChat<=0&&chats.length<(reach>40?3:1)){nextChat=4;
        const free=topics.filter(p=>[p.a,p.b].every(i=>{const r=team[i];return busy[i]&&r&&!r.meet&&!r.chat&&!r.carry&&(r.doing==='desk'||r.doing==='feet')})&&Math.abs((p.a+p.b)/2*gap-cx)<Math.min(reach,gap*1.6+99*(reach>40))).sort((p,q)=>(told.get(p.key)||0)-(told.get(q.key)||0)||Math.abs((p.a+p.b)/2*gap-cx)-Math.abs((q.a+q.b)/2*gap-cx))[0];
        if(free){told.set(free.key,t+1);if(told.size>80)told.delete(told.keys().next().value);const c={a:team[free.a],b:team[free.b],lines:free.lines,n:-1,left:0,age:0};c.a.chat=c.b.chat=c;follow(c.a,route(c.a,1),'chat');follow(c.b,route(c.b,-1),'chat');chats.push(c)}}
      for(let n=chats.length-1;n>=0;n--){const c=chats[n];c.age+=dt;if(c.a.doing==='chat'&&c.b.doing==='chat'){c.left-=dt;if(c.left<=0){c.n++;const l=c.lines[c.n];c.left=l?1.6+l[1].length*.055:0;c.act=pick(['explain','present','count','shrug']);c.hear=pick(['listen','nod','think'])}}
        if(c.n>=c.lines.length||c.age>40){for(const r of[c.a,c.b]){r.chat=null;r.left=0;follow(r,home(r),'desk')}chats.splice(n,1);nextChat=5}}
      const speaker=new Map(chats.filter(c=>c.lines[c.n]&&c.a.doing==='chat'&&c.b.doing==='chat').map(c=>[c.lines[c.n][0],c.lines[c.n][1]]));
      team.forEach(r=>{const words=speaker.get(r.i);bubbles[r.i].show(words||'',r.i*gap+r.x,r.base+2.32,r.z,dt||.05,far)});
      for(let n=waiting.length-1;n>=0;n--){const w=waiting[n],a=team[w.from],b=team[w.to],side=Math.sign(w.to-w.from);w.age+=dt;
        if(w.stage===0){if(performance.now()-w.created>10000||(!busy[w.from]&&!busy[w.to])){waiting.splice(n,1);continue}if(a.carry||a.meet||b.meet||a.chat||b.chat||a.steps?.length||b.steps?.length)continue;a.meet=b.meet=w;w.age=0;a.carry=paper(w.from);a.carry.position.set(0,1.28,.5);a.g.add(a.carry);head(a,side*EDGE,LANE,'meet');head(b,-side*EDGE,LANE,'meet');w.stage=1}
        else if(w.stage===1&&a.doing==='meet'&&b.doing==='meet'){a.g.remove(a.carry);const m=a.carry;a.carry=null;scene.add(m);flying.push({m,w,k:0,far:Math.abs(b.g.position.x-a.g.position.x)});w.stage=2;play(a,'hand_over',true);play(b,'receive',true)}
        else if(w.stage===3||w.age>30){a.meet=b.meet=null;if(a.carry){a.g.remove(a.carry);a.carry=null}head(a,DESK[0],DESK[1],'desk');head(b,DESK[0],DESK[1],'desk');waiting.splice(n,1)}}
      for(let n=flying.length-1;n>=0;n--){const f=flying[n],a=team[f.w.from],b=team[f.w.to],side=Math.sign(f.w.to-f.w.from);f.k=Math.min(1,f.k+dt/(.6+f.far*.035));const e=f.k*f.k*(3-2*f.k);
        f.m.position.set(ease(a.g.position.x+side*.45,b.g.position.x-side*.45,e),a.base+1.35+Math.sin(Math.PI*f.k)*(.45+f.far*.05),ease(a.g.position.z,b.g.position.z,e));f.m.rotation.y=f.k*Math.PI*2;
        if(f.k>=1){scene.remove(f.m);b.carry=f.m;f.m.rotation.set(0,0,0);f.m.position.set(0,1.28,.5);b.g.add(f.m);b.drop=2.6;f.w.stage=3;flying.splice(n,1)}}
      for(const r of team){const on=busy[r.i],seen=Math.abs(r.i*gap-cx)<reach;r.g.visible=seen;
        if(r.drop&&r.doing==='desk'&&(r.drop-=dt)<=0){r.g.remove(r.carry);r.carry=null;r.drop=0}
        if(!r.meet&&!r.chat&&!r.carry&&r.wasBusy!==!!on){r.wasBusy=!!on;r.act=on?pick(WORK[r.i]):'idle';r.left=6;if(!on&&(r.doing!=='desk'||r.go)){r.steps=[];head(r,DESK[0],DESK[1],'desk')}}
        let face=0,name=on?(r.act||WORK[r.i][0]):'idle',rate=on?1.15:.85;
        if(r.go){const dx=r.go.x-r.x,dz=r.go.z-r.z,d=Math.hypot(dx,dz),speed=r.carry?1.2:r.meet?1.9:r.chat?1.5:1.1,v=speed*dt;name=r.carry?'carry_walk':r.meet?'jog':'walk';rate=speed/PACE[name];
          if(dt&&d<=v){r.x=r.go.x;r.z=r.go.z;arrive(r,on)}else{r.x+=dx/(d||1)*v;r.z+=dz/(d||1)*v;face=Math.atan2(dx,dz)}}
        else if(r.doing==='chat'){face=r===r.chat?.a?Math.PI/2-.3:-Math.PI/2+.3;const c=r.chat;name=c&&c.n>=0&&c.lines[c.n]?c.lines[c.n][0]===r.i?c.act:c.hear:'idle';rate=1}
        else if(r.doing==='meet'){face=Math.sign(r.x)*Math.PI/2;name=['hand_over','receive'].includes(r.clip)?r.clip:r.carry?'carry':'idle';rate=1}
        else{if(!r.meet&&!r.chat)r.left-=dt;if(r.left<=0&&!r.meet&&!r.chat)choose(r,!!on);face=on?Math.sin(t*.35+r.i)*.18:0}
        if(glad>=0&&glad<2.6&&!r.go)name=r.i%3===0?'cheer':r.i%3===1?'clap':'jump',rate=1,face=0;else if(sad>=0&&!r.go)name=r.i%2?'facepalm':'sigh',rate=1,face=0;
        let turn=face-r.turn;turn=Math.atan2(Math.sin(turn),Math.cos(turn));r.turn+=turn*Math.min(1,dt*8);
        r.g.position.set(r.i*gap+r.x,r.base,r.z);r.g.rotation.y=r.turn;
        if(!r.mixer||!seen)continue;
        if(!['hand_over','receive'].includes(name))play(r,name);r.mixer.timeScale=rate;r.owed=(r.owed||0)+dt;if(!far||(r.tick=(r.tick||r.i)+1)%2===0){r.mixer.update(r.owed);r.owed=0}
        const blink=(t+r.i*.73)%3.4<.13;r.lids.forEach(l=>{l.o.position.copy(l.home);if(blink)l.o.position.add(l.down)});r.eyes.forEach(e=>e.scale.set(1,blink?.12:1,1));
      }},
    dispose(){bubbles.forEach(b=>b.dispose());sheet.dispose();inner.dispose();white.dispose();team.forEach(r=>r.mixer?.stopAllAction())}};
}
