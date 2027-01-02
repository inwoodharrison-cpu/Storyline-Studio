// The hoverboard: a properly shaped deck with kicked ends, painted skins, grip you can see, two glowing hover pods,
// and how it rides: sprung height, tilt with the ground, a boost tank, and tricks on Alt that only count if you land them.
import * as THREE from 'three';

export const BOARDS=[
  {key:'b-studio',title:'Studio',cost:0,base:'#3b1fc4',art:'#ff4d9d',ink:'#ffc83d',glow:'#37d6ff',pattern:'stripes'},
  {key:'b-sunset',title:'Sunset',cost:80,base:'#ff7a1a',art:'#ff2e6e',ink:'#ffe27a',glow:'#ff9a3d',pattern:'sun'},
  {key:'b-carbon',title:'Carbon',cost:150,base:'#14161c',art:'#2b2f3a',ink:'#e8ff3d',glow:'#e8ff3d',pattern:'weave'},
  {key:'b-tiger',title:'Tiger',cost:220,base:'#f59a16',art:'#1b120c',ink:'#fff3dc',glow:'#ffb02e',pattern:'tiger'},
  {key:'b-ocean',title:'Deep sea',cost:260,base:'#06415f',art:'#1fd1c1',ink:'#bff8ff',glow:'#1fd1c1',pattern:'waves'},
  {key:'b-gold',title:'Solid gold',cost:600,base:'#d9a520',art:'#fff0b0',ink:'#7a5200',glow:'#ffd84d',pattern:'flakes',metal:.9}];
export const boardSkin=key=>BOARDS.find(b=>b.key===key)||BOARDS[0];

