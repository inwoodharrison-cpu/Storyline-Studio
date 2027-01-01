// Drives a skinned (bone) model with the same poses the jointed toys use.
import * as THREE from 'three';
const{cos,abs,max}=Math;
export function boneRig(root){
  root.updateMatrixWorld(true);
  const q=new THREE.Quaternion(),e=new THREE.Euler(),v=new THREE.Vector3(),m=new THREE.Matrix3(),bones={};
  const take=name=>{const b=root.getObjectByName(name);if(!b)return null;const pq=new THREE.Quaternion(),toParent=new THREE.Matrix3();
    // Where the parent sits in the model, so a turn can be given in model terms (x sideways, y up, z forward).
    const rel=new THREE.Matrix4().copy(root.matrixWorld).invert().multiply(b.parent.matrixWorld);rel.decompose(v,pq,new THREE.Vector3());toParent.setFromMatrix4(rel).invert();
    return bones[name]={b,rest:b.quaternion.clone(),pos:b.position.clone(),pq,inv:pq.clone().invert(),toParent}};
  ['Hips','Spine02','Head','LeftArm','LeftForeArm','RightArm','RightForeArm','LeftUpLeg','LeftLeg','LeftFoot','RightUpLeg','RightLeg','RightFoot'].forEach(take);
  const turn=(name,x,y=0,z=0)=>{const o=bones[name];if(!o)return;q.setFromEuler(e.set(x,y,z));o.b.quaternion.copy(o.inv).multiply(q).multiply(o.pq).multiply(o.rest)};
  const move=(name,dy)=>{const o=bones[name];if(!o)return;o.b.position.copy(o.pos).add(v.set(0,dy,0).applyMatrix3(o.toParent))};
  const SIDE=['Right','Left']; // index 0 is the model's negative-x side
  return(o,s,scale,hip,free)=>{
    const drop=hip*(1-cos(max(abs(o.legs[0]),abs(o.legs[1]))*(1-s.air)))*.45;
    move('Hips',(o.y-drop)/scale);
    turn('Spine02',o.lean,o.twist,o.roll);
    turn('Head',o.headX,o.headY,o.headZ);
    for(let k=0;k<2;k++){const side=SIDE[k],dir=k?1:-1,knee=max(0,o.lift[k])*5.5;
      turn(side+'UpLeg',o.legs[k]-knee*.45);turn(side+'Leg',knee);turn(side+'Foot',-knee*.5-o.legs[k]*.5);
      // A short padded sleeve stretches if it goes right up, so this skin waves low and in front.
      const w=k===free?s.wave||0:0;
      turn(side+'Arm',o.arms[k][0]-.75*w,0,dir*(o.arms[k][1]*(1-.55*w)-.1));turn(side+'ForeArm',o.elbows[k][0]-.55*w,0,o.elbows[k][1]*(1-.3*w))}
  };
}
