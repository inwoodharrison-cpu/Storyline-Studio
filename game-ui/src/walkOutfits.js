// Alternative outfits: new fabrics and colours on the character's own clothes, plus something worn on the head.
// Worn live on the model you are already looking at, so the character screen is the preview.
import * as THREE from 'three';
import {cloth} from './walkCloth.js';
import {mat} from './walkDeck.js';

const{PI,cos,sin}=Math,TAU=PI*2;

// [colour, fabric, metalness]
const f=(color,kind='weave',metal=0)=>[color,kind,metal];
export const OUTFITS=[
  [{name:'Studio original'},
   {name:'Red carpet premiere',hat:'topper',band:'#d9a441',parts:{pearl:f('#15151c','silk',.35),blue:f('#d9a441','metal',1),orange:f('#f3f1ec','paint',.6)}},
   {name:'Golden age director',hat:'beret',band:'#5a2e14',parts:{pearl:f('#e9dcc0','paint',.2),blue:f('#7a4a24','leather',.2),orange:f('#c9982f','metal',.9)}},
   {name:'Night shoot',hat:'phones',band:'#ff7a1a',parts:{pearl:f('#222b3d','paint',.4),blue:f('#0d0f16','leather',.2),orange:f('#ff7a1a','paint',.4)}}],
  [{name:'Crochet classic'},
   {name:'Snowy day crochet',parts:{cardigan:f('#cfe8ff','knit'),knit_orange:f('#2f7fd0','knit'),knit_yellow:f('#f4fbff','knit'),clog:f('#1d4f9c','leather'),trousers:f('#34465f','twill')}},
   {name:'Strawberry crochet',parts:{cardigan:f('#e0244a','knit'),knit_orange:f('#2f9e44','knit'),knit_yellow:f('#ff5a72','knit'),clog:f('#2f9e44','leather'),trousers:f('#fbe4e0','weave')}},
   {name:'Bumblebee crochet',parts:{cardigan:f('#1c1a20','knit'),knit_orange:f('#ffc21a','knit'),knit_yellow:f('#ffd21f','knit'),clog:f('#1c1a20','leather'),trousers:f('#2a2630','twill')}}],
  [{name:'Pink suit'},
   {name:'White tuxedo',parts:{suit:f('#f4efe2','weave'),suit_dark:f('#17161c','silk'),fluff:f('#17161c','leather')}},
   {name:'Emerald silk',parts:{suit:f('#0d7a4f','silk'),suit_dark:f('#06422c','silk'),fluff:f('#d9a441','metal',.8)}},
   {name:'Velvet showman',parts:{suit:f('#4a1d8f','knit'),suit_dark:f('#d9a024','silk',.5),fluff:f('#f3f1ec','knit')}}],
  [{name:'Rugby stripes'},
   {name:'Away kit',parts:{cream:f('#eef2f8','weave'),red:f('#14357a','weave'),shorts:f('#eef2f8','weave'),sneaker:f('#14357a','leather')}},
   {name:'Keeper kit',parts:{cream:f('#d8f23c','weave'),red:f('#12833c','weave'),shorts:f('#102a16','weave'),sneaker:f('#d8f23c','leather')}},
   {name:'Champions',parts:{cream:f('#d9a024','silk',.5),red:f('#15151c','weave'),shorts:f('#15151c','twill'),sneaker:f('#d9a024','leather',.7)}}],
  [{name:'Blue puffer'},
   {name:'Solid gold puffer',parts:{puffer:f('#d9a024','quilt',.85),trainer:f('#f4e3a8','leather',.5),denim:f('#15151c','twill'),denim_seam:f('#d9a024','metal',1),sneaker:f('#d9a024','leather',.7)}},
   {name:'Tropical puffer',parts:{puffer:f('#ff7a1a','quilt'),trainer:f('#2f9e44','leather'),denim:f('#f2e4c4','twill'),denim_seam:f('#c9a86a','twill'),sneaker:f('#2f9e44','leather')}},
   {name:'Midnight puffer',parts:{puffer:f('#101014','quilt'),trainer:f('#17171d','leather'),denim:f('#14141a','twill'),denim_seam:f('#ff7a1a','weave'),sneaker:f('#1c1c22','leather')}}],
  [{name:'Frog onesie'},
   {name:'Blueberry frog',hue:222},
   {name:'Grape frog',hue:280},
   {name:'Strawberry frog',hue:355}]
];

