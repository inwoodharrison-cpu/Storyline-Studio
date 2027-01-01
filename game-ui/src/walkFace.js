// A mouth that lies on the face, and blinking eyes. The mouth smiles, opens when the character talks or flies through
// the air, and works by itself: nothing outside has to tick it except setting root.userData.talk to a time to stop.
import * as THREE from 'three';

// Where the mouth goes on each one, in the model's own units. Measured from the parts of each head.
const AT=[{y:1.715,w:.17},{y:1.675,w:.16},{y:1.86,w:.11},{y:1.22,w:.15},{y:1.5,w:.13},{y:.498,w:.12,of:true,x:-.14}];
const lip=new THREE.MeshStandardMaterial({color:'#8a3b35',roughness:.45}),dark=new THREE.MeshStandardMaterial({color:'#3a0d10',roughness:.6});

export function addFace(root,i){
  const spec=AT[i];if(!spec)return;
  const was={p:root.position.clone(),s:root.scale.clone(),q:root.quaternion.clone(),parent:root.parent};
  root.position.set(0,0,0);root.scale.setScalar(1);root.quaternion.identity();root.parent=null;root.updateMatrixWorld(true);
  const head=root.getObjectByName('head')||root.getObjectByName('Head'),skinned=[],eyes=[],glints=[];let brow=null;
  root.traverse(o=>{if(!o.isMesh||o.userData.pile)return;const c=o.material.color?.getHexString();if(c==='3a2214')brow=o;if(c==='0a0706')eyes.push(o);if(c==='f8f6ee')glints.push(o);if(o.isSkinnedMesh){o.skeleton.update();o.computeBoundingSphere();o.computeBoundingBox();skinned.push(o)}});
  const targets=skinned.length?skinned:[];if(!skinned.length)head?.traverse(o=>{if(o.isMesh&&!o.userData.pile)targets.push(o)});
  const mid=spec.x??(brow?new THREE.Box3().setFromObject(brow).getCenter(new THREE.Vector3()).x:0);
  const y=spec.of?new THREE.Box3().setFromObject(root).max.y*spec.y:spec.y,ray=new THREE.Raycaster(),front=(x,yy)=>{ray.set(new THREE.Vector3(x,yy,4),new THREE.Vector3(0,0,-1));const h=ray.intersectObjects(targets,false)[0];return h?h.point.z:null};
  const z0=front(mid,y);
  if(head&&z0!=null){
    const g=new THREE.Group(),w=spec.w;g.position.set(mid,y,z0);
    const pts=[...Array(9)].map((_,k)=>{const u=k/8*2-1,x=u*w/2,dy=u*u*w*.16-w*.05,z=front(mid+x,y+dy);return new THREE.Vector3(x,dy,(z??z0)-z0+.004)});
    const line=new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts),24,w*.055,8),lip);
    const ends=[0,8].map(k=>{const m=new THREE.Mesh(new THREE.SphereGeometry(w*.058,10,8),lip);m.position.copy(pts[k]);return m});
    const open=new THREE.Mesh(new THREE.SphereGeometry(w*.34,18,14),dark);open.position.set(0,-w*.08,-w*.04);open.scale.set(1,.01,.4);
    g.add(line,...ends,open);g.traverse(o=>{o.castShadow=false;o.userData.face=true});
    root.add(g);root.updateMatrixWorld(true);head.attach(g);
    // Eyes squash toward their own middle when they blink.
    const shut=eyes.map(e=>{e.geometry.computeBoundingBox();return{e,c:e.geometry.boundingBox.getCenter(new THREE.Vector3()),p:e.position.clone(),s:e.scale.clone(),o:new THREE.Vector3()}});
    const at=new THREE.Vector3(),seed=i*1.7;let gape=0,lastY=null,lastT=0;
    line.onBeforeRender=()=>{const now=root.userData.clock??performance.now()/1000,dt=Math.min(.05,now<lastT?.033:now-lastT);if(dt<.004)return;at.setFromMatrixPosition(g.matrixWorld);const vy=lastY==null?0:(at.y-lastY)/dt;lastY=at.y;lastT=now;
      const talking=(root.userData.talk||0)>now*1000,air=Math.abs(vy)>2.6;
      const want=talking?.25+.75*Math.abs(Math.sin(now*11+seed)*Math.sin(now*4.3)):air?.85:0;gape+=(want-gape)*Math.min(1,dt*18);
      open.scale.set(1-gape*.15,Math.max(.01,gape),.4);open.position.y=-w*.08-gape*w*.12;g.updateMatrixWorld(true);
      const u=(now+seed)%3.7,k=u<.13?Math.max(.08,Math.abs(u/.065-1)):1;
      for(const q of shut){q.e.scale.y=q.s.y*k;q.o.set(0,q.c.y*q.s.y*(1-k),0).applyQuaternion(q.e.quaternion);q.e.position.copy(q.p).add(q.o)}for(const h of glints)h.visible=k>.6};
    line.frustumCulled=false;
  }
  root.position.copy(was.p);root.scale.copy(was.s);root.quaternion.copy(was.q);root.parent=was.parent;root.updateMatrixWorld(true);
}
