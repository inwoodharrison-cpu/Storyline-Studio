// The studio's own cast, dressed up to act in the short videos. Built into video-maker/assets/cast.bundle.js.
import * as THREE from 'three';
import {clone as cloneRig} from 'three/addons/utils/SkeletonUtils.js';
import {loadToys,TOYS} from '../walkToys.js';
import {tailor} from '../walkCloth.js';
import {addPile} from '../walkFur.js';
import {boneRig} from '../walkRig.js';

export const NAMES=['director','big-ears','ginger-man','wide-head','pineapple-man','tiny-grandad'];
const STUDS=3,R=Math.PI/180;           // the video world counts in studs; an ordinary grown-up is about 5.5 tall
// Where each mouth goes, measured on the models (see walkFace.js).
const AT=[null,{y:1.715,w:.17},{y:1.675,w:.16},{y:1.86,w:.11},{y:1.22,w:.15},{y:.498,w:.12,of:true,x:-.14}];
// curve: + smile / - frown; gape: mouth held open; brow: up/down; tilt; eye: how wide the eyes are
const FACES={neutral:{},smile:{curve:.7},happy:{curve:1,eye:.55},grin:{curve:1,gape:.35},laugh:{curve:1,gape:.8,eye:.2},proud:{curve:.6,brow:.5},smirk:{curve:.5,tilt:.18},cool:{curve:.35,brow:-.3,eye:.6},
  shock:{gape:1,brow:1,eye:1.45},scared:{curve:-.6,gape:.7,brow:.9,eye:1.35},surprised:{gape:.8,brow:1,eye:1.35},sad:{curve:-1,brow:.35,tilt:-.1},cry:{curve:-1,gape:.5,eye:.15},mad:{curve:-.8,brow:-1,eye:.75},
  angry:{curve:-.8,brow:-1,eye:.75},determined:{curve:-.2,brow:-.8},confused:{curve:-.25,tilt:.3,brow:.3},nervous:{curve:-.4,brow:.6},worried:{curve:-.6,brow:.7},bored:{curve:-.15,eye:.45,brow:-.2},
  sleep:{eye:.06,gape:.2},love:{curve:1,eye:.7},evil:{curve:.8,brow:-.8,tilt:.12}};
const lip=new THREE.MeshPhysicalMaterial({color:'#8a3b35',roughness:.35,clearcoat:.6}),dark=new THREE.MeshStandardMaterial({color:'#2d080b',roughness:.55}),tooth=new THREE.MeshStandardMaterial({color:'#f6f1e6',roughness:.3});

let sources=null;
export async function load(){sources=await loadToys();return NAMES}

