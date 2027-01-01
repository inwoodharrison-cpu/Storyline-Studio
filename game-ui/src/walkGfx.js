// How the floor is lit and finished: soft shadows, contact shading, glow, colour grade,
// rim light on the characters, shafts of light, drifting dust and a polished floor.
import * as THREE from 'three';
import {EffectComposer,RenderPass,EffectPass,BloomEffect,SMAAEffect,SMAAPreset,ToneMappingEffect,ToneMappingMode,HueSaturationEffect,BrightnessContrastEffect,VignetteEffect} from 'postprocessing';
import {N8AOPostPass} from 'n8ao';
import {Reflector} from 'three/addons/objects/Reflector.js';

// high: everything. medium: no mirror floor. low: phones and slow machines.
export const LEVELS=['low','medium','high'];
export const LEVEL={
  high:{ratio:1.5,shadow:2048,ao:true,mirror:true,smaa:SMAAPreset.HIGH},
  medium:{ratio:1.35,shadow:2048,ao:true,mirror:false,smaa:SMAAPreset.MEDIUM},
  low:{ratio:1.35,shadow:1024,ao:false,mirror:false,smaa:SMAAPreset.LOW}
};
export const autoLevel=()=>matchMedia('(pointer:coarse)').matches||(navigator.hardwareConcurrency||8)<6?'low':'high';

// A thin bright edge on the side facing away, so characters stand out from what is behind them.
export function rimLight(root,color='#bfd8ff',strength=.5){
  const done=new Map();
  root.traverse(o=>{if(!o.isMesh||!o.material?.isMeshStandardMaterial)return;let m=done.get(o.material);
    if(!m){m=o.material.clone();const tint={value:new THREE.Color(color).multiplyScalar(strength)};
      m.onBeforeCompile=shader=>{shader.uniforms.rimTint=tint;shader.fragmentShader='uniform vec3 rimTint;\n'+shader.fragmentShader.replace('#include <opaque_fragment>','outgoingLight+=rimTint*(.15+.85*smoothstep(.01,.2,dot(diffuseColor.rgb,vec3(.3,.6,.1))))*pow(1.-saturate(dot(normal,normalize(vViewPosition))),3.)*(.35+.65*saturate(normal.y+.5));\n#include <opaque_fragment>')};
      m.customProgramCacheKey=()=>'rim';done.set(o.material,m)}
    o.material=m});
}

const canvasMap=(w,h,draw)=>{const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t};
const seeded=()=>{let s=7;return()=>(s=(s*16807)%2147483647)/2147483647};

// Floorboards, each a slightly different shade with grain, so the floor is not one flat colour.
export function boards(){
  const r=seeded(),t=canvasMap(1024,1024,(g,W,H)=>{const rows=12,rh=H/rows;
    for(let y=0;y<rows;y++){let x=-r()*300;while(x<W){const len=260+r()*380,light=54+r()*9;g.fillStyle='hsl('+(25+r()*6)+' '+(52+r()*10)+'% '+light+'%)';g.fillRect(x,y*rh,len,rh);
      g.strokeStyle='hsla(20,55%,28%,.14)';for(let k=0;k<5;k++){const gy=y*rh+8+r()*(rh-16);g.lineWidth=1+r()*2;g.beginPath();g.moveTo(x,gy);g.bezierCurveTo(x+len*.3,gy+r()*10-5,x+len*.7,gy+r()*10-5,x+len,gy+r()*6-3);g.stroke()}
      g.fillStyle='hsla(20,50%,22%,.5)';g.fillRect(x,y*rh,3,rh);x+=len}
      g.fillStyle='hsla(20,50%,22%,.45)';g.fillRect(0,y*rh,W,3)}});
  t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=8;return t;
}

const softDot=()=>canvasMap(64,64,(g)=>{const d=g.createRadialGradient(32,32,0,32,32,32);d.addColorStop(0,'#ffff');d.addColorStop(.4,'#fff7');d.addColorStop(1,'#fff0');g.fillStyle=d;g.fillRect(0,0,64,64)});
// A cone of lit air: brightest at the lamp, fading toward the floor and at its edges.
const shaft=color=>new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,
  uniforms:{tint:{value:new THREE.Color(color)}},
  vertexShader:'varying float h;varying float e;void main(){h=uv.y;vec4 p=modelViewMatrix*vec4(position,1.);e=abs(dot(normalize(normalMatrix*normal),normalize(-p.xyz)));gl_Position=projectionMatrix*p;}',
  fragmentShader:'uniform vec3 tint;varying float h;varying float e;void main(){gl_FragColor=vec4(tint,pow(h,1.6)*pow(e,2.)*.13);}'});

// Everything that is only there to be looked at.
export function atmosphere(scene,{lamps,pools,hall}){
  const made=new THREE.Group();scene.add(made);
  const cone=new THREE.CylinderGeometry(.6,2.7,5.8,32,1,true),beam=shaft('#ffdca8'),dot=softDot();
  for(const[x,z]of lamps){const m=new THREE.Mesh(cone,beam);m.position.set(x,2.95,z);made.add(m)}
  // Light landing on the floor and taking the colour of the place: a cheap stand-in for bounced light.
  const flat=new THREE.PlaneGeometry(1,1);
  for(const[x,z,size,color,opacity]of pools){const m=new THREE.Mesh(flat,new THREE.MeshBasicMaterial({map:dot,color,transparent:true,opacity,depthWrite:false,blending:THREE.AdditiveBlending}));m.rotation.x=-Math.PI/2;m.position.set(x,.1,z);m.scale.setScalar(size);made.add(m)}
  const r=seeded(),n=700,at=new Float32Array(n*3);for(let i=0;i<n;i++){at[i*3]=(r()-.5)*hall.x*2;at[i*3+1]=.3+r()*6;at[i*3+2]=(r()-.5)*hall.z*2}
  const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(at,3));
  const motes=new THREE.Points(geo,new THREE.PointsMaterial({map:dot,color:'#ffe6bd',size:.07,transparent:true,opacity:.65,depthWrite:false,blending:THREE.AdditiveBlending}));made.add(motes);
  return{tick(t){motes.position.set(Math.sin(t*.11)*.7,Math.sin(t*.17)*.35,Math.cos(t*.09)*.7)}};
}