const seeded=n=>()=>(n=(n*16807)%2147483647)/2147483647;
// The art on the underside and rails, painted once for each skin.
export function paintSkin(skin,w=256,h=1024,k=1){
  const c=document.createElement('canvas');c.width=w*k;c.height=h*k;const x=c.getContext('2d');x.scale(k,k);const r=seeded(7+skin.key.length*13);
  x.fillStyle=skin.base;x.fillRect(0,0,w,h);x.fillStyle=skin.art;x.strokeStyle=skin.ink;
  if(skin.pattern==='stripes'){for(let i=-3;i<14;i++){x.save();x.translate(0,i*95);x.rotate(.35);x.fillStyle=i%2?skin.art:skin.ink;x.fillRect(-60,0,w+160,i%2?38:10);x.restore()}}
  else if(skin.pattern==='sun'){for(let i=9;i>0;i--){x.fillStyle=i%2?skin.art:skin.ink;x.beginPath();x.arc(w/2,h*.5,i*38,0,7);x.fill()}x.fillStyle=skin.base;for(let i=0;i<9;i++)x.fillRect(0,h*.52+i*34,w,6+i*2)}
  else if(skin.pattern==='weave'){const s=16;for(let i=0;i<w/s;i++)for(let j=0;j<h/s;j++){x.fillStyle=(i+j)%2?skin.art:skin.base;x.fillRect(i*s,j*s,s,s);x.fillStyle='rgba(255,255,255,.07)';x.fillRect(i*s,j*s,(i+j)%2?s:3,(i+j)%2?3:s)}x.fillStyle=skin.ink;x.fillRect(w*.47,0,w*.06,h)}
  else if(skin.pattern==='tiger'){for(let i=0;i<34;i++){const y=r()*h,left=i%2;x.fillStyle=skin.art;x.beginPath();x.moveTo(left?0:w,y);x.quadraticCurveTo(w*(left?.4:.6),y+20+r()*30,w*(left?.5+r()*.3:.5-r()*.3),y+55+r()*40);x.quadraticCurveTo(w*(left?.3:.7),y+40,left?0:w,y+45+r()*30);x.fill()}}
  else if(skin.pattern==='waves'){for(let j=0;j<26;j++){x.strokeStyle=j%3?skin.art:skin.ink;x.lineWidth=j%3?16:5;x.beginPath();for(let i=0;i<=w;i+=8)x.lineTo(i,j*44+Math.sin(i/30+j)*18);x.stroke()}}
  else for(let i=0;i<2600;i++){x.fillStyle=r()>.5?skin.art:skin.ink;x.globalAlpha=.25+r()*.6;x.beginPath();x.arc(r()*w,r()*h,r()*3.5,0,7);x.fill()}
  x.globalAlpha=1;x.save();x.translate(w/2,h*.5);x.rotate(-Math.PI/2);x.scale(h/1024,h/1024);x.font='900 74px "Mona Sans Variable","Arial Black",sans-serif';x.textAlign='center';x.textBaseline='middle';x.lineJoin='round';x.lineWidth=12;x.strokeStyle='#0c0a12';x.strokeText('STORYLINE',0,0);x.fillStyle='#fff';x.fillText('STORYLINE',0,0);x.restore();
  // Scratches and wear, so it looks ridden and not moulded.
  for(let i=0;i<260;i++){x.strokeStyle='rgba(255,255,255,'+r()*.16+')';x.lineWidth=r()*1.4;const px=r()*w,py=r()*h;x.beginPath();x.moveTo(px,py);x.lineTo(px+(r()-.5)*22,py+r()*30);x.stroke()}
  return c;
}
// The top: each skin's own artwork under clear grit, moulded foot pads, and lines of light set into the deck.
// Returns three paintings: the colour, the height (for the relief) and the parts that shine.
function topCanvases(skin){
  const W=512,H=2048,make=()=>{const c=document.createElement('canvas');c.width=W;c.height=H;return[c,c.getContext('2d')]};
  const[col,x]=make(),[hgt,h]=make(),[lit,l]=make(),r=seeded(91+skin.key.length*5),mid=W/2;
  // Artwork: the skin's own pattern, deepened so the pads and lights stand out on it.
  x.drawImage(paintSkin(skin,256,1024,2),0,0);x.fillStyle='rgba(8,8,16,.38)';x.fillRect(0,0,W,H);
  h.fillStyle='#777';h.fillRect(0,0,W,H);l.fillStyle='#000';l.fillRect(0,0,W,H);
  // Clear grit you can see the art through.
  for(let i=0;i<26000;i++){const px=r()*W,py=r()*H,v=r();x.fillStyle=v>.5?'rgba(255,255,255,.16)':'rgba(0,0,0,.28)';x.fillRect(px,py,2,2);h.fillStyle=v>.5?'#999':'#666';h.fillRect(px,py,2,2)}
  const path=(c,pts)=>{c.beginPath();pts.forEach(([px,py],i)=>i?c.lineTo(px,py):c.moveTo(px,py));c.closePath()};
  // Two foot pads with raised hex cells, and an arrowed kick pad at each tip.
  for(const cy of[530,1518]){const pad=[[mid-150,cy-190],[mid+150,cy-190],[mid+180,cy-100],[mid+180,cy+100],[mid+150,cy+190],[mid-150,cy+190],[mid-180,cy+100],[mid-180,cy-100]];
    for(const[c,fill]of[[x,'#14151c'],[h,'#aaa']]){path(c,pad);c.fillStyle=fill;c.fill()}
    x.save();path(x,pad);x.clip();h.save();path(h,pad);h.clip();
    for(let row=0;row<11;row++)for(let n=0;n<9;n++){const px=mid-176+n*44+(row%2)*22,py=cy-182+row*37,hex=[0,1,2,3,4,5].map(k=>[px+19*Math.cos(k*Math.PI/3+Math.PI/6),py+19*Math.sin(k*Math.PI/3+Math.PI/6)]);
      path(x,hex);x.fillStyle=(row+n)%3?'#2a2c38':'#343747';x.fill();path(h,hex);h.fillStyle='#eee';h.fill()}
    x.restore();h.restore();
    path(x,pad);x.strokeStyle=skin.ink;x.lineWidth=9;x.stroke();path(l,pad);l.strokeStyle=skin.glow;l.lineWidth=5;l.stroke()}
  for(const[tip,dir]of[[60,1],[H-60,-1]])for(let i=0;i<3;i++){const y=tip+dir*(40+i*52),w=70+i*34;
    for(const[c,style,line]of[[x,skin.ink,20],[h,'#ddd',20],[l,skin.glow,8]]){c.beginPath();c.moveTo(mid-w,y+dir*36);c.lineTo(mid,y);c.lineTo(mid+w,y+dir*36);c.strokeStyle=style;c.lineWidth=line;c.lineJoin=c.lineCap='round';c.stroke()}}
  // Circuit lines of light down both sides, joining a round core in the middle.
  for(const side of[-1,1]){const px=mid+side*208;for(const[c,style,line]of[[x,'#0b0c12',18],[h,'#444',18],[x,skin.glow,8],[l,skin.glow,8]]){c.beginPath();c.moveTo(px-side*90,250);c.lineTo(px,340);c.lineTo(px,900);c.lineTo(px-side*66,966);c.moveTo(px-side*66,1082);c.lineTo(px,1148);c.lineTo(px,1708);c.lineTo(px-side*90,1798);c.strokeStyle=style;c.lineWidth=line;c.stroke()}
    for(const y of[340,900,1148,1708])for(const[c,style]of[[x,skin.glow],[l,skin.glow]]){c.beginPath();c.arc(px,y,13,0,7);c.fillStyle=style;c.fill()}}
  for(const[rad,line]of[[118,14],[92,6]])for(const[c,style]of[[x,skin.ink],[h,'#ddd'],[l,skin.glow]]){c.beginPath();c.arc(mid,1024,rad,0,7);c.strokeStyle=style;c.lineWidth=line;c.stroke()}
  for(const[c,style]of[[x,skin.glow],[h,'#fff'],[l,skin.glow]]){path(c,[[mid-34,972],[mid+56,1024],[mid-34,1076]]);c.fillStyle=style;c.fill()} // a play button: it is a studio board
  return[col,hgt,lit];
}