function faceOn(root,i){
  const spec=AT[i];if(!spec)return null;
  const head=root.getObjectByName('head')||root.getObjectByName('Head'),targets=[],eyes=[],glints=[];let brow=null;
  root.updateMatrixWorld(true);
  root.traverse(o=>{if(!o.isMesh||o.userData.pile)return;const c=o.material.color?.getHexString();if(c==='3a2214')brow=o;if(c==='0a0706')eyes.push(o);if(c==='f8f6ee')glints.push(o);if(o.isSkinnedMesh){o.skeleton.update();o.computeBoundingSphere();o.computeBoundingBox();targets.push(o)}});
  if(!targets.length)head?.traverse(o=>{if(o.isMesh&&!o.userData.pile)targets.push(o)});
  const mid=spec.x??(brow?new THREE.Box3().setFromObject(brow).getCenter(new THREE.Vector3()).x:0);
  const y=spec.of?new THREE.Box3().setFromObject(root).max.y*spec.y:spec.y,ray=new THREE.Raycaster();
  const front=(x,yy)=>{ray.set(new THREE.Vector3(x,yy,6),new THREE.Vector3(0,0,-1));const h=ray.intersectObjects(targets,false)[0];return h?h.point.z:null};
  const z0=front(mid,y);if(!head||z0==null)return null;
  const g=new THREE.Group(),w=spec.w;g.position.set(mid,y,z0);
  const lines=[-1,-.5,0,.5,1].map(c=>{const pts=[...Array(9)].map((_,k)=>{const u=k/8*2-1,x=u*w/2,dy=c*(u*u*w*.22-w*.07),z=front(mid+x,y+dy);return new THREE.Vector3(x,dy,(z??z0)-z0+.006)});
    const line=new THREE.Group();line.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts),24,w*.055,8),lip));
    for(const k of[0,8]){const m=new THREE.Mesh(new THREE.SphereGeometry(w*.056,10,8),lip);m.position.copy(pts[k]);line.add(m)}return line});
  const open=new THREE.Mesh(new THREE.SphereGeometry(w*.36,22,16),dark),teeth=new THREE.Mesh(new THREE.BoxGeometry(w*.44,w*.09,w*.08),tooth);
  g.add(...lines,open,teeth);g.traverse(o=>{o.userData.face=true});root.add(g);root.updateMatrixWorld(true);head.attach(g);
  const keep=e=>{e.geometry.computeBoundingBox();return{e,c:e.geometry.boundingBox.getCenter(new THREE.Vector3()),p:e.position.clone(),s:e.scale.clone()}};
  const eyeSet=eyes.map(keep),browAt=brow&&{p:brow.position.clone(),r:brow.rotation.z,h:w*.16/Math.max(.001,brow.parent.getWorldScale(new THREE.Vector3()).y)},o=new THREE.Vector3();
  return({expr='neutral',mouth=0,blink=0,look=[0,0]})=>{
    const f={curve:.15,gape:0,brow:0,tilt:0,eye:1,...FACES[expr]};
    const at=Math.round((f.curve+1)*2);lines.forEach((l,k)=>l.visible=k===at);
    const talk=mouth?mouth.open??mouth:0,round=mouth?.shape==='round',wide=mouth?.shape==='wide';
    const gape=Math.max(talk,mouth?0:f.gape);
    open.visible=gape>.04;open.scale.set((round?.6:wide?1.2:1)*(1-gape*.1),Math.max(.05,gape),.4);open.position.set(0,-w*.07-gape*w*.14,.002);
    teeth.visible=gape>.35&&!round;teeth.position.set(0,open.position.y+gape*w*.25,w*.08);
    if(talk>.05)lines.forEach(l=>l.position.y=w*.01);
    const k=blink?.08:f.eye;
    for(const q of eyeSet){q.e.scale.set(q.s.x*Math.max(1,f.eye),q.s.y*k,q.s.z);o.set(0,q.c.y*q.s.y*(1-k),0).applyQuaternion(q.e.quaternion);q.e.position.copy(q.p).add(o);q.e.position.x+=look[0]*w*.06;q.e.position.y+=look[1]*w*.05}
    for(const h of glints)h.visible=k>.5;
    if(browAt){brow.position.y=browAt.p.y+f.brow*browAt.h;brow.rotation.z=browAt.r+f.tilt}
  };
}

// A townsperson is one of the family in different colours: clothes change hue, faces and hair do not.
function recolour(root,shift){
  const done=new Map();
  root.traverse(o=>{if(!o.isMesh||!o.material?.color||/^(skin|eye|hair|brow|ginger|afro)|^$/.test(o.material.name))return;
    if(!done.has(o.material)){const m=o.material.clone();m.onBeforeCompile=o.material.onBeforeCompile;m.customProgramCacheKey=o.material.customProgramCacheKey.bind(o.material);m.color.offsetHSL(shift,0,0);done.set(o.material,m)}o.material=done.get(o.material)});
}

