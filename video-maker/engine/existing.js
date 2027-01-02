import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {clone} from 'three/addons/utils/SkeletonUtils.js';
const CAST={ 'big-ears':{h:4.5,y:1.675,w:.16},'ginger-man':{h:6.2,y:1.86,w:.11},'wide-head':{h:4.1,y:1.22,w:.15},'pineapple-man':{h:5.5,y:1.5,w:.13},'tiny-grandad':{h:3.6,y:.498,w:.12,of:true,x:-.14}};
const LIB={};
export async function loadExisting(){
 const loader=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
 await Promise.all(Object.keys(CAST).map(async k=>{LIB[k]=(await loader.loadAsync('../assets/cast/'+k+'.glb')).scene;}));
}
const v=()=>new THREE.Vector3(), rad=Math.PI/180;
const proxyGeo=new THREE.BoxGeometry(1,1,1), proxyMat=new THREE.MeshBasicMaterial({visible:false});
export function existingChar(spec){
 const info=CAST[spec.existing], original=LIB[spec.existing];
 if(!info||!original) throw Error('Missing exact character: '+spec.existing);
 const asset=clone(original), root=new THREE.Group(), lift=new THREE.Group();
 const isGrandad=spec.existing==='tiny-grandad'; 
 // Quantized skinned source is collapsed by this Three revision's bound calculation.
 // Use its exact unmodified rest-pose textured mesh for this draft; animate whole-body weight and motion.
 if(isGrandad){const skins=[];asset.traverse(o=>{if(o.isSkinnedMesh)skins.push(o)});for(const sk of skins){const mesh=new THREE.Mesh(sk.geometry,sk.material);mesh.name='GrandadExactRest';mesh.position.copy(sk.position);mesh.quaternion.copy(sk.quaternion);mesh.scale.copy(sk.scale);sk.parent.add(mesh);sk.removeFromParent();}}

 root.add(lift);lift.add(asset);
 asset.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true;if(o.isSkinnedMesh){o.frustumCulled=false;o.skeleton.update();o.computeBoundingBox();}}});
 asset.updateMatrixWorld(true);
 const bounding=new THREE.Box3().setFromObject(asset), size=bounding.getSize(v()), center=bounding.getCenter(v()), h=info.h;
 const k=h/size.y; 
 const find=(...names)=>names.map(n=>asset.getObjectByName(n)).find(Boolean);
 const rigHead=find('head','Head'), torso=find('body','Spine'), left=find('arm_n','LeftArm'),right=find('arm_p','RightArm'),ll=find('leg_n','LeftUpLeg'),rl=find('leg_p','RightUpLeg');
 const eyes=[],brows=[],targets=[];
 asset.traverse(o=>{if(o.isMesh){const c=o.material?.color?.getHexString(); if(c==='0a0706')eyes.push([o,o.scale.clone()]);if(c==='3a2214')brows.push([o,o.rotation.z]); if(o.isSkinnedMesh)targets.push(o);}});
 if(isGrandad)asset.traverse(o=>{if(o.isMesh)targets.push(o)});if(!targets.length)rigHead?.traverse(o=>{if(o.isMesh)targets.push(o)});
 const ray=new THREE.Raycaster(), y=info.of?bounding.max.y*info.y:info.y, x=info.x??0;
 ray.set(new THREE.Vector3(x,y,bounding.max.z+2),new THREE.Vector3(0,0,-1));
 const hit=ray.intersectObjects(targets,false)[0];
 let lips;
 if(hit&&rigHead){
   lips=new THREE.Group(); lips.position.set(x,y,hit.point.z+.012);
   const mat=new THREE.MeshStandardMaterial({color:0x62291d,roughness:.46});
   const mouth=new THREE.Mesh(new THREE.SphereGeometry(info.w*.47,16,10),mat);mouth.scale.set(1,.11,.2); lips.add(mouth);asset.add(lips);asset.updateMatrixWorld(true);if(!isGrandad)rigHead.attach(lips);lips.userData.mouth=mouth;
 }
 asset.scale.setScalar(k);asset.position.set(-center.x*k,-bounding.min.y*k,-center.z*k);asset.updateMatrixWorld(true);
 let headCenter,headSize;
 if(rigHead&&!isGrandad&&!targets.some(o=>o.isSkinnedMesh)){const hb=new THREE.Box3().setFromObject(rigHead);headCenter=hb.getCenter(v());headSize=hb.getSize(v());}
 else{headCenter=new THREE.Vector3(-h*.13,h*.60,0);headSize=new THREE.Vector3(h*.47,h*.36,h*.33);}
 const head=new THREE.Group();head.position.copy(headCenter);lift.add(head);const hidden=new THREE.Mesh(proxyGeo,proxyMat);hidden.scale.copy(headSize);head.add(hidden);
 const fallback=()=>new THREE.Group(); const armProxy=(bone,side)=>{const p=new THREE.Group();lift.add(p);p.position.set(side*h*.21,h*.53,0);const hand=new THREE.Group();hand.position.set(0,-h*.22,.1);p.add(hand);p.userData.hand=hand;return p;};
 const P={head,armL:armProxy(left,-1),armR:armProxy(right,1),torso:torso||fallback(),legL:ll||fallback(),legR:rl||fallback()};
 const rest=new Map();for(const o of [rigHead,torso,left,right,ll,rl].filter(Boolean))rest.set(o,o.quaternion.clone());
 function bend(o,a,b,c,limit=1){if(!o)return;const q=new THREE.Quaternion().setFromEuler(new THREE.Euler((a||0)*rad*limit,(b||0)*rad*limit,(c||0)*rad*limit,'XYZ'));o.quaternion.copy(rest.get(o)).multiply(q);}
 const st={size:1,head:1,neck:0,belly:1,shoes:1}, C={root,P,spec,st,scaleK:h/5.3,height:()=>h*st.size,topY:()=> (isGrandad?h*.80:h)*st.size,headY:()=>headCenter.y*st.size,setTraits(o){Object.assign(st,o);root.scale.setScalar(st.size);},
 tint(){},
 setFace(o){let exp=o.expr||'neutral',gap=({shock:.8,scared:.9,worried:.4,confused:.25,laugh:.65,smirk:.12,smile:.16,proud:.12})[exp]||.1;if(o.mouth?.open)gap=Math.max(gap,o.mouth.open);if(lips){lips.userData.mouth.scale.set(exp==='shock'?.66:1,Math.max(.08,gap),.22);lips.rotation.z=exp==='confused'?.18:0;}for(const [e,s] of eyes)e.scale.set(s.x,s.y*(o.blink?.1:1),s.z);for(const [e,z] of brows)e.rotation.z=z+(exp==='worried'?.08:exp==='shock'?.05:0);},
 pose(p){if(isGrandad){const stride=(p.legL||[0])[0]||0;lift.rotation.set((p.torso?.[0]||0)*rad*.4,0,stride*rad*.09);lift.position.y=(p.lift||0)*.4+Math.abs(stride)*.004;return;}const a=p.armL||[0,0],b=p.armR||[0,0],h0=p.head||[0,0,0],t=p.torso||[0,0,0];bend(left,-a[0],0,-a[1],.72);bend(right,-b[0],0,b[1],.72);bend(ll,-(p.legL||[0])[0],0,0,.65);bend(rl,-(p.legR||[0])[0],0,0,.65);bend(rigHead,...h0,.75);bend(torso,t[0],t[1],t[2],.36);lift.position.y=(p.lift||0)*.62;P.armL.rotation.set(-a[0]*rad,0,-a[1]*rad);P.armR.rotation.set(-b[0]*rad,0,b[1]*rad);}
 };return C;
}
