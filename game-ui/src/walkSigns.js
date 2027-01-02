// A name and a beam of light over every place in town, the same size however far off, so you can always see where to go.
import * as THREE from 'three';
import {PLACES_ON_MAP} from './walkMap.js';
const label=(name,color)=>{const c=document.createElement('canvas');c.width=512;c.height=112;const g=c.getContext('2d');
  g.font="800 46px 'Mona Sans Variable',system-ui,sans-serif";const w=Math.min(500,g.measureText(name).width+70);g.fillStyle='rgba(8,12,30,.86)';g.beginPath();g.roundRect(256-w/2,12,w,86,24);g.fill();g.lineWidth=5;g.strokeStyle=color;g.stroke();
  g.fillStyle='#f3f1ec';g.textAlign='center';g.textBaseline='middle';g.fillText(name,256,57,460);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t};
export function signs(group){
  // The drop-in pad, and a coloured trail of arrows from it to everywhere worth going.
  const glow=(color,opacity)=>new THREE.MeshBasicMaterial({color,transparent:true,opacity,blending:THREE.AdditiveBlending,depthWrite:false,side:THREE.DoubleSide,toneMapped:false});
  for(const[r,color]of[[1.5,'#46b4ff'],[2.3,'#ff7a1a']]){const ring=new THREE.Mesh(new THREE.RingGeometry(r,r+.28,64),glow(color,.85));ring.rotation.x=-Math.PI/2;ring.position.set(0,.07,18);group.add(ring)}
  const arrow=new THREE.Shape([[0,.75],[.6,-.15],[.34,-.4],[0,.12],[-.34,-.4],[-.6,-.15]].map(([x,y])=>new THREE.Vector2(x,y))),shape=new THREE.ShapeGeometry(arrow).rotateX(-Math.PI/2),one=new THREE.Object3D();
  for(const p of PLACES_ON_MAP){if(p.level!=null||!p.to||['plaza','arena','football','climb','race'].includes(p.id))continue;
    const[x,z]=p.id==='factory'?[0,42]:[p.to[1],p.to[2]],dx=x,dz=z-18,d=Math.hypot(dx,dz),n=Math.floor((d-12)/3.2);if(n<1)continue;
    const m=new THREE.InstancedMesh(shape,glow(p.color,.6),n);one.rotation.y=Math.atan2(-dx,-dz);
    for(let i=0;i<n;i++){const k=(9+i*3.2)/d;one.position.set(dx*k,.06,18+dz*k);one.updateMatrix();m.setMatrixAt(i,one.matrix)}
    m.computeBoundingSphere();group.add(m)}
  for(const p of PLACES_ON_MAP){if(p.id==='plaza'||!p.to)continue;const[world,x,,z]=p.to;if(world==='arena'||x==null&&world==='backlot')continue;
    const at=world==='factory'?[0,42]:[x,p.to[2]];
    const s=new THREE.Sprite(new THREE.SpriteMaterial({map:label(p.name,p.color),sizeAttenuation:false,depthTest:false,depthWrite:false,transparent:true,toneMapped:false}));
    s.scale.set(.16,.035,1);s.position.set(at[0],10,at[1]);s.renderOrder=20;group.add(s);
    const beam=new THREE.Mesh(new THREE.CylinderGeometry(.18,.18,9,8,1,true),new THREE.MeshBasicMaterial({color:p.color,transparent:true,opacity:.35,blending:THREE.AdditiveBlending,depthWrite:false,toneMapped:false}));
    beam.position.set(at[0],5,at[1]);group.add(beam)}
}
