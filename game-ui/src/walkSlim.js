// On a phone, store each shape's directions and colours in a quarter of the memory. Looks the same.
import * as THREE from 'three';
const done=new WeakSet();
const pack=(a,Type,k)=>{const out=new THREE.BufferAttribute(new Type(a.count*a.itemSize),a.itemSize,true),v=out.array,s=a.array;for(let i=0;i<v.length;i++)v[i]=Math.round(Math.max(-1,Math.min(1,s[i]))*k);return out};
export function compact(root){
  root?.traverse(o=>{const g=o.geometry;if(!g||done.has(g)||o.isSkinnedMesh)return;done.add(g);
    const n=g.attributes.normal,c=g.attributes.color;let changed=false;
    if(n&&!n.isInterleavedBufferAttribute&&n.array instanceof Float32Array&&n.usage===THREE.StaticDrawUsage){g.setAttribute('normal',pack(n,Int8Array,127));changed=true}
    // Colours brighter than white are kept as they are.
    if(c&&!c.isInterleavedBufferAttribute&&c.array instanceof Float32Array&&c.usage===THREE.StaticDrawUsage&&c.array.every(x=>x>=0&&x<=1)){g.setAttribute('color',pack(c,Uint8Array,255));changed=true}
    if(changed)g.dispose()});
}