// The deck itself, swept along its length: rounded ends, a dished top, rolled rails and kicked nose and tail.
const HALF=1.02,WIDE=.34,THICK=.075,LONG=56,ROUND=28;
const kick=z=>{const e=Math.max(0,Math.abs(z)/HALF-.6)/.4;return e*e*(z>0?.2:.17)};
function deckGeometry(){
  const pos=[],uv=[],idx=[],ids=[[],[]];
  for(let i=0;i<=LONG;i++){const z=-HALF+2*HALF*i/LONG,u=Math.abs(z)/HALF,half=WIDE*Math.pow(Math.max(.0004,1-Math.pow(u,5)),.5)*(1-.07*(1-u*u)),thin=THICK*(1-.45*u*u*u*u);
    for(let j=0;j<=ROUND;j++){const a=j/ROUND*Math.PI*2,cx=Math.cos(a),cy=Math.sin(a),x=half*Math.sign(cx)*Math.pow(Math.abs(cx),.45),dish=cy>0?Math.pow(Math.abs(x)/WIDE,2)*.022:0;
      pos.push(x,kick(z)+thin*.5*Math.sign(cy)*Math.pow(Math.abs(cy),.65)+dish,z);uv.push(.5+x/(WIDE*2),i/LONG)}}
  for(let i=0;i<LONG;i++)for(let j=0;j<ROUND;j++){const a=i*(ROUND+1)+j,b=a+ROUND+1,top=j>0&&j<ROUND/2-1;ids[top?0:1].push(a,a+1,b,a+1,b+1,b)}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setIndex([...ids[0],...ids[1]]);g.addGroup(0,ids[0].length,0);g.addGroup(ids[0].length,ids[1].length,1);g.computeVertexNormals();return g;
}