// ---- headwear, built about one head wide, sitting on y = 0 ----
const add=(g,geo,m,x=0,y=0,z=0,rx=0,ry=0,rz=0)=>{const o=new THREE.Mesh(geo,m);o.position.set(x,y,z);o.rotation.set(rx,ry,rz);o.castShadow=true;g.add(o);return o};
const lathe=pts=>new THREE.LatheGeometry(pts.map(([x,y])=>new THREE.Vector2(x,y)),48);
const ring=(r,t,arc=TAU)=>new THREE.TorusGeometry(r,t,14,56,arc).rotateX(PI/2);
const orb=(r,sx=1,sy=1,sz=1)=>new THREE.SphereGeometry(r,28,20).scale(sx,sy,sz);
const dome=(r,sy=1)=>new THREE.SphereGeometry(r,40,20,0,TAU,0,PI/2).scale(1,sy,1);
const HATS={
  beret(g,band){const wool=mat('knit','#2a1410',{repeat:5,bump:.8});add(g,orb(.52,1.05,.3,1),wool,.06,.13,0,0,0,-.16);add(g,ring(.4,.05),mat('biscuit',band,{repeat:3,coat:.6}),0,.05,0);add(g,new THREE.CylinderGeometry(.02,.028,.12,10),wool,.07,.3,0)},
  topper(g,band){const felt=mat('knit','#121218',{repeat:5,coat:.15,bump:.5});add(g,lathe([[0,0],[.6,0],[.63,.03],[.6,.06],[.36,.07],[.34,.1],[.36,.62],[.33,.66],[0,.66]]),felt);add(g,ring(.355,.04),mat('paint',band,{repeat:3,metal:.6}),0,.17,0)},
  bowler(g,band){const felt=mat('knit','#241812',{repeat:5,bump:.5});add(g,lathe([[0,0],[.55,0],[.6,.07],[.56,.08],[.4,.06]]),felt);add(g,dome(.41,.95),felt,0,.04,0);add(g,ring(.41,.035),mat('brass',band,{metal:1}),0,.09,0)},
  cowboy(g,band){const hide=mat('biscuit','#8a5a30',{repeat:3,bump:.7,coat:.5});const brim=lathe([[0,0],[.45,0],[.72,.03],[.8,.1],[.77,.11],[.7,.06],[.4,.05]]);const p=brim.attributes.position;for(let i=0;i<p.count;i++){const x=p.getX(i),z=p.getZ(i),r=Math.hypot(x,z);if(r>.45)p.setY(i,p.getY(i)+(x*x/(r*r))*(r-.45)*.5)}brim.computeVertexNormals();add(g,brim,hide);add(g,lathe([[.4,0],[.36,.36],[.28,.44],[.12,.38],[0,.4]]),hide);add(g,ring(.385,.04),mat('wood',band,{repeat:3}),0,.1,0)},
  usher(g,band){const velvet=mat('knit','#8e1020',{repeat:6,bump:.4});add(g,lathe([[0,0],[.38,0],[.38,.3],[.36,.33],[0,.34]]),velvet);add(g,ring(.385,.03),mat('brass',band,{metal:1}),0,.05,0);add(g,ring(.37,.022),mat('brass',band,{metal:1}),0,.28,0);add(g,orb(.06),mat('brass',band,{metal:1}),0,.37,0)},
  antenna(g,band){const chrome=mat('brushed','#c8ced9',{metal:1});add(g,ring(.34,.035),chrome,0,.03,0);for(const s of[-1,1]){add(g,new THREE.CylinderGeometry(.015,.022,.46,12),chrome,s*.26,.24,0,0,0,-s*.4);add(g,orb(.07),new THREE.MeshPhysicalMaterial({color:band,emissive:band,emissiveIntensity:1.6,roughness:.2,clearcoat:1}),s*.35,.46,0)}},
  beanie(g,band){const wool=mat('knit','#2f7fd0',{repeat:4,coat:0,bump:1.6});add(g,dome(.52,.85),wool,0,0,0);add(g,ring(.52,.09),mat('knit',band,{repeat:5,coat:0,bump:1.4}),0,.05,0);add(g,orb(.15),mat('knit',band,{repeat:3,coat:0,bump:2.4}),0,.52,0)},
  phones(g,band){const shell=mat('paint','#15151d',{coat:1,repeat:3}),cush=mat('quilt',band,{repeat:2});add(g,new THREE.TorusGeometry(.56,.05,14,48,PI),shell,0,-.3,0);for(const s of[-1,1]){add(g,new THREE.CylinderGeometry(.19,.19,.14,32).rotateZ(PI/2),shell,s*.58,-.32,0);add(g,new THREE.TorusGeometry(.14,.055,14,32).rotateY(PI/2),cush,s*.49,-.32,0);add(g,new THREE.TorusGeometry(.11,.014,10,32).rotateY(PI/2),new THREE.MeshPhysicalMaterial({color:band,emissive:band,emissiveIntensity:1.4}),s*.66,-.32,0)}},
  cap(g,band){const c=mat('knit','#17171f',{repeat:5,bump:.6});add(g,dome(.5,.72),c);const peak=new THREE.CylinderGeometry(.34,.34,.035,32,1,false,-PI/2,PI);add(g,peak,mat('paint',band,{repeat:3}),0,.06,.4,.12,0,0);add(g,orb(.045,1,.6,1),mat('paint',band),0,.36,0);add(g,ring(.5,.03),mat('paint',band,{repeat:3}),0,.03,0)},
  goggles(g,band){const hide=mat('biscuit','#2a1a10',{repeat:3,coat:.8}),chrome=mat('brushed',band,{metal:1});add(g,dome(.51,.62),hide);add(g,ring(.52,.05),hide,0,.03,0);for(const s of[-1,1]){add(g,new THREE.TorusGeometry(.14,.04,14,32),chrome,s*.17,.14,.47,-.35,s*.3,0);add(g,new THREE.CircleGeometry(.125,32),new THREE.MeshPhysicalMaterial({color:'#ff9a2e',metalness:.8,roughness:.05,clearcoat:1}),s*.17,.14,.47,-.35,s*.3,0)}},
  chef(g,band){const linen=mat('knit','#fbf8f0',{repeat:6,bump:.35,coat:0});add(g,lathe([[0,0],[.38,0],[.4,.32],[0,.32]]),linen);for(let i=0;i<7;i++){const a=i/7*TAU;add(g,orb(.22,1,1.15,1),linen,cos(a)*.24,.44,sin(a)*.24)}add(g,orb(.27,1,1.1,1),linen,0,.52,0);add(g,ring(.39,.04),mat('paint',band,{repeat:3}),0,.06,0)},
  crown(g,band){const gold=mat('brass','#e8b53a',{metal:1,repeat:3});add(g,new THREE.CylinderGeometry(.38,.35,.18,48,1,true),gold,0,.09,0);add(g,ring(.355,.028),gold,0,.01,0);add(g,ring(.38,.022),gold,0,.18,0);const jewel=new THREE.MeshPhysicalMaterial({color:band,emissive:band,emissiveIntensity:.5,roughness:.06,clearcoat:1,metalness:.3});for(let i=0;i<7;i++){const a=i/7*TAU+PI/2;add(g,new THREE.ConeGeometry(.075,.24,4),gold,cos(a)*.37,.29,sin(a)*.37,0,-a,0);add(g,orb(.035),gold,cos(a)*.37,.43,sin(a)*.37);add(g,new THREE.OctahedronGeometry(.055,1),jewel,cos(a)*.39,.09,sin(a)*.39)}g.traverse(o=>{if(o.material===gold)o.material.side=THREE.DoubleSide})},
  bucket(g,band){const c=mat('quilt','#3d5a2a',{repeat:3,bump:.8});add(g,lathe([[0,.38],[.36,.36],[.42,.08],[.68,-.06],[.66,-.09],[.4,.03],[0,.03]]),c);add(g,ring(.42,.035),mat('paint',band,{repeat:3}),0,.11,0)},
  nightcap(g,band){const wool=mat('knit','#b81426',{repeat:5,bump:1.2}),fur=mat('knit',band,{repeat:4,bump:2.4});const path=new THREE.CatmullRomCurve3([[0,.05,0],[.03,.42,0],[.22,.68,0],[.52,.62,0],[.66,.34,0]].map(p=>new THREE.Vector3(...p)));
    const N=30,R=24,pos=[],uv=[],idx=[],fr=path.computeFrenetFrames(N);for(let i=0;i<=N;i++){const k=i/N,c=path.getPointAt(k),r=.4*(1-k)+.03;for(let j=0;j<=R;j++){const a=j/R*TAU,v=c.clone().addScaledVector(fr.normals[i],cos(a)*r).addScaledVector(fr.binormals[i],sin(a)*r);pos.push(v.x,v.y,v.z);uv.push(j/R*2,k*2);if(i<N&&j<R){const q=i*(R+1)+j;idx.push(q,q+R+1,q+1,q+1,q+R+1,q+R+2)}}}
    const geo=new THREE.BufferGeometry;geo.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));geo.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));geo.setIndex(idx);geo.computeVertexNormals();wool.side=THREE.DoubleSide;add(g,geo,wool);add(g,ring(.41,.085),fur,0,.06,0);add(g,orb(.12),fur,.68,.3,0)},
  captain(g,band){const white=mat('knit','#f6f4ee',{repeat:6,bump:.35}),navy=mat('knit','#122247',{repeat:6,bump:.5}),gold=mat('brass',band,{metal:1});add(g,lathe([[0,.34],[.5,.3],[.52,.24],[.4,.16],[0,.16]]),white);add(g,new THREE.CylinderGeometry(.4,.4,.17,48),navy,0,.085,0);add(g,new THREE.CylinderGeometry(.33,.33,.035,32,1,false,-PI/2,PI),mat('paint','#101018',{coat:1}),0,.02,.28,.18,0,0);add(g,ring(.41,.022),gold,0,.07,0);add(g,new THREE.TorusGeometry(.06,.016,10,24),gold,0,.15,.41);add(g,new THREE.BoxGeometry(.025,.13,.02),gold,0,.14,.415)}
};

