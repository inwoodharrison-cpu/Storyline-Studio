// Bursts, rings and trails. One draw call for every spark on screen, so a big moment costs the same as a small one.
import * as THREE from 'three';

const MANY=420;
export function createFx(scene){
  const made=new THREE.Group();scene.add(made);
  const geo=new THREE.IcosahedronGeometry(.085,0),bits=new THREE.InstancedMesh(geo,new THREE.MeshBasicMaterial({toneMapped:false}),MANY);
  bits.frustumCulled=false;bits.castShadow=false;made.add(bits);
  const list=[...Array(MANY)].map(()=>({life:0,x:0,y:0,z:0,vx:0,vy:0,vz:0,size:1,pull:0,spin:0})),m=new THREE.Matrix4(),q=new THREE.Quaternion(),e=new THREE.Euler(),p=new THREE.Vector3(),s=new THREE.Vector3(),c=new THREE.Color(),none=new THREE.Matrix4().makeScale(0,0,0);
  let at=0;for(let i=0;i<MANY;i++){bits.setMatrixAt(i,none);bits.setColorAt(i,c.set('#fff'))}
  const bit=(x,y,z,vx,vy,vz,{color='#ffffff',size=1,life=.7,pull=12}={})=>{const i=at++%MANY,b=list[i];Object.assign(b,{x,y,z,vx,vy,vz,size,life,full:life,pull,spin:Math.random()*6});bits.setColorAt(i,c.set(color));bits.instanceColor.needsUpdate=true};
  const pick=a=>Array.isArray(a)?a[Math.floor(Math.random()*a.length)]:a;
  const ringGeo=new THREE.TorusGeometry(1,.06,8,56),domeGeo=new THREE.SphereGeometry(1,28,14,0,Math.PI*2,0,Math.PI/2);
  const shells=[...Array(14)].map(()=>{const r=new THREE.Mesh(ringGeo,new THREE.MeshBasicMaterial({transparent:true,depthWrite:false,toneMapped:false,side:THREE.DoubleSide}));r.visible=false;made.add(r);return{r,life:0}});let ringAt=0;
  const ring=(x,y,z,{color='#fff',to=6,life=.55,flat=true,yaw=0,dome=false,from=.3}={})=>{const k=shells[ringAt++%shells.length];Object.assign(k,{life,full:life,to,from,dome});k.r.geometry=dome?domeGeo:ringGeo;k.r.material.color.set(color);k.r.position.set(x,y,z);k.r.rotation.set(dome?0:flat?Math.PI/2:0,flat?0:yaw,0);k.r.visible=true};
  return{
    ring,
    // Thrown out in every direction.
    burst(x,y,z,n=18,o={}){const v=o.speed??6;for(let i=0;i<n;i++){const a=Math.random()*Math.PI*2,u=Math.random()*1.6-.5;bit(x,y,z,Math.cos(a)*v*(.4+Math.random()*.6),u*v*.7+(o.up??2),Math.sin(a)*v*(.4+Math.random()*.6),{...o,color:pick(o.color||'#fff'),size:(o.size??1)*(.5+Math.random())})}},
    // One or two left behind while something moves.
    trail(x,y,z,o={}){const w=o.spread??.3;bit(x+(Math.random()-.5)*w,y+(Math.random()-.5)*w,z+(Math.random()-.5)*w,(Math.random()-.5)*.8,(o.up??.5)+Math.random()*.6,(Math.random()-.5)*.8,{life:.6,...o,pull:o.pull??0,color:pick(o.color||'#fff')})},
    tick(dt){
      for(let i=0;i<MANY;i++){const b=list[i];if(b.life<=0)continue;b.life-=dt;if(b.life<=0){bits.setMatrixAt(i,none);continue}
        b.vy-=b.pull*dt;b.x+=b.vx*dt;b.y+=b.vy*dt;b.z+=b.vz*dt;const k=b.size*Math.min(1,b.life/b.full*1.6);b.spin+=dt*5;
        bits.setMatrixAt(i,m.compose(p.set(b.x,b.y,b.z),q.setFromEuler(e.set(b.spin,b.spin*.7,0)),s.set(k,k,k)))}
      bits.instanceMatrix.needsUpdate=true;
      for(const k of shells){if(k.life<=0)continue;k.life-=dt;const u=1-Math.max(0,k.life)/k.full,w=k.from+(k.to-k.from)*(1-Math.pow(1-u,3));k.r.scale.set(w,w,w);k.r.material.opacity=(1-u)*(k.dome?.3:.95);if(k.life<=0)k.r.visible=false}
    },
    clear(){for(let i=0;i<MANY;i++){list[i].life=0;bits.setMatrixAt(i,none)}bits.instanceMatrix.needsUpdate=true;shells.forEach(k=>{k.life=0;k.r.visible=false})}
  };
}