// position/heading on the outer group, ground tilt on "tilt", tricks on "flip".
export function createBoard({lamp=true}={}){
  const g=new THREE.Group(),tilt=new THREE.Group(),flip=new THREE.Group();g.add(tilt);tilt.add(flip);flip.scale.setScalar(1.22);
  const deck=new THREE.Mesh(deckGeometry(),[new THREE.MeshStandardMaterial({roughness:.93,metalness:.05}),new THREE.MeshPhysicalMaterial({roughness:.28,metalness:.25,clearcoat:1,clearcoatRoughness:.08,sheen:.3})]);
  deck.castShadow=deck.receiveShadow=true;flip.add(deck);
  const steel=new THREE.MeshPhysicalMaterial({color:'#c9ced8',metalness:1,roughness:.24,clearcoat:.6}),dark=new THREE.MeshStandardMaterial({color:'#1a1c24',metalness:.7,roughness:.45});
  const glow=new THREE.MeshBasicMaterial({color:'#37d6ff',toneMapped:false}),haze=new THREE.MeshBasicMaterial({color:'#37d6ff',transparent:true,opacity:.22,blending:THREE.AdditiveBlending,depthWrite:false,side:THREE.DoubleSide,toneMapped:false});
  const add=(geo,mat,x,y,z,parent=flip)=>{const m=new THREE.Mesh(geo,mat);m.position.set(x,y,z);m.castShadow=mat!==haze&&mat!==glow;parent.add(m);return m};
  const rings=[],cones=[];
  const shell=new THREE.LatheGeometry([[.001,0],[.17,0],[.235,-.025],[.25,-.07],[.225,-.115],[.18,-.125],[.165,-.095],[.001,-.095]].map(([x,y])=>new THREE.Vector2(x,y)).reverse(),40);
  for(const s of[-1,1]){const z=s*.6,y=-.035;
    add(shell,steel,0,y,z);add(new THREE.TorusGeometry(.197,.022,14,44),glow,0,y-.122,z).rotation.x=Math.PI/2;
    const core=add(new THREE.TorusGeometry(.1,.014,10,32),glow,0,y-.1,z);core.rotation.x=Math.PI/2;rings.push(core);
    for(let k=0;k<6;k++){const a=k/6*Math.PI*2;add(new THREE.BoxGeometry(.028,.05,.05),dark,Math.cos(a)*.24,y-.06,z+Math.sin(a)*.24).rotation.y=-a}
    cones.push(add(new THREE.CylinderGeometry(.17,.34,.3,32,1,true),haze,0,y-.27,z));
    for(const dx of[-.07,.07])for(const dz of[-.06,.06])add(new THREE.CylinderGeometry(.018,.018,.012,10),steel,dx,.042+kick(z),z+dz);
  }
  add(new THREE.BoxGeometry(.2,.06,.62),dark,0,-.065,0);for(let k=-2;k<=2;k++)add(new THREE.BoxGeometry(.21,.018,.035),glow,0,-.092,k*.1);
  for(const s of[-1,1]){add(new THREE.CapsuleGeometry(.018,.9,4,8),glow,s*.33,-.004,0).rotation.x=Math.PI/2}
  // Twin thrusters on the tail, with a live flame, and swept fins with a lit edge.
  const flameMat=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,uniforms:{t:{value:0},power:{value:0},tint:{value:new THREE.Color('#37d6ff')}},
    vertexShader:'uniform float t,power;varying vec2 u;void main(){u=uv;vec3 p=position;float k=1.-uv.y;p.x+=sin(t*41.+uv.y*19.)*.012*k;p.z+=sin(t*33.+uv.x*12.)*.012*k;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}',
    fragmentShader:'uniform float t,power;uniform vec3 tint;varying vec2 u;void main(){float a=pow(u.y,1.6);float n=.75+.25*sin(u.y*34.+t*38.+sin(u.x*25.))*sin(u.x*18.-t*21.);vec3 c=mix(tint,vec3(1.),smoothstep(.62,1.,u.y));gl_FragColor=vec4(c*1.7,a*n*(.25+.75*power));}'});
  const flames=[],coneGeo=new THREE.ConeGeometry(.078,1,28,12,true);coneGeo.translate(0,.5,0);
  for(const s of[-1,1]){const nz=new THREE.LatheGeometry([[.05,0],[.062,.02],[.075,.12],[.092,.17],[.078,.175],[.062,.13],[.04,.03]].map(([x,y])=>new THREE.Vector2(x,y)),32);
    const n=add(nz,steel,s*.14,.03,-.86);n.rotation.x=-Math.PI/2;add(new THREE.TorusGeometry(.07,.012,10,32),glow,s*.14,.03,-1.03);
    const f=add(coneGeo,flameMat,s*.14,.03,-1.02);f.rotation.x=-Math.PI/2;f.castShadow=false;flames.push(f);
    const fin=new THREE.Shape();fin.moveTo(0,0);fin.lineTo(.46,0);fin.quadraticCurveTo(.2,.05,.03,.24);fin.closePath();
    const fg=new THREE.ExtrudeGeometry(fin,{depth:.012,bevelEnabled:true,bevelSize:.006,bevelThickness:.006,bevelSegments:2});const fm=add(fg,dark,s*.27,.05,-1.02);fm.rotation.set(0,-Math.PI/2,s*-.3,'ZYX');
    const edge=add(new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(new THREE.Vector3(0,.245,0),new THREE.Vector3(.16,.06,0),new THREE.Vector3(.46,.006,0)),24,.01,8),glow,s*.27,.05,-1.02);edge.rotation.copy(fm.rotation)}
  // A pool of light on the ground under the board.
  const pad=(()=>{const c=document.createElement('canvas');c.width=c.height=128;const x=c.getContext('2d'),gr=x.createRadialGradient(64,64,4,64,64,64);gr.addColorStop(0,'rgba(255,255,255,.9)');gr.addColorStop(.45,'rgba(255,255,255,.32)');gr.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=gr;x.fillRect(0,0,128,128);return new THREE.CanvasTexture(c)})();
  const pool=new THREE.Mesh(new THREE.PlaneGeometry(1.5,3),new THREE.MeshBasicMaterial({map:pad,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,toneMapped:false,color:'#37d6ff'}));pool.rotation.x=-Math.PI/2;g.add(pool);
  // Two ribbons of light that hang in the air behind the tail. They live in the world, not on the board.
  const LEN=26,ribbonGeo=new THREE.BufferGeometry(),rp=new Float32Array(LEN*2*2*3),rc=new Float32Array(LEN*2*2*3),ri=[];
  for(let s=0;s<2;s++)for(let i=0;i<LEN-1;i++){const a=s*LEN*2+i*2;ri.push(a,a+1,a+2,a+1,a+3,a+2)}
  ribbonGeo.setAttribute('position',new THREE.BufferAttribute(rp,3));ribbonGeo.setAttribute('color',new THREE.BufferAttribute(rc,3));ribbonGeo.setIndex(ri);
  const ribbon=new THREE.Mesh(ribbonGeo,new THREE.MeshBasicMaterial({vertexColors:true,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,toneMapped:false}));ribbon.frustumCulled=false;ribbon.visible=false;
  const trail=[[],[]],tail=new THREE.Vector3(),tint=new THREE.Color('#37d6ff');
  function streak(power,on){
    if(!on){trail[0].length=trail[1].length=0;ribbon.visible=false;return}
    g.updateMatrixWorld(true);ribbon.visible=true;
    trail.forEach((list,s)=>{flip.localToWorld(tail.set(s?.14:-.14,.03,-1.05));list.unshift(tail.clone());if(list.length>LEN)list.pop();
      for(let i=0;i<LEN;i++){const p=list[Math.min(i,list.length-1)],f=Math.pow(1-i/(LEN-1),1.7)*power,half=.05*(1-i/LEN)*flip.scale.x,o=(s*LEN*2+i*2)*3;
        rp.set([p.x,p.y+half,p.z,p.x,p.y-half,p.z],o);rc.set([tint.r*f,tint.g*f,tint.b*f,tint.r*f,tint.g*f,tint.b*f],o)}});
    ribbonGeo.attributes.position.needsUpdate=ribbonGeo.attributes.color.needsUpdate=true;
  }
  const light=new THREE.PointLight('#37d6ff',3.5,3.2,2);light.position.y=-.3;
  let worn=null;const maps=new Map();
  function dress(key){
    const skin=boardSkin(key);if(worn===skin.key)return;worn=skin.key;
    if(!maps.has(skin.key)){const tex=(c,colour)=>{const t=new THREE.CanvasTexture(c);if(colour)t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=16;return t};const[col,hgt,lit]=topCanvases(skin);maps.set(skin.key,{top:tex(col,true),bump:tex(hgt),lit:tex(lit,true),art:tex(paintSkin(skin,256,1024,2),true)})}
    const m=maps.get(skin.key),[top,under]=deck.material;top.map=m.top;top.bumpMap=m.bump;top.bumpScale=4;top.emissive.set('#ffffff');top.emissiveMap=m.lit;top.emissiveIntensity=1.6;top.roughness=.72;top.metalness=(skin.metal??.1)*.6;under.map=m.art;under.metalness=skin.metal??.25;top.needsUpdate=under.needsUpdate=true;
    for(const x of[glow,haze,light,pool.material])x.color.set(skin.glow);tint.set(skin.glow);flameMat.uniforms.tint.value.set(skin.glow);
  }
  dress();
  // A small rider gets a small board and a tall one a long board.
  const fit=height=>{const k=Math.max(.72,Math.min(1.22,height/1.75));flip.scale.setScalar(1.22*k);pool.scale.setScalar(k);return k};
  // The lamp is handed back to sit in the scene itself: a light that appears or vanishes makes every material rebuild, which froze the game.
  return{light:lamp?light:null,g,tilt,flip,dress,fit,ribbon,streak,
    // power 0..1: how hard the pods are pushing.
    glow(t,power,drop=.5){deck.material[0].emissiveIntensity=1.1+power*1.4+Math.sin(t*5)*.25;flameMat.uniforms.t.value=t;flameMat.uniforms.power.value=power;for(const f of flames)f.scale.set(.8+power*.5,.1+power*power*.85+Math.sin(t*47)*.02*power,.8+power*.5);
      pool.position.y=-drop+.07;pool.material.opacity=Math.max(0,(.5+power*.45)*(1-Math.max(0,drop-.5)*.6));rings.forEach((r,i)=>{r.rotation.z=t*(6+i);r.scale.setScalar(1+Math.sin(t*14+i*2)*.06)});haze.opacity=.14+power*.3+Math.sin(t*23)*.02;light.intensity=2.5+power*6;for(const c of cones)c.scale.y=.8+power*.9}};
}