// Where the top of the head is and how wide it is, measured once in the model's own space.
function crownOf(toy){
  if(toy.root.userData.crown)return toy.root.userData.crown;
  const root=toy.root,head=root.getObjectByName('Head')||root.getObjectByName('head');if(!head)return null;
  root.updateMatrixWorld(true);const back=root.matrixWorld.clone().invert(),box=new THREE.Box3(),v=new THREE.Vector3();
  const skinned=!!head.isBone;
  root.traverse(o=>{if(!o.isMesh||o.userData.pile||o.userData.face||o.userData.beam||o.userData.worn)return;
    if(!skinned){let p=o;while(p&&p!==head)p=p.parent;if(!p)return}
    const pos=o.geometry.attributes.position;for(let i=0;i<pos.count;i+=3){v.fromBufferAttribute(pos,i);if(o.isSkinnedMesh)o.applyBoneTransform(i,v);v.applyMatrix4(o.matrixWorld).applyMatrix4(back);box.expandByPoint(v)}});
  if(box.isEmpty())return null;
  let h=box.max.y-box.min.y;
  // One skin for the whole body: the head is the part above the neck.
  if(skinned){const neck=new THREE.Vector3().setFromMatrixPosition(head.matrixWorld).applyMatrix4(back).y,b2=new THREE.Box3();
    root.traverse(o=>{if(!o.isSkinnedMesh||o.userData.worn)return;const pos=o.geometry.attributes.position;for(let i=0;i<pos.count;i+=3){v.fromBufferAttribute(pos,i);o.applyBoneTransform(i,v);v.applyMatrix4(o.matrixWorld).applyMatrix4(back);if(v.y>neck)b2.expandByPoint(v)}});box.copy(b2);h=box.max.y-neck}
  const size=box.getSize(new THREE.Vector3()),mid=box.getCenter(new THREE.Vector3());
  return root.userData.crown={head,x:mid.x,y:box.max.y,z:mid.z,w:Math.min(size.x,h*1.15,size.z*1.5),h}
}