export function makeActor(name,{shift=0,fur=true}={}){
  const i=Math.max(0,NAMES.indexOf(name)),info=TOYS[i],source=sources[i];
  let model,rig=null;
  if(info.build)model=info.build();
  else{const skinned=!!source.getObjectByProperty('isSkinnedMesh',true);model=skinned?cloneRig(source):source.clone(true);
    model.traverse(o=>{if(o.isMesh&&o.isSkinnedMesh){o.frustumCulled=false;o.material.roughness=.82;o.material.metalness=0}});
    if(skinned)rig=boneRig(model);tailor(model)}
  model.traverse(o=>{if(o.isMesh&&!o.userData.beam){o.castShadow=o.receiveShadow=true}});
  model.updateMatrixWorld(true);
  const box=new THREE.Box3();model.traverse(o=>{if(o.isMesh&&!o.userData.beam){if(o.isSkinnedMesh){o.computeBoundingBox();box.union(o.boundingBox.clone().applyMatrix4(o.matrixWorld))}else box.expandByObject(o)}});
  const tall=box.max.y,K=info.height*STUDS/tall;
  const face=faceOn(model,i);
  if(shift)recolour(model,shift);else if(fur&&!rig&&!info.build)addPile(model,14);
  const find=n=>model.getObjectByName(n),head=rig?find('Head'):find('head'),body=rig?null:find('body');
  const legs=rig?[]:[find('leg_n'),find('leg_p')],arms=rig?[]:[find('arm_n'),find('arm_p')],fores=rig?[]:[find('fore_n'),find('fore_p')];
  const headBox=new THREE.Box3();if(!rig)head.traverse(o=>{if(o.isMesh&&!o.userData.pile)headBox.expandByObject(o)});else headBox.set(new THREE.Vector3(-.2,tall*.4,-.2),new THREE.Vector3(.2,tall*.72,.2));
  const headMid=headBox.getCenter(new THREE.Vector3()).y*K;
  // The hands: a marker at the bottom of each arm, for things that are held.
  const hands=[-1,1].map((s,k)=>{const h=new THREE.Object3D();
    const bone=rig?find((s<0?'Right':'Left')+'Hand'):fores[k]||arms[k];
    if(bone){if(!rig){const b=new THREE.Box3().setFromObject(bone),c=b.getCenter(new THREE.Vector3());bone.worldToLocal(h.position.set(c.x,b.min.y+.06,c.z))}bone.add(h)}else model.add(h);return h});
  const rest={legs:legs.map(l=>l.position.clone()),head:head?.scale.clone(),headP:head?.position.clone(),body:body?.scale.clone(),bodyP:body?.position.clone()};

  const root=new THREE.Group(),lifter=new THREE.Group(),size=new THREE.Group();root.add(lifter);lifter.add(size);size.add(model);model.scale.multiplyScalar(K);
  const st={neck:0,head:1,belly:1,size:1,shoes:1,legs:0},extra=[];
  const armWrap=k=>({userData:{hand:hands[k]},getWorldPosition:v=>(arms[k]||hands[k]).getWorldPosition(v)});
  const P={head:head||model,torso:body||model,armL:armWrap(0),armR:armWrap(1),legL:legs[0]||model,legR:legs[1]||model};
  const scaleK=tall*K/5.3;
  function layout(){
    size.scale.setScalar(st.size);
    if(head&&!rig){head.scale.copy(rest.head).multiplyScalar(st.head);head.position.y=rest.headP.y+st.neck*.62/K*STUDS*.33}
    if(head&&rig)head.scale.setScalar(st.head);
    if(body){body.scale.set(rest.body.x*(1+(st.belly-1)*.35),rest.body.y,rest.body.z*st.belly)}
    // Extra legs sprout between the two there already.
    const want=Math.max(0,Math.min(4,st.legs));
    while(legs.length&&extra.length<Math.ceil(want)){const n=extra.length,leg=legs[n%2].clone(true);leg.userData.n=n;leg.traverse(o=>{o.name=''});legs[0].parent.add(leg);extra.push(leg)}
    extra.forEach((leg,n)=>{const k=Math.max(0,Math.min(1,want-n)),from=rest.legs[n%2];leg.visible=k>0.01;leg.position.set(from.x*(n<2?.12:1.9)*(n<2&&n%2===0?-1:1),from.y,from.z+(n%2?-.1:.12));
      const pop=k<1?k*(1+Math.sin(k*Math.PI)*.35):1;leg.scale.copy(legs[n%2].scale).multiplyScalar(pop||.001)});
  }
  layout();
  const C={cast:true,name,root,P,scaleK,st,spec:{},
    height(){return tall*K*st.size},topY(){return (tall*K+(st.head-1)*(tall*K-headMid))*st.size},headY(){return headMid*st.size},
    setTraits(o){Object.assign(st,o);layout()},
    setFace(o){face?.(o)},
    tint(){},
    // The same acting the blocky ones did: degrees, arm [forward,out], leg [forward], head [down,turn,tilt], torso [lean,turn,tilt].
    pose(p){
      lifter.position.y=(p.lift||0)*scaleK;
      const H=p.head||[0,0,0],T=p.torso||[0,0,0],A=[p.armL||[0,5],p.armR||[0,5]],L=[p.legL?.[0]||0,p.legR?.[0]||0];
      if(rig){
        const pose={legs:L.map(v=>-v*R),arms:A.map(a=>[-a[0]*R,(a[1]||0)*R]),elbows:[[0,0],[0,0]],lift:[0,0],y:0,lean:(T[0]||0)*R,twist:(T[1]||0)*R,roll:(T[2]||0)*R,headX:(H[0]||0)*R,headY:(H[1]||0)*R,headZ:(H[2]||0)*R,air:0};
        rig(pose,{air:0,wave:0},model.scale.x,info.height*.25,-1);return}
      legs.forEach((l,k)=>{l.rotation.x=-L[k]*R});
      extra.forEach((l,n)=>{l.rotation.x=-L[(n+1)%2]*R*.8-(n%2?-1:1)*.06});
      arms.forEach((a,k)=>{if(!a)return;const[f,out]=A[k],side=k?1:-1;a.rotation.set(-f*R,0,side*((out||0)*R+.06),'ZXY');if(fores[k])fores[k].rotation.x=-Math.max(0,Math.min(45,f*.3))*R});
      if(head)head.rotation.set((H[0]||0)*R*.8,(H[1]||0)*R,(H[2]||0)*R*.8);
      if(body)body.rotation.set((T[0]||0)*R,(T[1]||0)*R,(T[2]||0)*R);
    }};
  C.setFace({expr:'neutral'});
  return C;
}
