// Storyline Arena: a 5 against 5 team deathmatch with Call of Duty movement, six guns and camos you earn.
import {EMBLEMS,CARDS} from './cards.js';
import * as THREE from 'three';
import {EffectComposer,RenderPass,ClearPass,EffectPass,Effect,BloomEffect,SMAAEffect,ToneMappingEffect,ToneMappingMode,VignetteEffect} from 'postprocessing';
import {N8AOPostPass} from 'n8ao';
import {Reflector} from 'three/addons/objects/Reflector.js';
import {makeToy,TOYS} from '../walkToys.js';
import {makeSoldier,loadSoldier,SKINS} from './soldier.js';
import {animate} from '../walkAnim.js';
import {createMoves,TAC,ledge,OPEN} from '../walkMoves.js';
import {cover} from '../loadCover.js';
import {GUNS,CAMOS,CLASSES,SPECIALIST_LEVEL,levelOf,canPlay,load,save,unlocked,stats,fitted,gunLevel,ATTACH,LONGSHOT,STREAK,loadGuns,makeGun,PERKS,LETHAL,TACTICAL,specFor,usable,applyClass,useChar,weapon,base} from './weapons.js';
import {KNIVES} from './knives.js';
import {createLoadout} from './loadout.js';
import {createGear,COUNT,ITEM} from './gear.js';
import {MOVES,moveName} from './tricks.js';
import {createArmoury} from './armoury.js';
import {warm} from '../walkWarm.js';
import {buildArenaMap,MAPS} from './maps.js';
import {loadReal,realKit} from './realMaps.js';
import {createLobby} from './lobby3d.js';
import {smackNames} from './smackNames.js';
import {createNav,think,SKILL,NAMES} from './bots.js';
import {createSfx} from './sfx.js';
import {createHud,TEAM} from './hud.js';
import {createViewModel} from './view.js';

const{PI,sin,cos,min,max,abs,hypot,atan2,random,floor,sqrt}=Math,TAU=PI*2;
const damp=(a,b,k,dt)=>a+(b-a)*(1-Math.exp(-k*dt));
const V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z);
const TALL=1.75,RAD=.34,STEP=.38,GOAL=50,LENGTH=900;

// Where a ray meets a box: distance and which face, or null.
function rayBox(o,d,b){let t0=0,t1=1e9,face=0,sign=0;
  for(let a=0;a<3;a++){const lo=a===0?b.x0:a===1?b.y0:b.z0,hi=a===0?b.x1:a===1?b.y1:b.z1;if(abs(d[a])<1e-8){if(o[a]<lo||o[a]>hi)return null;continue}let n=(lo-o[a])/d[a],f=(hi-o[a])/d[a],s=-1;if(n>f){const k=n;n=f;f=k;s=1}if(n>t0){t0=n;face=a;sign=s}if(f<t1)t1=f;if(t0>t1)return null}
  return{t:t0,face,sign}}
function raySphere(o,d,cx,cy,cz,r){const x=o[0]-cx,y=o[1]-cy,z=o[2]-cz,b=x*d[0]+y*d[1]+z*d[2],c=x*x+y*y+z*z-r*r,h=b*b-c;if(h<0)return null;const t=-b-sqrt(h);return t>0?t:c<0?0:null}

