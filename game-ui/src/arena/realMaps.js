// Smack Ops 2's realistic maps. Our own layouts. Surfaces, skies and props are CC0 files from Poly Haven.
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {HDRLoader} from 'three/addons/loaders/HDRLoader.js';
import {detail} from './realDetail.js';
import {LAYOUTS} from './realLayouts.js';

const{PI,sin,cos,min,max,abs,floor}=Math;
const hash=(x,y)=>{const h=sin(x*127.1+y*311.7)*43758.5453;return h-floor(h)};
const ROOT=import.meta.url.replace(/assets\/[^/]*$/,'real/');

export const REAL_MAPS={
  skyline:{real:true,name:'Skyline',say:'An unfinished high-rise. Long drops, high ledges',x:28,z:19,sky:'industrial_sunset_puresky',hor:[.42,.34,.3],sunLight:'#ffc98a',sunPower:5.6},
  departures:{real:true,name:'Departures',say:'A grounded airliner beside the terminal',x:32,z:21,sky:'overcast_soil_puresky',hor:[.5,.53,.56],sunLight:'#fff0dc',sunPower:4.2},
  hillside:{real:true,name:'Hillside',say:'Painted houses stacked up a hill. Own the rooftops',x:30,z:21,sky:'industrial_sunset_puresky',hor:[.45,.36,.3],sunLight:'#ffd29a',sunPower:5.4},
  duststop:{real:true,name:'Dust Stop',say:'A desert petrol station and diner',x:30,z:20,sky:'industrial_sunset_puresky',hor:[.55,.4,.27],sunLight:'#ffbe78',sunPower:6},
  clifftop:{real:true,name:'Clifftop',say:'A white villa and pool high over the sea',x:29,z:20,sky:'industrial_sunset_puresky',hor:[.42,.38,.38],sunLight:'#ffd6a8',sunPower:5.2},
  flightdeck:{real:true,name:'Flight Deck',say:'An aircraft carrier at sea',x:34,z:18,sky:'overcast_soil_puresky',hor:[.44,.5,.56],sunLight:'#f3f6ff',sunPower:4.4},
};
const TEX={asphalt:['asphalt_02',3],brick:['red_brick',2.2],wall:['cracked_concrete_wall',3],floor:['concrete_floor_worn_001',3],iron:['corrugated_iron',2],rust:['rusty_metal_02',1.6],planks:['weathered_brown_planks',1.8],plaster:['painted_plaster_wall',2.5],roof:['roof_09',2],gravel:['gravel_embedded_concrete',2]};
const PROPS={barrel:'Barrel_01',crate:'wooden_crate_01',barrier:'concrete_road_barrier',tyre:'old_tyre',tub:'plastic_container'};

const cache={tex:{},sky:{},prop:{}};let loading=null;
export function loadReal(){
  if(loading)return loading;
  const small=matchMedia('(pointer:coarse)').matches,tl=new THREE.TextureLoader();
  const shrink=t=>{if(small&&t.image.width>512){const c=document.createElement('canvas');c.width=c.height=512;c.getContext('2d').drawImage(t.image,0,0,512,512);t.image=c}return t};
  const tex=(file,srgb)=>tl.loadAsync(ROOT+'tex/'+file+'.jpg').then(t=>{shrink(t);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=small?4:16;if(srgb)t.colorSpace=THREE.SRGBColorSpace;t.needsUpdate=true;return t}).catch(()=>null);
  const textures=Object.entries(TEX).map(async([k,[f,metres]])=>{const[map,normalMap,arm]=await Promise.all([tex(f+'_d',true),tex(f+'_n'),tex(f+'_a')]);cache.tex[k]={map,normalMap,arm,metres}});
  const skies=[...new Set(Object.values(REAL_MAPS).map(m=>m.sky))].map(async name=>{const t=await new HDRLoader().setDataType(THREE.FloatType).loadAsync(ROOT+'sky/'+name+'.hdr');t.mapping=THREE.EquirectangularReflectionMapping;
    // Find the sun in the picture, so the shadows fall the way the sky says they should.
    const{data,width,height}=t.image;let best=0,at=0;for(let i=0;i<width*height;i+=3){const v=data[i*4]+data[i*4+1]+data[i*4+2];if(v>best){best=v;at=i}}
    const u=(at%width+.5)/width,v=(floor(at/width)+.5)/height,lon=(u-.5)*PI*2,lat=(.5-v)*PI,el=max(lat,.34);cache.sky[name]={tex:t,sun:[cos(el)*cos(lon),sin(el),cos(el)*sin(lon)]}});
  const props=Object.entries(PROPS).map(async([k,f])=>{try{const g=await new GLTFLoader().loadAsync(ROOT+'obj/'+f+'/'+f+'.gltf'),o=g.scene;o.traverse(m=>{if(m.isMesh){m.castShadow=m.receiveShadow=true}});const b=new THREE.Box3().setFromObject(o);cache.prop[k]={o,b,size:b.getSize(new THREE.Vector3()),mid:b.getCenter(new THREE.Vector3())}}catch(e){console.warn('prop',f,e)}});
  return loading=Promise.all([...textures,...skies,...props]).catch(e=>{loading=null;throw e});
}