// A second copy of a skin with everything that is not flesh coloured turned to a new hue.
const dyed=new Map;
function dye(map,hue){
  const key=map.uuid+hue;if(dyed.has(key))return dyed.get(key);
  const im=map.image,c=document.createElement('canvas');c.width=im.width;c.height=im.height;const g=c.getContext('2d',{willReadFrequently:true});g.drawImage(im,0,0);
  const d=g.getImageData(0,0,c.width,c.height),a=d.data,col=new THREE.Color,hsl={};
  for(let i=0;i<a.length;i+=4){col.setRGB(a[i]/255,a[i+1]/255,a[i+2]/255);col.getHSL(hsl);const deg=hsl.h*360;if(deg<58||deg>175||hsl.s<.22)continue;
    col.setHSL(((hue+(deg-110)*.35+360)%360)/360,Math.min(1,hsl.s*1.05),hsl.l);a[i]=col.r*255;a[i+1]=col.g*255;a[i+2]=col.b*255}
  g.putImageData(d,0,0);const t=map.clone();t.source=new THREE.Source(c);t.needsUpdate=true;dyed.set(key,t);return t
}

const made=new Map,scale=new THREE.Vector3;
// Puts outfit n on one of the six (who). n = 0 takes everything off again.
export function wearOutfit(toy,who,n){
  const o=OUTFITS[who][n]||OUTFITS[who][0],root=toy.root;
  root.updateMatrixWorld(true);
  const changed=new Set();
  root.traverse(m=>{if(!m.isMesh||m.userData.pile||m.userData.worn||m.userData.face||Array.isArray(m.material))return;
    const own=m.userData.own||=m.material;m.material=own;
    const part=o.parts?.[own.name];
    if(part){const[color,kind,metal]=part,size=m.getWorldScale(scale).x/Math.max(1e-6,root.getWorldScale(new THREE.Vector3()).x),key=[who,own.name,color,kind,size.toFixed(4)].join();
      if(!made.has(key)){const base=new THREE.MeshPhysicalMaterial({name:own.name,color,metalness:metal,roughness:metal?.28:.7,clearcoat:kind==='paint'||kind==='leather'?.6:.1,sheen:kind==='silk'?.6:0,sheenColor:new THREE.Color('#ffffff')});made.set(key,cloth(base,kind,size))}
      m.material=made.get(key);changed.add(own.name)}
    else if(o.hue!=null&&own.map&&own.map.image){const key=own.uuid+o.hue;if(!made.has(key)){const c=own.clone();c.map=dye(own.map,o.hue);c.onBeforeCompile=own.onBeforeCompile;c.customProgramCacheKey=own.customProgramCacheKey;made.set(key,c)}m.material=made.get(key)}});
  // Fur and pile belong to the original clothes.
  root.traverse(m=>{if(m.userData.pile)m.visible=!changed.has(m.material.name||m.userData.of)&&!(o.parts&&o.parts[m.userData.of])});
  const old=root.userData.hat;if(old){old.removeFromParent();old.traverse(m=>m.geometry?.dispose());root.userData.hat=null}
  if(!o.hat)return;
  const c=crownOf(toy);if(!c)return;
  const hat=new THREE.Group();HATS[o.hat](hat,o.band);hat.traverse(m=>{if(m.isMesh)m.userData.worn=true});
  const s=c.w*(o.hat==='phones'?.95:.86);hat.scale.setScalar(s);hat.position.set(c.x,c.y-s*(o.hat==='phones'?-.02:.1),c.z);
  root.add(hat);root.updateMatrixWorld(true);c.head.attach(hat);root.userData.hat=hat
}
