// Takes a studio photograph of a 3D character on a clear background, for the picker and the panels.
import * as THREE from 'three';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';

export function portrait(renderer,source,{w=676,h=1100,face=false,turn=-.22,build}={}){
  const scene=new THREE.Scene(),pm=new THREE.PMREMGenerator(renderer);scene.environment=pm.fromScene(new RoomEnvironment(),.03).texture;scene.environmentIntensity=.55;pm.dispose();
  const model=build?build():source.clone(true);model.position.set(0,0,0);model.rotation.set(0,turn,0);model.scale.setScalar(1);scene.add(model);model.traverse(o=>{if(o.userData.beam)o.visible=false});
  const light=(c,i,x,y,z)=>{const l=new THREE.DirectionalLight(c,i);l.position.set(x,y,z);scene.add(l)};light('#fff1de',1.35,-3,4,5);light('#dfe8ff',.35,5,1,3);light('#46b4ff',2.4,4,3,-4);light('#ff7a1a',1.8,-5,1,-3);
  model.updateMatrixWorld(true);const box=new THREE.Box3();model.traverse(o=>{if(o.isMesh&&o.visible&&!o.userData.beam)box.expandByObject(o)});
  if(face){const head=model.getObjectByName('head');if(head){box.makeEmpty().expandByObject(head)}}
  const size=box.getSize(new THREE.Vector3()),mid=box.getCenter(new THREE.Vector3()),cam=new THREE.PerspectiveCamera(20,w/h,.1,80);
  const need=Math.max(size.y,size.x/(w/h))*(face?1.04:1.05),d=need/2/Math.tan(THREE.MathUtils.degToRad(10))+size.z/2;cam.position.set(mid.x,mid.y,mid.z+d);cam.lookAt(mid);
  const S=2,rt=new THREE.WebGLRenderTarget(w*S,h*S,{samples:4});rt.texture.colorSpace=THREE.SRGBColorSpace;
  const was=renderer.getRenderTarget(),colour=renderer.getClearColor(new THREE.Color()),alpha=renderer.getClearAlpha();
  renderer.setRenderTarget(rt);renderer.setClearColor(0,0);renderer.clear();renderer.render(scene,cam);
  const px=new Uint8Array(w*S*h*S*4);renderer.readRenderTargetPixels(rt,0,0,w*S,h*S,px);renderer.setRenderTarget(was);renderer.setClearColor(colour,alpha);rt.dispose();
  const big=document.createElement('canvas');big.width=w*S;big.height=h*S;const img=new ImageData(w*S,h*S);for(let y=0;y<h*S;y++)img.data.set(px.subarray((h*S-1-y)*w*S*4,(h*S-y)*w*S*4),y*w*S*4);big.getContext('2d').putImageData(img,0,0);
  const out=document.createElement('canvas');out.width=w;out.height=h;const g=out.getContext('2d');g.imageSmoothingQuality='high';g.drawImage(big,0,0,w,h);return out.toDataURL('image/webp',.94);
}
