// The cinema: one big screen, three raked rows of velvet seats, real curtains, and you choose what plays.
// Everything is textured and stitched for real, the same way the instruments are.
import * as THREE from 'three';
import {mat,fur,stitches} from './walkDeck.js';
import {shared} from './walkKit.js';

const{PI,sin,cos,min,max,hypot}=Math;
const rnd=i=>{const v=sin(i*91.7)*43758.5453;return v-Math.floor(v)};
const put=(to,geo,m,x=0,y=0,z=0,rx=0,ry=0,rz=0)=>{const o=new THREE.Mesh(geo,m);o.position.set(x,y,z);o.rotation.set(rx,ry,rz);o.castShadow=o.receiveShadow=true;to.add(o);return o};
const soft=(w,h,d,r=.08)=>{const s=new THREE.Shape,x=-w/2,y=-h/2;r=min(r,w/2,h/2);s.moveTo(x+r,y);s.lineTo(-x-r,y);s.quadraticCurveTo(-x,y,-x,y+r);s.lineTo(-x,-y-r);s.quadraticCurveTo(-x,-y,-x-r,-y);s.lineTo(x+r,-y);s.quadraticCurveTo(x,-y,x,-y-r);s.lineTo(x,y+r);s.quadraticCurveTo(x,y,x+r,y);
  const b=min(.05,d/3),g=new THREE.ExtrudeGeometry(s,{depth:d-b*2,bevelThickness:b,bevelSize:b,bevelSegments:3,curveSegments:12});g.translate(0,0,-(d-b*2)/2);return g};
const loop=(w,h,z,y=0)=>[[-w/2,y-h/2,z],[w/2,y-h/2,z],[w/2,y+h/2,z],[-w/2,y+h/2,z]];

// A curtain that really hangs in folds, deeper at the bottom.
function drape(w,h,folds,m){const g=new THREE.PlaneGeometry(w,h,folds*12,24),p=g.attributes.position;
  for(let i=0;i<p.count;i++){const u=p.getX(i)/w+.5,v=p.getY(i)/h+.5,k=.09+.09*(1-v);p.setZ(i,sin(u*folds*PI*2)*k+sin(u*folds*PI*5.3+v*3)*.018);p.setX(i,p.getX(i)*(1-.12*sin(v*PI)))}
  g.computeVertexNormals();const uv=g.attributes.uv;for(let i=0;i<uv.count;i++)uv.setXY(i,uv.getX(i)*w*.6,uv.getY(i)*h*.6);return new THREE.Mesh(g,m)}

// One seat, built once and copied: velvet cushions with pile and piping, wooden arms, brass fittings.
function seatModel(){
  const g=new THREE.Group(),velvet=mat('weave','#a8123c',{repeat:3,bump:1.6,sheen:.35,sheenColor:new THREE.Color('#ff5a7e')}),wood=mat('wood','#5a2a14',{coat:.9,repeat:2,bump:1.2}),brass=mat('brass','#d9a441',{metal:1}),iron=mat('brushed','#23262f',{metal:.8});
  const base=put(g,soft(.86,.2,.74),velvet,0,.5,-.04);fur(base,700,.02,.0028,'#c01c48',{mess:1});
  const back=put(g,soft(.86,.82,.2,.2),velvet,0,1.02,.34,-.1);fur(back,900,.02,.0028,'#c01c48',{mess:1});
  stitches(back,loop(.7,.64,.112),'#ffd7a0',{closed:true,gap:.045,thick:.006});
  for(const s of[-1,1]){put(g,soft(.1,.08,.72,.04),wood,s*.5,.76,.02);put(g,soft(.08,.44,.6,.04),iron,s*.5,.5,.06);put(g,new THREE.SphereGeometry(.035,16,12),brass,s*.5,.81,-.34)}
  put(g,soft(.16,.38,.16,.03),iron,0,.22,.02);put(g,soft(.34,.09,.05,.02),brass,0,1.36,.47,-.1);
  return g}

