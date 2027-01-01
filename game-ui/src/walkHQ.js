// The Storyline building itself, the one on the outside view with the tower beside it, standing at the head of the town.
// The same models the studio's front page uses, with their light already painted in. You can walk up to it and onto
// both floors' open front; the inside is only drawn when you are close, so the town stays quick.
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {shared} from './walkKit.js';

// Where the works sits: its ground floor starts here, and its yard runs down to the back of the high street.
export const HQ={x:-18,z:-106};
export const onHQ=(x,z,m=0)=>x>HQ.x-90-m&&x<HQ.x+120+m&&z<-58+m&&z>HQ.z-60-m;

export function buildHQ(p){
  const root=new THREE.Group();root.position.set(HQ.x,.06,HQ.z);root.name='hq';p.group.add(root);
  const loader=new GLTFLoader();loader.setMeshoptDecoder(MeshoptDecoder);
  const paints={w_painted:new THREE.MeshBasicMaterial({vertexColors:true}),w_lit:new THREE.MeshBasicMaterial({vertexColors:true,color:new THREE.Color(1.25,1.25,1.25)}),
    w_gloss:new THREE.MeshStandardMaterial({vertexColors:true,roughness:.08,metalness:.55,envMapIntensity:1.5,color:new THREE.Color(1.6,1.6,1.6)}),
    w_floor:new THREE.MeshBasicMaterial({vertexColors:true,color:'#a9b6d2'}),
    w_fence:new THREE.MeshStandardMaterial({color:'#cfe6ff',roughness:.05,metalness:.1,transparent:true,opacity:.14,depthWrite:false,side:THREE.DoubleSide})};
  // What stands between you and the camera melts away, as it does everywhere else in the game.
  for(const m of Object.values(paints)){m.onBeforeCompile=s=>{s.uniforms.arm=shared.arm;s.vertexShader='varying vec3 vSee;\n'+s.vertexShader.replace('#include <project_vertex>','#include <project_vertex>\nvSee=mvPosition.xyz;');
      s.fragmentShader='uniform float arm;varying vec3 vSee;\n'+s.fragmentShader.replace('#include <map_fragment>','#include <map_fragment>\nif(arm>1.){float d_=-vSee.z,k_=min(smoothstep(.7,2.2,length(vSee)),max(smoothstep(.8,1.7,length(vSee.xy)),smoothstep(arm-1.1,arm-.5,d_)));if(fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))>k_)discard;}')};m.customProgramCacheKey=()=>'hq'}
  const add=(url,y=0)=>new Promise(done=>loader.load(url.href,g=>{g.scene.traverse(o=>{if(!o.isMesh)return;o.material=paints[o.material.name]||o.material;o.castShadow=o.receiveShadow=false;o.matrixAutoUpdate=false;o.updateMatrix()});g.scene.position.y=y;root.add(g.scene);done(g.scene)},undefined,()=>done(null)));
  let floors=[],asked=false;
  // The front-page model came with lawns and trees; there is no grass out here, so those faces are left out.
  const clearPlanting=g=>g?.traverse(o=>{const c=o.isMesh&&o.geometry.attributes.color;if(!c)return;const geo=o.geometry,ix=geo.index?geo.index.array:null,n=ix?ix.length:c.count,keep=[];
    const green=v=>{const r=c.getX(v),gr=c.getY(v),b=c.getZ(v);return gr>r*1.18&&gr>b*1.18};
    for(let i=0;i<n;i+=3){const t=ix?[ix[i],ix[i+1],ix[i+2]]:[i,i+1,i+2];if(t.filter(green).length<2)keep.push(...t)}geo.setIndex(keep)});
  add(new URL('./outside.glb',import.meta.url)).then(clearPlanting);
  p.ticks.push(()=>{const f=shared.feet.value,near=f.z<HQ.z+55&&Math.abs(f.x-HQ.x-18)<80;
    if(near&&!asked){asked=true;Promise.all([add(new URL('./factory-world.glb',import.meta.url)),add(new URL('./studio-floor.glb',import.meta.url),7.4)]).then(l=>floors=l.filter(Boolean))}
    for(const s of floors)s.visible=near});
  const solid=(x,z,w,h,d)=>p.solid(HQ.x+x,0,HQ.z+z,w,h,d,false);
  solid(18,-6.6,56,14,.6);            // back wall
  solid(-11,-2.25,2,14,8.5);solid(47,-2.25,2,14,8.5);   // the two ends
  solid(18,.9,44,1.1,1.1);            // the belt that carries the videos
  solid(-24.3,-3,11,27,11);           // the tower
}
