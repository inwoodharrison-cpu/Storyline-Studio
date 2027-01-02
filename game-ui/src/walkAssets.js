// Real scanned models, real surfaces and real skies, fetched only when a world needs them.
// Where each one came from is listed in credits.json.
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {HDRLoader} from 'three/addons/loaders/HDRLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import INFO from './sky.json';

const here=g=>Object.fromEntries(Object.entries(g).map(([k,v])=>[k.replace(/^.*\/|\.\w+$/g,''),v]));
const PROPS=here(import.meta.glob('./props/*.glb',{eager:true,query:'?url',import:'default'})),TEX=here(import.meta.glob('./tex/*.webp',{eager:true,query:'?url',import:'default'})),
  SKY=here(import.meta.glob('./sky/*.webp',{eager:true,query:'?url',import:'default'})),LIGHT=here(import.meta.glob('./sky/*.hdr',{eager:true,query:'?url',import:'default'}));
const small=matchMedia('(pointer:coarse)').matches,glb=new GLTFLoader();glb.setMeshoptDecoder(MeshoptDecoder);
const image=new THREE.TextureLoader(),maps=new Map(),props=new Map(),lights=new Map();

export function texture(name,colour=false){
  if(!maps.has(name)){const t=image.load(TEX[name]);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=small?4:12;if(colour)t.colorSpace=THREE.SRGBColorSpace;maps.set(name,t)}return maps.get(name)}
// Some scans carry 2K pictures for a thing you see a hand high. Cut those down once, to save the graphics card.
const LIMIT=matchMedia('(pointer:coarse)').matches?256:512,trimmed=new WeakSet();
const trim=m=>{for(const t of Object.values(m)){const i=t?.isTexture&&t.image;if(!i||trimmed.has(t.source)||!(Math.max(i.width,i.height)>LIMIT))continue;trimmed.add(t.source);const k=LIMIT/Math.max(i.width,i.height),c=document.createElement('canvas');c.width=Math.round(i.width*k);c.height=Math.round(i.height*k);c.getContext('2d').drawImage(i,0,0,c.width,c.height);i.close?.();t.image=c;t.needsUpdate=true}};
// A model becomes a list of meshes, each remembering which piece of the set it belongs to.
const read=(name,scene,prepare)=>{scene.updateMatrixWorld(true);const list=[];let tops=scene.children;while(tops.length===1&&!tops[0].isMesh)tops=tops[0].children;
  if(tops.length<2)tops=[scene];tops.forEach((top,part)=>top.traverse(o=>{if(!o.isMesh)return;const m=o.material,glass=m.transparent&&/glass|honey/i.test(m.name);trim(m);if(/^WM_/.test(m.name)){m.transparent=false;m.depthWrite=true}
      if(m.map)m.map.anisotropy=small?4:12;if(glass){m.depthWrite=false;m.opacity=Math.min(m.opacity,.25);m.roughness=.05;m.transmission=0}else if(m.transparent||m.alphaTest){m.transparent=false;m.alphaTest=.45;m.side=THREE.DoubleSide;m.userData.leaf=true}
      list.push({geo:o.geometry,mat:prepare(m,name),at:o.matrixWorld.clone(),part,name:top.name,glass})}));
  return{list,box:new Map()}};
export const loadProps=(names,prepare)=>Promise.all(names.filter(n=>!props.has(n)).map(n=>{if(!PROPS[n])throw Error('No model called '+n);return glb.loadAsync(PROPS[n]).then(g=>props.set(n,read(n,g.scene,prepare)))}));
export const prop=n=>props.get(n);
// part is a number, a bit of a name, or a list of either.
export const picks=(m,part)=>part==null||[].concat(part).some(p=>typeof p==='string'?m.name.includes(p):p===m.part);
// The size of a model, or of one piece of a set.
export function bounds(name,part){const p=props.get(name),key=String(part);if(p.box.has(key))return p.box.get(key);const b=new THREE.Box3(),one=new THREE.Box3();for(const m of p.list){if(!picks(m,part))continue;m.geo.computeBoundingBox();b.union(one.copy(m.geo.boundingBox).applyMatrix4(m.at))}p.box.set(key,b);return b}

// Light from a photographed sky: for the glow on everything, and for what shiny things reflect.
export function skyLight(key,renderer){if(!lights.has(key))lights.set(key,new HDRLoader().loadAsync(LIGHT[key]).then(t=>{t.mapping=THREE.EquirectangularReflectionMapping;const p=new THREE.PMREMGenerator(renderer),e=p.fromEquirectangular(t).texture;t.dispose();p.dispose();return e}));return lights.get(key)}
export const skyInfo=k=>INFO[k];
const skies=new Map();
export const skyImage=key=>{if(!skies.has(key))skies.set(key,image.loadAsync(SKY[key]).then(t=>{t.colorSpace=THREE.SRGBColorSpace;t.wrapS=THREE.RepeatWrapping;t.minFilter=THREE.LinearFilter;t.generateMipmaps=false;return t}));return skies.get(key)};
export const forget=()=>{lights.clear()};