// ---- tricks ----
export const TRICKS={
  KeyA:{name:'Kickflip',dur:.5,points:200,roll:-1},KeyD:{name:'Heelflip',dur:.5,points:200,roll:1},KeyS:{name:'Pop shove-it',dur:.45,points:150,board:1},
  KeyW:{name:'360 flip',dur:.65,points:400,roll:-1,board:2},KeyQ:{name:'Indy grab',dur:.6,points:250,pose:'indy'},KeyZ:{name:'Method grab',dur:.7,points:300,pose:'method'},KeyR:{name:'360 spin',dur:.75,points:350,spin:1}};

// The state of the ride. step() is told where things stand and says what happened.
export function createRide(){
  const r={boost:1,boosting:false,trick:null,done:[],points:0,combo:0,lift:.5,liftV:0,pitch:0,roll:0,air:0,wobble:0,offs:{roll:0,yaw:0,spin:0}};
  r.reset=()=>{r.trick=null;r.done=[];r.combo=0;r.air=0;r.wobble=0;Object.assign(r.offs,{roll:0,yaw:0,spin:0})};
  r.start=(code,airborne)=>{if(!airborne||r.trick||!TRICKS[code])return null;r.trick={...TRICKS[code],t:0};return r.trick};
  r.step=({dt,t,grounded,landed,fell,wantBoost,speed,ground,lean})=>{
    let event=null;
    if(r.boost<=.02)r.dry=true;else if(r.boost>.25)r.dry=false;r.boosting=wantBoost&&!r.dry;r.boost=Math.max(0,Math.min(1,r.boost+(r.boosting?-.42:grounded?.14:.05)*dt));
    const k=r.trick;
    if(k){k.t+=dt;const p=Math.min(1,k.t/k.dur),e=p*p*(3-2*p);r.offs.roll=(k.roll||0)*e*Math.PI*2;r.offs.yaw=(k.board||0)*e*Math.PI;r.offs.spin=(k.spin||0)*e*Math.PI*2;
      if(p>=1){r.done.push(k);r.trick=null;r.offs.roll=r.offs.yaw=r.offs.spin=0;event={type:'done',name:k.name}}}
    if(!grounded){r.air+=dt;r.idle=0}else if((r.idle=(r.idle||0)+dt)>4)r.combo=0; // a combo runs out if you stop doing things
    if(landed){
      if(r.trick&&r.trick.t<r.trick.dur*.85){event={type:'bail',name:r.trick.name};r.done=[];r.combo=0;r.wobble=1;r.boost=Math.max(0,r.boost-.25)}
      else{if(r.trick)r.done.push(r.trick);if(r.done.length){r.combo=Math.min(5,r.combo+1);const score=r.done.reduce((n,x)=>n+x.points,0)*r.done.length*r.combo;r.points+=score;r.boost=Math.min(1,r.boost+.18*r.done.length);
          event={type:'land',names:r.done.map(x=>x.name),score,combo:r.combo,coins:Math.max(1,Math.round(score/150))}}else if(r.air>.8)r.combo=0}
      r.trick=null;r.done=[];r.air=0;Object.assign(r.offs,{roll:0,yaw:0,spin:0});
      r.liftV-=Math.min(2.4,Math.max(0,-fell)*.16);
    }
    // Sprung height: it sinks into a landing and floats back up.
    const rest=.5+Math.sin(t*3.1)*.025+(r.boosting?.05:0);r.liftV+=((rest-r.lift)*90-r.liftV*11)*dt;r.lift=Math.max(.22,Math.min(.85,r.lift+r.liftV*dt));
    // Follow the shape of the ground; in the air the nose follows the arc.
    const pitch=grounded?Math.atan2(ground.back-ground.front,1.4):Math.max(-.35,Math.min(.3,-fell*.022)),roll=(grounded?Math.atan2(ground.right-ground.left,.6):0)-lean*Math.min(1,speed/8)*.55;
    const ease=1-Math.exp(-9*dt);r.pitch+=(pitch-r.pitch)*ease;r.roll+=(Math.max(-.6,Math.min(.6,roll))-r.roll)*ease;
    r.wobble=Math.max(0,r.wobble-dt*1.6);
    return event;
  };
  return r;
}
