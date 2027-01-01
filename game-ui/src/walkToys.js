// The Director and the five cast, as the high-detail models built from their reference sheets.
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import * as THREE from 'three';
import {clone as cloneRig} from 'three/addons/utils/SkeletonUtils.js';
import {addPile} from './walkFur.js';
import {boneRig} from './walkRig.js';
import {addFace} from './walkFace.js';
import {tailor} from './walkCloth.js';
import director from './cast-glb/director.glb?url';
import bigEars from './cast-glb/big-ears.glb?url';
import gingerMan from './cast-glb/ginger-man.glb?url';
import wideHead from './cast-glb/wide-head.glb?url';
import pineappleMan from './cast-glb/pineapple-man.glb?url';
import tinyGrandad from './cast-glb/tiny-grandad.glb?url';

// In the order the factory knows them. height is in metres on the floor; free is the hand that
// holds nothing, so it is the one that waves; carry keeps arms still that are holding something.
export const TOYS=[
  {url:director,height:2.15,free:1,carry:[.35,0]},
  {url:bigEars,height:1.45,free:1,carry:[0,0]},
  {url:gingerMan,height:2.05,free:1,carry:[0,0]},
  {url:wideHead,height:1.35,free:1,carry:[0,0]},
  {url:pineappleMan,height:1.9,free:1,carry:[1,1],single:true},
  {url:tinyGrandad,height:1.2,free:0,carry:[0,.8],reach:.8}
];

export function loadToys(){
  const loader=new GLTFLoader();loader.setMeshoptDecoder(MeshoptDecoder);
  return Promise.all(TOYS.map(t=>loader.loadAsync(t.url).then(g=>g.scene)));
}

export function makeToy(source,i,layers=24){
  const info=TOYS[i];
  // How tall the model really is, measured once.
  let top=source.userData.top,skinned=source.userData.skinned;
  if(!top){source.updateMatrixWorld(true);skinned=source.userData.skinned=!!source.getObjectByProperty('isSkinnedMesh',true);top=source.userData.top=new THREE.Box3().setFromObject(source).max.y}
  const root=skinned?cloneRig(source):source.clone(true),find=name=>root.getObjectByName(name);
  root.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true;if(o.isSkinnedMesh){o.frustumCulled=false;o.material.roughness=.86;o.material.metalness=0}}});
  const scale=info.height/top;
  // One scanned skin on bones (the newest models).
  if(skinned){const hips=find('Hips'),hip=hips?new THREE.Vector3().setFromMatrixPosition(hips.matrixWorld).y*scale:info.height*.25,rig=boneRig(root);tailor(root);addFace(root,i);root.scale.setScalar(scale);return{root,rig,info,scale,hip}}
  tailor(root);
  root.scale.setScalar(scale);
  addFace(root,i);
  addPile(root,layers);
  const legs=[find('leg_n'),find('leg_p')],arms=[find('arm_n'),find('arm_p')],fores=[find('fore_n'),find('fore_p')],body=find('body'),head=find('head');
  return{root,body,head,legs,arms,fores,info,scale,hip:body.position.y,legX:legs.map(l=>l.position.y)};
}