import {createOnline} from './online.js';
export function createArena(renderer,host,{onExit,who=()=>0,whoName=i=>'Director',toys,pad,level=()=>'high',smack=false}){
  if(smack){TEAM[0].name='Sentinels';TEAM[1].name='Marauders';smackNames()}
  if(smack)who=who||(()=>0);const callsign=i=>smack?'Operator':whoName(i);
  const S=load(),sfx=createSfx(()=>({mode:!open||document.hidden?'off':state==='play'&&!paused?'match':'lobby',hp:me?.hp??100,alive:!!me?.alive})),keys=new Set(),touch={mx:0,my:0,id:null,lid:null,lx:0,ly:0,ox:0,oy:0,fire:false,ads:false};
  sfx.mix(S);
  // Smack Ops opens on its realistic map the first time; Storyline's Arena never shows one.
  if(smack){if(!MAPS[S.map]?.real)S.map='skyline'}else if(MAPS[S.map]?.real)S.map='town';
  let open=false,state='off',map=null,nav=null,scene=null,camera=null,composer=null,rush=null,vm=null,ao=null,M=null;
  let actors=[],me=null,moves=null,score=[0,0],time=LENGTH,clock=0,paused=false,locked=false,wantBoard=false,endData=null,token=0,acc=0;
  let fx=null,view={third:false,fov:78,shake:0,recoil:0,roll:0},match=null,lastLook=[0,0],orbit=0,ready=false;

  const hud=createHud(host,{click:()=>sfx.ui(),loadout:()=>openLoadout(),touch:(k,down,e)=>{if(k==='fire'){touch.fire=down;if(down){touch.lx=e.clientX;touch.ly=e.clientY}}else if(k==='ads'){if(me?.gun.spec.akimbo)touch.ads=down;else if(down)touch.ads=!touch.ads}else if(k==='drop'){if(down)press('left');else release('left')}else if(down)press(k);else release(k)},
    drag:e=>{turn((e.clientX-touch.lx)*.006*flick(e.clientX-touch.lx)*air(e.clientX-touch.lx)*(S.sens||1)*assist(),(e.clientY-touch.ly)*.006*(S.sens||1)*assist());touch.lx=e.clientX;touch.ly=e.clientY}});

  // ---------- the world ----------
  function clear(){
    shutArmoury();
    // Shadow maps and textures made for one match must not pile up over the next.
    for(const root of[scene,vm?.scene])root?.traverse(o=>{o.shadow?.dispose?.();const m=o.material;if(o.isSprite&&m?.map&&o.parent?.type==='Group'){m.map.dispose();m.dispose()}});
    composer?.dispose();composer=null;vm?.dispose();vm=null;
    if(scene){scene.environment?.dispose();for(const d of fx.dispose)d.dispose?.()}
    map?.dispose();map=null;scene=null;actors=[];me=null;match=null;
  }
  function makeWorld(key){
    clear();map=buildArenaMap(key);nav=createNav(map);
    const low=level()==='low';scene=new THREE.Scene();camera=new THREE.PerspectiveCamera(78,1,.08,400);
    const pm=new THREE.PMREMGenerator(renderer);scene.environment=pm.fromEquirectangular(map.env).texture;pm.dispose();scene.background=map.env;scene.environmentIntensity=map.real?.55:.75;scene.backgroundIntensity=map.real?.95:.9;
    scene.fog=new THREE.FogExp2(new THREE.Color(...map.def.sky.hor).multiplyScalar(map.real?1:.55),map.real?.0062:.0045);
    scene.add(map.group);
    const sun=new THREE.DirectionalLight(map.def.sunLight,map.real?map.def.sunPower:3);sun.position.set(...map.def.sky.sun).normalize().multiplyScalar(60);sun.castShadow=true;sun.shadow.mapSize.setScalar(low?2048:4096);
    const e=max(map.X,map.Z)+4;Object.assign(sun.shadow.camera,{left:-e,right:e,top:e,bottom:-e,near:10,far:140});sun.shadow.bias=-.0002;sun.shadow.normalBias=.035;sun.shadow.radius=3;
    scene.add(sun,new THREE.HemisphereLight(map.def.fill,map.real?'#5a4a38':'#241a33',map.real?.32:.75));
    for(const s of map.real?[]:[-1,1]){const p=new THREE.PointLight(s<0?'#1e7bff':'#ff7a1a',90,30,2);p.position.set(s*(map.X-6),4,0);scene.add(p)}
    const disposables=[];
    // Water far below, mirroring the whole map.
    if(map.real){}
    else if(!low){const sea=new Reflector(new THREE.PlaneGeometry(320,320),{textureWidth:512,textureHeight:512,color:'#26324f',clipBias:.003});sea.rotation.x=-PI/2;sea.position.y=-6;const m=sea.material;
      m.uniforms.time={value:0};m.fragmentShader=m.fragmentShader.replace('uniform sampler2D tDiffuse;','uniform sampler2D tDiffuse;uniform float time;').replace('vec4 base = texture2DProj( tDiffuse, vUv );','vec4 q=vUv;q.x+=sin(q.y*.9+time*1.3)*.006*q.w+sin(q.y*3.1-time*2.)*.002*q.w;q.y+=cos(q.x*1.2+time)*.005*q.w;vec4 base=texture2DProj(tDiffuse,q);');
      m.needsUpdate=true;scene.add(sea);map.ticks.push(t=>m.uniforms.time.value=t);disposables.push(sea.getRenderTarget(),m,sea.geometry)}
    else{const sea=new THREE.Mesh(new THREE.PlaneGeometry(320,320),new THREE.MeshStandardMaterial({color:'#101c3c',metalness:.9,roughness:.15}));sea.rotation.x=-PI/2;sea.position.y=-6;scene.add(sea)}
    vm=createViewModel(TEAM[0].color);vm.scene.environment=scene.environment;vm.scene.environmentIntensity=.9;

    class Rush extends Effect{constructor(){super('ArenaRush','uniform float amt;void mainImage(const in vec4 i,const in vec2 uv,out vec4 o){if(amt<.002){o=i;return;}vec2 d=(uv-.5)*amt;vec4 s=i;for(int k=1;k<8;k++)s+=texture2D(inputBuffer,uv-d*float(k)/7.*smoothstep(.1,.7,length(uv-.5)));o=s/8.;}',{uniforms:new Map([['amt',new THREE.Uniform(0)]]),attributes:2})}}
    class Grade extends Effect{constructor(){super('ArenaGrade','uniform float seed;uniform float flash;void mainImage(const in vec4 i,const in vec2 uv,out vec4 o){vec3 c=i.rgb;float l=dot(c,vec3(.3,.59,.11));c=mix(vec3(l),c,1.14);c*=mix(vec3(.94,.98,1.09),vec3(1.06,1.,.93),smoothstep(.15,.8,l));c=mix(c,c*c*(3.-2.*c),.2);c+=(fract(sin(dot(uv,vec2(12.9898,78.233))+seed)*43758.5453)-.5)*.012;o=vec4(c+flash,i.a);}',{uniforms:new Map([['seed',new THREE.Uniform(0)],['flash',new THREE.Uniform(0)]])})}}
    rush=new Rush();const grade=new Grade();
    // The film look for the real maps: deeper blacks, cool shadows, warm highlights.
    class Film extends Effect{constructor(){super('ArenaFilm','void mainImage(const in vec4 i,const in vec2 uv,out vec4 o){vec3 c=i.rgb;float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,1.18);c*=mix(vec3(.9,.98,1.1),vec3(1.09,1.01,.9),smoothstep(.05,.6,l));c=mix(c,c*c*(3.-2.*c),.42);vec2 t=uv-.5;c+=(fract(sin(dot(uv,vec2(12.9898,78.233)))*43758.5453)-.5)*.014;o=vec4(max(c,0.),i.a);}')}}
    composer=new EffectComposer(renderer,{frameBufferType:THREE.HalfFloatType,multisampling:0});
    composer.addPass(new RenderPass(scene,camera));
    ao=null;if(!low){ao=new N8AOPostPass(scene,camera,1,1);Object.assign(ao.configuration,{aoRadius:.9,distanceFalloff:1,intensity:2.6,halfRes:true,transparencyAware:false});ao.configuration.color=new THREE.Color('#070a1e');ao.setQualityMode('Medium');composer.addPass(ao)}
    const wipe=new ClearPass(false,true,false),hands=new RenderPass(vm.scene,vm.camera);hands.clearPass.enabled=false;composer.addPass(wipe);composer.addPass(hands);
    composer.addPass(new EffectPass(camera,rush));
    composer.addPass(new EffectPass(camera,new BloomEffect({mipmapBlur:true,intensity:map.real?.25:.75,luminanceThreshold:.95,luminanceSmoothing:.2,radius:.65}),new ToneMappingEffect({mode:map.real?ToneMappingMode.AGX:ToneMappingMode.NEUTRAL}),map.real?new Film():grade,new VignetteEffect({darkness:.46,offset:.3})));
    composer.addPass(new EffectPass(camera,new SMAAEffect()));
    const passes={wipe,hands};
    fx=makeFx(scene,disposables,vm.flare);fx.passes=passes;fx.grade=grade;sized[0]=sized[1]=0;
  }
  const sized=[0,0];
  const fit=()=>{const w=host.clientWidth,h=host.clientHeight;if(!w||!h||!composer)return;const s=renderer.getSize(new THREE.Vector2());if(sized[0]!==s.x||sized[1]!==s.y){sized[0]=s.x;sized[1]=s.y;composer.setSize(s.x,s.y,false);camera.aspect=s.x/s.y;camera.updateProjectionMatrix()}};

  // What each kind of round looks like in the air.
  const ROUND={shotgun:{speed:90,size:.6},pistol:{speed:95,size:.8,tail:.45,core:.07},smg:{speed:120,size:.65,tail:.8,wide:.7,core:.09},rifle:{speed:140,size:1,tail:1.7,core:.17},marksman:{speed:165,size:1.2,tail:2.8,wide:1.1,core:.24},sniper:{speed:180,size:2,tail:4.5,wide:1.7,core:.36,vapour:26}};
  // ---------- effects ----------
  function makeFx(scene,disposables,flare){
    const dot=(()=>{const c=document.createElement('canvas');c.width=c.height=64;const g=c.getContext('2d'),r=g.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,'#fff');r.addColorStop(.35,'rgba(255,255,255,.6)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,64,64);return new THREE.CanvasTexture(c)})();
    const lamps=[0,1,2].map(()=>{const l=new THREE.PointLight('#fff',0,12,2);l.userData.t=0;scene.add(l);return l});let lamp=0;
    const live=[],wait=[],add=(o,life,tick)=>{scene.add(o);live.push({o,life,max:life,tick})};
    const traceGeo=new THREE.BoxGeometry(1,1,1),holeC=document.createElement('canvas');holeC.width=holeC.height=64;{const g=holeC.getContext('2d'),r=g.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,'rgba(0,0,0,.95)');r.addColorStop(.25,'rgba(15,12,18,.9)');r.addColorStop(.45,'rgba(120,130,160,.35)');r.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=r;g.fillRect(0,0,64,64);g.strokeStyle='rgba(0,0,0,.55)';for(let i=0;i<9;i++){g.beginPath();g.moveTo(32,32);g.lineTo(32+cos(i*2.4)*(14+i*2),32+sin(i*2.4)*(14+i*2));g.stroke()}}
    const holeTex=new THREE.CanvasTexture(holeC),holeGeo=new THREE.PlaneGeometry(.17,.17),holeMat=new THREE.MeshBasicMaterial({map:holeTex,transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2}),holes=[];
    const burst=(x,y,z,color,n,speed,size=.07,grav=9,life=.5)=>{const p=new Float32Array(n*3),v=[],g=new THREE.BufferGeometry();for(let i=0;i<n;i++){p[i*3]=x;p[i*3+1]=y;p[i*3+2]=z;const a=random()*TAU,b=random()*2-1,s=speed*(.3+random()),c=sqrt(1-b*b);v.push(cos(a)*c*s,b*s+speed*.3,sin(a)*c*s)}g.setAttribute('position',new THREE.BufferAttribute(p,3));
      const m=new THREE.PointsMaterial({color:new THREE.Color(color).multiplyScalar(2.4),size,map:dot,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending}),o=new THREE.Points(g,m);o.frustumCulled=false;add(o,life,(e,dt)=>{for(let i=0;i<n;i++){v[i*3+1]-=grav*dt;p[i*3]+=v[i*3]*dt;p[i*3+1]+=v[i*3+1]*dt;p[i*3+2]+=v[i*3+2]*dt}g.attributes.position.needsUpdate=true;m.opacity=e.life/e.max})};
    const puff=(x,y,z,color,size,grow,life,op=.5)=>{const m=new THREE.SpriteMaterial({map:dot,color,transparent:true,depthWrite:false,opacity:op}),o=new THREE.Sprite(m);o.position.set(x,y,z);o.scale.setScalar(size);add(o,life,(e,dt)=>{o.scale.addScalar(grow*dt);o.position.y+=dt*.5;m.opacity=op*e.life/e.max})};
    return{dispose:[dot,holeTex,holeGeo,holeMat,traceGeo,...disposables],burst,puff,
      // One round you can watch: a white-hot slug, a short coloured tail and a glow, flying from muzzle to mark.
      bullet(a,b,color,{speed=140,size=1,tail:long=1.5,wide=1,vapour=0,core=.17}={},arrive){const d=b.clone().sub(a),len=d.length();if(len<.4){arrive?.();return}d.divideScalar(len);const flight=max(.07,len/speed),tail=min(long,len*.5);
        const skin=(c,k,op=1)=>new THREE.MeshBasicMaterial({color:new THREE.Color(c).multiplyScalar(k),transparent:true,opacity:op,blending:THREE.AdditiveBlending,depthWrite:false});
        const slug=new THREE.Mesh(traceGeo,skin('#fff6df',3.4)),trail=new THREE.Mesh(traceGeo,skin(color,2.4,.6)),glow=new THREE.Sprite(new THREE.SpriteMaterial({map:dot,color:new THREE.Color(color).multiplyScalar(2.2),transparent:true,blending:THREE.AdditiveBlending,depthWrite:false}));
        slug.scale.set(.028*size,.028*size,core);trail.scale.set(.012*wide,.012*wide,.001);glow.scale.setScalar(.14*size);
        // The heavy rifle leaves a trail of vapour hanging where its round passed.
        for(let i=1,n=min(vapour,floor(len*.9));i<=n;i++){const p=a.clone().addScaledVector(d,len*i/(n+1));puff(p.x,p.y,p.z,'#bfe0ff',.07,.42,.55+random()*.25,.3)}
        const place=e=>{const far=min(len,(1-max(0,e.life-.02)/flight)*len),back=min(tail,far);slug.position.copy(a).addScaledVector(d,far);slug.lookAt(b);glow.position.copy(slug.position);trail.position.copy(a).addScaledVector(d,far-back/2);trail.lookAt(b);trail.scale.z=max(.001,back);slug.visible=glow.visible=trail.visible=true};
        slug.visible=glow.visible=trail.visible=false;slug.position.copy(a);add(slug,flight+.02,place);add(trail,flight+.02);add(glow,flight+.02);if(arrive)wait.push({t:flight,arrive})},
      hole(p,n){const o=new THREE.Mesh(holeGeo,holeMat);o.position.copy(p).addScaledVector(n,.008);o.lookAt(p.clone().add(n));o.rotateZ(random()*TAU);scene.add(o);holes.push(o);if(holes.length>80)scene.remove(holes.shift())},
      flash(p){const s=new THREE.Sprite(new THREE.SpriteMaterial({map:flare,color:new THREE.Color(3,2.2,1.4),transparent:true,depthWrite:false,blending:THREE.AdditiveBlending}));s.position.copy(p);s.scale.setScalar(.55);s.material.rotation=random()*6;add(s,.05)},
      boom(x,y,z,r,color){burst(x,y+.3,z,color,90,r*1.6,.22,7,.7);burst(x,y+.3,z,'#fff1c0',40,r*2.4,.1,14,.5);for(let i=0;i<9;i++)puff(x+(random()-.5)*r*.6,y+.4+random(),z+(random()-.5)*r*.6,'#2b2f45',1.2,2.2,1.4+random(),.55);
        const m=new THREE.MeshBasicMaterial({color:new THREE.Color(color).multiplyScalar(2),transparent:true,blending:THREE.AdditiveBlending,depthWrite:false}),o=new THREE.Mesh(new THREE.SphereGeometry(1,24,16),m);o.position.set(x,y+.4,z);add(o,.28,e=>{const k=1-e.life/e.max;o.scale.setScalar(.4+k*r*.8);m.opacity=(1-k)*.8});
        const l=lamps[lamp++%lamps.length];l.color.set(color);l.distance=r*4;l.position.set(x,y+1.4,z);l.userData.t=.25},
      strike(x,y,z){const m=new THREE.MeshBasicMaterial({color:new THREE.Color('#46b4ff').multiplyScalar(2.6),transparent:true,blending:THREE.AdditiveBlending,depthWrite:false}),o=new THREE.Mesh(new THREE.CylinderGeometry(.5,.5,40,16,1,true),m);o.position.set(x,y+20,z);add(o,.6,e=>{m.opacity=e.life/e.max;o.scale.x=o.scale.z=.3+e.life/e.max})},
      tick(dt){for(const l of lamps){l.userData.t=max(0,l.userData.t-dt);l.intensity=1200*l.userData.t}for(let i=wait.length-1;i>=0;i--)if((wait[i].t-=dt)<=0)wait.splice(i,1)[0].arrive();for(let i=live.length-1;i>=0;i--){const e=live[i];e.life-=dt;if(e.life<=0){scene.remove(e.o);e.o.geometry&&e.o.geometry!==traceGeo&&e.o.geometry.dispose?.();e.o.material?.dispose?.();live.splice(i,1)}else e.tick?.(e,dt)}}};
  }

  // ---------- people ----------
  const tag=(text,color)=>{const c=document.createElement('canvas');c.width=256;c.height=64;const g=c.getContext('2d');g.font='400 30px "Anton SO",system-ui';g.textAlign='center';g.textBaseline='middle';g.lineWidth=7;g.strokeStyle='rgba(4,6,18,.85)';g.strokeText(text,128,34);g.fillStyle=color;g.fillText(text,128,34);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;
    const s=new THREE.Sprite(new THREE.SpriteMaterial({map:t,transparent:true,depthWrite:false,toneMapped:false}));s.scale.set(1.5,.375,1);return s};
  const myCard=()=>({name:S.tag?.trim()||'You',level:levelOf(S.xp).level,emblem:S.emblem||'reel',card:S.card||'strip',color:TEAM[0].color});
  // Bots get a card their level could really have unlocked.
  function botCard(name,team){const level=1+floor(random()*40),open=set=>{const l=Object.keys(set).filter(k=>set[k].lvl<=level);return l[floor(random()*l.length)]};return{name,level,emblem:open(EMBLEMS),card:open(CARDS),color:TEAM[team].color}}
  function makeActor(name,team,toyIndex,you){
    const g=new THREE.Group(),toy=makeToy(toys[toyIndex],toyIndex,you?10:3),k=TALL/TOYS[toyIndex].height;toy.scale*=k;toy.hip*=toy.rig?k:1;toy.root.scale.setScalar(toy.scale);g.add(toy.root);scene.add(g);
    // Smack Ops fields real soldiers in place of the cast.
    let soldier=null;if(smack){const names=Object.keys(SKINS);soldier=makeSoldier('bot',you?(S.skin||'wraith'):team===0?'nightops':(toyIndex%2?'desert':'woodland'));if(soldier){g.remove(toy.root);toy.root=soldier.root;g.add(soldier.root)}}
    const color=TEAM[team].color,ring=new THREE.Mesh(new THREE.TorusGeometry(.5,.035,8,40),new THREE.MeshBasicMaterial({color:new THREE.Color(color).multiplyScalar(2.6)}));ring.rotation.x=-PI/2;ring.position.y=.04;g.add(ring);
    // A team coloured battle harness, so friend and foe read at a glance.
    const harness=new THREE.Mesh(new THREE.TorusGeometry(.27,.045,10,32),new THREE.MeshStandardMaterial({color,emissive:color,emissiveIntensity:1.5,roughness:.4,metalness:.5}));harness.rotation.x=PI/2;harness.position.y=.86;harness.scale.set(1.1,.85,1);if(!soldier)g.add(harness);
    let label=null;if(!you){label=tag(name,team===0?'#8cc4ff':'#ffb072');label.position.y=TALL+.42;label.visible=team===0;g.add(label)}
    const holder=new THREE.Group();g.add(holder);
    return{name,team,you,net:null,stance:'',to:null,life:0,g,toy,soldier,ring,label,holder,x:0,y:0,z:0,vx:0,vy:0,vz:0,yaw:0,pitch:0,grounded:true,alive:true,hp:100,safe:0,respawn:0,height:TALL,phase:0,air:0,poseK:1,die:0,firedAt:-9,hurtAt:-9,by:null,helpers:new Map(),streak:0,lastKill:-9,multi:0,nemesis:null,
      stats:{score:0,kills:0,deaths:0,assists:0,heads:0},ai:{target:null,seen:0,scan:random()*.2,path:[],repath:0,strafe:1,strafeT:0,burst:0,check:1,was:null,last:null,lastT:0,errX:0,errY:0},want:{mx:0,mz:0,fire:false},jumpBuf:0,launched:false,gun:null,guns:[],ads:0,cool:0,reload:0,bolt:0,swapT:0};
  }
  function arm(a,key,camo='stock',spare,att=[]){
    const spec=specFor(key,att),model=makeGun(key);model.camo(camo);model.attach(att);
    return{key,spec,model,att,camo,ammo:spec.mag,spare:spare??spec.spare};
  }
  function equip(a,i){
    const g=a.guns[i];if(!g)return;a.gun=g;a.slot=i;cancelReload(a);a.reload=0;a.bolt=0;a.holder.clear();
    // Held at the chest, pointing where they look.
    a.holder.add(g.model.root);
    if(a===me){vm.hold(makeViewGun(g),twin(g));}
  }
  // The copy in your own hands is separate from the one the world sees.
  const viewGuns=new Map(),twins=new Map();
  const twin=g=>{if(!g.spec.akimbo)return null;if(!twins.has(g)){const m=makeGun(g.key);m.camo(g.camo);m.attach(g.att);twins.set(g,m)}return twins.get(g)};
  function makeViewGun(g){if(!viewGuns.has(g)){const m=makeGun(g.key);m.camo(g.camo);m.attach(g.att);viewGuns.set(g,m)}return viewGuns.get(g)}

  const knives=new Map();
  function myKnife(){const key=S.knife;if(!KNIVES[key])return null;if(!knives.has(key))knives.set(key,makeGun(key));const m=knives.get(key),camo=camoFor(key,S.kcamo[key]||'stock');if(m.painted!==camo){m.painted=camo;m.camo(camo)}return m}
  // Holding the inspect button shows the knife off for as long as you hold it; letting go finishes the move.
  function inspectKnife(){if(!me.alive||me.melee>0||!KNIVES[S.knife])return false;me.flip=me.flip||.001;me.flipping=true;return true}
  const camoFor=(g,k=S.camo[g]||'stock')=>unlocked(S,g,k)?k:'stock';
  const fill=g=>{g.ammo=g.spec.mag;g.spare=g.key==='premiere'?12:g.spec.spare};
  // Hand a fighter the class: two guns, their equipment and perks.
  const has=(a,k)=>a.perks?.includes(k);
  function giveClass(a,c){
    const primary=arm(a,c.gun,c.camo,undefined,c.att),sid=c.second||'pistol',second=arm(a,sid,c.pcamo,undefined,base(sid)==='pistol'?(c.kit==='knife'?['tknife']:c.kit==='akimbo'?['akimbo']:[]):[]);if(c.gun==='premiere')primary.spare=12;
    a.guns=[primary,second];a.premiere=false;a.cls=c.gun;a.perks=[...c.perks];a.lethal=c.lethal;a.tac=c.tac;a.nades=COUNT[c.lethal];a.tacs=COUNT[c.tac];
    if(a===me){me.scope=c.scope;moves.m.tacMax=has(me,'longtake')?TAC*2:TAC;moves.m.tacLeft=moves.m.tacMax}
  }
  const myClass=()=>{const c=S.classes[S.slot];if(!usable(S,c))applyClass(S,0);const k=S.classes[S.slot];return{...k,att:fitted(S,k.gun,k.att),camo:camoFor(k.gun,k.camo),pcamo:camoFor(k.second||'pistol',k.pcamo)}};
  // The 3D armoury behind the class menu.
  let armoury=null;
  const loadout=createLoadout(hud.menu,sfx);
  const openArmoury=()=>{armoury||(armoury=createArmoury(renderer,map?.env||Object.values(realKit().sky)[0]?.tex,{low:level()==='low',camoFor,locked:k=>!canPlay(S,k)}))};
  const shutArmoury=()=>{armoury?.dispose();armoury=null};
  let shut=null;
  function chooseClass(title,back,action){
    openArmoury();hud.playing(false);shut=back;
    loadout.show(S,{title,action,who:callsign(who()),back,deploy:pickClass,changed:c=>{save(S);armoury?.recamo({gun:c.gun,list:c.att,preview:c.preview,previewGun:c.previewGun})}});
  }
  // Open Create a Class from anywhere in the Arena.
  function openLoadout(){
    if(!ready&&state!=='lobby')return;
    if(state==='lobby'){if(!map&&!smack)return;chooseClass('Create a Class',()=>{shutArmoury();toLobby()},'Use this class');return}
    if(state!=='play')return;
    if(!paused){paused=true;keys.clear();me.mouseFire=me.mouseAds=false;unlock()}
    chooseClass('Create a Class',backToMatch,me.alive&&!match.count?'Use from next life':'Use this class');
  }
  function backToMatch(){shutArmoury();paused=false;hud.hideMenu();hud.playing(true);lock()}
  // Choosing at the start begins the match; choosing later waits for your next life.
  function pickClass(i){
    if(typeof i==='string')i=S.classes.findIndex(c=>c.gun===i);
    if(!applyClass(S,i))return;save(S);const c=S.classes[i];sfx.ui();
    if(state==='lobby'){shutArmoury();toLobby();return}
    if(state==='pick'){shutArmoury();giveClass(me,myClass());equip(me,0);begin();return}
    if(state!=='play')return;
    if(match.count>0){giveClass(me,myClass());equip(me,0)}else me.nextClass=true;
    if(paused)backToMatch();
    hud.say(c.name,me.nextClass&&me.alive?'From your next life':GUNS[c.gun].name,'#46b4ff');
  }
  function begin(){hud.hideMenu();hud.playing(true);state='play';match.count=match.practice?0:5;setTimeout(()=>online.begun(),0);match.shown=0;sfx.preload();if(match.practice){hud.range(MOVES,match.done);hud.say('Practice Range','Pull each move off to tick it','#35ffb0');lock();return}hud.say('Team deathmatch',MAPS[S.map].name+'. First team to '+GOAL+' kills.','#46b4ff');lock()}
  // 5, 4, 3, 2, 1: you can look around, but nobody moves or shoots until it ends.
  function countdown(dt){
    const n=Math.ceil(match.count);if(n!==match.shown){match.shown=n;hud.count(n);sfx.count()}
    match.count-=dt;if(match.count<=0){match.count=0;hud.count('GO');sfx.count(true);sfx.announce('Go go go');sfx.boom(.5);sfx.medal();view.shake=.2}}
  function spawn(a,first){
    const list=map.spawns[a.team],foes=actors.filter(o=>o.team!==a.team&&o.alive);
    let best=list[floor(random()*list.length)],far=-1;
    if(!first)for(const s of list){const d=min(40,...foes.map(o=>hypot(o.x-s.x,o.z-s.z)))+random()*6;if(d>far){far=d;best=s}}else best=list[actors.filter(o=>o.team===a.team).indexOf(a)%list.length];
    Object.assign(a,{x:best.x,y:0,z:best.z,vx:0,vy:0,vz:0,yaw:best.yaw,pitch:0,alive:true,hp:100,slow:0,burn:0,flame:null,windup:null,flourish:null,reverse:0,inspect:0,zoom:false,xDown:null,seq:null,chain:[],throwT:0,melee:0,flip:0,flipHold:null,swapT:0,swapTo:null,safe:first?0:1.6,die:0,grounded:true,launched:false,ads:0,cool:0,by:null,nades:COUNT[a.lethal]??2,tacs:COUNT[a.tac]??2,airSpin:0,offHigh:false,blind:0,sprintOut:0,loaded:false,nadeT:6+random()*18,breath:1});a.helpers.clear();a.g.visible=true;a.g.rotation.set(0,best.yaw+PI,0);a.toy.root.rotation.set(0,0,0);
    for(const g of a.guns)fill(g);
    if(a.mark){Object.assign(a,{x:a.mark.x,y:a.mark.y,z:a.mark.z,yaw:a.mark.yaw});a.mark=null}
    if(a===me){if(a.nextClass){giveClass(a,myClass());a.nextClass=null}match.cam=null}
    if(a.premiere){a.guns.splice(2);a.premiere=false}equip(a,0);if(a===me&&!first)sfx.respawn();if(a===me&&moves.m.tacMax)moves.m.tacLeft=moves.m.tacMax;Object.assign(a.ai,{target:null,path:[],seen:0,lastT:0,was:null});
    if(a===me){moves.stand();view.recoil=0;hud.dead(null);vm.S.lower=0}
    online.spawned(a);
  }

  // ---------- moving ----------
  const blocked=(x,z,r,y,h)=>{for(const b of map.boxes)if(x>b.x0-r&&x<b.x1+r&&z>b.z0-r&&z<b.z1+r&&b.y1>y+STEP&&b.y0<y+h)return true;return false};
  const under=(x,y,z)=>{let top=map.ground(x,z)?0:-40;const r=RAD*.6;for(const b of map.boxes)if(x>b.x0-r&&x<b.x1+r&&z>b.z0-r&&z<b.z1+r&&b.y1<=y+STEP&&b.y1>top&&b.y1>0)top=b.y1;return{top}};
  const roof=(x,y,z,h)=>map.boxes.some(b=>x>b.x0-RAD*.6&&x<b.x1+RAD*.6&&z>b.z0-RAD*.6&&z<b.z1+RAD*.6&&b.y0>=y+h*.6&&b.y0<y+h);
  function move(a,wx,wz,rate,dt,h,held){
    a.vx=damp(a.vx,wx,rate,dt);a.vz=damp(a.vz,wz,rate,dt);
    const far=hypot(a.vx,a.vz)*dt,bits=max(1,Math.ceil(far/.25));const stuck=blocked(a.x,a.z,RAD,a.y,h);
    for(let i=0;i<bits;i++){const nx=max(-map.X+RAD,min(map.X-RAD,a.x+a.vx*dt/bits)),nz=max(-map.Z+RAD,min(map.Z-RAD,a.z+a.vz*dt/bits));if(stuck||!blocked(nx,a.z,RAD,a.y,h))a.x=nx;else a.vx*=.4;if(stuck||!blocked(a.x,nz,RAD,a.y,h))a.z=nz;else a.vz*=.4}
    a.vy-=(a.vy<0?OPEN.gravity[1]:held||a.launched?OPEN.gravity[0]:OPEN.gravity[2])*dt;a.vy=max(a.vy,-30);
    if(a.vy>0&&roof(a.x,a.y,a.z,h))a.vy=0;
    const was=a.grounded,fall=a.vy;a.y+=a.vy*dt;const floorY=under(a.x,a.y-a.vy*dt,a.z).top;
    if(a.y<=floorY&&a.vy<=0&&floorY>-30){a.y=floorY;a.vy=0;a.grounded=true;a.launched=false;if(!was){a.landedAt=clock;a.fell=-fall}}
    else if(was&&a.vy<=0&&a.y-floorY<.42&&floorY>-30){a.y=floorY;a.vy=0}
    else a.grounded=false;
    for(const p of map.pads)if(a.vy<=.1&&abs(a.y-p.y)<.35&&hypot(a.x-p.x,a.z-p.z)<p.r){a.vy=p.vy;a.vx=p.vx||a.vx*1.1;a.vz=p.vz||a.vz*1.1;a.grounded=false;a.launched=true;a.offHigh=true;a.padAt=clock;fx.burst(p.x,p.y+.3,p.z,'#46b4ff',24,4,.09,4,.5);if(a===me){sfx.pad();view.shake=.25}}
    if(a.y<-12)damage(a,999,a.by||a,{gun:'the drop'});
  }

  // ---------- fighting ----------
  const eyeOf=a=>[a.x,a.y+(a.you?TALL*moves.m.eye:1.55),a.z];
  const heightOf=a=>a.you?TALL*moves.m.body:TALL*.94*(a.stance==='crouch'||a.stance==='slide'?.7:a.stance==='prone'||a.stance==='dive'?.35:1);
  function trace(o,d,limit=200){let t=limit,hit=null;for(const b of map.boxes){const r=rayBox(o,d,b);if(r&&r.t<t){t=r.t;hit={...r,box:b}}}
    // The floor stops bullets too.
    if(d[1]<-1e-4){const f=-o[1]/d[1];if(f>0&&f<t&&map.ground(o[0]+d[0]*f,o[2]+d[2]*f)){t=f;hit={t:f,face:1,sign:1}}}return{t,hit}}
  function bodies(o,d,from,limit){const out=[];for(const a of actors){if(a===from||!a.alive||a.team===from.team||a.safe>0)continue;const h=heightOf(a),headY=a.y+h*.84,head=raySphere(o,d,a.x,headY,a.z,.25);
      let t=head,isHead=head!=null;const body=rayBox(o,d,{x0:a.x-.31,x1:a.x+.31,y0:a.y,y1:a.y+h*.72,z0:a.z-.31,z1:a.z+.31});if(body&&(t==null||body.t<t)){t=body.t;isHead=false}if(t!=null&&t<limit)out.push({a,t,head:isHead})}return out.sort((p,q)=>p.t-q.t)}
  const sees=(eye,o)=>{const tx=o.x-eye[0],ty=o.y+heightOf(o)*.7-eye[1],tz=o.z-eye[2],d=hypot(tx,ty,tz),dir=[tx/d,ty/d,tz/d];for(const s of match.smokes){const t=raySphere(eye,dir,s.x,s.y,s.z,s.r);if(t!=null&&t<d)return false}for(const b of map.boxes){const r=rayBox(eye,dir,b);if(r&&r.t<d)return false}return true};

  const PIERCE={shotgun:.15,pistol:.28,smg:.28,assault:.5,marksman:.65,sniper:.95};
  const exitOf=(o,d,b)=>{let t=1e9;[['x0','x1'],['y0','y1'],['z0','z1']].forEach(([lo,hi],i)=>{if(abs(d[i])>1e-8)t=min(t,(b[d[i]>0?hi:lo]-o[i])/d[i])});return t};
  function shoot(a,origin,dir,info){
    const g=a.gun,spec=g.spec,d=[dir.x,dir.y,dir.z],w=trace(origin,d);let list=bodies(origin,d,a,w.t),wall=null,stop=w.t;
    // Thin cover does not stop a bullet; it takes the sting out of it.
    if(w.hit?.box){const out=exitOf(origin,d,w.hit.box),thick=out-w.t;if(thick<=((PIERCE[base(g.key)]||0)*(spec.pierce||1))){const from=origin.map((v,i)=>v+d[i]*(out+.02)),next=trace(from,d);wall={at:w.t,face:w.hit,point:V(...origin).addScaledVector(dir,w.t)};stop=out+.02+next.t;list=[...list,...bodies(origin,d,a,stop).filter(h=>h.t>out)]}}
    const muzzle=a===me&&!view.third?V(...origin).addScaledVector(dir,.7).add(V(.12*cos(a.yaw)*(1-a.ads),-.12*(1-a.ads*.8),-.12*sin(a.yaw)*(1-a.ads))):a.holder.localToWorld(V(0,0,.7));
    let end=V(...origin).addScaledVector(dir,stop),kills=0;
    // Your own casing hits the floor; someone else's round cracks past your head or chips the wall.
    if(a===me){if(g.key!=='premiere')sfx.shell()}else if(me?.alive){const e=eyeOf(me),to=[e[0]-origin[0],e[1]-origin[1],e[2]-origin[2]],along=to[0]*d[0]+to[1]*d[1]+to[2]*d[2];if(along>3&&along<stop&&hypot(to[0]-d[0]*along,to[1]-d[1]*along,to[2]-d[2]*along)<1.7)sfx.whiz()}
    if(w.hit&&!list.length){const far=hypot(end.x-me.x,end.z-me.z);if(far<22)sfx.impact(1-far/26)}
    const victims=base(g.key)==='sniper'?list.slice(0,2):list.slice(0,1),sparks=[];
    for(const h of victims){const t=h.t,far=max(0,min(1,(t-14)/26)),dmg=(spec.dmg[0]+(spec.dmg[1]-spec.dmg[0])*far)*(h.head?spec.head:1)*(a.you||a.net!=null?1:M.skill.hurt)*(wall&&h.t>wall.at?.6:1);
      const at=V(...origin).addScaledVector(dir,t);sparks.push(()=>fx.burst(at.x,at.y,at.z,h.head?'#ffd23f':'#ff5a4d',h.head?26:14,3,.07,8,.4));
      if(damage(h.a,dmg,a,{head:h.head,dist:t,gun:spec.name,key:g.key,collateral:kills>0,wallbang:!!wall&&t>wall.at,...info}))kills++;
      else if(spec.burn&&h.a.alive)h.a.flame={n:3,t:.5,by:a,gun:spec.name,key:g.key}}
    if(wall){const p=wall.point;sparks.push(()=>{fx.burst(p.x,p.y,p.z,'#ffca7a',10,3,.045,10,.3);fx.puff(p.x,p.y,p.z,'#8890b0',.14,1.2,.45,.4)})}
    if(!victims.length&&w.hit&&!wall){const n=V(w.hit.face===0?w.hit.sign:0,w.hit.face===1?w.hit.sign:0,w.hit.face===2?w.hit.sign:0);const e=end;sparks.push(()=>{fx.hole(e,n);fx.burst(e.x,e.y,e.z,'#ffca7a',8,2.6,.045,10,.3);fx.puff(e.x,e.y,e.z,'#8890b0',.12,1.1,.45,.35)})}
    else if(victims.length&&base(g.key)!=='sniper')end=V(...origin).addScaledVector(dir,victims[0].t);
    const land=()=>{for(const f of sparks)f()},to=end.clone();
    if(g.key==='premiere')fx.bullet(muzzle,to,'#ff7a1a',{speed:70,size:3},()=>{land();explode(to,spec.blast,130,a,spec.name,'#ff7a1a',g.key)});
    else fx.bullet(muzzle,to,a.team===0?'#8fd0ff':'#ffb060',ROUND[spec.sound],land);
    if(!spec.quiet&&!(a===me&&!view.third))fx.flash(muzzle);
  }
  // A shotgun blast: eight pellets, counted up for each body so a clean kill is one kill.
  function blast(a,origin,dir,info){
    const spec=a.gun.spec,hits=new Map(),muzzle=a===me&&!view.third&&!camLive()?V(...origin).addScaledVector(dir,.7).add(V(.12*cos(a.yaw)*(1-a.ads),-.12,-.12*sin(a.yaw)*(1-a.ads))):a.holder.localToWorld(V(0,0,.7));
    const cone=spec.ads+(spec.hip-spec.ads)*(1-a.ads);
    for(let i=0;i<spec.pellets;i++){const d=dir.clone().add(V((random()-.5)*cone*2,(random()-.5)*cone*2,(random()-.5)*cone*2)).normalize(),dd=[d.x,d.y,d.z],w=trace(origin,dd),h=bodies(origin,dd,a,w.t)[0],t=h?h.t:min(w.t,40),end=V(...origin).addScaledVector(d,t);
      if(h){const far=max(0,min(1,(t-5)/12)),c=hits.get(h.a)||{dmg:0,head:false,t};c.dmg+=(spec.dmg[0]+(spec.dmg[1]-spec.dmg[0])*far)*(h.head?spec.head:1)*(a.you||a.net!=null?1:M.skill.hurt);c.head=c.head||h.head;hits.set(h.a,c)}
      fx.bullet(muzzle,end,'#ffb060',{speed:90,size:.6,tail:.6,wide:.6,core:.06},()=>{fx.burst(end.x,end.y,end.z,h?'#ff5a4d':'#ffca7a',h?8:4,2.5,.05,9,.3)})}
    for(const[v,c]of hits)damage(v,c.dmg,a,{head:c.head,dist:c.t,gun:spec.name,key:a.gun.key,...info});
    if(!(a===me&&!view.third))fx.flash(muzzle);
  }
  function explode(p,radius,power,by,gun,color='#ffb347',key){
    fx.boom(p.x,p.y,p.z,radius,color);const d=me?hypot(me.x-p.x,me.z-p.z):30;sfx.boom(max(.15,1-d/45));view.shake=max(view.shake,max(0,.7-d/20));
    for(const a of actors){if(!a.alive||a.safe>0||(a.team===by.team&&a!==by))continue;const r=hypot(a.x-p.x,a.y+1-p.y,a.z-p.z);if(r>radius)continue;const s=V(a.x-p.x,a.y+1-p.y,a.z-p.z).normalize();const w=trace([p.x,p.y+.15,p.z],[s.x,s.y,s.z],r);if(w.t<r-.5)continue;damage(a,power*(1-r/radius*.6)*(a===by?.4:1),by,{gun,key,blast:true,dist:hypot(by.x-a.x,by.z-a.z)})}
  }
  // 360 or 720 if you jumped off something (a ledge, a roof, a launch pad), span that far and are still in the air, or only just down.
  function trickSpin(){if(!me.offHigh||(me.grounded&&clock-(me.landedAt||0)>.25))return 0;const turns=abs(me.airSpin||0)/TAU;return turns>=3.9?1440:turns>=2.9?1080:turns>=1.9?720:turns>=.92?360:0}
  function damage(a,amount,by,info={}){
    if(!a.alive||state!=='play'||match.ending>0)return false;
    // Online, the host alone takes health off. A guest says what they hit; the host's copy of a friend's grenade counts for nothing.
    if(online.role==='guest'){if(a!==me&&by===me){hud.hit(info.head,false);info.head?sfx.head():sfx.hit()}if(a===me?by===me||info.gun==='the drop':true)online.claim(a,amount,by,info,clock);return false}
    if(by.net!=null&&by!==a&&!info.claim)return false;
    if(a!==by)online.hurt(a,by);
    const full=a.hp>=100;if(info.blast&&has(a,'screen'))amount*=.45;
    a.hp-=amount;a.hurtAt=clock;a.by=by;if(by!==a){a.helpers.set(by,(a.helpers.get(by)||0)+amount);a.ai.target=a.ai.target||by;a.ai.last={x:by.x,z:by.z};a.ai.lastT=3}
    const dead=a.hp<=0;
    if(by===me&&a!==me){hud.hit(info.head,dead);if(!dead){info.head?sfx.head():sfx.hit()}}
    if(a===me&&by!==me){const ang=atan2(by.x-me.x,by.z-me.z),mine=atan2(-sin(me.yaw),-cos(me.yaw));hud.from(mine-ang);sfx.hurt();view.shake=max(view.shake,.16);pad?.rumble?.(.5,.3,120)}
    if(dead){if(by===me&&a!==me&&info.spin&&full&&!info.blast){sfx.trick();hud.trick(info.spin);view.shake=.5;pad?.rumble?.(1,1,420)}else info.spin=0;kill(a,by,info)}return dead;
  }
  // XP is banked as it is earned, and a level up is announced.
  const earn=n=>{const was=levelOf(S.xp).level;S.xp+=n;match.xp+=n;const now=levelOf(S.xp).level;if(now>was){sfx.medal();const spec=was<SPECIALIST_LEVEL&&now>=SPECIALIST_LEVEL;hud.say('Level '+now,spec?'Specialist class unlocked':'Keep it up',spec?'#ff7a1a':'#46b4ff');if(spec)match.unlocks.push('Specialist class')}};
  const xp=(text,n,kind)=>{me.stats.score+=n;earn(n);hud.pop(text,n,kind);save(S)};
  function kill(v,by,info){
    online.killed(v,by,info);
    v.alive=false;v.hp=0;v.die=.001;v.respawn=3.2;v.stats.deaths++;const self=by===v||by.team===v.team;
    fx.burst(v.x,v.y+1,v.z,TEAM[v.team].color,46,4.5,.11,6,.9);fx.puff(v.x,v.y+1,v.z,TEAM[v.team].color,.6,3,.5,.6);
    if(match.last&&!(by===me&&info.spin&&!self)){if(by===me&&!self)hud.say('Trick shot it','Only a trick shot ends this one','#ff7a1a')}
    else if(!self){score[by.team]++;by.stats.kills++;by.streak++;if(info.head)by.stats.heads++}else if(!match.last)score[1-v.team]++;
    for(const[h,d]of v.helpers)if(h!==by&&h!==v&&d>30){h.stats.assists++;if(h===me)xp('Assist',25);else h.stats.score+=25}
    hud.feed(self?v:by,v,self?info.gun||'fell':info.gun||'',info.head);
    if(!self&&by!==me){by.stats.score+=info.head?150:100;by.multi=clock-by.lastKill<4?by.multi+1:1;by.lastKill=clock}
    if(by===me&&!self){
      const blink=info.ads!=null;sfx.kill();if(vm?.gun){vm.gun.level?.(me.streak);vm.gun.heat?.(1.6)}if(info.head)sfx.head();
      xp('Kill',100);const medals=[];if(info.head)medals.push(['Headshot',50]);
      if(base(info.key)==='sniper'){if(info.ads<.2)medals.push(['No scope',100]);else if(info.quick)medals.push(['Quickscope',75])}
      if(info.spin)medals.push([info.spin+' trick shot',info.spin>=1440?750:info.spin>=1080?500:info.spin>=720?300:150]);if(info.air)medals.push([info.pad?'Pad shot':'Mid-air',50]);if(info.slide)medals.push(['Slide kill',25]);if(info.dist>30&&blink)medals.push(['Longshot',50]);if(info.collateral)medals.push(['Collateral',100]);if(info.wallbang)medals.push(['Wallbang',50]);
      if(has(me,'unit')){for(const w of me.guns)w.spare=min(w.spec.spare,w.spare+w.spec.mag);me.nades=min(2,me.nades+1);me.tacs=min(2,me.tacs+1)}
      if(!match.first){match.first=true;medals.push(['First blood',50]);sfx.announce('First blood')}
      me.multi=clock-me.lastKill<4?me.multi+1:1;me.lastKill=clock;if(me.multi>1){const call=['','','Double kill','Triple kill','Fury kill','Frenzy kill'][min(5,me.multi)];medals.push([call,me.multi*25]);sfx.announce(call)}
      if(me.nemesis===v){medals.push(['Payback',50]);me.nemesis=null}
      for(const[n,p]of medals){xp(n,p,p>=75?'big':'');if(n==='Headshot')match.heads++}if(medals.length)sfx.medal();match.kills++;
      // Every kill counts towards that gun's camos and level, and anything newly open is announced.
      if(info.key&&weapon(info.key)){const key=info.key,open=()=>new Set(CAMOS.filter(c=>unlocked(S,key,c.key)).map(c=>c.key)),before=open(),lvl=gunLevel(S,key),p=stats(S,key);
        S.kills[key]=(S.kills[key]||0)+1;if(info.head)p.heads++;if((info.dist||0)>(LONGSHOT[key]||30))p.longs++;if(info.spin)S.tricks=(S.tricks||0)+1;
        match.life=match.life||{};if((match.life[key]=(match.life[key]||0)+1)===STREAK){p.streaks++;match.life[key]=0}
        const worn=me.guns.find(g=>g.key===key)?.camo;if(worn&&worn!=='stock')p.worn[worn]=(p.worn[worn]||0)+1;
        save(S);
        const got=[...open()].filter(c=>!before.has(c)).map(c=>CAMOS.find(x=>x.key===c))[0];
        if(got){match.unlocks.push(weapon(key).name+': '+got.name);hud.say('Camo unlocked',got.name+' for the '+weapon(key).name,got.b);sfx.medal()}
        else if(GUNS[key]&&gunLevel(S,key)>lvl){const a=ATTACH.find(x=>x.level===gunLevel(S,key));if(a){match.unlocks.push(weapon(key).name+' level '+a.level+': '+a.name);hud.say(weapon(key).name+' level '+a.level,a.name+' unlocked','#46b4ff')}}}
      if(me.streak===3){me.uav=22;sfx.announce('U A V online');hud.say('UAV online','Enemies show on your map','#46b4ff');sfx.medal()}
      if(me.streak===5){if(me.cls==='premiere'){me.guns[0].spare+=8;hud.say('Resupply','Eight more rounds.','#ff7a1a')}else{const g=arm(me,'premiere','stock',0);g.camo='stock';me.guns[2]=g;me.premiere=true;equip(me,2);hud.say(smack?'Rocket launcher':'The Premiere','Four rounds. Make them count.','#ff7a1a')}sfx.medal()}
      if(me.streak===7){match.strike=1.6;sfx.announce('Air strike incoming');hud.say(smack?'Air strike incoming':'Reshoot incoming','Air strike on every enemy','#46b4ff');sfx.medal()}
    }
    if(by===me&&v!==me){const done=(me.chain||[]).filter(c=>clock-c.at<5);if(done.length){xp([...new Set(done.map(c=>moveName(c.key)))].join(' + '),25*done.length);me.chain=[]}
      // A trick shot plays straight back, then the match carries on.
      if(info.spin&&!online.role){const c=makeCam(me,v,info,1.7,'trick');if(c)match.cam=c}}
    if(v===me){sfx.die();match.life={};cancelReload(me);me.windup=null;if(!self){if(!match.cam?.freeze)match.cam=makeCam(by,me,info,.9);me.respawn=match.cam?4.4:3.2}me.nemesis=by===me?null:by;me.streak=0;me.uav=0;vm?.gun?.level?.(0);match.killer={by:self?'Yourself':by.name,gun:info.gun||'',card:self?null:by.pc};moves.stand();vm.S.lower=1;touch.fire=false}else v.streak=0;
    if(!match.practice&&(score[0]>=GOAL||score[1]>=GOAL)){
      // The last kill is played back before the final screen.
      if(!(match.ending>0)){match.cam=self?null:makeCam(by,v,info,info.spin?1.9:.9,'final');match.ending=match.cam?.6:1}}
  }

  // ---------- you ----------
  function turn(dx,dy){if(state!=='play'||paused||!me)return;const k=(me.slow>0?.55:1)*1+(camera.fov/78*1.1-1)*min(1,me.ads);me.yaw-=dx*k;me.pitch=max(-1.45,min(1.45,me.pitch-dy*k));lastLook[0]+=dx*400;lastLook[1]+=dy*400;if(!me.grounded)me.airSpin=(me.airSpin||0)+dx*k}
  const DRAW={shotgun:.28,pistol:.15,smg:.2,assault:.26,marksman:.32,sniper:.4,premiere:.38},OUT={shotgun:.18,pistol:.1,smg:.12,assault:.18,marksman:.24,sniper:.3,premiere:.3};
  const cancelReload=a=>{if(!a.reload)return;a.reload=0;a.loaded=false;if(a===me){a.stopReload?.();a.stopReload=null}};
  // An empty gun takes longer: the bolt or slide has to be pulled.
  function reload(a){const g=a.gun;if(a.reload>0||a.swapT>0||g.ammo>=g.spec.mag||g.spare<=0)return;
    a.empty=g.ammo===0;a.reloadDur=g.spec.reload*(a.empty?1.32:1)*(has(a,'quick')?.8:1);a.reload=.001;a.loaded=false;a.bolt=0;if(a===me){a.stopReload=sfx.reload(a.reloadDur,a.empty);me.inspect=0}}
  function swap(to){const base=me.swapTo??me.slot,next=to??(base+1)%me.guns.length;if(!me.guns[next]||!me.alive||next===base)return;
    cancelReload(me);me.bolt=0;me.flourish=null;sfx.swap();
    if(next===me.slot){me.swapTo=null;me.swapOut=0;me.swapDraw=me.swapT=.16;return}
    const q=has(me,'quick')?.6:1,out=OUT[base(me.gun.key)]*q,draw=DRAW[base(me.guns[next].key)]*q;me.swapTo=next;me.swapOut=out;me.swapDraw=draw;me.swapT=out+draw}
  // A move you pulled off: shown on screen, ticked on the range, and paid out if a kill follows.
  function did(key){if(!me)return;me.chain=(me.chain||[]).filter(c=>clock-c.at<5);me.chain.push({key,at:clock});hud.move(moveName(key));sfx.ui();
    if(match?.practice&&!match.done.has(key)){match.done.add(key);hud.range(MOVES,match.done);sfx.medal()}}
  const flair=(kind,time)=>{me.flourish={kind,k:0,time}};
  // Change guns with no draw at all.
  function snap(i,draw=.1){cancelReload(me);me.bolt=0;me.swapTo=null;if(i!==me.slot)equip(me,i);me.swapOut=0;me.swapDraw=me.swapT=draw;sfx.swap()}
  const other=()=>((me.swapTo??me.slot)+1)%me.guns.length;
  function swapPress(){
    if(!me.alive||me.guns.length<2)return;const now=clock,w=me.windup;
    if(w){me.windup=null;me.throwT=0;me.swapTo=null;me.swapOut=0;me.swapDraw=me.swapT=.24;sfx.swap();flair('snap',.24);did(w.kind==='axe'?'axecancel':w.kind==='shock'?'shockcancel':'cancel');return}
    if(me.melee>0){me.melee=0;snap(other(),.08);did('knifeswap');return}
    if(me.xDown!=null&&now-me.xDown>.22){snap(other());did('fade');me.fades=(me.fades||[]).filter(t=>now-t<5);me.fades.push(now);if(me.fades.length>=3){did('infade');me.fades=[]}return}
    if(me.xDown!=null&&me.reload>0){snap(other());did('reloadnac');return}
    if(me.bolt>.08&&me.bolt<.85&&me.gun.spec.bolt){const skree=now-(me.reloadedAt??-9)<2.5;me.swappedAt=now;snap(other());did(skree?'skree':'boltnac');return}
    const seq=me.seq;me.seq=null;
    if(seq&&now-seq.at<.32){const g=me.guns[seq.from],recent=now-(me.sprintSwapAt??-9)<2.5;snap(seq.from,.14);
      if(base(g.key)==='shotgun'&&recent){flair('roll',.62);me.swapT=me.swapDraw=0;did('roll');sfx.bolt()}
      else if(g.spec.tknife&&seq.sprint){flair('catwalk',.6);me.swapT=me.swapDraw=0;did('catwalk')}
      else if(g.spec.tknife&&recent){flair('flip',.55);me.swapT=me.swapDraw=0;did('flip')}
      else{flair('snap',.22);did('yy')}return}
    if(me.ots!=null&&now-me.ots<1.3&&!me.sprinting){me.ots=null;snap(1,.14);flair('snap',.22);did('ots');return}
    const from=me.swapTo??me.slot,sprinting=!!me.sprinting;me.seq={at:now,from,sprint:sprinting};
    if(sprinting){me.sprintSwapAt=now;if(from===1)me.ots=now}
    me.swappedAt=now;swap()}
  function reloadPress(){
    if(!me.alive)return;me.xDown=clock;const now=clock,g=me.gun;
    if(me.seq&&now-me.seq.at<.12&&me.swapT>0){const i=other()===me.seq.from?me.swapTo:me.swapTo??me.slot;snap(i??me.slot);did('reloadnac');me.seq=null;return}
    if(now-(me.shotAt??-9)<1&&now-(me.swappedAt??-9)<.6){snap(me.swapTo??me.slot,.06);did('moni');me.shotAt=null;return}
    if(g.spec.akimbo&&me.sprinting){const r=now-(me.fireR??-9)<1.6,l=now-(me.fireL??-9)<1.6;if(r||l){flair('twist',.55);did(r&&l?'twist':r?'righty':'lefty')}}
    if(g.ammo>=g.spec.mag&&!me.reload&&!me.swapT){me.reverse=.001;sfx.reload(1.1,false);did('reverse');return}
    if(base(g.key)==='sniper'&&me.ads>.72)me.zoom=true;
    reload(me)}
  function trickState(dt){
    const a=me;if(a.flourish){a.flourish.k+=dt/a.flourish.time;if(a.flourish.k>=1)a.flourish=null}
    if(a.reverse){a.reverse+=dt/1.1;if(a.reverse>=1)a.reverse=0}
    if(a.flip&&(a.reload>0||a.swapT>0||a.windup||a===me&&a.ads>.1))a.flip=0;
    if(a.holdF!=null&&clock-a.holdF>.5){a.holdF=null;a.inspect=0;vm.S.swap=1.3;sfx.clink();sfx.swap();did('canswap')}
    if(a.zoom){if(!a.reload||!a.wantAim)a.zoom=false;else if(a.loaded){cancelReload(a);a.zoom=false;a.ads=.95;a.adsAt=clock;did('zoom')}}
    windup(dt)}
  // How far the gun is lowered, 0 to 1, while changing weapons.
  const holster=a=>!a.swapT?0:a.swapT>a.swapDraw?1-(a.swapT-a.swapDraw)/a.swapOut:a.swapT/a.swapDraw;
  const swayNow=a=>{if(a!==me||base(a.gun.key)!=='sniper'||a.ads<.72)return[0,0];
    // The scope settles in late, so a quickscope stays true.
    const ramp=max(0,min(1,(clock-me.adsAt-a.gun.spec.aim-.3)/.5)),st=moves.m.stance;
    const A=.0085*ramp*(st==='prone'?.35:st==='crouch'?.6:1)*(1+min(1,(a.speed||0)/3))*(has(a,'steady')?.6:1)*(a.holding?.06:a.breath<=0?1.8:1);
    return[(sin(clock*.9)+sin(clock*2.1)*.4)*A,(sin(clock*1.4)+sin(clock*3.3)*.25)*A*.8]};
  function fire(a,left){
    const g=a.gun,ck=left?'coolL':'cool';if((a[ck]||0)>0||a.swapT>0||!a.alive||a.melee>0||a.blind>0&&a!==me)return;
    if(a===me&&(a.sprintOut>0||a.windup))return false;
    // Once the new magazine is in, the rest of the reload can be cut short by firing.
    if(a.reload>0){if(a.loaded&&g.ammo>0)cancelReload(a);else return}
    if(g.ammo<=0){if(a===me){sfx.empty();a[ck]=.25;if(g.spare>0)reload(a);else if(g.key==='premiere'&&me.guns[2]===g){me.guns.splice(2);me.premiere=false;me.slot=2;swap(0)}}else reload(a);return}
    g.ammo--;a[ck]=60/g.spec.rpm+Math.max(a[ck]||0,-.017);a.firedAt=clock;if(a.safe>0)a.safe=0;
    const origin=eyeOf(a),spec=g.spec,aimed=a.ads;
    let spread=spec.ads+(spec.hip-spec.ads)*(1-min(1,max(0,(aimed-.45)/.4)));
    if(a===me&&base(g.key)==='sniper'&&aimed>.55&&clock-me.adsAt<spec.aim*1.7)spread=0;   // the quickscope window
    const moving=hypot(a.vx,a.vz);if(aimed<.5){spread*=1+min(1,moving/8)*.5+(a.grounded?0:.35);if(a===me&&moves.m.stance!=='stand')spread*=.65}
    // A trick shot is a no scope: spun off a drop and fired from the hip. The rifle holds a tight cone for it, so it lands when you are on them.
    const noScope=aimed<.2,spun=a===me&&noScope?trickSpin():0;if(spun&&base(g.key)==='sniper')spread=.008;
    const drift=swayNow(a),yaw=a.yaw+drift[0]+(random()-.5)*spread*2,pitch=a.pitch+drift[1]+(a===me?view.recoil:0)+(random()-.5)*spread*2;
    const dir=V(-sin(yaw)*cos(pitch),sin(pitch),-cos(yaw)*cos(pitch));
    const info=a===me?{ads:aimed,quick:clock-me.adsAt<spec.aim+.35,air:!a.grounded,pad:a.launched,spin:spun,slide:moves.m.stance==='slide'}:{};
    online.fired(a,origin,[dir.x,dir.y,dir.z]);
    if(spec.pellets)blast(a,origin,dir,info);else shoot(a,origin,dir,info);
    const d=me?hypot(me.x-a.x,me.z-a.z):0;sfx.shot(spec.sound,(spec.quiet?.4:1)*(a===me?1:max(0,.55-d/90)),a===me||d<.1?0:max(-.85,min(.85,((a.x-me.x)*cos(me.yaw)-(a.z-me.z)*sin(me.yaw))/d)));
    if(a===me&&base(a.gun.key)==='shotgun')a.shotAt=clock;if(a===me&&spec.akimbo){if(left)a.fireL=clock;else a.fireR=clock}
    if(a===me){view.recoil+=spec.kick*(aimed>.5?.7:1)*(moves.m.stance==='crouch'||moves.m.stance==='prone'?.7:1);me.yaw+=(random()-.5)*spec.kick*.3;view.shake=max(view.shake,spec.kick*2.4);vm.fired(spec.quiet);me.gunView?.heat(.3);pad?.rumble?.(min(1,spec.kick*14),.5,90);if(spec.bolt&&g.ammo>0){a.bolt=.001;sfx.bolt()}}
    if(g.ammo===0&&g.spare>0&&a!==me)reload(a);
  }
  function timers(a,dt){
    if(a.slow>0)a.slow-=dt;
    a.cool=max(-.05,a.cool-dt);a.coolL=max(-.05,(a.coolL||0)-dt);a.safe=max(0,a.safe-dt);
    if(a.bolt>0){a.bolt+=dt/(60/a.gun.spec.rpm*.92);if(a.bolt>=1)a.bolt=0}
    if(a.reload>0){const g=a.gun;a.reload+=dt/a.reloadDur;
      // The rounds count the moment the magazine clicks home, not when your hand gets back.
      if(!a.loaded&&a.reload>=.7){const n=min(g.spec.mag-g.ammo,g.spare);g.ammo+=n;g.spare-=n;a.loaded=true}
      if(a.reload>=1){a.reload=0;a.loaded=false;if(a===me)a.reloadedAt=clock}}
    else if(a.alive&&a.gun.ammo===0&&a.gun.spare>0&&a.cool<=0&&!a.bolt)reload(a);
    // Incendiary rounds keep burning for a second and a half.
    const f=a.flame;if(f&&a.alive&&(f.t-=dt)<=0){f.t=.5;if(!--f.n)a.flame=null;fx.burst(a.x,a.y+1,a.z,'#ff8a2a',8,2,.05,2,.35);damage(a,7,f.by,{gun:f.gun,key:f.key,dist:0})}
    if(a.alive&&clock-a.hurtAt>(has(a,'retake')?2.5:4.5)&&a.hp<100)a.hp=min(100,a.hp+35*dt);
  }
  let gear=null;
  const toss=(a,kind,cook,yaw,pitch)=>{online.tossed(a,[kind,cook,yaw,pitch]);gear.toss(a,kind,cook,yaw,pitch)};
  // Press to get it ready, let go to throw. Swapping while it is ready cancels it.
  function grenade(tactical){if(!me.alive||me.swapT>0||me.windup)return;const kind=tactical?me.tac:me.lethal;
    if(kind==='remote'&&gear.detonate(me))return;
    if((tactical?me.tacs:me.nades)<=0)return;me.windup={tactical,kind,t:0,go:false};cancelReload(me);sfx.clink();
    if(base(me.gun.key)==='sniper'&&clock-me.firedAt<.35){did('silent');vm.fired(true)}}
  function windup(dt){const w=me.windup;if(!w)return;w.t+=dt;me.throwT=min(.3,.02+w.t*2);
    if(w.go&&w.t>=.14){me.windup=null;me.throwT=.5;if(w.tactical)me.tacs--;else me.nades--;toss(me,w.kind,w.tactical?0:min(1.8,w.t),me.yaw,me.pitch+(w.kind==='blade'?.04:.16));if(w.kind==='stim')moves.m.tacLeft=moves.m.tacMax}}
  // A flash blinds by how close it is and whether you were looking at it. Your own counts too.
  function flash(p,by){
    fx.burst(p.x,p.y+.2,p.z,'#ffffff',60,7,.12,2,.5);sfx.boom(.35);
    for(const a of actors){if(!a.alive||a.safe>0||(a.team===by.team&&a!==by))continue;const eye=eyeOf(a),dx=p.x-eye[0],dy=p.y+.2-eye[1],dz=p.z-eye[2],d=hypot(dx,dy,dz)||1;if(d>15)continue;
      const w=trace(eye,[dx/d,dy/d,dz/d],d);if(w.t<d-.3)continue;const facing=(-sin(a.yaw)*dx-cos(a.yaw)*dz)/(hypot(dx,dz)||1),time=3.4*(1-d/15*.6)*(facing>.35?1:facing>-.3?.62:.3)*(has(a,'tint')?.25:1);
      a.blind=max(a.blind||0,time);if(a===me){sfx.flash(time);pad?.rumble?.(.6,.4,200)}else if(by===me){hud.hit(false,false);sfx.hit();xp('Flashed',25)}}
  }
  function smoke(p){
    const s={x:p.x,y:p.y+1.2,z:p.z,r:2.9,t:11,puff:0};match.smokes.push(s);sfx.hiss();
  }
  function smokes(dt){for(let i=match.smokes.length-1;i>=0;i--){const s=match.smokes[i];s.t-=dt;s.puff-=dt;
      if(s.puff<=0&&s.t>1.5){s.puff=.14;for(let k=0;k<3;k++){const a=random()*TAU,r=random()*s.r*.75;fx.puff(s.x+cos(a)*r,s.y-.9+random()*1.8,s.z+sin(a)*r,'#aab2c8',.7,2.4,.75,2.2)}}
      if(s.t<=0)match.smokes.splice(i,1)}}
  // Which way to the live explosives near you.
  const warnings=()=>match.nades.filter(n=>(n.kind==='frag'||n.kind==='sticky'||n.kind==='mine'||n.kind==='remote')&&(n.by===me||n.by.team!==me.team)&&hypot(n.ball.position.x-me.x,n.ball.position.z-me.z)<7.5)
    .map(n=>atan2(-sin(me.yaw),-cos(me.yaw))-atan2(n.ball.position.x-me.x,n.ball.position.z-me.z));

  // ---------- killcam ----------
  function record(){const h=match.history;if(h.length&&clock-h[h.length-1].t<1/32)return;
    h.push({t:clock,a:actors.map(o=>[o.x,o.y,o.z,o.yaw,o.pitch,o.alive,o.speed||0,o.phase||0,o.grounded]),v:actors.map(o=>({gun:o.gun,ads:o.ads,reload:o.reload,bolt:o.bolt,holster:holster(o),fired:o.firedAt,eye:eyeOf(o)[1]-o.y,sprint:!!o.sprinting,sliding:!!o.sliding,melee:o.melee||0,knife:o===me?myKnife():null,flip:o.flip||0,throw:o.throwT||0}))});while(h[0].t<clock-5)h.shift()}
  // A killcam: the last seconds replayed through the killer's eyes. Trick shots and the last kill of the match get one.
  function makeCam(killer,victim,info,wait,kind){
    record();const back=kind==='death'?2.4:3.6,frames=match.history.filter(f=>f.t>=clock-back);if(frames.length<6||killer===victim)return null;
    return{killer,victim,wait,kind,final:kind==='final',freeze:kind!=='death',frames,head:frames[0].t,end:frames[frames.length-1].t,hold:kind==='death'?.9:1.5,gun:info.gun||'',spin:info.spin||0,head2:!!info.head,fired:frames[0].v[actors.indexOf(killer)].fired,bullet:false,view:null};
  }
  const camLive=()=>match?.cam&&match.cam.wait<=0&&(match.cam.head<match.cam.end||match.cam.hold>0);
  const camDone=()=>!match.cam||match.cam.wait<=0&&match.cam.head>=match.cam.end&&match.cam.hold<=0;
  function runCam(dt){const c=match.cam;if(!c)return;if(c.wait>0){c.wait-=dt;if(c.wait<=0){hud.trick(0)}return}
    // The last half second runs slow, so you see the round land.
    if(c.head<c.end){c.head=min(c.end,c.head+dt*(c.kind!=='death'&&c.end-c.head<.45?.28:1))}else c.hold-=dt}
  function skipCam(){if(!camLive()||match.cam.freeze)return false;match.cam=null;me.respawn=min(me.respawn,.15);return true}
  // Put everyone back where they were, film it from behind the killer's eyes, then put them back again.
  function filmCam(dt,t){
    const c=match.cam;let i=0;while(i<c.frames.length-1&&c.frames[i+1].t<=c.head)i++;
    const f=c.frames[i],g=c.frames[min(i+1,c.frames.length-1)],q=g.t>f.t?max(0,min(1,(c.head-f.t)/(g.t-f.t))):0,done=c.head>=c.end;
    const mix=(k,n)=>f.a[k][n]+(g.a[k][n]-f.a[k][n])*q,keep=actors.map(o=>[o.x,o.y,o.z,o.yaw,o.pitch,o.alive,o.speed,o.phase,o.grounded,o.die,o.safe]);
    const K=actors.indexOf(c.killer),v=c.victim;
    actors.forEach((o,k)=>{const r=f.a[k];o.x=mix(k,0);o.y=mix(k,1);o.z=mix(k,2);o.yaw=r[3]+atan2(sin(g.a[k][3]-r[3]),cos(g.a[k][3]-r[3]))*q;if(k===K)o.yaw=mix(k,3);o.pitch=mix(k,4);o.alive=r[5];o.speed=r[6];o.phase=r[7];o.grounded=r[8];o.safe=0;if(o===v){o.alive=!done;o.die=done?1.5-c.hold:0}else if(o.alive)o.die=0;else o.die=2;o.g.visible=o!==c.killer});
    dress(dt,t,c.killer);
    const s=f.v[K],n=g.v[K],ads=s.ads+(n.ads-s.ads)*q,k=c.killer,gun=s.gun||k.gun;
    camera.position.set(k.x,k.y+s.eye,k.z);camera.rotation.set(k.pitch,k.yaw,0,'YXZ');
    const fov=78+(gun.spec.fov-78)*ads;if(abs(camera.fov-fov)>.01){camera.fov=fov;camera.updateProjectionMatrix()}
    const shot=s.fired!==c.fired&&s.fired>=c.frames[0].t-.01;c.fired=s.fired;
    c.view={gun,shot,state:{t,ads,sprint:s.sprint,sliding:s.sliding,speed:k.speed||0,grounded:k.grounded,side:0,look:[(g.a[K][3]-f.a[K][3])*-60,0],reload:s.reload,empty:false,holster:s.holster,bolt:s.bolt,cycle:0,inspect:0,melee:s.melee,knife:s.knife,flip:s.flip,throw:s.throw,landed:0},scoped:base(gun.key)==='sniper'&&ads>.72};
    if(shot)sfx.shot(gun.spec.sound,gun.spec.quiet?.4:.9);
    if(!c.bullet&&c.head>=c.end-.12){c.bullet=true;const eye=V(k.x,k.y+s.eye,k.z),to=V(v.x,v.y+(c.head2?1.5:1.05),v.z),dir=to.clone().sub(eye).normalize();
      if(c.gun!=='Knife')fx.bullet(eye.clone().addScaledVector(dir,.9).add(V(0,-.08,0)),to,k.team===0?'#8fd0ff':'#ffb060',{speed:c.kind==='death'?60:24,size:1.8,tail:2.2,wide:1.4,core:.3},()=>{fx.burst(to.x,to.y,to.z,TEAM[v.team].color,40,4,.1,6,.8)})}
    actors.forEach((o,n)=>{[o.x,o.y,o.z,o.yaw,o.pitch,o.alive,o.speed,o.phase,o.grounded,o.die,o.safe]=keep[n]});
  }

  function knife(){if(!me.alive||me.melee>0||me.swapT>0)return;me.melee=.001;me.inspect=0;me.flip=0;me.flipHold=null;const k=KNIVES[S.knife];me.swing=(k?.swing||.5)*(me.gun.spec.tknife?.7:1);cancelReload(me);sfx.swap();
    let best=null,bd=2.3;for(const a of actors){if(a.team===me.team||!a.alive||a.safe>0)continue;const dx=a.x-me.x,dz=a.z-me.z,d=hypot(dx,dz);if(d<bd&&(-sin(me.yaw)*dx-cos(me.yaw)*dz)/(d||1)>.5&&abs(a.y-me.y)<1.5){bd=d;best=a}}
    if(best){me.vx=(best.x-me.x)*5;me.vz=(best.z-me.z)*5;damage(best,135,me,{gun:'Knife',key:k?S.knife:undefined,dist:bd})}}

  const sliding0=m=>m.stance==='slide';
  function player(dt){
    const a=me,m=moves.m,P=OPEN;
    const pk=pad?.state||{};
    let fwd=(keys.has('KeyW')||keys.has('ArrowUp')?1:0)-(keys.has('KeyS')||keys.has('ArrowDown')?1:0)-touch.my-(pk.ly||0),side=(keys.has('KeyD')||keys.has('ArrowRight')?1:0)-(keys.has('KeyA')||keys.has('ArrowLeft')?1:0)+touch.mx+(pk.lx||0);
    const mag=min(1,hypot(fwd,side));
    // The right stick aims, and slows a little over an enemy.
    view.rx=damp(view.rx||0,pk.rx||0,pk.rx?30:60,dt);view.ry=damp(view.ry||0,pk.ry||0,pk.ry?30:60,dt);
    let slow=1;if(pk.rx||pk.ry){const o=eyeOf(a),d=[-sin(a.yaw)*cos(a.pitch),sin(a.pitch),-cos(a.yaw)*cos(a.pitch)];for(const e of actors)if(e.team!==a.team&&e.alive){const t=raySphere(o,d,e.x,e.y+1.1,e.z,.9);if(t!=null&&sees(o,e)){slow=.6;break}}}
    view.slow=damp(view.slow||1,slow,14,dt);
    if(abs(view.rx)>.001||abs(view.ry)>.001){const q=(1+(pk.turn||0)*.6*(1-a.ads))*view.slow*(1-.15*a.ads);turn(view.rx*3.4*q*dt*assist()*(S.sens||1)*(!me.grounded&&Math.abs(view.rx)>.92?6.8:1),view.ry*2.4*q*dt*assist()*(S.sens||1))}
    if(a.padSprint&&(pk.lm||0)<.5)a.padSprint=false;
    if(!a.alive){a.respawn-=dt;hud.dead(camLive()?null:{...match.killer,in:a.respawn,next:a.nextClass?S.classes[S.slot].name:null});if(a.respawn<=0&&online.role!=='guest')spawn(a);return}
    // Aiming down the sight. Sprinting lets go of it.
    const aim=a.mouseAds||touch.ads||keys.has('PadAds');a.wantAim=aim;const akimbo=a.gun.spec.akimbo;
    const wantAds=!akimbo&&!a.windup&&aim&&!(a.blind>2)&&!a.reload&&!a.swapT&&!(a.melee>0)&&a.inspect===0;
    if(wantAds&&!a.wasAds){a.adsAt=clock;m.tac=false}a.wasAds=wantAds;
    a.ads=max(0,min(1,a.ads+(wantAds?(a.sprintOut>.08?.35:1):-1.15)*dt/a.gun.spec.aim));
    const firing=a.mouseFire||touch.fire||keys.has('PadFire');
    const sprint=mag>.1&&!wantAds&&!firing&&(keys.has('ShiftLeft')||keys.has('ShiftRight')||a.padSprint||(-touch.my>.92));
    // A reload carries on while you sprint; coming out of a sprint takes a moment before you can fire.
    if(sprint&&!a.wasSprint){if(a.bolt>.08&&a.gun.spec.bolt){a.bolt=0;did('adalia')}}a.wasSprint=sprint;
    const step=moves.step({dt,grounded:a.grounded,speed:hypot(a.vx,a.vz),yaw:atan2(a.vx,a.vz),sprint,forward:fwd,side,mag,P,roomToStand:!blocked(a.x,a.z,RAD,a.y,TALL*.9)});
    if(step.events.includes('dive')){a.vy=4.4;a.grounded=false;sfx.jump()}
    if(step.events.includes('slide')){sfx.slide();view.shake=.12}
    const sliding=m.stance==='slide'&&a.grounded,diving=m.stance==='dive';
    const len=hypot(fwd,side)||1,top=step.top*(1-a.ads*.55)*(has(a,'stunt')?1.08:1)*(a.slow>0?.45:1);
    const SPRINT_OUT={shotgun:.18,pistol:.1,smg:.13,assault:.19,marksman:.24,sniper:.3,premiere:.3};
    if(step.sprinting)a.sprintOut=SPRINT_OUT[base(a.gun.key)]*(has(a,'steady')?.6:1);else if(sliding0(m))a.sprintOut=min(a.sprintOut,.08);else a.sprintOut=max(0,a.sprintOut-dt);
    let wx=(-sin(a.yaw)*fwd+cos(a.yaw)*side)/len*mag*top,wz=(-cos(a.yaw)*fwd-sin(a.yaw)*side)/len*mag*top;
    if(sliding||diving){wx=sin(m.yaw)*step.top*.9+wx*.1;wz=cos(m.yaw)*step.top*.9+wz*.1}
    // Jumping: buffered, with a little grace off a ledge.
    a.coyote=a.grounded?.12:(a.coyote||0)-dt;a.jumpBuf-=dt;
    if(a.jumpBuf>0&&a.coyote>0&&!m.mantle){const r=moves.jump({speed:hypot(a.vx,a.vz),P});if(r==='up'){a.vy=P.jump;a.grounded=false;a.coyote=0;sfx.jump();a.airSpin=0;a.offHigh=a.y>=.9||a.launched}a.jumpBuf=0}
    if(!m.mantle&&!a.grounded&&fwd>.5&&a.vy<2.5&&a.ads<.5){const to=ledge(under,blocked,a.x,a.y,a.z,-sin(a.yaw),-cos(a.yaw),TALL,RAD);if(to&&to.y<a.y+1.5){m.mantle={t:0,dur:.24+(to.y-a.y)*.09,from:{x:a.x,y:a.y,z:a.z},to};m.stance='stand';sfx.jump()}}
    if(m.mantle){const c=m.mantle;c.t=min(c.dur,c.t+dt);const k=c.t/c.dur,up=1-(1-min(1,k*1.4))**2,over=max(0,(k-.35)/.65);a.x=c.from.x+(c.to.x-c.from.x)*over;a.z=c.from.z+(c.to.z-c.from.z)*over;a.y=c.from.y+(c.to.y-c.from.y)*up;a.vx=a.vy=a.vz=0;if(k>=1){a.grounded=true;m.mantle=null}}
    else{const was=a.grounded;move(a,wx,wz,!a.grounded?(a.launched?.6:m.boost>1?2.4:3.4):sliding?9:mag>.01?13:16,dt,TALL*m.body,a.held);if(was&&!a.grounded){a.airSpin=0;a.offHigh=a.y>=.9||a.launched}if(!was&&a.grounded){moves.land();if(a.fell>5){view.shake=max(view.shake,min(.4,a.fell/30));sfx.step(1.6)}}}
    if(a.grounded&&clock-(a.airSpinEnd||0)>1.5)a.airSpin=0;
    const speed=hypot(a.vx,a.vz);if(a.grounded&&!sliding){a.phase+=speed*dt*1.9;const st=floor(a.phase/PI);if(st!==a.stride){a.stride=st;if(speed>2)sfx.step(step.sprinting?1:.55)}}
    if(a.swapT>0){a.swapT-=dt;if(a.swapT<=a.swapDraw&&a.swapTo!=null){equip(a,a.swapTo);a.swapTo=null}if(a.swapT<=0)a.swapT=0}
    if(a.melee>0){a.melee+=dt/(a.swing||.5);if(a.melee>=1)a.melee=0}if(a.throwT>0&&!a.windup){a.throwT+=dt/.55;if(a.throwT>=1)a.throwT=0}if(a.flip>0){const loop=KNIVES[S.knife]?.loop||3,was=a.flip;a.flip+=dt;if(!a.flipping&&(Math.floor(a.flip/loop)>Math.floor(was/loop)||a.flip>loop&&a.flip%loop<.25))a.flip=0;if(!a.alive||a.melee>0)a.flip=0}if(a.flipHold!=null&&clock-a.flipHold>.22){a.flipHold=null;inspectKnife()}if(a.inspect>0){a.inspect+=dt/3.2;if(a.inspect>=1)a.inspect=0}
    if(a.blind>0)a.blind-=dt;
    // Hold your breath to steady a scope.
    const scoped=base(a.gun.key)==='sniper'&&a.ads>.72;a.holding=scoped&&a.breath>0&&(keys.has('ShiftLeft')||keys.has('ShiftRight')||clock<(a.breathUntil||0));
    a.breath=a.holding?max(0,a.breath-dt/(has(a,'steady')?5.5:3.6)):min(1,a.breath+dt/3);if(!scoped)a.breathUntil=0;
    const left=akimbo&&aim;if(left&&!a.triggeredL){if(fire(a,true)!==false){a.triggeredL=true}}if(!left)a.triggeredL=false;
    if(firing&&(a.gun.spec.auto||!a.triggered)){if(a.inspect)a.inspect=0;a.flip=0;if(fire(a)!==false)a.triggered=true}if(!firing)a.triggered=false;
    if(a.uav>0)a.uav-=dt;
    trickState(dt);if(a.stimmed){a.stimmed=false}
    a.speed=speed;a.sprinting=step.sprinting;a.sliding=sliding;a.diving=diving;a.side=side;
  }

  function bot(a,dt){
    if(online.role==='guest')return;
    if(!a.alive){a.respawn-=dt;if(a.respawn<=0){spawn(a);if(match.practice&&a.dummy)Object.assign(a,a.dummy,{safe:0})}return}
    if(a.net!=null)return;   // a friend drives this one
    if(match.practice){move(a,0,0,11,dt,TALL,true);a.speed=0;return}
    think(a,dt,M);const w=a.want;
      if(match.last){w.fire=false;w.melee=false;a.nadeT=9}   // a trickshot lobby: nobody else shoots
    const len=hypot(w.mx,w.mz),sp=(len>.05?(w.sprint&&!w.fire?OPEN.sprint*.92:OPEN.walk*.92):0)*(a.slow>0?.45:1);
    if(w.jump&&a.grounded){a.vy=OPEN.jump;a.grounded=false}
    if(a.blind>0){a.blind-=dt;w.fire=false;a.ai.seen=0;a.yaw+=sin(clock*7+a.phase)*dt*2.5}
    else if(a.ai.target&&(a.nadeT-=dt)<=0){const e=a.ai.target,dx=e.x-a.x,dz=e.z-a.z,d=hypot(dx,dz);a.nadeT=3;if(e.alive&&d>6&&d<12&&sees(eyeOf(a),e)&&random()<.35){a.nadeT=16+random()*14;toss(a,random()<.65?'frag':'flash',.4,atan2(-dx,-dz),.5*Math.asin(min(1,d/11)))}}
    move(a,len?w.mx/max(1,len)*sp:0,len?w.mz/max(1,len)*sp:0,a.grounded?11:a.launched?.6:3,dt,TALL,true);
    a.ads=damp(a.ads,a.ai.target?1:0,8,dt);
    if(w.reload)reload(a);if(w.fire)fire(a);
    a.speed=hypot(a.vx,a.vz);a.phase+=a.grounded?a.speed*dt*1.9:0;
  }

  // Put every body where it is and pose it.
  function dress(dt,t,eyes){
    for(const a of actors){
      const dead=!a.alive;
      if(dead){a.die+=dt;const k=min(1,a.die*3.2);a.toy.root.rotation.x=-k*1.5;a.toy.root.position.y=k*.16;a.ring.visible=false;a.holder.visible=false;if(a.die>1.4)a.g.visible=false;continue}
      a.ring.visible=!a.soldier;a.holder.visible=true;a.air=damp(a.air,a.grounded?0:1,a.grounded?22:14,dt);
      a.g.position.set(a.x,a.y,a.z);a.g.rotation.y=a.yaw+PI;
      const mine=a===me,st=mine?moves.m.stance:a.stance||'stand',sliding=st==='slide',prone=st==='prone'||st==='dive',crouch=st==='crouch';
      if(!a.soldier)animate(a.toy,{t:t+a.phase*.1,p:a.phase,speed:sliding||prone?0:a.speed||0,vy:a.vy,air:a.air,wave:0,squash:0,cheer:0,pose:sliding?'slide':prone?'prone':crouch?'crouch':'aim',poseK:1,look:a.pitch,head:0,reload:a.reload||0,swap:mine?holster(a):0});
      const r=a.toy.root;r.rotation.x=prone?1.45:0;r.position.y=prone?.2:0;r.position.z=prone?-.75:0;
      const h=a.holder;h.position.set(-.16,sliding?.62:prone?.28:crouch?.78:1.02,.22);const rl=a.reload>0?sin(min(1,a.reload*1.1)*PI):0,hs=mine?holster(a):0;if(a.soldier){h.position.y+=prone?0:.24;h.position.x=-.11;h.position.z=.26}h.position.y-=rl*.08+hs*.34;h.rotation.set(-a.pitch+rl*.5+hs*.9,0,rl*.45);const gm=a.gun.model;if(gm.parts.mag)gm.parts.mag.visible=!(a.reload>.34&&a.reload<.46);gm.root.rotation.set(0,-PI/2,0);gm.tick(t,dt);
      if(a.soldier){a.g.updateMatrixWorld(true);const right=h.localToWorld(V(0,-.03,0)),left=h.localToWorld(V(0,-.02,min(.36,a.gun.spec.length*.34)));a.soldier.tick(t,dt,{speed:sliding||prone?0:a.speed||0,crouch:crouch||sliding?1:0,hands:[right,left]})}
      a.g.visible=eyes?a!==eyes:!(mine&&!view.third)&&!(a.safe>0&&floor(t*14)%2);
    }
  }

  // ---------- the camera ----------
  function aimCamera(dt,t){
    const a=me,hipFov=host.clientWidth<host.clientHeight?92:78;
    view.recoil=damp(view.recoil,0,a.gun.spec.bolt?6:9,dt);view.shake=damp(view.shake,0,7,dt);
    const scoped=a.ads>.72&&base(a.gun.key)==='sniper'&&a.alive;
    const want=hipFov+(a.gun.spec.fov-hipFov)*(a.ads*a.ads*(3-2*a.ads))+(a.alive&&a.sprinting?(moves.m.tac?9:5):0)*(1-a.ads)+(a.sliding?8:0)*(1-a.ads);
    view.fov=damp(view.fov,want,a.ads>0?26:12,dt);if(abs(camera.fov-view.fov)>.01){camera.fov=view.fov;camera.updateProjectionMatrix()}
    view.roll=damp(view.roll,a.sliding?.075:(a.side||0)*-.012,9,dt);
    const eye=eyeOf(a),rose=a.y-(view.lastY??a.y);view.lastY=a.y;
    view.lift=a.alive&&a.grounded&&abs(rose)<.5?max(-.45,min(.45,(view.lift||0)-rose)):view.lift||0;view.lift=damp(view.lift,0,14,dt);eye[1]+=view.lift;
    const sh=view.shake*.05,drift=swayNow(a),pitch=a.pitch+drift[1]+view.recoil+(random()-.5)*sh,yaw=a.yaw+drift[0]+(random()-.5)*sh;
    if(!a.alive){const k=min(1,a.die*.8);camera.position.set(a.x+sin(a.yaw)*(1+k*2),a.y+1.6+k*1.6,a.z+cos(a.yaw)*(1+k*2));camera.lookAt(a.x,a.y+.5,a.z);return}
    camera.rotation.set(pitch,yaw,view.roll,'YXZ');
    if(view.third){const back=2.6-1.3*a.ads,right=.75-.25*a.ads,dir=V(-sin(yaw)*cos(pitch),sin(pitch),-cos(yaw)*cos(pitch)),r=V(cos(yaw),0,-sin(yaw));
      const from=V(eye[0],eye[1]+.18,eye[2]),to=from.clone().addScaledVector(dir,-back).addScaledVector(r,right),d=to.clone().sub(from),len=d.length();d.normalize();const w=trace([from.x,from.y,from.z],[d.x,d.y,d.z],len+.2);camera.position.copy(from).addScaledVector(d,min(len,max(.2,w.t-.2)))}
    else camera.position.set(eye[0],eye[1]+(a.grounded&&!a.sliding?sin(a.phase*2)*.018*min(1,(a.speed||0)/7)*(1-a.ads):0),eye[2]);
    return scoped
  }

  // ---------- the match ----------
  // The way Call of Duty does it: a picture of the map you are dropping into, its name and the mode, and a bar filling.
  function mapScreen(practice){
    host.querySelector(':scope>.mapload')?.remove();
    let shot='';
    try{if(map&&map.key===S.map){camera.position.set(map.X*.95,19,map.Z*.95);camera.lookAt(0,0,0);camera.fov=62;camera.updateProjectionMatrix();composer.render(0);shot=renderer.domElement.toDataURL('image/jpeg',.84)}}catch(e){console.warn('map picture',e)}
    const d=document.createElement('div'),el=(tag,cls,to,text)=>{const e=document.createElement(tag);e.className=cls;if(text)e.textContent=text;to.appendChild(e);return e},at=performance.now();
    d.className='mapload';if(shot)el('div','ml-shot',d).style.backgroundImage='url('+shot+')';
    const box=el('div','ml-text',d);el('p','ml-mode',box,practice?'Practice range':'Team deathmatch');el('h2','',box,MAPS[S.map].name);el('p','ml-say',box,MAPS[S.map].say);
    el('p','ml-goal',box,practice?'No timer. Try anything.':'First team to '+GOAL+' kills wins');el('i','ml-bar',box);host.append(d);
    return hold=>setTimeout(()=>{d.classList.add('out');setTimeout(()=>d.remove(),350)},Math.max(0,hold-(performance.now()-at)));
  }
  async function startMatch(practice=false,from=null){practice=practice===true;if(practice)online.leave();online.reset();
    const mine=++token;state='loading';fresh=null;hud.hideMenu();hud.say('Loading',MAPS[S.map].name);await loadGuns();if(MAPS[S.map].real)await loadReal();if(mine!==token||!open)return;
    if(from)S.map=from.map;const done=mapScreen(practice);await new Promise(r=>setTimeout(r,80));if(mine!==token||!open){done(0);return}
    makeWorld(S.map);moves=createMoves();const last=from?from.last:smack&&!practice&&S.mode==='last';score=from?[...from.score]:[last?GOAL-1:0,0];time=from?from.time:LENGTH;clock=0;paused=false;acc=0;view.third=false;view.fov=78;viewGuns.clear();
    const mineToy=who()%TOYS.length,others=TOYS.map((_,i)=>i).filter(i=>i!==mineToy),names=[...NAMES].sort(()=>random()-.5);
    const roster=from?.actors||[...Array(10)].map((_,i)=>({name:i?names[i-1]:'You',team:i<5?0:1})),mine_=from?from.you:0;
    actors=roster.map((r,i)=>makeActor(i===mine_?'You':r.name,r.team,i===mine_?mineToy:others[i%others.length],i===mine_));me=actors[mine_];
    useChar(S,'c'+mineToy);save(S);
    const bots={assault:'assault',smg:'smg',marksman:'marksman',sniper:'sniper'};
    for(const a of actors){
      if(a===me){giveClass(me,myClass());me.pc=myCard();continue}
      a.pc=botCard(a.name,a.team);const r=from?.actors[actors.indexOf(a)];
      if(r){giveClass(a,{gun:r.gun,camo:r.camo,pcamo:'stock',att:[],lethal:'frag',tac:'flash',perks:r.perks||[]});a.net=r.human?-1:null;if(a.label)a.label.visible=a.team===me.team;continue}
      const key=['assault','smg','assault','marksman','sniper'][floor(random()*5)],camo=['stock','nitrate','neon','aurora','stock','gold'][floor(random()*6)];
      giveClass(a,{gun:key,camo,pcamo:'stock',att:[],lethal:'frag',tac:'flash',perks:PERKS.map(p=>p[floor(random()*p.length)].key)});
    }
    match={last,kills:0,heads:0,xp:0,first:false,unlocks:[],nades:[],fires:[],smokes:[],practice,done:new Set(),history:[],cam:null,ending:0,killer:null,strike:0,started:clock};
    M={actors,skill:SKILL[S.skill],sees,nav,hotspot:team=>{const r=random();if(r<.5){const e=map.spawns[1-team][floor(random()*6)];return{x:e.x*.5,z:e.z}}if(r<.75)return{x:(random()-.5)*8,z:(random()-.5)*map.Z}; const p=map.perches[floor(random()*map.perches.length)];return p?{x:p.x,z:p.z}:nav.any()}};
    for(const a of actors)spawn(a,true);
    if(from)actors.forEach((a,i)=>{const r=from.actors[i];Object.assign(a,{x:r.x,z:r.z,yaw:r.yaw,life:r.life})});
    if(last)hud.say('Trickshot lobby','One kill left. It has to be a trick shot.','#ff7a1a');
    gear=createGear({scene,fx,sfx,actors,me,match,hud,trace,heightOf,eyeOf,damage,explode,flash,smoke,xp});
    if(practice)standTargets();hud.range(null);
    hud.drawMap(map);
    await new Promise(r=>setTimeout(r,40));if(mine!==token||!open)return;fit();
    try{warm(scene,()=>warm(vm.scene,()=>composer.render(.016)))}catch(e){console.warn('arena warm-up',e)}
    done(from?900:2600);state='pick';ready=true;
    // Joining or quick play drops you straight in with your class.
    if(from||quickly){quickly=false;begin();if(from){match.count=from.count;hud.say('You are on '+TEAM[me.team].name,MAPS[S.map].name,TEAM[me.team].color)}return}
    chooseClass('Choose your class',toLobby,'Deploy');
  }
  // Still targets in front of you, and everything topped up.
  function standTargets(){
    me.pitch=0;
    const f=[-sin(me.yaw),-cos(me.yaw)],r=[cos(me.yaw),-sin(me.yaw)];let n=0;
    for(const a of actors)if(a.team===1){const d=7+n*2.6,off=((n%3)-1)*3.2,x=max(-map.X+1,min(map.X-1,me.x+f[0]*d+r[0]*off)),z=max(-map.Z+1,min(map.Z-1,me.z+f[1]*d+r[1]*off));a.dummy={x,z,y:max(0,under(x,30,z).top),yaw:me.yaw+PI};Object.assign(a,a.dummy,{safe:0});n++}
  }
  function restock(dt){match.stock=(match.stock||0)+dt;if(match.stock<2.5)return;match.stock=0;for(const g of me.guns)g.spare=g.spec.spare;me.nades=max(me.nades,COUNT[me.lethal]);me.tacs=max(me.tacs,COUNT[me.tac])}
  function finish(){
    if(state!=='play')return;state='over';online.over(score);const won=score[me.team]>score[1-me.team],draw=score[0]===score[1];S.played++;if(won)S.wins++;save(S);
    sfx.announce(won?'Victory':draw?'Draw':'Defeat');earn(won?500:150);save(S);endData={won,draw,mvp:[...actors].sort((a,b)=>b.stats.score-a.stats.score).map(a=>a===me?myCard():a.pc)[0],score:[...score],actors,xp:match.xp,total:S.xp,kills:match.kills,heads:match.heads,unlocks:match.unlocks};sfx.end(won);hud.playing(false);hud.scoreboard(null);unlock();
    hud.over(endData,{start:()=>{if(online.role==='guest')hud.say('Waiting','The host starts the next one');else startMatch()},lobby:toLobby,leave:onExit,online:!!online.role});
  }
  const menus={smack,online:()=>online,rename(v){S.tag=v.replace(/\s+/g,' ').trim().slice(0,16);save(S)},left(v){S.leftFire=v;save(S);hud.leftFire(v)},who:()=>callsign(who()),card:myCard,tag(v){S.tag=v.slice(0,14);save(S)},knifeCamo(k){sfx.ui();S.kcamo={...S.kcamo,[S.knife]:k};save(S)},wear(k,v){sfx.ui();S[k]=v;save(S)},loadout:()=>{sfx.ui();openLoadout()},set(k,v){sfx.ui();S[k]=v;save(S);if(k==='map'||k==='skin')preview();if(k==='vol'||k==='music'||k==='voice')sfx.mix(S);if(!menus.smack)hud.lobby(S,menus)},start:()=>{online.leave();startMatch()},practice:()=>startMatch(true),leave:()=>onExit()};
  // ---------- other people ----------
  let quickly=false;
  function relabel(a,name){a.name=name;if(a.label){a.g.remove(a.label);a.label.material.map?.dispose();a.label.material.dispose();a.label=tag(name,a.team===0?'#8cc4ff':'#ffb072');a.label.position.y=TALL+.42;a.label.visible=a.team===me.team;a.g.add(a.label)}}
  // A friend takes a bot's place, or a bot takes it back.
  function sit(a,p){
    if(p){a.botName=a.botName||a.name;a.net=p.id;relabel(a,p.name);const c=p.cls||{},gun=GUNS[c.gun]?c.gun:'assault';
      giveClass(a,{gun,camo:CAMOS.some(x=>x.key===c.camo)?c.camo:'stock',pcamo:'stock',att:[],lethal:'frag',tac:'flash',perks:Array.isArray(c.perks)?c.perks:[]});a.pc={name:p.name,level:c.level||1,emblem:c.emblem,card:c.card,color:TEAM[a.team].color};
      Object.assign(a.stats,{score:0,kills:0,deaths:0,assists:0,heads:0});spawn(a)}
    else{a.net=null;a.to=null;a.stance='';relabel(a,a.botName||a.name);a.pc=botCard(a.name,a.team);Object.assign(a.ai,{target:null,path:[],seen:0})}
  }
  const online=createOnline({
    actors:()=>actors,state:()=>state,running:()=>state==='play',map:()=>S.map,stance:()=>moves?.m.stance||'stand',
    name:()=>(S.tag||'').trim(),cls:()=>{const c=myClass(),m=myCard();return{gun:c.gun,camo:c.camo,perks:c.perks,level:m.level,emblem:m.emblem,card:m.card}},
    menu:()=>{if(state==='lobby'&&hud.online())hud.lobby(S,menus,'online')},askName:()=>hud.lobby(S,menus,'name'),
    badge:t=>hud.net(t),say:t=>hud.say(t,'','#ff7a1a'),lobby:()=>toLobby(),
    hostStart:()=>{quickly=true;startMatch()},guestStart:d=>{state='lobby';return startMatch(false,d)},
    setup:()=>({map:S.map,last:!!match.last,score,time,count:match.count}),tally:()=>({s:score,t:time}),clock:(s,t)=>{score=[...s];time=t},
    seat:sit,rename:relabel,spawn:(a,e)=>{spawn(a);Object.assign(a,{x:e.x,z:e.z,yaw:e.yaw})},kill:(v,by,info)=>kill(v,by,info),damage,
    hold:(a,key,camo)=>{if(a.gun.key===key&&a.gun.camo===camo||!weapon(key))return;const gun=arm(a,key,camo);a.guns[0]=gun;equip(a,0)},
    remoteShot:(a,o,d)=>{if(state!=='play'||!a.gun)return;a.firedAt=clock;const spec=a.gun.spec,w=trace(o,d,120),end=V(...o).addScaledVector(V(...d),w.t);fx.bullet(a.holder.localToWorld(V(0,0,.7)),end,a.team===0?'#8fd0ff':'#ffb060',ROUND[spec.sound]);
      const far=hypot(me.x-a.x,me.z-a.z)||1;sfx.shot(spec.sound,(spec.quiet?.4:1)*max(0,.55-far/90),max(-.85,min(.85,((a.x-me.x)*cos(me.yaw)-(a.z-me.z)*sin(me.yaw))/far)))},
    remoteToss:(a,...v)=>{if(state==='play')gear.toss(a,...v)},
    hurt:by=>{hud.from(atan2(-sin(me.yaw),-cos(me.yaw))-atan2(by.x-me.x,by.z-me.z));sfx.hurt();view.shake=max(view.shake,.16);pad?.rumble?.(.5,.3,120)},
    over:s=>{score=[...s];if(state==='play'&&!(match.ending>0))finish()}
  });
  hud.leftFire(S.leftFire);
  // The menu shows the chosen map turning behind it, with your gun in front.
  let fresh=null; // a map already built and waiting, so the lobby opens on it at once
  async function preview(){const mine=++token;let c=null;
    // Smack Ops has its own 3D lobby; the map is only built once you start a match.
    if(smack){if(!stage){host.querySelector(':scope>.lc')?.remove();c=document.createElement('div');c.className='lc';c.innerHTML=cover('Smack Ops 2','Opening the armoury');host.append(c)}
      try{await loadGuns();await loadReal();await Promise.all([loadSoldier('lobby'),loadSoldier('bot')]).catch(e=>console.warn('soldier',e));if(mine!==token||!open||state!=='lobby'){c?.remove();return}
        stage||=createLobby(renderer,Object.values(realKit().sky)[0]?.tex);stageGun();if(c){c.classList.add('out');setTimeout(()=>c.remove(),500)}}
      catch(e){console.error(e);if(c)c.querySelector('.lc-line').textContent='Smack Ops could not load: '+(e?.message||e)}return}
    if(fresh!==S.map){host.querySelector(':scope>.lc')?.remove();c=document.createElement('div');c.className='lc';c.innerHTML=cover(smack?'Smack Ops 2':'Storyline Arena','Building the map. The first time takes longest.');host.append(c)}
    try{await loadGuns();if(MAPS[S.map].real)await loadReal();if(mine!==token||!open||state!=='lobby'){c?.remove();return}
      if(fresh!==S.map){c?.querySelector('.lc-bar').style.setProperty('--p',.6);await new Promise(r=>setTimeout(r,60));if(mine!==token){c?.remove();return}makeWorld(S.map);const rt=new THREE.WebGLRenderTarget(4,4,{type:THREE.HalfFloatType}),was=renderer.getRenderTarget();renderer.setRenderTarget(rt);const built=renderer.compileAsync(scene,camera);renderer.setRenderTarget(was);await built.catch(()=>{});rt.dispose();if(mine!==token){c?.remove();return}}fresh=null;orbit=0;previewGun();if(c){c.classList.add('out');setTimeout(()=>c.remove(),500)}}
    catch(e){console.error(e);if(c)c.querySelector('.lc-line').textContent='The Arena could not load: '+(e?.message||e)}}
  // Called while the game is still loading: the guns, the map and its shaders.
  async function prepare(){await loadGuns();if(!smack&&MAPS[S.map]?.real)S.map='town';if(MAPS[S.map].real)await loadReal();if(smack)await loadSoldier('bot').catch(e=>console.warn('soldier',e));if(open)return;makeWorld(S.map);camera.position.set(map.X,14,map.Z*.75);camera.lookAt(0,0,0);composer.setSize(renderer.domElement.width,renderer.domElement.height,false);warm(scene,()=>composer.render(.016));sized[0]=sized[1]=0;fresh=S.map}
  let showcase=null,stage=null;
  const stageGun=()=>{const camo=S.camo[S.primary]||'stock',g=makeGun(S.primary);g.camo(unlocked(S,S.primary,camo)?camo:'stock');g.attach(S.classes[S.slot].att);stage.show(g,S.skin||'wraith')};
  function previewGun(){if(!vm)return;const camo=S.camo[S.primary]||'stock';showcase=makeGun(S.primary);showcase.camo(unlocked(S,S.primary,camo)?camo:'stock');showcase.attach(S.classes[S.slot].att);vm.scene.children.filter(o=>o.userData.show).forEach(o=>vm.scene.remove(o));showcase.root.userData.show=true;vm.scene.add(showcase.root)}
  function toLobby(){shutArmoury();useChar(S,'c'+who()%TOYS.length);save(S);hud.count(null);hud.range(null);hud.trick(0);hud.killcam(null);hud.flash(0);hud.nades([]);if(state!=='lobby'&&state!=='off')online.leave();state='lobby';paused=false;hud.playing(false);hud.scoreboard(null);hud.dead(null);unlock();hud.lobby(S,menus);preview()}

  // ---------- input ----------
  const lock=()=>{if(matchMedia('(pointer:coarse)').matches)return;try{hud.look.requestPointerLock()?.catch?.(()=>{})}catch{}};
  const unlock=()=>{if(document.pointerLockElement===hud.look)document.exitPointerLock()};
  function pause(){if(state!=='play'||paused)return;paused=true;keys.clear();me.mouseFire=me.mouseAds=false;unlock();pauseMenu()}
  function pauseMenu(){shutArmoury();hud.playing(true);hud.pause({resume:()=>{paused=false;hud.hideMenu();lock()},classes:()=>chooseClass('Create a Class',pauseMenu,me.alive&&!match.count?'Use from next life':'Use this class'),lobby:toLobby,leave:onExit,code:online.code})}
  function press(n){
    if(state!=='play'){if(n==='b'||n==='pause'){if(hud.picking&&loadout.back())return;if(state==='lobby'){if(hud.picking){shutArmoury();toLobby()}else if(hud.editing)toLobby();else onExit()}else if(state==='pick')toLobby()}return}
    if(paused){if(n==='start'||n==='b'||n==='pause'){if(hud.picking){if(!loadout.back())shut()}else{paused=false;hud.hideMenu()}}return}
    const a=me;sfx.wake();
    if(match.cam?.freeze&&match.cam.wait<=0&&!['back','score','start','pause'].includes(n))return;
    if(match.count>0&&!['up','right','class','back','score','start','pause'].includes(n))return;
    if(n==='right'||n==='class'){openLoadout();return}
    if(!a.alive){if(n==='y'||n==='swap'){openLoadout();return}if((n==='a'||n==='jump'||n==='x'||n==='rt')&&skipCam())return}
    if(n==='a'||n==='jump'){a.jumpBuf=.16;a.held=true}
    else if(n==='b'||n==='crouch'){const r=moves.press({grounded:a.grounded,speed:hypot(a.vx,a.vz),yaw:atan2(a.vx,a.vz),sprinting:moves.m.sprinting,P:OPEN});if(r==='slide'){sfx.slide();view.shake=.12}}
    else if(n==='x'||n==='reload')reloadPress();else if(n==='y'||n==='swap')swapPress();else if(n==='rb'||n==='nade')grenade(false);else if(n==='flash'||n==='lb')grenade(true);else if(n==='left'){a.inspect=.001;a.holdF=clock}else if(n==='melee')knife();else if(n==='r3'){if(KNIVES[S.knife])a.flipHold=clock;else knife()}else if(n==='inspect')inspectKnife();
    else if(n==='l3'){if(base(a.gun.key)==='sniper'&&a.ads>.72){a.breathUntil=clock+4;return}if(a.padSprint)moves.m.tac=moves.m.tacLeft>.3;a.padSprint=true}
    else if(n==='rt')keys.add('PadFire');else if(n==='lt')keys.add('PadAds');
    else if(n==='up')view.third=!view.third;else if(n==='down')moves.m.stance=moves.m.stance==='prone'?'crouch':'prone';
    else if(n==='back'||n==='score')wantBoard=n==='score'?!wantBoard:true;else if(n==='start'||n==='pause')pause();
  }
  function release(n){
    if(!me||!moves)return;
    if(n==='a'||n==='jump')me.held=false;else if(n==='b'||n==='crouch')moves.release();else if(n==='rt')keys.delete('PadFire');else if(n==='lt')keys.delete('PadAds');else if(n==='back')wantBoard=false;else if(n==='x'||n==='reload')me.xDown=null;else if(n==='left')me.holdF=null;else if(n==='r3'){if(me.flipHold!=null){me.flipHold=null;knife()}else me.flipping=false}else if(n==='inspect')me.flipping=false;else if((n==='rb'||n==='nade'||n==='lb'||n==='flash')&&me.windup)me.windup.go=true
  }
  const kd=e=>{if(!open||e.target?.tagName==='INPUT')return;if(e.code==='Escape'){if(hud.picking&&loadout.back())return;if(state==='play'){if(!paused)pause();else if(hud.picking)shut()}else if(state==='lobby'){if(hud.picking){shutArmoury();toLobby()}else if(hud.editing)toLobby();else onExit()}else if(state==='pick')toLobby();return}
    const n=/^Digit([1-5])$/.exec(e.code)?.[1];if(n&&(state==='pick'||state==='play'&&(paused?hud.picking:!me.alive))){pickClass(n-1);return}
    if(e.code==='KeyL'&&(state==='lobby'||state==='play'&&!paused)){openLoadout();return}
    if(state!=='play'||paused)return;if(/^(Key[WASDCRGVFTZQLE]|Arrow|Shift|Space|Tab|Digit)/.test(e.code))e.preventDefault();keys.add(e.code);if(e.repeat)return;sfx.wake();
    if(e.code==='Space')press('jump');if(e.code==='KeyC'||e.code==='ControlLeft')press('crouch');if(e.code==='KeyZ')press('down');if(e.code==='KeyR')press('reload');if(e.code==='Digit1'||e.code==='Digit2')swapPress();if(e.code==='Digit3')swap(2);if(e.code==='KeyG')press('nade');if(e.code==='KeyQ')press('flash');if(e.code==='KeyV')knife();if(e.code==='KeyF')press('left');if(e.code==='KeyE')press('inspect');if(e.code==='KeyT')view.third=!view.third;if(e.code==='Tab')wantBoard=true;if(e.code==='ShiftLeft'||e.code==='ShiftRight')moves.tapSprint()};
  const ku=e=>{keys.delete(e.code);if(!open||!me)return;if(e.code==='Space')release('jump');if(e.code==='KeyC'||e.code==='ControlLeft')release('crouch');if(e.code==='KeyG')release('nade');if(e.code==='KeyQ')release('flash');if(e.code==='KeyR')release('reload');if(e.code==='KeyF')release('left');if(e.code==='KeyE')release('inspect');if(e.code==='Tab')wantBoard=false};
  // In the air a fast flick carries a bit further again, enough for a 1440 with quick swipes. Aiming slowly is unchanged.
  const air=d=>me&&!me.grounded&&Math.abs(d)>20?1.35:1;
  // A quick flick turns further than a slow drag, so a thumb can spin all the way round in mid air.
  // Follows the finger's real speed, not the size of each event, so a slow drag is exact and a flick turns the same on any phone.
  let flickAt=0;
  function flick(d){const now=performance.now(),ms=Math.min(60,Math.max(8,now-flickAt));flickAt=now;return 1+Math.min(2.2,Math.max(0,Math.abs(d)/ms-.6)*1.5)}
  // Aim assist, as Call of Duty gives thumbs and sticks: the look slows a little while an enemy you can see is under the crosshair. Never for a mouse, and never mid air.
  function assist(){if(!me||!me.grounded||state!=='play')return 1;const eye=eyeOf(me);
    return actors.some(o=>{if(!o.alive||o.team===me.team)return false;const x=o.x-eye[0],z=o.z-eye[2],d=Math.hypot(x,z);if(d>45||d<1)return false;const off=Math.atan2(-x,-z)-me.yaw;
      return Math.abs(Math.atan2(Math.sin(off),Math.cos(off)))<Math.atan(.8/d)&&Math.abs(Math.atan2(o.y+1-eye[1],d)-me.pitch)<Math.atan(1.3/d)&&sees(eye,o)})?.6:1}
  const md=e=>{e.stopPropagation();if(state!=='play'||paused)return;sfx.wake();
    if(e.pointerType==='mouse'){if(document.pointerLockElement!==hud.look)lock();if(e.button===0)me.mouseFire=true;if(e.button===2)me.mouseAds=true;return}
    const r=host.getBoundingClientRect(),left=e.clientX-r.left<r.width*.45;try{hud.look.setPointerCapture(e.pointerId)}catch{}
    if(left&&touch.id==null){touch.id=e.pointerId;touch.ox=e.clientX;touch.oy=e.clientY;Object.assign(hud.stick.style,{opacity:1,left:e.clientX-r.left+'px',top:e.clientY-r.top+'px'})}else if(touch.lid==null){touch.lid=e.pointerId;touch.lx=e.clientX;touch.ly=e.clientY}};
  // A second mouse button pressed while one is already down arrives only as a move, so read the buttons off it.
  const buttons=e=>{if(e.pointerType==='mouse'&&me&&state==='play'&&!paused){me.mouseFire=!!(e.buttons&1);me.mouseAds=!!(e.buttons&2)}};
  const mv=e=>{buttons(e);if(document.pointerLockElement===hud.look){if(Math.abs(e.movementX)+Math.abs(e.movementY)<500)turn(e.movementX*.0022*(S.sens||1),e.movementY*.0022*(S.sens||1));return}
    if(e.pointerId===touch.id){let dx=e.clientX-touch.ox,dy=e.clientY-touch.oy;const d=hypot(dx,dy),k=55;if(d>k){dx*=k/d;dy*=k/d}touch.mx=dx/k;touch.my=dy/k;hud.stick.firstChild.style.transform=`translate(${dx}px,${dy}px)`}
    else if(e.pointerId===touch.lid){turn((e.clientX-touch.lx)*.0062*flick(e.clientX-touch.lx)*air(e.clientX-touch.lx)*(S.sens||1)*assist(),(e.clientY-touch.ly)*.0062*(S.sens||1)*assist());touch.lx=e.clientX;touch.ly=e.clientY}};
  const mu=e=>{if(e.pointerType==='mouse'){if(me){if(e.button===0)me.mouseFire=false;if(e.button===2)me.mouseAds=false}return}if(e.pointerId===touch.id){touch.id=null;touch.mx=touch.my=0;hud.stick.style.opacity=0;hud.stick.firstChild.style.transform=''}if(e.pointerId===touch.lid)touch.lid=null};
  const wheel=e=>{e.preventDefault();if(state==='play'&&!paused&&!match.count)swapPress()};
  const plc=()=>{if(document.pointerLockElement===hud.look)locked=true;else{if(locked&&open&&state==='play')pause();locked=false}};
  hud.look.addEventListener('pointerdown',md);hud.look.addEventListener('pointermove',mv);hud.look.addEventListener('pointerup',mu);hud.look.addEventListener('pointercancel',mu);hud.look.addEventListener('wheel',wheel,{passive:false});
  host.addEventListener('contextmenu',e=>e.preventDefault());for(const t of['pointerdown','pointerup','click'])host.addEventListener(t,e=>e.stopPropagation());

  function tick(dt){
    if(state!=='play'||paused&&!online.role)return;
    if(match.count>0){countdown(dt);return}
    if(match.ending>0){runCam(dt);if(camDone())match.ending-=dt;if(match.ending<=0)finish();return}
    // A trick shot replay holds the match still until it has played.
    if(match.cam?.freeze&&match.cam.wait<=0){runCam(dt);if(camDone()){match.cam=null;hud.trick(0)}return}
    runCam(dt);record();
    clock+=dt;if(!match.practice)time-=dt;
    player(dt);for(const a of actors){if(a!==me)bot(a,dt);if(a===me||online.role!=='guest')timers(a,dt)}
    gear.tick(dt);smokes(dt);if(match.practice)restock(dt);
    if(match.strike>0){match.strike-=dt;if(match.strike<=0)for(const a of actors)if(a.team!==me.team&&a.alive){fx.strike(a.x,a.y,a.z);explode(V(a.x,a.y+.4,a.z),3.5,200,me,smack?'Air strike':'Reshoot','#46b4ff')}}
    if(time<=0)finish();
  }

  return{
    get open(){return open},get playing(){return open&&state==='play'&&!paused},get state(){return state},
    show(){if(open)return;open=true;host.hidden=false;addEventListener('keydown',kd);addEventListener('keyup',ku);document.addEventListener('pointerlockchange',plc);sfx.wake();toLobby()},
    prepare,
    hide(){if(!open)return;online.leave();const keep=state==='lobby'&&map;open=false;token++;state='off';host.hidden=true;removeEventListener('keydown',kd);removeEventListener('keyup',ku);document.removeEventListener('pointerlockchange',plc);keys.clear();unlock();hud.playing(false);hud.hideMenu();if(keep){if(showcase){vm.scene.remove(showcase.root);showcase=null}fresh=map.key}else clear()},
    press,release,
    set muted(m){sfx.muted=m},get sound(){return sfx.state},
    resized(){sized[0]=sized[1]=0},
    frame(dt,t){
      if(!open)return;
      if(smack&&state==='lobby'&&stage&&!armoury){stage.tick(t,dt,host);return}
      if(!composer){if(armoury){const c=loadout.viewing;armoury.frame(dt,t,null,base(c?.gun||S.primary),true)}return}fit();
      // Small fixed steps keep fast bullets and jumps honest on a slow machine.
      tick(min(.05,dt));if(state==='play')online.frame(min(.05,dt));if(!open||!composer)return;
      if(armoury){const c=loadout.viewing;armoury.frame(dt,t,null,base(c?.gun||S.primary),true);return}
      if(state==='loading')return;
      for(const f of map.ticks)f(t,dt);fx.tick(paused?0:dt);
      const fp=state==='play'&&me.alive&&!view.third&&!camLive();
      if(state==='lobby'){orbit+=dt*.06;const r=map.X*1.15;camera.position.set(cos(orbit+.7)*r,13+sin(orbit*1.7)*2,sin(orbit+.7)*r*.75);camera.lookAt(0,0,0);camera.fov=host.clientWidth<host.clientHeight?80:55;camera.updateProjectionMatrix();
        fx.passes.hands.enabled=fx.passes.wipe.enabled=!!showcase&&host.clientWidth>800;if(showcase){const vc=vm.camera;vc.aspect=camera.aspect;vc.fov=40;vc.updateProjectionMatrix();showcase.root.position.set(0,-.06,-1.9);showcase.root.rotation.set(sin(t*.7)*.12,PI*.06+sin(t*.35)*.55,.06,'XYZ');showcase.tick(t,dt)}rush.uniforms.get('amt').value=0}
      else if(map){
        if(showcase){vm.scene.remove(showcase.root);showcase=null}
        let scoped=false;if(camLive())filmCam(paused?0:dt,t);else{dress(paused?0:dt,t);scoped=state==='play'?aimCamera(dt,t):false}
        if(state==='play'){const c=camLive()?match.cam:null;hud.killcam(c&&{title:c.kind==='final'?'Final killcam':c.kind==='trick'?(c.spin?c.spin+' trick shot':'Trick shot')+' killcam':'Killcam',name:c.killer===me?'You':c.killer.name,card:c.killer===me?myCard():c.killer.pc,gun:c.gun,victim:c.victim===me?'you':c.victim.name,perks:PERKS.flat().filter(p=>c.killer.perks?.includes(p.key)).map(p=>p.name).join(', '),skip:c.kind==='death'});hud.flash(me.blind>0?me.blind/1.4:0);hud.nades(me.alive?warnings():[]);hud.breath(me.alive&&base(me.gun.key)==='sniper'&&me.ads>.72?me.breath:null)}
        const replay=camLive()?match.cam.view:null;fx.passes.hands.enabled=fx.passes.wipe.enabled=replay?!replay.scoped:fp&&!scoped;
        if(replay){const g=makeViewGun(replay.gun);if(vm.gun!==g)vm.hold(g,twin(replay.gun));if(replay.shot){vm.fired(replay.gun.spec.quiet);g.heat(.3)}vm.update(paused?0:dt,replay.state,camera.aspect);g.tick(t,dt)}
        if(!replay&&fp){const g=makeViewGun(me.gun);if(vm.gun!==g)vm.hold(g,twin(me.gun));me.gunView=g;vm.update(dt,{t,ads:me.ads,sprint:me.sprinting,sliding:me.sliding,speed:me.speed||0,grounded:me.grounded,side:me.side,look:lastLook,reload:me.reverse?1-me.reverse:me.reload,flourish:me.flourish,empty:me.empty,holster:holster(me),bolt:me.bolt,cycle:me.gun.spec.bolt?0:max(0,1-(clock-me.firedAt)*14),inspect:me.inspect||0,melee:me.melee||0,knife:myKnife(),flip:me.flip||0,throw:me.throwT||0,landed:me.landedAt===clock?me.fell:0},camera.aspect);g.tick(t,dt)}
        const spin=hypot(lastLook[0],lastLook[1]);rush.uniforms.get('amt').value=damp(rush.uniforms.get('amt').value,(me.sliding?.035:0)+(me.launched?.03:0)+(moves.m.tac&&me.sprinting?.022:0)+min(.03,spin/4000)*(1-me.ads),9,dt);
        lastLook[0]=lastLook[1]=0;
        if(state==='play'){
          const spec=me.gun.spec,spread=spec.ads+(spec.hip-spec.ads)*(1-me.ads);let range=0;
          if(scoped){const o=eyeOf(me),d=[-sin(me.yaw)*cos(me.pitch),sin(me.pitch),-cos(me.yaw)*cos(me.pitch)];range=trace(o,d).t;if(range>150)range=0}
          hud.update({score,time,hp:me.hp,streak:me.streak,ammo:me.gun.ammo,spare:me.gun.spare,mag:spec.mag,gun:spec.name,nades:me.nades,tacs:me.tacs,reload:me.reload,spread:spread+view.recoil*.3,ads:me.ads,sniper:base(me.gun.key)==='sniper'&&me.alive,style:me.scope||S.scope,range,scoped,keepCross:view.third});
          if(replay)hud.scope(replay.scoped,me.scope||S.scope);
          // Who is under the crosshair.
          let name='';{const o=[camera.position.x,camera.position.y,camera.position.z],f=camera.getWorldDirection(V()),d=[f.x,f.y,f.z],w=trace(o,d),hit=bodies(o,d,me,w.t)[0];if(hit)name=hit.a.name}
          for(const a of actors)if(a.label&&a.team!==me.team)a.label.visible=a.alive&&a.name===name;
          hud.tip(me.safe>0&&me.alive?'Spawn protection':'');
          hud.minimap(map,me,actors,me.uav>0,clock);
          acc+=dt;if(acc>.25){acc=0;hud.scoreboard(wantBoard?actors:null,score)}if(!wantBoard&&hud.board.classList.contains('on'))hud.scoreboard(null);else if(wantBoard&&!hud.board.classList.contains('on'))hud.scoreboard(actors,score)
        }
      }
    },
    render(dt){if(armoury)armoury.render(dt);else if(smack&&state==='lobby'&&stage)stage.render(dt);else composer?.render(dt)},
    // For checking without a person at the controls.
    test:{S,damage,pick:pickClass,loadout:openLoadout,keys,toss,get me(){return me},get actors(){return actors},get map(){return map},get moves(){return moves},get score(){return score},get view(){return view},start:startMatch,lobby:toLobby,press,release,keys,
      card(k,c){const g=makeGun(k);g.camo(c);if(c!=='stock'){g.charge=1}const sc=new THREE.Scene(),cam=new THREE.PerspectiveCamera(24,16/9,.01,20);
        const pm=new THREE.PMREMGenerator(renderer),lit=pm.fromEquirectangular(map?.env||Object.values(realKit().sky)[0].tex);sc.environment=lit.texture;sc.environmentIntensity=.9;sc.background=new THREE.Color('#0d0f14');
        const key=new THREE.DirectionalLight('#fff0dc',2.6);key.position.set(1,2,2);const rim=new THREE.DirectionalLight('#ff7a1a',2.2);rim.position.set(-2,1,-1.5);sc.add(key,rim,g.root);
        for(let i=0;i<30;i++)g.tick(i/10,.1);const box=new THREE.Box3().setFromObject(g.model),mid=box.getCenter(new THREE.Vector3()),size=box.getSize(new THREE.Vector3()),d=Math.max(size.x/1.72,size.y)/2/Math.tan(cam.fov*PI/360)*1.12+size.z;
        cam.position.set(mid.x+d*.18,mid.y+d*.08,mid.z+d);cam.lookAt(mid);const w=renderer.domElement.width,h=renderer.domElement.height;renderer.setViewport(0,0,w/renderer.getPixelRatio(),h/renderer.getPixelRatio());
        const tm=renderer.toneMapping;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.setRenderTarget(null);renderer.render(sc,cam);renderer.toneMapping=tm;const url=renderer.domElement.toDataURL('image/jpeg',.92);lit.dispose();pm.dispose();return url},
      give(k){const g=arm(me,k,'stock',0);g.camo='stock';me.guns[0]=g;equip(me,0)},run(n,dt=1/60){for(let i=0;i<n;i++)tick(dt)},look(x,y,z,tx,ty,tz,fov=62,hands=false){camera.position.set(x,y,z);camera.lookAt(tx,ty,tz);camera.fov=fov;camera.updateProjectionMatrix();const h=fx.passes.hands,was=h.enabled;h.enabled=hands;composer.render(0);h.enabled=was},set(k,v){menus.set(k,v)},end(){finish()},board(v){wantBoard=v},put(x,z,yaw,y=0,pitch=0){Object.assign(me,{x,z,y,yaw,pitch,vx:0,vy:0,vz:0,safe:0})},kill(n=1,info={}){for(const a of actors){if(n<=0)break;if(a.team===1&&a.alive){a.safe=0;damage(a,500,me,{gun:me.gun.spec.name,key:me.gun.key,ads:1,...info});n--}}}},
    dispose(){this.hide();sfx.drop();host.innerHTML=''}
  };
}
