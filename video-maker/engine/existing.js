import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {clone} from 'three/addons/utils/SkeletonUtils.js';
import {applyOutfit} from './outfits.js';
const CAST={ 'big-ears':{h:4.5,y:1.675,w:.16},'ginger-man':{h:6.2,y:1.86,w:.11},'wide-head':{h:4.1,y:1.22,w:.15},'pineapple-man':{h:5.5,y:1.5,w:.13},'tiny-grandad':{h:3.6,y:.498,w:.12,of:true,x:-.14}};
const LIB={};
export async function loadExisting(){
 const loader=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
 await Promise.all(Object.keys(CAST).map(async k=>{LIB[k]=(await loader.loadAsync('../assets/cast/'+k+'.glb')).scene;}));
}
const v=()=>new THREE.Vector3(),rad=Math.PI/180,xAxis=v().set(1,0,0),yAxis=v().set(0,1,0),zAxis=v().set(0,0,1);
const proxyGeo=new THREE.BoxGeometry(1,1,1),proxyMat=new THREE.MeshBasicMaterial({visible:false});
function rawBounds(o){const bounds=new THREE.Box3();o.updateMatrixWorld(true);o.traverse(m=>{if(m.isMesh&&m.geometry?.attributes.position){if(!m.geometry.boundingBox)m.geometry.computeBoundingBox();bounds.union(m.geometry.boundingBox.clone().applyMatrix4(m.matrixWorld));}});return bounds;}
function headWeightedBounds(skins){
 const box=new THREE.Box3();
 for(const mesh of skins){
   const {position,skinIndex,skinWeight}=mesh.geometry.attributes;
   const heads=new Set(mesh.skeleton.bones.flatMap((b,i)=>/^(head|head_end|headfront|neck)$/i.test(b.name)?[i]:[]));
   if(!position||!skinIndex||!skinWeight||!heads.size)continue;
   for(let i=0;i<position.count;i+=2){
     let w=0;for(let k=0;k<4;k++){const j=skinIndex.getComponent(i,k);if(heads.has(j))w+=skinWeight.getComponent(i,k);}
     if(w>=.55)box.expandByPoint(v().fromBufferAttribute(position,i).applyMatrix4(mesh.matrixWorld));
   }
 }return box;
}
const worldPoint=(o)=>o.getWorldPosition(v());
export function existingChar(spec){
 const info=CAST[spec.existing],original=LIB[spec.existing];
 if(!info||!original)throw Error('Missing exact character: '+spec.existing);
 const asset=clone(original),root=new THREE.Group(),lift=new THREE.Group(),grandad=spec.existing==='tiny-grandad';
 root.add(lift);lift.add(asset);
 const skins=[];asset.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true;if(o.isSkinnedMesh){o.frustumCulled=false;skins.push(o);}}});
 // Quantized source positions are large integers but mesh node transforms
 // decode them. Bound the exact rest geometry in world units (not a stale
 // skinned bounding box), retaining the original skeleton/weights/materials.
 asset.updateMatrixWorld(true);for(const sk of skins)sk.skeleton.update();
 const bounding=rawBounds(asset),size=bounding.getSize(v()),center=bounding.getCenter(v()),h=info.h;
 if(!Number.isFinite(size.y)||size.y<=0)throw Error('Invalid exact cast geometry: '+spec.existing);
 const k=h/size.y, find=(...names)=>names.map(n=>asset.getObjectByName(n)).find(Boolean);
 const rigHead=find('head','Head'),torso=find('body','Spine'),left=find('arm_n','RightArm'),right=find('arm_p','LeftArm'),ll=find('leg_n','RightUpLeg'),rl=find('leg_p','LeftUpLeg');
 const lf=find('RightForeArm'),rf=find('LeftForeArm'),lh=find('RightHand'),rh=find('LeftHand'),lk=find('RightLeg'),rk=find('LeftLeg'),feet=[find('RightFoot'),find('LeftFoot')].filter(Boolean);
 const eyes=[],brows=[],targets=[];
 function facialPart(o){if(!o.geometry.boundingBox)o.geometry.computeBoundingBox();return {o,scale:o.scale.clone(),position:o.position.clone(),quaternion:o.quaternion.clone(),center:o.geometry.boundingBox.getCenter(v())};}
 function aroundCenter(part,sy=1,angle=0){const {o,scale,position,quaternion,center}=part,old=center.clone().multiply(scale).applyQuaternion(quaternion);o.scale.copy(scale);o.scale.y*=sy;o.quaternion.copy(quaternion).multiply(new THREE.Quaternion().setFromAxisAngle(zAxis,angle));o.position.copy(position).add(old).sub(center.clone().multiply(o.scale).applyQuaternion(o.quaternion));}
 rigHead?.traverse(o=>{if(o.isMesh){const n=o.material?.name,c=o.material?.color?.getHexString();if(n==='black'||c==='0a0706')eyes.push(facialPart(o));if(n==='brow'||c==='3a2214')brows.push(facialPart(o));targets.push(o);}});
 if(grandad)targets.push(...skins);
 const ray=new THREE.Raycaster(),y=info.of?bounding.max.y*info.y:info.y,x=info.x??0;
 ray.set(new THREE.Vector3(x,y,bounding.max.z+2),new THREE.Vector3(0,0,-1));
 const hit=ray.intersectObjects(targets,false)[0];let lips;
 if(hit&&rigHead){
   lips=new THREE.Group();lips.position.set(x,y,hit.point.z+.012);
   const mat=new THREE.MeshStandardMaterial({color:0x62291d,roughness:.48});
   const mouth=new THREE.Mesh(new THREE.SphereGeometry(info.w*.47,16,10),mat);mouth.scale.set(1,.11,.2);lips.add(mouth);
   asset.add(lips);asset.updateMatrixWorld(true);rigHead.attach(lips);lips.userData.mouth=mouth;
 }
 asset.scale.setScalar(k);asset.position.set(-center.x*k,-bounding.min.y*k,-center.z*k);asset.updateMatrixWorld(true);
 for(const sk of skins)sk.skeleton.update();
 let hb=grandad?headWeightedBounds(skins):rigHead?rawBounds(rigHead):new THREE.Box3();
 if(hb.isEmpty())hb.set(v().set(-h*.37,h*.42,-h*.165),v().set(h*.10,h*.78,h*.165));
 const headCenter=hb.getCenter(v()),headSize=hb.getSize(v());
 const head=new THREE.Group(),hidden=new THREE.Mesh(proxyGeo,proxyMat);head.position.copy(headCenter);hidden.scale.copy(headSize);head.add(hidden);lift.add(head);
 root.updateMatrixWorld(true);if(rigHead)rigHead.attach(head);
 // Hand markers follow the actual articulated hand/arm rather than a
 // fixed invented chest-height point. This also aligns held props.
 function armProxy(bone,handBone,side){
   const p=new THREE.Group(),hand=new THREE.Group();lift.add(p);p.add(hand);p.userData.hand=hand;
   let at;
   if(handBone){
     at=worldPoint(handBone);const tip=handBone.children.find(n=>n.isBone);
     if(tip)at.lerp(worldPoint(tip),.28);
   }else if(bone){
     const b=new THREE.Box3();bone.traverse(o=>{if(o.isMesh&&/^(skin|skin_tan)$/.test(o.material?.name||''))b.union(rawBounds(o));});
     if(!b.isEmpty())at=b.getCenter(v());
     else {const box=rawBounds(bone);at=box.isEmpty()?worldPoint(bone):box.getCenter(v()).setY(box.min.y+box.getSize(v()).y*.16);}
   }else at=v().set(side*h*.21,h*.31,.1);
   p.position.copy(at);root.updateMatrixWorld(true);(handBone||bone||lift).attach(p);return p;
 }
 const fallback=()=>new THREE.Group(),P={head,armL:armProxy(left,lh,-1),armR:armProxy(right,rh,1),torso:torso||fallback(),legL:ll||fallback(),legR:rl||fallback()};
 const rest=new Map(),axes=new Map();
 for(const o of [rigHead,torso,left,right,ll,rl,lf,rf,lk,rk].filter(Boolean)){
   rest.set(o,o.quaternion.clone());const inv=o.getWorldQuaternion(new THREE.Quaternion()).invert();
   axes.set(o,[xAxis.clone().applyQuaternion(inv),yAxis.clone().applyQuaternion(inv),zAxis.clone().applyQuaternion(inv)]);
 }
 const footY=feet.length?Math.min(...feet.map(o=>worldPoint(o).y)):0;
 function bend(o,a=0,b=0,c=0,limit=1,canonical=false){
   if(!o)return;
   let q;
   if(canonical){const [x,y,z]=axes.get(o);q=new THREE.Quaternion().setFromAxisAngle(x,a*rad*limit).multiply(new THREE.Quaternion().setFromAxisAngle(y,b*rad*limit)).multiply(new THREE.Quaternion().setFromAxisAngle(z,c*rad*limit));}
   else q=new THREE.Quaternion().setFromEuler(new THREE.Euler(a*rad*limit,b*rad*limit,c*rad*limit,'XYZ'));
   o.quaternion.copy(rest.get(o)).multiply(q);
 }
 const outfitChanges=applyOutfit(asset,spec.existing,spec.outfit||0);
 const st={size:1,head:1,neck:0,belly:1,shoes:1},C={root,P,spec,st,scaleK:h/5.3,height:()=>h*st.size,topY:()=>h*st.size,headY:()=>headCenter.y*st.size,setTraits(o){Object.assign(st,o);root.scale.setScalar(st.size);},
 tint(){},outfitChanges,
 setFace(o){
   const exp=o.expr||'neutral';
   const shapes={neutral:[1,.09],smile:[1.15,.20],happy:[1.2,.30],grin:[1.3,.40],laugh:[1,.70],smirk:[.95,.13],proud:[1.1,.15],shock:[.62,.96],scared:[.70,.82],worried:[.85,.30],confused:[.90,.25],sad:[.9,.12],cry:[.75,.68],angry:[1,.28],mad:[1,.45],determined:[1,.11],bored:[1.05,.10],sleep:[.8,.35],yell:[.82,1.05],thrilled:[.99,.85],shook:[.72,.88]};
   const [w,g]=shapes[exp]||shapes.neutral,gap=Math.max(g,o.mouth?.open||0);
   if(lips){lips.userData.mouth.scale.set(w,Math.max(.08,gap),.22);lips.rotation.z=exp==='confused'?.19:exp==='smirk'?-.15:exp==='sad'?.08:0;}
   const eye=({shock:1.20,scared:1.13,angry:.72,mad:.7,determined:.85,sad:.83,bored:.68,sleep:.08,laugh:.55,grin:.88})[exp]||1;
   for(const part of eyes)aroundCenter(part,o.blink?.08:eye);
   const brow=({shock:.18,scared:.20,worried:.16,sad:.16,cry:.21,angry:-.24,mad:-.31,determined:-.13,confused:.10,smirk:.09})[exp]||0;
   for(const part of brows)aroundCenter(part,1+Math.abs(brow)*.8,brow*.20);
 },
 pose(p){
   const a=p.armL||[0,0],b=p.armR||[0,0],h0=p.head||[0,0,0],t=p.torso||[0,0,0],l=(p.legL||[0])[0]||0,r=(p.legR||[0])[0]||0;
   lift.rotation.set(0,0,0);lift.position.y=(p.lift||0)*(grandad?.50:.62);
   if(grandad){
     // The rig's joint axes differ from the rigid toy limbs. Apply a
     // character-space swing through each bone's original local basis.
     // Grandad's textured cane is part of the merged skin and its original
     // staff-side weights are not safe for wide shoulder/forearm swings.
     // Keep that arm anchored, perform the gesture on his free arm, and
     // animate feet/head independently. No pulled or detached staff verts.
     const free=Math.max(a[0],b[0]),roll=free===a[0]?a[1]:b[1];
     bend(left,-Math.min(30,free),0,-Math.max(-9,Math.min(9,roll||0)),.48,true);
     bend(lf,-Math.min(14,Math.max(0,free-18)*.18),0,0,.55,true);
     bend(right,Math.max(-5,Math.min(5,-b[0]*.08)),0,0,.5,true);bend(rf,0,0,0,.5,true);
     bend(ll,-l,0,0,.68,true);bend(rl,-r,0,0,.68,true);
     bend(lk,Math.max(0,-l)*.35,0,0,.6,true);bend(rk,Math.max(0,-r)*.35,0,0,.6,true);
     bend(rigHead,Math.max(-14,Math.min(14,h0[0]||0)),Math.max(-14,Math.min(14,h0[1]||0)),Math.max(-10,Math.min(10,h0[2]||0)),.55,true);bend(torso,t[0],t[1],t[2],.14,true);
     // The original source skin remains active; let the GPU deform the
     // actual textured mesh rather than replacing it with a rigid stand-in.
   }else{
     bend(left,-a[0],0,-a[1],.72);bend(right,-b[0],0,b[1],.72);
     bend(ll,-l,0,0,.65);bend(rl,-r,0,0,.65);bend(rigHead,h0[0],h0[1],h0[2],.75);bend(torso,t[0],t[1],t[2],.36);
   }
 }
 };return C;
}
