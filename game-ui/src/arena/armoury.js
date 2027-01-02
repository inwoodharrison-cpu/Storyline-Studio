// The class picker's 3D room: five guns on lit pedestals, drawn with the same pipeline as the maps.
import * as THREE from 'three';
import {EffectComposer,RenderPass,EffectPass,BloomEffect,SMAAEffect,ToneMappingEffect,ToneMappingMode,VignetteEffect} from 'postprocessing';
import {N8AOPostPass} from 'n8ao';
import {Reflector} from 'three/addons/objects/Reflector.js';
import {mat} from '../walkDeck.js';
import {CLASSES,makeGun} from './weapons.js';

const{PI,sin,cos,min,max}=Math;
const damp=(a,b,k,dt)=>a+(b-a)*(1-Math.exp(-k*dt));

export function createArmoury(renderer,env,{low,camoFor,locked}){
  const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(34,1,.1,80),own=[];
  const pm=new THREE.PMREMGenerator(renderer),lit_=pm.fromEquirectangular(env);pm.dispose();scene.environment=lit_.texture;scene.environmentIntensity=.8;scene.background=env;scene.backgroundBlurriness=.35;scene.backgroundIntensity=.35;own.push(lit_);
  const SM=document.body.classList.contains('smackops'),C=(studio,smack)=>SM?smack:studio;
  const M={plate:mat('brushed',C('#232c4e','#22252b'),{repeat:3,metal:.8}),white:mat('paint',C('#f3f1ec','#3a3e46'),{repeat:1.5,coat:.8,bump:.8}),brass:mat('brass','#d7a854',{metal:1}),leather:mat('leather',C('#141a33','#16141a'),{repeat:4,coat:.4}),wall:mat('weave',C('#1a2348','#15171d'),{repeat:6,bump:1.6})};
  const glow=(c,k=3)=>new THREE.MeshStandardMaterial({color:'#05070d',emissive:c,emissiveIntensity:k});
  const add=(geo,m,x,y,z,to=scene)=>{const o=new THREE.Mesh(geo,m);o.position.set(x,y,z);o.castShadow=o.receiveShadow=true;to.add(o);return o};
  // A mirror floor under a smoked glass sheet.
  if(!low){const mirror=new Reflector(new THREE.PlaneGeometry(40,24),{textureWidth:1024,textureHeight:512,color:C('#30406a','#2c1d14'),clipBias:.003});mirror.rotation.x=-PI/2;mirror.position.y=-.002;scene.add(mirror);own.push(mirror.getRenderTarget(),mirror.material)}
  const floor=add(new THREE.PlaneGeometry(40,24),new THREE.MeshPhysicalMaterial({color:C('#0a0f22','#0a090b'),metalness:.6,roughness:.34,transparent:true,opacity:low?1:.72,clearcoat:.6}),0,0,0);floor.rotation.x=-PI/2;floor.castShadow=false;
  // Back wall: ribs, panels and light strips.
  for(let i=-8;i<=8;i++){add(new THREE.BoxGeometry(.16,5.6,.3),M.white,i*1.1,2.8,-3.6);add(new THREE.BoxGeometry(.9,5.4,.1),i%2?M.plate:M.wall,i*1.1+.55,2.7,-3.8);add(new THREE.BoxGeometry(.03,4.6,.03),glow(i<0?C('#1e7bff','#7fb4d8'):'#ff6a1a',2.2),i*1.1+.1,2.6,-3.44)}
  add(new THREE.BoxGeometry(19,.14,.4),M.brass,0,.62,-3.45);
  scene.add(new THREE.HemisphereLight(C('#9fc4ff','#c9b8a8'),'#1a1020',.5));
  const key=new THREE.DirectionalLight('#fff0dc',2.4);key.position.set(3,7,5);key.castShadow=true;key.shadow.mapSize.setScalar(low?1024:2048);Object.assign(key.shadow.camera,{left:-7,right:7,top:5,bottom:-3,near:1,far:20});key.shadow.bias=-.0003;key.shadow.radius=5;scene.add(key);
  for(const[x,c]of[[-5,C('#1e7bff','#6aa8d8')],[5,'#ff7a1a']]){const p=new THREE.PointLight(c,26,14,2);p.position.set(x,2.2,1.4);scene.add(p)}
  const beams=[],beam=(color,x)=>{const m=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,uniforms:{c:{value:new THREE.Color(color)},k:{value:.2},time:{value:0}},
      vertexShader:'varying vec3 n,v,p;void main(){p=position;vec4 mv=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);v=-mv.xyz;gl_Position=projectionMatrix*mv;}',
      fragmentShader:'uniform vec3 c;uniform float k,time;varying vec3 n,v,p;float r(vec2 q){return fract(sin(dot(q,vec2(12.9,78.2)))*43758.5);}float ns(vec2 q){vec2 i=floor(q),f=fract(q);f=f*f*(3.-2.*f);return mix(mix(r(i),r(i+vec2(1,0)),f.x),mix(r(i+vec2(0,1)),r(i+1.),f.x),f.y);}void main(){float f=pow(abs(dot(normalize(n),normalize(v))),2.4),u=p.y/3.4+.5,d=.6+.4*ns(vec2(atan(p.z,p.x)*6.,p.y*3.-time*.8));gl_FragColor=vec4(c*f*d*k*u,1.);}'});
    const o=add(new THREE.CylinderGeometry(.14,.74,3.4,32,1,true),m,x,2.1,0);o.castShadow=o.receiveShadow=false;beams.push(m);return m};
  const dotC=document.createElement('canvas');dotC.width=dotC.height=32;{const g=dotC.getContext('2d'),r=g.createRadialGradient(16,16,0,16,16,16);r.addColorStop(0,'#fff');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,32,32)}
  const dot=new THREE.CanvasTexture(dotC);own.push(dot);
  const N=220,pos=new Float32Array(N*3),dust=new THREE.BufferGeometry();dust.setAttribute('position',new THREE.BufferAttribute(pos,3));const motes=new THREE.Points(dust,new THREE.PointsMaterial({color:'#9fd0ff',size:.035,map:dot,transparent:true,opacity:.7,depthWrite:false,blending:THREE.AdditiveBlending}));motes.frustumCulled=false;scene.add(motes);
  const hash=(a,b)=>{const h=sin(a*127.1+b*311.7)*43758.5453;return h-Math.floor(h)};

  const stands=CLASSES.map((c,i)=>{const x=(i-2)*1.72,color=c.key==='premiere'||SM?'#ff6a1a':'#46b4ff',g=new THREE.Group();g.position.x=x;scene.add(g);
    add(new THREE.CylinderGeometry(.6,.68,.12,8),M.plate,0,.06,0,g);add(new THREE.CylinderGeometry(.5,.56,.34,40),M.leather,0,.29,0,g);add(new THREE.CylinderGeometry(.54,.54,.06,40),M.white,0,.49,0,g);
    const ring=add(new THREE.TorusGeometry(.555,.014,10,64),glow(color),0,.525,0,g);ring.rotation.x=PI/2;const ring2=add(new THREE.TorusGeometry(.63,.01,8,64),glow(color,2),0,.13,0,g);ring2.rotation.x=PI/2;
    for(let k=0;k<8;k++){const a=k*PI/4;add(new THREE.SphereGeometry(.022,10,8),M.brass,cos(a)*.525,.44,sin(a)*.525,g)}
    const beamM=beam(color,x),spin=new THREE.Group();spin.position.y=1.12;g.add(spin);
    const gun=makeGun(c.key),closed=locked(c.key);gun.camo(closed?'stock':camoFor(c.key));const k=min(1.75,1.35/gun.spec.length);gun.root.scale.setScalar(k);
    const box=new THREE.Box3().setFromObject(gun.model),mid=box.getCenter(new THREE.Vector3());gun.root.position.copy(mid).multiplyScalar(-k);spin.add(gun.root);
    // A class you have not earned yet is only a hologram of its gun.
    if(closed)gun.model.traverse(o=>{if(o.isMesh){o.material=new THREE.MeshBasicMaterial({color:new THREE.Color('#ff7a1a').multiplyScalar(1.4),wireframe:true,transparent:true,opacity:.22});o.castShadow=false}});
    return{key:c.key,x,g,spin,gun,beamM,ring,hot:0}});

  const composer=new EffectComposer(renderer,{frameBufferType:THREE.HalfFloatType,multisampling:low?0:4});
  composer.addPass(new RenderPass(scene,camera));
  if(!low){const ao=new N8AOPostPass(scene,camera,1,1);Object.assign(ao.configuration,{aoRadius:.4,distanceFalloff:.6,intensity:2.6,halfRes:true,transparencyAware:false});ao.setQualityMode('Medium');composer.addPass(ao)}
  composer.addPass(new EffectPass(camera,new BloomEffect({mipmapBlur:true,intensity:.9,luminanceThreshold:.9,luminanceSmoothing:.2,radius:.68}),new ToneMappingEffect({mode:ToneMappingMode.NEUTRAL}),new VignetteEffect({darkness:.55,offset:.25})));
  composer.addPass(new EffectPass(camera,new SMAAEffect()));
  const size=[0,0];let pan=0;
  return{
    // hover: the class under the pointer. sel: the one you have.
    recamo(att){for(const o of stands)if(!locked(o.key)){o.gun.camo(att?.preview&&att.previewGun===o.key?att.preview:camoFor(o.key));if(o.key===att?.gun)o.gun.attach(att.list)}},
    frame(dt,t,hover,sel,close){
      const s=renderer.getSize(new THREE.Vector2());if(size[0]!==s.x||size[1]!==s.y){size[0]=s.x;size[1]=s.y;composer.setSize(s.x,s.y,false)}
      const aspect=s.x/s.y,wide=aspect>1.25,focus=stands.find(o=>o.key===(hover||sel))||stands[0];camera.aspect=aspect;
      // On a wide screen all five line up over their cards; on a tall one the camera walks to the chosen gun.
      pan=damp(pan,wide&&!close?0:focus.x,6,dt);const half=wide?(close?2.15:4.45):1.05,dist=half/(Math.tan(camera.fov*PI/360)*aspect);
      camera.position.set(pan+sin(t*.25)*.08,1.55+dist*.045,dist);camera.lookAt(pan,close?.9:wide?.56:.35,0);camera.updateProjectionMatrix();
      for(const o of stands){o.hot=damp(o.hot,o===focus?1:0,9,dt);o.spin.position.y=1.08+o.hot*.17+sin(t*1.6+o.x)*.022;o.spin.rotation.y=o.hot<.5?sin(t*.4+o.x)*.22+.25:o.spin.rotation.y+dt*.9*o.hot;o.spin.scale.setScalar(1+o.hot*.12);o.beamM.uniforms.k.value=.12+o.hot*.42;o.beamM.uniforms.time.value=t;o.ring.scale.setScalar(1+o.hot*(.04+sin(t*5)*.02));o.gun.tick(t,dt)}
      for(let i=0;i<N;i++){const u=(hash(i,2)+t*.03*(.4+hash(i,4)))%1;pos[i*3]=(hash(i,1)-.5)*11;pos[i*3+1]=u*3.6;pos[i*3+2]=(hash(i,3)-.6)*4}dust.attributes.position.needsUpdate=true
    },
    render(dt){composer.render(dt)},
    dispose(){composer.dispose();key.shadow.dispose();scene.traverse(o=>o.geometry?.dispose());for(const d of own)d.dispose()}
  };
}