// A faint mirror laid over the boards, like varnish.
function varnish(hall){
  const m=new Reflector(new THREE.PlaneGeometry(hall.x*2,hall.z*2),{textureWidth:768,textureHeight:768,multisample:0,shader:{
    uniforms:{color:{value:null},tDiffuse:{value:null},textureMatrix:{value:null}},
    vertexShader:'uniform mat4 textureMatrix;varying vec4 vUv;varying vec3 w;void main(){vUv=textureMatrix*vec4(position,1.);w=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:'uniform sampler2D tDiffuse;varying vec4 vUv;varying vec3 w;void main(){vec2 p=vUv.xy/vUv.w;vec3 c=vec3(0.);for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)c+=texture2D(tDiffuse,p+vec2(x,y)*.0035).rgb;c/=9.;float low=1.-abs(normalize(cameraPosition-w).y);gl_FragColor=vec4(c,.07+.3*low*low*low);}'}});
  m.material.transparent=true;m.material.depthWrite=false;m.rotation.x=-Math.PI/2;m.position.y=.006;return m;
}

export function createLook(renderer,scene,camera,hall){
  renderer.toneMapping=THREE.NoToneMapping;renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFShadowMap;
  // Warm light bouncing up off the boards, cool light falling from the roof.
  const hemi=new THREE.HemisphereLight('#cfd9ff','#d9945c',1.15);scene.add(hemi);
  const sun=new THREE.DirectionalLight('#ffe6c2',2.35);sun.castShadow=true;scene.add(sun,sun.target);
  const back=new THREE.DirectionalLight('#8f7bff',.75);back.position.set(10,7,-14);scene.add(back);
  Object.assign(sun.shadow.camera,{left:-19,right:19,top:19,bottom:-19,near:1,far:60});sun.shadow.bias=-.0004;sun.shadow.normalBias=.03;sun.shadow.radius=3;
  let composer=null,level='',mirror=null,size={w:1,h:1},shiny=true,colour=null,sat=.13,angle=[-11,24,13];
  const build=name=>{level=name;const q=LEVEL[name];composer?.dispose();
    sun.shadow.map?.dispose();sun.shadow.map=null;sun.shadow.mapSize.set(q.shadow,q.shadow);
    if(mirror){scene.remove(mirror);mirror.geometry.dispose();mirror.dispose();mirror=null}
    if(q.mirror){mirror=varnish(hall);mirror.visible=shiny;scene.add(mirror)}
    composer=new EffectComposer(renderer,{frameBufferType:THREE.HalfFloatType,multisampling:0});
    composer.addPass(new RenderPass(scene,camera));
    if(q.ao){const ao=new N8AOPostPass(scene,camera,size.w,size.h);Object.assign(ao.configuration,{aoRadius:1.1,distanceFalloff:1,intensity:2.6,halfRes:true,transparencyAware:false});ao.configuration.color=new THREE.Color('#1c0f33');ao.setQualityMode(name==='high'?'Medium':'Performance');composer.addPass(ao)}
    const bloom=new BloomEffect({mipmapBlur:true,intensity:name==='low'?.5:.7,luminanceThreshold:.88,luminanceSmoothing:.2,radius:.65});
    composer.addPass(new EffectPass(camera,bloom,new ToneMappingEffect({mode:ToneMappingMode.NEUTRAL}),colour=new HueSaturationEffect({saturation:sat}),new BrightnessContrastEffect({contrast:.07}),new VignetteEffect({darkness:.42,offset:.3})));
    composer.addPass(new EffectPass(camera,new SMAAEffect({preset:q.smaa})));
  };
  return{
    get level(){return level},
    resize(w,h,name,ratio){size={w,h};if(name!==level)build(name);renderer.setPixelRatio(ratio);composer.setSize(w,h)},
    // The shadow box travels with the player, moved in whole shadow pixels so edges do not crawl.
    follow(x,z,y=0){const step=38/sun.shadow.mapSize.x,sx=Math.round(x/step)*step,sz=Math.round(z/step)*step;sun.position.set(sx+angle[0],y+24,sz+angle[2]);sun.target.position.set(sx,y,sz)},
    // The light and air of a place; nothing given means the factory.
    mood(m){shiny=!m;if(mirror)mirror.visible=shiny;sun.color.set(m?.lamp||'#ffe6c2');sun.intensity=m?.light??2.35;hemi.color.set(m?.up||'#cfd9ff');hemi.groundColor.set(m?.down||'#d9945c');hemi.intensity=m?.95:1.15;scene.environmentIntensity=m?.3:.42;back.intensity=m?.3:.75;angle=m?[m.at[0]*22,24,m.at[2]<0?-9:13]:[-11,24,13];scene.fog.color.set(m?.fog||'#3a2a6b');scene.fog.near=m?.near||38;scene.fog.far=m?.far||90;scene.background.set(m?.fog||'#2a1d55')},
    drain(k){const v=.13-k*.8;if(Math.abs(v-sat)>.004){sat=v;if(colour)colour.saturation=v}},
    render(dt){composer.render(dt)},
    dispose(){composer?.dispose();mirror?.geometry.dispose();mirror?.dispose();sun.shadow.map?.dispose()}
  };
}