// The loaded surfaces, skies and props, for anything else that wants to build with them.
export const realKit=()=>cache;

// Nothing outdoors is evenly clean: broad grime and wear everywhere, and standing water on the flat ground.
function weather(m,wet){
  m.onBeforeCompile=s=>{s.uniforms.uWet={value:wet};
    s.vertexShader='varying vec3 vW;\n'+s.vertexShader.replace('#include <worldpos_vertex>','#include <worldpos_vertex>\nvW=(modelMatrix*vec4(transformed,1.)).xyz;');
    s.fragmentShader=`varying vec3 vW;
#define ARENA_DETAIL
uniform float uWet;float wet=0.;
float wH(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float wN(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(wH(i),wH(i+vec2(1,0)),f.x),mix(wH(i+vec2(0,1)),wH(i+1.),f.x),f.y);}
float wF(vec2 p){return wN(p)*.55+wN(p*2.7)*.3+wN(p*7.9)*.15;}
`+s.fragmentShader.replace('#include <roughnessmap_fragment>',`#include <roughnessmap_fragment>
{float grime=wF(vW.xz*.23+vW.y*.31),streak=wF(vec2((vW.x+vW.z)*1.7,vW.y*.22));
diffuseColor.rgb*=mix(.62,1.14,grime);
#ifdef USE_MAP
{vec3 fine=texture2D(map,vMapUv*6.3).rgb;float l=dot(fine,vec3(.33));diffuseColor.rgb*=mix(1.,clamp(l*3.2,.55,1.5),.45*(1.-smoothstep(6.,30.,length(vViewPosition))));}
#endif
diffuseColor.rgb*=.94+.12*step(.86,wF(vW.xz*9.+vW.y*13.));
roughnessFactor=clamp(roughnessFactor*mix(.7,1.2,wF(vW.xz*1.9+vW.y*2.3)),.05,1.);
vec3 nW=inverseTransformDirection(normalize(vNormal),viewMatrix);
if(abs(nW.y)<.5)diffuseColor.rgb*=mix(1.,.72,smoothstep(.45,.8,streak))*mix(.7,1.,smoothstep(0.,.7,fract(max(vW.y,0.)/40.)*40.));
if(nW.y>.9&&vW.y<.06&&uWet>0.){wet=smoothstep(1.-uWet-.05,1.-uWet+.03,wF(vW.xz*.19+3.7));diffuseColor.rgb*=mix(1.,.45,wet);roughnessFactor=mix(roughnessFactor,.03,wet);}}`)
      .replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
#ifdef USE_NORMALMAP
{vec3 d=texture2D(normalMap,vNormalMapUv*6.3).xyz*2.-1.;normal=normalize(normal+tbn*vec3(d.xy*.55,0.));}
#endif
normal=normalize(mix(normal,normalize(vNormal),wet));`);};
  m.customProgramCacheKey=()=>'weather';
}

export function buildRealMap(key){
  const def=REAL_MAPS[key],group=new THREE.Group(),boxes=[],pads=[],ticks=[],perches=[],voids=[],mats={},geos=[];
  const X=def.x,Z=def.z,sky=cache.sky[def.sky];
  const M=(k,tint='#ffffff',o={})=>{const id=k+tint+JSON.stringify(o);if(mats[id])return mats[id];const t=cache.tex[k]||{};
    const m=mats[id]=new THREE.MeshStandardMaterial({color:tint,map:t.map||null,normalMap:t.normalMap||null,aoMap:t.arm||null,roughnessMap:t.arm||null,metalnessMap:t.arm||null,roughness:1,metalness:t.arm?1:0,normalScale:new THREE.Vector2(1.7,1.7),aoMapIntensity:1.35,userData:{m:t.metres||2},...o});weather(m,def.wet??0);return m};
  const plain=(color,rough=.7,metal=0)=>mats['p'+color+rough+metal]||(mats['p'+color+rough+metal]=new THREE.MeshStandardMaterial({color,roughness:rough,metalness:metal}));
  // Boxes whose texture stays the same size whatever the size of the box.
  const geo=(w,h,d,m)=>{const r=min(.06,min(w,h,d)*.28),g=r>.008?new RoundedBoxGeometry(w,h,d,2,r):new THREE.BoxGeometry(w,h,d),p=g.attributes.position,n=g.attributes.normal,uv=g.attributes.uv,s=m.userData.m||2;for(let i=0;i<uv.count;i++){const ax=abs(n.getX(i)),ay=abs(n.getY(i));uv.setXY(i,(ax>.5?p.getZ(i):p.getX(i))/s+w*.13,(ay>.5?p.getZ(i):p.getY(i))/s+h*.07)}geos.push(g);return g};
  const mesh=(g,m,x,y,z)=>{const o=new THREE.Mesh(g,m);o.position.set(x,y,z);o.castShadow=o.receiveShadow=true;group.add(o);return o};
  const solid=(x,y,z,w,h,d,o={})=>boxes.push({x0:x-w/2,x1:x+w/2,y0:y,y1:y+h,z0:z-d/2,z1:z+d/2,...o});
  const block=(m,x,y,z,w,h,d,o={})=>{solid(x,y,z,w,h,d,o);return mesh(geo(w,h,d,m),m,x,y+h/2,z)};
  const deco=(m,x,y,z,w,h,d)=>mesh(geo(w,h,d,m),m,x,y+h/2,z);
  const rod=(m,ax,ay,az,bx,by,bz,r=.05)=>{const a=new THREE.Vector3(ax,ay,az),b=new THREE.Vector3(bx,by,bz),d=b.clone().sub(a),g=new THREE.CylinderGeometry(r,r,d.length(),7);geos.push(g);const o=mesh(g,m,0,0,0);o.position.copy(a).addScaledVector(d,.5);o.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),d.normalize());return o};
  const prop=(k,x,y,z,h,{ry=0,hit=true,lay=false}={})=>{const p=cache.prop[k];if(!p)return;const s=h/p.size.y,o=p.o.clone(),w=new THREE.Group();o.position.set(-p.mid.x,-p.b.min.y,-p.mid.z);const t=new THREE.Group();t.add(o);t.scale.setScalar(s);t.rotation.y=ry;w.add(t);w.position.set(x,y,z);
    if(lay){t.rotation.x=PI/2;t.position.y=p.size.z*s/2}group.add(w);if(hit){const c=abs(cos(ry)),n=abs(sin(ry));solid(x,y,z,(p.size.x*c+p.size.z*n)*s,h,(p.size.x*n+p.size.z*c)*s)}};

  const concrete=M('floor'),wall=M('wall'),rust=M('rust'),iron=M('iron'),planks=M('planks'),brick=M('brick'),gravel=M('gravel'),steel=plain('#4b4f52',.45,.85),yellow=plain('#b8891c',.55,.5),dark=plain('#17181a',.8,.3),hazard=plain('#c9a227',.6,.2);

  // Steps: scaffold treads you can run up. (dx,dz) is the way up.
  const stairs=(x,z,dx,dz,h,width=1.6,base=0)=>{const n=Math.ceil(h/.3);for(let i=0;i<n;i++){const y=h*(i+1)/n,px=x+dx*i*.42,pz=z+dz*i*.42;solid(px,base,pz,dz?width:.44,y,dx?width:.44,{stair:true});deco(planks,px,base+y-.07,pz,dz?width:.44,.07,dx?width:.44);if(i%4===3)for(const s of[-1,1])rod(steel,px+(dz?s*width/2:0),base,pz+(dx?s*width/2:0),px+(dz?s*width/2:0),base+y+1,pz+(dx?s*width/2:0),.035)}
    for(const s of[-1,1]){const ox=dz?s*width/2:0,oz=dx?s*width/2:0,L=(n-1)*.42;rod(rust,x+ox,base+1.15,z+oz,x+dx*L+ox,base+h+1,z+dz*L+oz,.04);rod(rust,x+ox,base+.1,z+oz,x+dx*L+ox,base+h-.15,z+dz*L+oz,.06)}};
  const rail=(x0,z0,x1,z1,y)=>{const L=Math.hypot(x1-x0,z1-z0),n=max(1,Math.round(L/1.6));for(let i=0;i<=n;i++){const x=x0+(x1-x0)*i/n,z=z0+(z1-z0)*i/n;rod(steel,x,y,z,x,y+1,z,.03)}rod(yellow,x0,y+1,z0,x1,y+1,z1,.035);rod(steel,x0,y+.55,z0,x1,y+.55,z1,.025)};
  // A hoist plate: a sprung steel plate that throws you high. Trick shots start here.
  const pad=(x,z,vy,vx=0,vz=0,y=0)=>{deco(dark,x,y,z,2,.1,2);deco(M('rust','#c8c8c8'),x,y+.1,z,1.7,.06,1.7);for(const s of[-1,1])for(let i=-2;i<=2;i++){deco(i%2?dark:hazard,x+i*.34,y+.161,z+s*.74,.34,.006,.16)}pads.push({x,z,y,r:1,vy,vx,vz})};
  const container=(x,z,w,d,tint,y=0)=>{const m=M('iron',tint);block(m,x,y,z,w,2.5,d);for(const yy of[y,y+2.4])deco(rust,x,yy,z,w+.08,.12,d+.08);const long=w>d;for(const s of[-1,1]){for(const t of[-1,1])deco(rust,x+(long?s*w/2:t*w/2),y,z+(long?t*d/2:s*d/2),.14,2.5,.14);for(const t of[-.45,-.15,.15,.45])rod(steel,x+(long?s*(w/2+.06):t*w),y+.15,z+(long?t*d:s*(d/2+.06)),x+(long?s*(w/2+.06):t*w),y+2.3,z+(long?t*d:s*(d/2+.06)),.025)}};
  const slab=(x0,x1,z0,z1)=>{block(concrete,(x0+x1)/2,-.5,(z0+z1)/2,x1-x0,.5,z1-z0,{ground:true});boxes.pop()};

  const kit={def,X,Z,THREE,group,boxes,pads,ticks,perches,voids,geos,mats,cache,M,plain,geo,mesh,solid,block,deco,rod,prop,stairs,rail,pad,container,slab,hash,concrete,wall,rust,iron,planks,brick,gravel,steel,yellow,dark,hazard};
  Object.assign(kit,detail(kit));
  (key==='skyline'?skyline:LAYOUTS[key])(kit);
  const spawns=[[],[]];for(let i=0;i<6;i++){const z=(i-2.5)*min(4.4,(Z*2-6)/6);spawns[0].push({x:-X+1.6,z,yaw:-PI/2});spawns[1].push({x:X-1.6,z:-z,yaw:PI/2})}
  const ground=(x,z)=>abs(x)<X&&abs(z)<Z&&!voids.some(v=>x>v.x0&&x<v.x1&&z>v.z0&&z<v.z1);
  return{key,def:{...def,fill:'#a9c4e8',sky:{hor:def.hor,sun:sky.sun}},real:true,group,env:sky.tex,boxes,pads,ticks,perches,spawns,X,Z,ground,
    // The loaded files are kept for next time; only what was made here is thrown away.
    dispose(){for(const g of geos)g.dispose();for(const m of Object.values(mats)){if(m.map&&m.map.userData.made)m.map.dispose();m.dispose()}}};
}

// The unfinished high-rise.
function skyline(k){
  const{X,Z,group,boxes,ticks,perches,voids,geos,M,plain,mesh,solid,block,deco,rod,prop,stairs,rail,pad,container,slab,concrete,wall,rust,iron,planks,brick,gravel,steel,yellow,dark,hazard}=k;
  // ----- the roof deck, with two open shafts through it -----
  slab(-X,-4,-Z,Z);slab(4,X,-Z,Z);slab(-4,4,-Z,-8);slab(-4,4,8,Z);slab(-4,4,-1.5,1.5);
  for(const[z0,z1]of[[-8,-1.5],[1.5,8]]){voids.push({x0:-4,x1:4,z0,z1});for(const x of[-4,4])rail(x,z0,x,z0+2,0),rail(x,z1-2,x,z1,0);const zm=(z0+z1)/2;deco(rust,0,-.5,zm,8,.25,.2);for(const x of[-2,2])rod(rust,x,-.3,z0,x,-.3,z1,.07);deco(wall,0,-6,z0,8,5.5,.2);deco(wall,0,-6,z1,8,5.5,.2)}
  // Gravel and asphalt patches, tyre marks of a working site.
  for(const[x,z,w,d,m]of[[-15,2,9,7,gravel],[14,-10,8,6,gravel],[-6,13,10,6,M('asphalt')],[12,12,7,8,M('asphalt')]])deco(m,x,0,z,w,.012,d);
  // The edge: a low wall with gaps of railing, and rebar sticking up where the next floor will go.
  for(const s of[-1,1]){for(let x=-X+3;x<X;x+=6){if((floor(x/6)+s)%2===0)block(wall,x,0,s*(Z+.15),6,1.15,.3);else{rail(x-3,s*Z,x+3,s*Z,0);solid(x,0,s*(Z+.15),6,1.1,.3)}}
    for(let z=-Z+3;z<Z;z+=6)block(wall,s*(X+.15),0,z,.3,1.15,min(6,2*(Z-z+3)));
    deco(wall,0,-7,s*(Z+.3),X*2+.6,6.5,.3);deco(wall,s*(X+.3),-7,0,.3,6.5,Z*2+.6)}

  // ----- west: the site office, two containers high (blue side) -----
  container(-20,-5,6,3,'#5c7690');container(-20,-1.9,6,3,'#8a8f92');container(-20,-3.5,6,3,'#5c7690',2.5);
  stairs(-20+3+.42*16,-3.5,-1,0,5,1.5);deco(planks,-20,5,-3.5,6,.05,3);rail(-23,-5,-23,-2,5);rail(-23,-5,-17,-5,5);perches.push({x:-20,y:5.05,z:-3.5});
  container(-19,8,2.6,6,'#9a4a34');container(-24,12,5,2.6,'#5e6b52');
  // ----- east: the concrete frame, two floors up (orange side) -----
  for(const x of[14,19,24])for(const z of[-7,0,7]){block(wall,x,0,z,.6,6.4,.6);for(const[a,b]of[[-.18,-.18],[.18,.18],[-.18,.18],[.18,-.18]])rod(rust,x+a,6.4,z+b,x+a*1.5,7.3+hash(x+a,z+b)*.5,z+b*1.5,.025)}
  block(concrete,19,3,0,10.8,.3,14.8,{roof:true});block(concrete,21.5,6.1,0,5.8,.3,14.8,{roof:true});
  stairs(14.6,8.3+.0,1,0,3.3,1.4);deco(planks,19.4,3.24,8,1.6,.06,1.4);solid(19.4,3,8,2,.3,1.4);
  stairs(16.4,-6.2,0,1,3.1,1.4,3.3);solid(17.6,6.1,-1,2.4,.3,2);deco(planks,17.6,6.33,-1,2.4,.07,2);
  rail(13.7,-7.4,13.7,-2,3.3);rail(13.7,2,13.7,7.4,3.3);rail(24.4,-7.4,24.4,7.4,6.4);rail(18.7,-7.4,24.4,-7.4,6.4);
  block(brick,24.2,3.3,-3,.3,1.4,5);block(brick,21,0,-7.2,4,3,.3);block(brick,16.4,0,7.2,3,3,.3);perches.push({x:21.5,y:6.4,z:0},{x:15,y:3.3,z:0});
  // ----- north: the tower crane and its platform -----
  const mast=(x,z,h)=>{for(const a of[-.8,.8])for(const b of[-.8,.8])rod(yellow,x+a,0,z+b,x+a,h,z+b,.09);for(let y=0;y<h;y+=1.6){for(const s of[-.8,.8]){rod(yellow,x-.8,y,z+s,x+.8,y+1.6,z+s,.035);rod(yellow,x+s,y,z-.8,x+s,y+1.6,z+.8,.035);rod(yellow,x-.8,y+1.6,z+s,x+.8,y+1.6,z+s,.035);rod(yellow,x+s,y+1.6,z-.8,x+s,y+1.6,z+.8,.035)}}solid(x,0,z,1.9,h,1.9)};
  mast(-7,-15,22);
  {const y=23;for(const z of[-15.6,-14.4]){rod(yellow,-16,y,z,18,y,z,.09)}rod(yellow,-16,y+1.4,-15,18,y+1.4,-15,.09);for(let x=-16;x<18;x+=1.4)rod(yellow,x,y,-15.6,x+.7,y+1.4,-15,.035),rod(yellow,x+.7,y+1.4,-15,x+1.4,y,-14.4,.035);deco(wall,-14,21.6,-15,3,1.4,1.6);deco(M('iron','#c9a227'),-6,20.6,-14.2,2,2,1.6);
    const hook=new THREE.Group();group.add(hook);const a=rod(dark,0,0,0,0,-11,0,.02);group.remove(a);hook.add(a);const load=deco(rust,0,0,0,3.4,.3,1);group.remove(load);load.position.y=-11.3;hook.add(load);hook.position.set(8,23,-15);ticks.push(t=>{hook.rotation.z=sin(t*.5)*.03;hook.rotation.x=sin(t*.37)*.02})}
  block(planks,1,5.6,-14,9,.3,4,{roof:true});for(const x of[-3,5])for(const z of[-15.6,-12.4])rod(steel,x,0,z,x,5.9,z,.08);rail(-3.5,-16,5.5,-16,5.9);rail(5.5,-16,5.5,-12,5.9);perches.push({x:1,y:5.9,z:-13});
  stairs(-3.5-.42*19,-13,1,0,5.9,1.5);
  // ----- south: scaffolding, two lifts of planks -----
  for(let x=-13;x<=-3;x+=2.5)for(const z of[14.4,16.6])rod(steel,x,0,z,x,6.2,z,.06);for(let x=-13;x<-3;x+=2.5)rod(steel,x,0,16.6,x+2.5,2.4,16.6,.03),rod(steel,x+2.5,2.4,16.6,x,4.8,16.6,.03);
  block(planks,-8,2.2,15.5,10,.2,2.4,{roof:true});block(planks,-9.25,4.6,15.5,7.5,.2,2.4,{roof:true});stairs(-13-.42*8,15.1,1,0,2.4,1.4);stairs(-3.4,16,-1,0,2.4,1,2.4);rail(-13,16.7,-3,16.7,2.4);rail(-13,16.7,-5.5,16.7,4.8);perches.push({x:-9,y:4.8,z:15.5});
  // ----- cover and clutter -----
  container(8,-9,2.6,5.6,'#b06a2c');container(-9,6,5.6,2.6,'#6d7f86');container(7,14,6,2.6,'#8c3a30');
  for(const[x,z,r]of[[-10,-6,0],[-10,-3.4,0],[10,4,0],[10,1.4,0],[-1,11,1.57],[1.6,11,1.57],[-1,-11,1.57],[-23,3,.3],[24,14,-.4]])prop('barrier',x,0,z,1.05,{ry:r+PI/2});
  for(const[x,z]of[[-12,10],[-12.9,10.4],[-12.3,11.1],[11,-3],[11.7,-2.4],[-5,-10],[22,11],[-26,-12],[26,-16],[5,-3.6+3.6]])prop('barrel',x,0,z,1.15,{ry:hash(x,z)*6});
  for(const[x,z,y]of[[-6,1,0],[-6,-.2,0],[-6,.4,1.1],[6,-1,0],[18,2,0],[19.2,2.3,0],[-22,15,0],[12,16,0],[15,-13,0],[15,-13,1.1],[22,-4,3.3],[-26,6,0]])prop('crate',x,y,z,1.1,{ry:hash(x,y+z)*.5-.25});
  for(const[x,z,n]of[[-24,-9,4],[25,9,3],[3,16,2]])for(let i=0;i<n;i++)prop('tyre',x+hash(i,x)*.1,i*.34,z,.34,{lay:true,hit:false}),i||solid(x,0,z,1,n*.34,1);
  for(const[x,z]of[[-2,-17],[-1.2,-16.8],[20,16],[-27,0]])prop('tub',x,0,z,.9,{ry:hash(z,x)*6});
  for(const[x,z,r]of[[-14,-12,2.2],[18,13,1.6],[9,-16,1.4]]){const g=new THREE.ConeGeometry(r,r*.65,14,3);const p=g.attributes.position;for(let i=0;i<p.count;i++)p.setXYZ(i,p.getX(i)*(1+hash(i,1)*.18),p.getY(i),p.getZ(i)*(1+hash(i,2)*.18));g.computeVertexNormals();geos.push(g);mesh(g,M('gravel','#b9a88e'),x,r*.32,z);solid(x,0,z,r*1.2,r*.45,r*1.2)}
  // Stacked blocks and steel beams waiting to go up.
  for(const[x,z]of[[3,-11.5],[-14,3],[13,-15]]){block(brick,x,0,z,1.8,1,1.1);deco(planks,x,1,z,1.9,.06,1.2);deco(brick,x-.2,1.06,z,1.1,.45,.9)}
  for(const[x,z]of[[-1,5],[17,-16],[-17,16]])for(let i=0;i<3;i++)deco(rust,x+i*.06,i*.17,z+(i%2)*.1,5,.15,.24),i||solid(x,0,z,5,.5,.4);

  pad(-12,-9,13,2.4,0);pad(10,9,14,0,-1.5);pad(3,-17,15,0,2.5);

  // ----- the city below -----
  {const win=(seed,lit)=>{const c=document.createElement('canvas');c.width=c.height=256;const g=c.getContext('2d');g.fillStyle=['#8d8a84','#75655a','#9aa0a4','#6b6f73'][seed];g.fillRect(0,0,256,256);for(let y=0;y<8;y++)for(let x=0;x<8;x++){g.fillStyle=hash(x+seed,y)>.86?lit:`rgb(${30+hash(x,y)*30|0},${40+hash(y,x)*34|0},${52+hash(x,y+seed)*40|0})`;g.fillRect(x*32+5,y*32+6,22,21);g.fillStyle='rgba(0,0,0,.35)';g.fillRect(x*32+5,y*32+6,22,3)}const t=new THREE.CanvasTexture(c);t.userData.made=true;t.colorSpace=THREE.SRGBColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=8;return new THREE.MeshStandardMaterial({map:t,roughness:.5,metalness:.15,userData:{m:18}})};
    const faces=[0,1,2,3].map(i=>win(i,'#ffd79a'));
    for(let i=0;i<150;i++){const a=hash(i,71)*PI*2,r=46+hash(i,72)*120,x=cos(a)*r*1.2,z=sin(a)*r,w=8+hash(i,74)*12,d=8+hash(i,76)*12,top=-34+hash(i,73)**3*(r>80?62:30),h=top+60;const o=deco(faces[i%4],x,-60,z,w,h,d);o.castShadow=false;deco(concrete,x,top,z,w*.5,1+hash(i,77)*2,d*.4).castShadow=false}
    const street=deco(M('asphalt','#8a8a8a',{userData:{m:8}}),0,-61,0,420,1,420);street.castShadow=false;
    const own=deco(faces[3],0,-60,0,X*2-1,53,Z*2-1);own.castShadow=false}

  k.dressSkyline(k);
}
