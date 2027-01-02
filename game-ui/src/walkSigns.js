// A name and a beam of light over every place in town, the same size however far off, so you can always see where to go.
import * as THREE from 'three';
import {PLACES_ON_MAP} from './walkMap.js';
const label=(name,color)=>{const c=document.createElement('canvas');c.width=512;c.height=112;const g=c.getContext('2d');
  g.font="800 46px 'Mona Sans Variable',system-ui,sans-serif";const w=Math.min(500,g.measureText(name).width+70);g.fillStyle='rgba(8,12,30,.86)';g.beginPath();g.roundRect(256-w/2,12,w,86,24);g.fill();g.lineWidth=5;g.strokeStyle=color;g.stroke();
  g.fillStyle='#f3f1ec';g.textAlign='center';g.textBaseline='middle';g.fillText(name,256,57,460);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t};
export function signs(group){
  for(const p of PLACES_ON_MAP){if(p.id==='plaza'||!p.to)continue;const[world,x,,z]=p.to;if(world==='arena'||x==null&&world==='backlot')continue;
    const at=world==='factory'?[0,42]:[x,p.to[2]];
    const s=new THREE.Sprite(new THREE.SpriteMaterial({map:label(p.name,p.color),sizeAttenuation:false,depthTest:false,depthWrite:false,transparent:true,toneMapped:false}));
    s.scale.set(.16,.035,1);s.position.set(at[0],10,at[1]);s.renderOrder=20;group.add(s);
    const beam=new THREE.Mesh(new THREE.CylinderGeometry(.18,.18,9,8,1,true),new THREE.MeshBasicMaterial({color:p.color,transparent:true,opacity:.35,blending:THREE.AdditiveBlending,depthWrite:false,toneMapped:false}));
    beam.position.set(at[0],5,at[1]);group.add(beam)}
}