export function cinema(p,b){
  const group=p.group,cx=b.x,back=b.z0+.62,W=8.6,H=4.2,Y=2.5;
  const wall=mat('weave','#241644',{repeat:2,bump:1.4}),wood=mat('wood','#4a2312',{coat:.7,repeat:2,bump:1.3}),brass=mat('brass','#d9a441',{metal:1}),velvet=mat('weave','#93102f',{repeat:1,bump:1.6,sheen:.3,sheenColor:new THREE.Color('#ff4d78'),side:THREE.DoubleSide});
  // Behind the screen: padded acoustic wall with wooden battens.
  put(group,soft(13.6,4.9,.16,.1),wall,cx,2.5,back-.22);
  for(let i=0;i<9;i++)for(const s of[-1,1])put(group,soft(.09,4.7,.09,.03),wood,cx+s*(W/2+.2+i*.27),2.45,back-.1);
  // The screen in a brass frame with screwed corners.
  put(group,soft(W+.34,H+.34,.14,.12),brass,cx,Y,back-.08);put(group,soft(W+.12,H+.12,.1,.08),mat('leather','#0b0910',{repeat:4}),cx,Y,back-.02);
  for(const sx of[-1,1])for(const sy of[-1,1])put(group,new THREE.CylinderGeometry(.07,.07,.08,20).rotateX(PI/2),brass,cx+sx*(W/2+.1),Y+sy*(H/2+.1),back+.04);
  // What is on the screen: the clip in the middle, what is playing and what is next either side.
  const can=document.createElement('canvas');can.width=1720;can.height=840;const g=can.getContext('2d'),card=new THREE.CanvasTexture(can);card.colorSpace=THREE.SRGBColorSpace;card.anisotropy=8;
  const face=put(group,new THREE.PlaneGeometry(W,H),new THREE.MeshBasicMaterial({map:card,toneMapped:false}),cx,Y,back+.04);face.castShadow=false;
  const filmH=H*.94,filmW=filmH*9/16,film=put(group,new THREE.PlaneGeometry(filmW,filmH),new THREE.MeshBasicMaterial({color:'#05040c',toneMapped:false}),cx,Y,back+.055);film.castShadow=false;
  let list=[],at=0,video=null,loud=false,key='';
  const wrap=(text,x,y,wide,size,lines=3)=>{g.font=`${size}px "Lilita One", "Trebuchet MS", sans-serif`;const words=String(text).split(' ');let line='',n=0;for(const w of words){if(g.measureText(line+w).width>wide&&line){g.fillText(line.trim(),x,y+n*size*1.15);line='';if(++n>=lines)return n}line+=w+' '}g.fillText(line.trim(),x,y+n*size*1.15);return n+1};
  function paint(){
    const grd=g.createLinearGradient(0,0,0,840);grd.addColorStop(0,'#171036');grd.addColorStop(1,'#07051a');g.fillStyle=grd;g.fillRect(0,0,1720,840);
    for(let i=0;i<5200;i++){g.fillStyle=`rgba(255,255,255,${rnd(i)*.06})`;g.fillRect(rnd(i+1)*1720,rnd(i+2)*840,2,2)}
    g.textBaseline='top';g.textAlign='left';
    if(!list.length){g.fillStyle='#fff';g.textAlign='center';wrap('No finished video yet',300,360,500,64)}
    else{g.fillStyle='#ff7a1a';wrap('Now showing',60,70,520,44,1);g.fillStyle='#fff';const n=wrap(list[at].title,60,140,520,68,5);
      g.fillStyle='#8fb8ff';wrap(`Clip ${at+1} of ${list.length}`,60,170+n*78,520,38,1);g.fillStyle=loud?'#7cf29a':'#c9c2f0';wrap(loud?'Sound on':'Sound off. Step on the back ring',60,740,540,34,1);
      g.fillStyle='#46b4ff';wrap('Up next',1160,70,500,44,1);let y=140;for(let i=1;i<min(5,list.length);i++){const it=list[(at+i)%list.length];g.fillStyle='rgba(255,255,255,.07)';g.fillRect(1140,y-14,530,128);g.fillStyle='#e8e4ff';wrap(it.title,1160,y,490,36,2);y+=145}}
    card.needsUpdate=true}
  function play(){
    video?.pause();video?.removeAttribute('src');video=null;film.material.map=null;film.material.color.set('#05040c');film.material.needsUpdate=true;paint();const it=list[at];if(!it)return;
    const v=document.createElement('video');Object.assign(v,{src:'/api/episodes/'+it.id+'/video',muted:!loud,loop:true,playsInline:true,preload:'auto',crossOrigin:'use-credentials'});video=v;
    const tex=new THREE.VideoTexture(v);tex.colorSpace=THREE.SRGBColorSpace;v.addEventListener('loadeddata',()=>{if(video!==v)return;film.material.map=tex;film.material.color.set('#fff');film.material.needsUpdate=true},{once:true});
    v.play().catch(()=>{v.muted=true;v.play().catch(()=>{})})}
  paint();document.fonts?.ready.then(paint);
  // Curtains, their tie-backs and a swagged pelmet.
  for(const s of[-1,1]){const c=drape(1.7,4.55,6,velvet);c.position.set(cx+s*(W/2+1.05),2.4,back+.24);c.castShadow=c.receiveShadow=true;group.add(c);fur(c,1600,.022,.003,'#b3163d',{mess:1});
    put(group,new THREE.TorusGeometry(.3,.045,14,40),brass,cx+s*(W/2+1.05),1.7,back+.3,PI/2.2);put(group,new THREE.ConeGeometry(.1,.34,18),mat('weave','#d9a441',{repeat:1,bump:2}),cx+s*(W/2+.74),1.45,back+.5)}
  for(let i=0;i<7;i++){const d=drape(1.8,.75,3,velvet);d.position.set(cx-5.1+i*1.7,4.62+(i%2)*.04,back+.36);group.add(d);put(group,new THREE.TorusGeometry(.8,.025,8,40,PI),brass,cx-5.1+i*1.7,4.5,back+.48,0,0,PI).scale.y=.35}
  // Three raked rows either side of the aisle, on carpeted steps with brass nosing and step lights.
  const seat=seatModel(),carpet=mat('weave','#2b1d5c',{repeat:1,bump:2}),bulb=new THREE.MeshBasicMaterial({color:'#ffd9a0',toneMapped:false}),rows=[[-1.35,.02],[.1,.17],[1.55,.32]];
  for(const[zz,up]of rows)for(const s of[-1,1]){const mid=cx+s*3.55;put(group,soft(5,up+.1,1.4,.03),carpet,mid,(up+.1)/2,b.z+zz);put(group,soft(5,.035,.045,.015),brass,mid,up+.1,b.z+zz-.7);
    for(let i=0;i<4;i++){const c=seat.clone();c.position.set(cx+s*(1.75+i*1.18),up+.07,b.z+zz);group.add(c)}
    for(let i=0;i<5;i++)put(group,new THREE.SphereGeometry(.028,10,8),bulb,cx+s*(1.1+i*1.22),.07+up*.5,b.z+zz-.72).castShadow=false}
  for(const s of[-1,1])p.solid(cx+s*3.55,0,b.z+.1,4.8,1.2,4.3,false);
  const runner=put(group,soft(1.9,8,.05,.04),mat('weave','#8e0f2e',{repeat:1,bump:2}),cx,.1,b.z-.4,-PI/2);stitches(runner,loop(1.65,7.7,.032),'#e8b53a',{closed:true,gap:.09,thick:.012});
  // The projector on its pillar at the back, with its beam and the dust in it.
  const px=cx,py=5.75,pz=b.z+3.0,iron=mat('brushed','#2b2f3a',{metal:.85,repeat:2});
  // Hung high from a truss on two side posts, well clear of your view.
  for(const s of[-1,1]){put(group,new THREE.CylinderGeometry(.07,.1,py+.1,16),iron,px+s*6.9,py/2,pz+.15);p.solid(px+s*6.9,0,pz+.15,.3,3,.3,false)}
  for(const dy of[-.25,-.5])put(group,soft(13.8,.07,.07,.02),iron,px,py+dy,pz+.15);for(let i=0;i<23;i++)put(group,soft(.04,.36,.04,.01),iron,px-6.6+i*.6,py-.375,pz+.15,0,0,(i%2?1:-1)*.75);
  put(group,soft(.8,.46,.9,.12),mat('leather','#15141c',{repeat:3,bump:1.4}),px,py,pz);put(group,new THREE.CylinderGeometry(.17,.2,.3,32).rotateX(PI/2),brass,px,py,pz-.56);
  const reels=[-.25,.33].map(dz=>{const r=new THREE.Group();r.position.set(px,py+.52,pz+dz);group.add(r);for(const x of[-.06,.06]){put(r,new THREE.TorusGeometry(.28,.03,10,36),brass,x,0,0,0,PI/2);for(let k=0;k<3;k++)put(r,soft(.03,.52,.05,.01),iron,x,0,0,k*PI/3)}put(r,new THREE.CylinderGeometry(.2,.2,.1,32).rotateZ(PI/2),mat('brushed','#0e0d14',{metal:.6,repeat:4}));return r});
  const lens=new THREE.Vector3(px,py,pz-.72),corners=[[-1,1],[1,1],[1,-1],[-1,-1]].map(([sx,sy])=>new THREE.Vector3(cx+sx*filmW/2,Y+sy*filmH/2,back+.07)),pos=[],fade=[];
  corners.forEach((c,i)=>{const d=corners[(i+1)%4];pos.push(...lens.toArray(),...c.toArray(),...d.toArray());fade.push(.8,.75,.7,0,0,0,0,0,0)});
  const bg=new THREE.BufferGeometry();bg.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));bg.setAttribute('color',new THREE.Float32BufferAttribute(fade,3));
  const beam=new THREE.Mesh(bg,new THREE.MeshBasicMaterial({vertexColors:true,transparent:true,opacity:.13,blending:THREE.AdditiveBlending,depthWrite:false,side:THREE.DoubleSide,fog:false}));group.add(beam);
  const motes=new Float32Array(240*3),mg=new THREE.BufferGeometry();mg.setAttribute('position',new THREE.BufferAttribute(motes,3));
  const dust=new THREE.Points(mg,new THREE.PointsMaterial({color:'#fff4d8',size:.025,transparent:true,opacity:.6,blending:THREE.AdditiveBlending,depthWrite:false}));dust.frustumCulled=false;group.add(dust);
  // Two rings on the floor: choose the clip at the front, turn the sound on at the back.
  const ring=(x,z,c)=>put(group,new THREE.TorusGeometry(.62,.035,10,48),new THREE.MeshBasicMaterial({color:c,toneMapped:false}),x,.15,z,PI/2).castShadow=false;
  ring(cx,b.z0+2.4,'#ff7a1a');ring(cx,b.z+2.6,'#46b4ff');
  p.uses.push({kind:'run',x:cx,z:b.z0+2.4,r:1.5,say:'Play the next clip',color:'#ff7a1a',state:()=>video&&{at,ready:video.readyState,t:+video.currentTime.toFixed(2),w:video.videoWidth,shown:film.material.map!==null,err:video.error?.code||0,src:video.getAttribute('src')},fn:()=>{if(!list.length)return;at=(at+1)%list.length;play()}});
  p.uses.push({kind:'run',x:cx,z:b.z+2.6,r:1.4,say:'Sound on or off',color:'#46b4ff',fn:()=>{loud=!loud;if(video){video.muted=!loud;video.play().catch(()=>{})}paint()}});
  p.screens=items=>{const k=items.map(i=>i.id).join();if(k===key)return;const now=list[at]?.id;key=k;list=items.map(i=>({...i,title:i.title.replace(/\s+\d{8,}$/,'')}));at=max(0,list.findIndex(i=>i.id===now));play()};
  p.ticks.push((t,dt)=>{const f=shared.feet.value,far=hypot(f.x-b.x,f.z-b.z),near=group.visible&&far<17;
    if(video){if(near&&video.paused)video.play().catch(()=>{});else if(!near&&!video.paused)video.pause();video.volume=max(0,min(1,(16-far)/9))}
    reels.forEach((r,i)=>r.rotation.x+=dt*(video&&!video.paused?2.4+i:0));
    if(near){for(let i=0;i<240;i++){const u=(rnd(i)+t*.012*(.4+rnd(i+9)))%1,sx=(rnd(i+3)-.5)*filmW,sy=(rnd(i+5)-.5)*filmH;motes[i*3]=lens.x+(cx+sx-lens.x)*u;motes[i*3+1]=lens.y+(Y+sy-lens.y)*u+sin(t+i)*.015;motes[i*3+2]=lens.z+(back-lens.z)*u}mg.attributes.position.needsUpdate=true;
      beam.material.opacity=.11+sin(t*23)*.008+sin(t*7.3)*.008}});
  p.quiet=()=>video?.pause();
}
