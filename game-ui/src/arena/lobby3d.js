// Smack Ops 2's lobby: your operator and your weapon in a night-time hangar. Wet floor, light shafts, rising embers, a slow low camera.
import * as THREE from 'three';
import {EffectComposer,RenderPass,EffectPass,BloomEffect,ToneMappingEffect,ToneMappingMode,VignetteEffect,SMAAEffect,NoiseEffect,ChromaticAberrationEffect,BlendFunction} from 'postprocessing';
import {Reflector} from 'three/addons/objects/Reflector.js';
import {realKit} from './realMaps.js';
import {makeSoldier} from './soldier.js';

const{PI,sin,cos,random,pow,max,min}=Math;
const EMBER='#ff5a14',ICE='#3f9dff';

export function createLobby(renderer,env){
  const{tex,prop}=realKit(),phone=matchMedia('(pointer:coarse)').matches,scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(34,1,.05,80),made=[];
  scene.background=new THREE.Color('#05070c');scene.fog=new THREE.FogExp2('#080b14',.062);
  const pm=new THREE.PMREMGenerator(renderer);if(env)scene.environment=pm.fromEquirectangular(env).texture;pm.dispose();scene.environmentIntensity=.34;
  const mat=(k,repeat,tint='#ffffff',o={})=>{const t=tex[k]||{},copy=x=>{if(!x)return null;const c=x.clone();c.repeat.set(...repeat);made.push(c);return c};const m=new THREE.MeshStandardMaterial({color:tint,map:copy(t.map),normalMap:copy(t.normalMap),roughnessMap:copy(t.arm),metalnessMap:copy(t.arm),roughness:1,metalness:t.arm?1:0,...o});made.push(m);return m};
  const add=(geo,m,x,y,z,rx=0,ry=0,rz=0,to=scene)=>{const o=new THREE.Mesh(geo,m);o.position.set(x,y,z);o.rotation.set(rx,ry,rz);o.castShadow=o.receiveShadow=true;to.add(o);made.push(geo);return o};
  const box=(m,x,y,z,w,h,d,ry=0)=>add(new THREE.BoxGeometry(w,h,d),m,x,y+h/2,z,0,ry);
  const glowing=(color,power,o={})=>{const m=new THREE.MeshBasicMaterial({color:new THREE.Color(color).multiplyScalar(power),...o});made.push(m);return m};
  const painted=(w,h,draw)=>{const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;made.push(t);return t};

  // A wet floor: a real mirror under a skin of worn concrete that lets puddles of it through.
  const FLOOR=-1.05;
  if(!phone){const mirror=new Reflector(new THREE.PlaneGeometry(30,20),{textureWidth:1024,textureHeight:1024,color:'#5a6068'});mirror.rotation.x=-PI/2;mirror.position.set(0,FLOOR-.004,-2);scene.add(mirror);made.push({dispose:()=>{mirror.dispose();mirror.geometry.dispose()}})}
  const pools=painted(512,512,(g,w,h)=>{g.fillStyle='#fff';g.fillRect(0,0,w,h);for(let i=0;i<70;i++){const x=random()*w,y=random()*h,r=14+random()*70,s=g.createRadialGradient(x,y,0,x,y,r);s.addColorStop(0,'rgba(0,0,0,.75)');s.addColorStop(.7,'rgba(0,0,0,.35)');s.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=s;g.fillRect(x-r,y-r,r*2,r*2)}});
  pools.colorSpace=THREE.NoColorSpace;
  add(new THREE.PlaneGeometry(30,20),mat('floor',[10,7],'#4a4e57',phone?{}:{transparent:true,alphaMap:pools,opacity:.92,metalness:.25,roughness:.55}),0,FLOOR,-2,-PI/2);
  // hangar back: corrugated door, steel columns, roof beams
  add(new THREE.PlaneGeometry(30,12),mat('wall',[8,3.5],'#30343e'),0,4,-7.2);
  add(new THREE.PlaneGeometry(9,5.4),mat('iron',[3,2],'#3a4150'),1.4,FLOOR+2.7,-7);
  const steel=mat('rust',[1,3],'#2d3038');for(const x of[-8,-3.9,6.4,10])box(steel,x,FLOOR,-6.7,.3,8,.4);for(const z of[-5,-2.4])box(steel,0,4.2,z,26,.25,.3);
  // strip lights, ember one side and ice the other, and a hot line under the door
  const bar=(color,x,y,z,w,h)=>add(new THREE.BoxGeometry(w,h,.05),glowing(color,4.5),x,y,z);
  for(const[x,c]of[[-3.55,ICE],[-3.15,ICE],[6.05,EMBER],[6.75,EMBER]])bar(c,x,1.1,-6.5,.055,3.4);
  bar(EMBER,1.4,FLOOR+.03,-6.94,9,.05);
  const put=(k,x,z,h,ry=0,y=0)=>{const p=prop[k];if(!p)return;const s=h/p.size.y,o=p.o.clone(),g=new THREE.Group();o.position.set(-p.mid.x,-p.b.min.y,-p.mid.z);g.add(o);g.scale.setScalar(s);g.position.set(x,FLOOR+y,z);g.rotation.y=ry;scene.add(g)};
  put('crate',-3.1,-4,1.05,.3);put('crate',-2,-4.7,1.05,-.2);put('crate',-2.8,-4.3,.85,.5,1.05);put('barrel',4.3,-3.9,1.25);put('barrel',5.1,-3.1,1.25,2);put('barrel',-4.9,-2.6,1.25,1);put('barrier',2.2,-5.4,.9,PI/2);put('crate',7,-5,1.3,.1);
  // shafts of light falling through the roof
  const beam=painted(128,256,(g,w,h)=>{const a=g.createLinearGradient(0,0,0,h);a.addColorStop(0,'rgba(255,255,255,.9)');a.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=a;g.beginPath();g.moveTo(w*.38,0);g.lineTo(w*.62,0);g.lineTo(w,h);g.lineTo(0,h);g.filter='blur(9px)';g.fill()});
  const shafts=[[-1.7,-3,.34,ICE,.16],[2.9,-3.6,-.3,'#ffb27a',.14],[.9,-5,.05,'#bcd4ff',.1]].map(([x,z,lean,color,o])=>{const m=new THREE.MeshBasicMaterial({map:beam,color,transparent:true,opacity:o,blending:THREE.AdditiveBlending,depthWrite:false,fog:false});made.push(m);const s=add(new THREE.PlaneGeometry(2.4,6.4),m,x,2.1,z,0,0,lean);s.castShadow=s.receiveShadow=false;return{m,o}});
  // light: warm key in front, ice rim from one shoulder, ember from the other
  const spot=(color,power,from,to,angle,shadow)=>{const l=new THREE.SpotLight(color,power,16,angle,.6,1.5);l.position.set(...from);l.target.position.set(...to);if(shadow){l.castShadow=true;l.shadow.mapSize.setScalar(2048);l.shadow.bias=-.0003;l.shadow.normalBias=.012}scene.add(l,l.target);return l};
  const key=spot('#ffe6cf',34,[-.9,3,2.8],[.55,-.2,0],.6,true),rimI=spot(ICE,150,[-1.9,1.9,-2],[.6,0,0],.55),rimE=spot(EMBER,130,[2.9,1.4,-1.7],[.55,-.1,0],.6);
  const low=new THREE.PointLight(EMBER,5,4,2);low.position.set(.5,-.75,.9);const deep=new THREE.PointLight(ICE,40,11,2);deep.position.set(-3,1,-5);const hot=new THREE.PointLight(EMBER,26,9,2);hot.position.set(2,-.6,-6);
  scene.add(low,deep,hot,new THREE.HemisphereLight('#56688c','#0b0a0c',.5));
  const dot=painted(64,64,g=>{const r=g.createRadialGradient(32,32,1,32,32,32);r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.4,'rgba(255,255,255,.35)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,64,64)});
  const smoke=[...Array(20)].map((_,i)=>{const m=new THREE.SpriteMaterial({map:dot,color:i%3?'#5a6682':'#a25a34',transparent:true,opacity:.085,depthWrite:false}),s=new THREE.Sprite(m);made.push(m);s.scale.setScalar(2+random()*3);scene.add(s);return{s,x:random()*12-6,y:random()*2.4-1.2,z:-1.5-random()*4,v:.05+random()*.12}});
  const N=phone?160:420,pos=new Float32Array(N*3),vel=[...Array(N)].map(()=>[random()*10-5,random(),random()*6-4.6,random()]),sg=new THREE.BufferGeometry();sg.setAttribute('position',new THREE.BufferAttribute(pos,3));
  const sm=new THREE.PointsMaterial({size:.028,map:dot,color:new THREE.Color('#ff8a30').multiplyScalar(5),transparent:true,depthWrite:false,blending:THREE.AdditiveBlending}),embers=new THREE.Points(sg,sm);embers.frustumCulled=false;scene.add(embers);made.push(sg,sm);
  // your operator stands on a lit ring
  const stand=new THREE.Group(),holder=new THREE.Group();scene.add(stand);
  add(new THREE.CylinderGeometry(.66,.72,.07,64),mat('rust',[2,2],'#23252c',{roughness:.5}),0,FLOOR+.02,0,0,0,0,stand);
  const ring=(r,t,color,power)=>add(new THREE.TorusGeometry(r,t,8,96),glowing(color,power),0,FLOOR+.058,0,PI/2,0,0,stand);
  ring(.665,.006,EMBER,4);ring(.6,.0025,EMBER,2);
  // post: bloom, a touch of lens fringe, filmic tones, grain, vignette, then smooth the edges
  const composer=new EffectComposer(renderer,{frameBufferType:THREE.HalfFloatType,multisampling:0});composer.addPass(new RenderPass(scene,camera));
  const grain=new NoiseEffect({blendFunction:BlendFunction.SOFT_LIGHT,premultiply:false});grain.blendMode.opacity.value=.3;
  composer.addPass(new EffectPass(camera,new BloomEffect({mipmapBlur:true,intensity:1.35,luminanceThreshold:.85,radius:.75}),new ToneMappingEffect({mode:ToneMappingMode.ACES_FILMIC}),new VignetteEffect({darkness:.62,offset:.24}),grain));
  if(!phone)composer.addPass(new EffectPass(camera,new ChromaticAberrationEffect({offset:new THREE.Vector2(.0006,.0004),radialModulation:true,modulationOffset:.35})));
  composer.addPass(new EffectPass(camera,new SMAAEffect()));
  let gun=null,man=null,arrived=0,spin=0;const size=new THREE.Vector2(),sized=[0,0],right=new THREE.Vector3(),left=new THREE.Vector3();
  return{
    show(g,wear='wraith'){holder.clear();gun=g;
      if(!man){man=makeSoldier('lobby',wear);if(man){man.root.position.y=FLOOR+.055;stand.add(man.root)}}else man.wear(wear);
      stand.add(holder);if(!g)return;holder.add(g.root);g.root.position.set(0,0,0);g.root.rotation.set(0,0,0)},
    turn(d){spin+=d},
    tick(t,dt,host){renderer.getSize(size);if(sized[0]!==size.x||sized[1]!==size.y){sized[0]=size.x;sized[1]=size.y;composer.setSize(size.x,size.y,false)}
      const w=host.clientWidth,h=host.clientHeight||1,tall=w<h;arrived=min(1,arrived+dt*.8);const e=1-pow(1-arrived,3);
      camera.aspect=w/h;camera.fov=tall?52:34;camera.updateProjectionMatrix();
      // A slow push in from low down.
      camera.position.set(sin(t*.11)*.14,-.08+sin(t*.17)*.04,(tall?4.6:3.5)+(1-e)*1.1);camera.lookAt(0,tall?.02:-.08,0);
      // Wide screens stand him right of the menu; tall ones stand him above it.
      stand.position.set(tall?0:.56*min(1.25,w/h/1.78),tall?.52:0,0);stand.rotation.y=-.32+spin+sin(t*.15)*.07-(1-e)*.8;
      const short=gun&&gun.spec.length<.45,breathe=sin(t*1.5)*.006;
      holder.position.set(short?-.2:-.17,(short?-.02:.02)+breathe,short?.34:.27);holder.rotation.set(0,short?-.55:-.12,short?-.22:-.32+breathe,'YZX');
      stand.updateMatrixWorld(true);gun?.tick?.(t,dt);
      if(man){holder.localToWorld(right.set(0,-.035,0));holder.localToWorld(left.set(short?.01:min(.36,gun?gun.spec.length*.36:.3),-.01,short?0:.01));man.tick(t,dt,{hands:[right,left]})}
      for(const p of smoke){p.x+=p.v*dt;if(p.x>7)p.x=-7;p.s.position.set(p.x,p.y+sin(t*.3+p.z)*.15,p.z)}
      for(let i=0;i<N;i++){const v=vel[i],u=(v[1]+t*(.03+v[3]*.09))%1;pos[i*3]=v[0]+sin(t*.9+i)*.18+u*.5;pos[i*3+1]=FLOOR+u*3.4;pos[i*3+2]=v[2]}sg.attributes.position.needsUpdate=true;
      shafts.forEach((s,i)=>s.m.opacity=s.o*(.8+sin(t*.6+i*2)*.2));
      key.intensity=34*(1+(random()<.01?-.3:0));rimI.intensity=150+sin(t*1.1)*18;rimE.intensity=130+sin(t*1.7)*22},
    render(dt){composer.render(dt)},
    dispose(){composer.dispose();for(const m of made)m.dispose?.();scene.environment?.dispose()}
  };
}
