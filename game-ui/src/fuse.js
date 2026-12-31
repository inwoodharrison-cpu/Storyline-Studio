// Turns a machine made of many small parts into one mesh per moving joint. Same look, a fraction of the drawing.
import * as THREE from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';

const solid=new THREE.MeshStandardMaterial({vertexColors:true,metalness:.18,roughness:.32}),bright=new THREE.MeshBasicMaterial({vertexColors:true,toneMapped:false});
export function fuse(root,keep=[]){
  const groups=[];root.traverse(o=>{if(!o.isMesh)groups.push(o)});
  for(const g of groups)for(const lit of[false,true]){
    const parts=g.children.filter(o=>o.isMesh&&!o.children.length&&!keep.includes(o)&&!o.material.map&&!o.material.transparent&&!!o.material.isMeshBasicMaterial===lit);
    if(parts.length<2)continue;
    const made=parts.map(o=>{o.updateMatrix();const s=o.geometry.index?o.geometry.toNonIndexed():o.geometry.clone(),n=new THREE.BufferGeometry(),count=s.attributes.position.count,c=new Float32Array(count*3);for(let i=0;i<count;i++)c.set([o.material.color.r,o.material.color.g,o.material.color.b],i*3);
      n.setAttribute('position',s.attributes.position);n.setAttribute('normal',s.attributes.normal);n.setAttribute('color',new THREE.BufferAttribute(c,3));n.applyMatrix4(o.matrix);return n});
    const mesh=new THREE.Mesh(mergeGeometries(made),lit?bright:solid);parts.forEach(o=>{g.remove(o);o.geometry.dispose()});made.forEach(m=>m.dispose());g.add(mesh);
  }
  return root;
}
// Many copies of one shape that never move apart from each other.
export const scatter=(shape,places,material)=>new THREE.Mesh(mergeGeometries(places.map(p=>shape.clone().translate(...p))),material);
