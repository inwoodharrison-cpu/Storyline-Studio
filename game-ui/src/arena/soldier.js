// The Smack Ops soldier: a scanned-style rigged figure that walks, runs and holds his weapon, with skins.
// Model: grab3d.com "soldier" (CC0).
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {clone} from 'three/addons/utils/SkeletonUtils.js';

const ROOT=import.meta.url.replace(/assets\/[^/]*$/,'real/obj/soldier/');
export const SKINS={
  wraith:{name:'Ember Wraith',a:'#17181c',b:'#34302f',glow:'#ff5a10',power:2.6},
  voidwalker:{name:'Void Walker',a:'#141021',b:'#2c2344',glow:'#9a4bff',power:2.4},
  nightops:{name:'Night Ops',a:'#1a222b',b:'#37475a',glow:'#36b6ff',power:.9},
  desert:{name:'Desert Raider',a:'#8d7148',b:'#c3a87a',glow:'#ff8a2a',power:0},
  arctic:{name:'Arctic',a:'#aab4bd',b:'#eef2f5',glow:'#7fd0ff',power:0},
  woodland:{name:'Woodland',a:'#3d4628',b:'#77704a',glow:'#ffffff',power:0},
};
const files={},pending={};
export function loadSoldier(kind,url){
  return pending[kind]||=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url||ROOT+'soldier_'+kind+'.glb').then(g=>files[kind]=g).catch(e=>{delete pending[kind];throw e});
}
const clock={value:0};
const materials=new Map();
function skinned(src,key,box){
  const id=src.uuid+key;if(materials.has(id))return materials.get(id);
  const s=SKINS[key]||SKINS.woodland,m=src.clone();m.envMapIntensity=.9;
  const size=box.getSize(new THREE.Vector3());
  m.onBeforeCompile=sh=>{
    Object.assign(sh.uniforms,{sTime:clock,sA:{value:new THREE.Color(s.a)},sB:{value:new THREE.Color(s.b)},sG:{value:new THREE.Color(s.glow)},sP:{value:s.power},sMin:{value:box.min},sScale:{value:new THREE.Vector3(1.28/size.x,1.8/size.y,.46/size.z)}});
    sh.vertexShader='varying vec3 vSk;uniform vec3 sMin,sScale;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvSk=(position-sMin)*sScale;');
    sh.fragmentShader=`varying vec3 vSk;uniform vec3 sA,sB,sG;uniform float sTime,sP;
float sH(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}
float sN(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(sH(i),sH(i+vec3(1,0,0)),f.x),mix(sH(i+vec3(0,1,0)),sH(i+vec3(1,1,0)),f.x),f.y),mix(mix(sH(i+vec3(0,0,1)),sH(i+vec3(1,0,1)),f.x),mix(sH(i+vec3(0,1,1)),sH(i+vec3(1,1,1)),f.x),f.y),f.z);}
`+sh.fragmentShader
      .replace('#include <map_fragment>',`#include <map_fragment>
{float l=dot(diffuseColor.rgb,vec3(.2126,.7152,.0722));float n=sN(vSk*11.)*.65+sN(vSk*27.)*.35;vec3 c=mix(sA,sB,smoothstep(.46,.54,n));diffuseColor.rgb=c*clamp(l*5.,.35,2.1);}`)
      .replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>
if(sP>0.){float f=sN(vSk*9.+vec3(0.,-sTime*.35,0.))*.6+sN(vSk*21.-sTime*.2)*.4,d=abs(f-.5),w=fwidth(f)+.004;float vein=1.-smoothstep(w,w*2.4,d);float area=smoothstep(.45,.65,sN(vSk*3.5+7.));float pulse=.65+.35*sin(sTime*2.2-vSk.y*5.);totalEmissiveRadiance+=sG*vein*area*pulse*sP;}`);
  };
  m.customProgramCacheKey=()=>'soldier-skin';materials.set(id,m);return m;
}
const V=()=>new THREE.Vector3(),a_=V(),b_=V(),c_=V(),d_=V(),q_=new THREE.Quaternion(),p_=new THREE.Quaternion(),r_=new THREE.Quaternion();
// Turn one bone so that its child points at a spot in the world.
function aim(bone,child,target){
  bone.getWorldPosition(a_);child.getWorldPosition(b_);b_.sub(a_).normalize();c_.copy(target).sub(a_).normalize();
  q_.setFromUnitVectors(b_,c_);bone.getWorldQuaternion(r_);bone.parent.getWorldQuaternion(p_);bone.quaternion.copy(p_.invert().multiply(q_.multiply(r_)));bone.updateMatrixWorld(true);
}
// Two-bone reach: put a hand on a spot, with the elbow falling the natural way.
function reach(upper,fore,hand,target,pole){
  const S=V(),E=V(),H=V();upper.getWorldPosition(S);fore.getWorldPosition(E);hand.getWorldPosition(H);
  const a=S.distanceTo(E),b=E.distanceTo(H),to=d_.copy(target).sub(S),d=Math.min(to.length(),a+b-.005);to.normalize();
  const x=(a*a-b*b+d*d)/(2*d),h=Math.sqrt(Math.max(0,a*a-x*x)),side=pole.clone().addScaledVector(to,-pole.dot(to)).normalize();
  const elbow=S.clone().addScaledVector(to,x).addScaledVector(side,h);aim(upper,fore,elbow);aim(fore,hand,S.clone().addScaledVector(to,d));
}
export function makeSoldier(kind,skin){
  const file=files[kind];if(!file)return null;
  const model=clone(file.scene),root=new THREE.Group();root.add(model);
  const bones={};let box=null;
  model.traverse(o=>{if(o.isBone)bones[o.name]=o;if(o.isSkinnedMesh){o.geometry.boundingBox||o.geometry.computeBoundingBox();box=o.geometry.boundingBox;o.castShadow=o.receiveShadow=true;o.frustumCulled=false;o.userData.src=o.material}});
  const wear=key=>model.traverse(o=>{if(o.isSkinnedMesh)o.material=skinned(o.userData.src,key,box)});wear(skin);
  const mixer=new THREE.AnimationMixer(model),clip=n=>{const c=THREE.AnimationClip.findByName(file.animations,n);if(!c)return null;const a=mixer.clipAction(c);a.play();a.setEffectiveWeight(0);return a},walk=clip('walk'),run=clip('run');
  const right=V(),left=V(),pr=V(),pl=V();
  return{root,wear,bones,
    // speed in metres a second; crouch 0..1; hands are world positions for the right and left hand.
    tick(t,dt,{speed=0,crouch=0,hands}={}){
      clock.value=t;
      const w=Math.min(1,speed/1.5),r=Math.max(0,Math.min(1,(speed-3)/2.5));
      walk?.setEffectiveWeight(w*(1-r));run?.setEffectiveWeight(w*r);walk?.setEffectiveTimeScale(Math.max(.6,speed/1.7));run?.setEffectiveTimeScale(Math.max(.7,speed/4.6));mixer.update(dt);
      const chest=bones.Spine02;if(chest&&speed<.2)chest.rotation.x+=Math.sin(t*1.6)*.0025;
      model.position.y=-crouch*.42;
      root.updateMatrixWorld(true);
      // Knees bend when crouched, feet staying on the floor.
      if(crouch>.01)for(const s of['Left','Right']){const foot=bones[s+'Foot'];foot.getWorldPosition(left);left.y+=crouch*.42;pr.set(0,0,1).applyQuaternion(root.getWorldQuaternion(q_));reach(bones[s+'UpLeg'],bones[s+'Leg'],foot,left,pr.clone())}
      if(hands){root.getWorldQuaternion(p_);pr.set(-.8,-.6,-.35).applyQuaternion(p_);pl.set(.7,-.7,-.1).applyQuaternion(root.getWorldQuaternion(q_));
        reach(bones.RightArm,bones.RightForeArm,bones.RightHand,right.copy(hands[0]),pr.clone());reach(bones.LeftArm,bones.LeftForeArm,bones.LeftHand,left.copy(hands[1]),pl.clone())}
    }};
}
