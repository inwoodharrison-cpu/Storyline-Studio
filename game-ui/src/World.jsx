import React,{useEffect,useRef,useState} from 'react';
import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {Footprints,Orbit,Plus,Minus,ChevronUp,ChevronDown,ChevronLeft,ChevronRight,Navigation,MapPin,X} from 'lucide-react';
import './world-explore.css';

export const ROOMS=[
 ['research','Research Lab',-6.5,-3.2,'#a7b8bb',.55,.95,3.25],
 ['writer','Writers’ Room',-1.7,-5.1,'#c49a6c',.36,.95,3.45],
 ['storyboard','Storyboard Workshop',3,-4.8,'#d2b68c',.22,.95,3.30],
 ['reviewer','Review Cinema',0,-.25,'#ba7561',.20,.95,3.15],
 ['renderer','Render Farm',6.6,-1,'#d08d61',.47,.95,3.60],
 ['scheduler','Scheduling Office',6,3.8,'#a3adb5',.08,.95,2.10],
 ['publisher','Publishing Studio',1.4,4.3,'#cbb6a0',.08,.95,2.10],
 ['analytics','Analytics Centre',-5.4,2.8,'#8fb7c4',.18,.95,2.25]
].map(([key,title,x,z,color,y,agentOffset,labelY],i)=>({key,title,x,z,color,y,agentOffset,labelY,index:i}));
// Actual campus footprints measured from the authored GLB. Navigation treats these
// cutaway platforms as solid; routes use the campus paths rather than ghosting through desks.
const WALK_BOUNDS={xmin:-9.79,xmax:9.79,zmin:-7.30,zmax:6.91};
const FOOTPRINTS=[
 {x:-6.5,z:-3.2,w:2.20,d:2.09},{x:-1.7,z:-5.1,w:2.13,d:1.82},
 {x:3,z:-4.8,w:2.15,d:2.02},{x:0,z:-.25,r:2.82},
 {x:6.6,z:-1,w:2.0,d:1.86},{x:6,z:3.8,w:1.79,d:1.85},
 {x:1.4,z:4.3,w:2.19,d:1.83},{x:-5.4,z:2.8,r:2.18}
];
// Tree collision radii include the actual measured outer crown vertices in the GLB
// (not just the planters), plus public seating and fixed physical front bollards.
const LANDSCAPE=[
 [-8,5.1,.92],[-3,5.25,.86],[-9,0,1.12],[8.65,-5.7,.77],[4.95,6.55,.79],[-7.8,-6.2,.89],
 [-7.9,3.7,.65],[8.5,1.8,.65],[-3.2,-2.6,.65],
 ...[-7.3,-4.9,-1.3,2.2,6.6].map(x=>[x,6,.12])
];
const START={x:-1.8,z:6.6},STEP=.20;
const dist=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);
export function walkable(x,z){
 const p=.12;
 if(x<WALK_BOUNDS.xmin||x>WALK_BOUNDS.xmax||z<WALK_BOUNDS.zmin||z>WALK_BOUNDS.zmax)return false;
 return !FOOTPRINTS.some(o=>o.r?Math.hypot(x-o.x,z-o.z)<o.r+p:Math.abs(x-o.x)<o.w+p&&Math.abs(z-o.z)<o.d+p)
 &&!LANDSCAPE.some(([a,b,r])=>Math.hypot(x-a,z-b)<r+p);
}
const along=(a,b)=>{const n=Math.max(1,Math.ceil(dist(a,b)/.1));for(let i=0;i<=n;i++){const t=i/n;if(!walkable(a.x+(b.x-a.x)*t,a.z+(b.z-a.z)*t))return false;}return true};
const GRID_W=Math.floor((WALK_BOUNDS.xmax-WALK_BOUNDS.xmin)/STEP)+1,GRID_H=Math.floor((WALK_BOUNDS.zmax-WALK_BOUNDS.zmin)/STEP)+1;
const gridPos=id=>({x:WALK_BOUNDS.xmin+(id%GRID_W)*STEP,z:WALK_BOUNDS.zmin+Math.floor(id/GRID_W)*STEP});
const gridID=(x,z)=>Math.round((z-WALK_BOUNDS.zmin)/STEP)*GRID_W+Math.round((x-WALK_BOUNDS.xmin)/STEP);
const WALK_GRID=Uint8Array.from({length:GRID_W*GRID_H},(_,id)=>{const p=gridPos(id);return walkable(p.x,p.z)?1:0});
const gridWalkable=id=>id>=0&&id<WALK_GRID.length&&WALK_GRID[id]===1;
const nearestGrid=p=>{let id=gridID(p.x,p.z);if(gridWalkable(id)&&along(p,gridPos(id)))return id;let best=-1,d=Infinity;for(let i=0;i<GRID_W*GRID_H;i++){if(!gridWalkable(i))continue;const q=gridPos(i),k=dist(p,q);if(k<d&&along(p,q)){d=k;best=i}}return best};
export function planWalk(from,roomIndex){
 const room=ROOMS[roomIndex];if(!room||!walkable(from.x,from.z))return [];
 const start=nearestGrid(from);if(start<0)return [];
 const footprint=FOOTPRINTS[roomIndex],goals=[];
 // Doors are intentionally modeled as open cutaways. The guided camera arrives
 // at the closest reachable approach, not inside a desk or raised floor.
 for(let i=0;i<GRID_W*GRID_H;i++){
  if(!gridWalkable(i))continue;const p=gridPos(i),dx=Math.abs(p.x-room.x),dz=Math.abs(p.z-room.z);
  const edge=footprint.r?Math.hypot(dx,dz)-footprint.r:Math.hypot(Math.max(0,dx-footprint.w),Math.max(0,dz-footprint.d));
  if(edge>=.13&&edge<=.81&&nearRoom(p)===roomIndex)goals.push(i);
 }
 if(!goals.length)return [];
 const goalSet=new Set(goals),cost=new Map([[start,0]]),came=new Map(),closed=new Set(),open=[start];
 let reached=-1;
 // A* heuristic estimates distance to the building edge; choose the actual reachable
 // closest standing position. Euclidean diagonal cost and corner clearance avoid clipping.
 const heuristic=i=>{const p=gridPos(i),dx=Math.abs(p.x-room.x),dz=Math.abs(p.z-room.z);return Math.max(0,(footprint.r?Math.hypot(dx,dz)-footprint.r:Math.hypot(Math.max(0,dx-footprint.w),Math.max(0,dz-footprint.d)))-.81)};
 while(open.length){
   let best=0,score=Infinity;
   for(let k=0;k<open.length;k++){const f=cost.get(open[k])+heuristic(open[k]);if(f<score){score=f;best=k}}
   const current=open.splice(best,1)[0];if(closed.has(current))continue;closed.add(current);
   if(goalSet.has(current)){reached=current;break}
   const cx=current%GRID_W,cz=Math.floor(current/GRID_W);
   for(const [dx,dz] of [[1,0],[-1,0],[0,1],[0,-1],[1,1],[-1,1],[1,-1],[-1,-1]]){
    if(cx+dx<0||cx+dx>=GRID_W||cz+dz<0||cz+dz>=GRID_H)continue;
    const n=current+dz*GRID_W+dx;if(closed.has(n)||!gridWalkable(n)||!along(gridPos(current),gridPos(n)))continue;
    const alt=cost.get(current)+Math.hypot(dx,dz)*STEP;
    if(alt<(cost.get(n)??Infinity)){cost.set(n,alt);came.set(n,current);if(!open.includes(n))open.push(n)}
   }
 }
 if(reached<0)return [];
 const raw=[gridPos(reached)];for(let id=reached;id!==start;){id=came.get(id);if(id==null)return [];raw.unshift(gridPos(id))}
 raw.unshift({...from});const smooth=[raw[0]];
 let i=0;while(i<raw.length-1){let j=raw.length-1;while(j>i+1&&!along(raw[i],raw[j]))j--;smooth.push(raw[j]);i=j}
 return smooth.slice(1);
}
const wrapAngle=a=>Math.atan2(Math.sin(a),Math.cos(a));
const heading=(a,b)=>Math.atan2(b.x-a.x,-(b.z-a.z));
const nearRoom=p=>{let best=-1,bestD=Infinity;for(let i=0;i<ROOMS.length;i++){const r=ROOMS[i],f=FOOTPRINTS[i],dx=Math.abs(p.x-r.x),dz=Math.abs(p.z-r.z),d=f.r?Math.hypot(dx,dz)-f.r:Math.hypot(Math.max(0,dx-f.w),Math.max(0,dz-f.d));if(d<bestD){best=i;bestD=d}}return bestD<1.35?best:-1};
const assetURL=name=>name==='studio-world.glb'?new URL('./studio-world.glb',import.meta.url).href:new URL('./studio-workers.glb',import.meta.url).href;
const easing=(dt,k=6)=>1-Math.exp(-dt*k);
export default function World({selected,onSelect,workers,quality,reset,simKeys=[]}){
 const el=useRef(null),latest=useRef({selected,onSelect,workers,reset,simKeys}),labels=useRef([]),engine=useRef(null),[state,setState]=useState('loading'),[mode,setMode]=useState('orbit'),[walkHUD,setWalkHUD]=useState({x:START.x,z:START.z,yaw:0,near:-1,route:-1,remaining:0,failed:false});
 latest.current={selected,onSelect,workers,reset,simKeys,mode};
 const switchMode=next=>{setMode(next);if(next==='walk')engine.current?.focus()};
 const routeTo=i=>{engine.current?.routeTo(i);engine.current?.focus()};
 const hold=(direction,down)=>engine.current?.hold(direction,down);
 useEffect(()=>{
  let dead=false,raf,dirty=true,renderedAt=0,previousBusy='';const host=el.current;if(!host)return;setState('loading');
  let renderer;try{renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,preserveDrawingBuffer:true,powerPreference:'high-performance'})}catch{setState('unavailable');return}
  renderer.setPixelRatio(Math.min(window.devicePixelRatio,quality==='high'?1.75:1.0));renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.shadowMap.autoUpdate=false;renderer.shadowMap.needsUpdate=true;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=.9;renderer.outputColorSpace=THREE.SRGBColorSpace;host.prepend(renderer.domElement);renderer.domElement.tabIndex=0;renderer.domElement.setAttribute('aria-label','Studio campus. Use arrow keys or WASD in walk mode.');
  const scene=new THREE.Scene();scene.background=new THREE.Color('#15191d');scene.fog=new THREE.FogExp2('#15191d',.004);
  const env=new RoomEnvironment(),gen=new THREE.PMREMGenerator(renderer),envTex=gen.fromScene(env,.06);env.dispose();scene.environment=envTex.texture;scene.environmentIntensity=.43;
  scene.add(new THREE.HemisphereLight('#fff4e5','#787676',.68));
  const key=new THREE.DirectionalLight('#fff1da',1.75);key.position.set(-9,24,14);key.castShadow=true;key.shadow.mapSize.set(quality==='high'?2048:1024,quality==='high'?2048:1024);Object.assign(key.shadow.camera,{left:-18,right:18,top:15,bottom:-15,near:1,far:55});key.shadow.normalBias=.018;key.shadow.radius=3;key.shadow.bias=-.0001;scene.add(key);
  const rim=new THREE.DirectionalLight('#bad6ff',.5);rim.position.set(12,14,-12);scene.add(rim);
  const shadow=new THREE.Mesh(new THREE.PlaneGeometry(160,160),new THREE.ShadowMaterial({opacity:.35}));shadow.rotation.x=-Math.PI/2;shadow.position.y=-.865;shadow.receiveShadow=true;scene.add(shadow);
  const ground=new THREE.Mesh(new THREE.PlaneGeometry(160,160),new THREE.MeshBasicMaterial({color:'#22272c',toneMapped:false}));ground.rotation.x=-Math.PI/2;ground.position.y=-.875;ground.receiveShadow=true;scene.add(ground);
  const camera=new THREE.OrthographicCamera(-14,14,8,-8,.1,150),home=new THREE.Vector3(12.5,25.5,23);camera.position.copy(home);const orbit=new OrbitControls(camera,renderer.domElement);orbit.target.set(0,.5,0);orbit.enableDamping=true;orbit.dampingFactor=.075;orbit.minZoom=.65;orbit.maxZoom=3.4;orbit.maxPolarAngle=1.23;orbit.minPolarAngle=.34;orbit.update();let manual=false;orbit.addEventListener('start',()=>{manual=true;dirty=true});orbit.addEventListener('change',()=>{dirty=true});
  const walkCamera=new THREE.PerspectiveCamera(66,1,.08,110);
  const walker={x:START.x,z:START.z,yaw:0,pitch:-.03,path:[],destination:-1,failed:false};
  walkCamera.position.set(walker.x,1.62,walker.z);
  let activeCamera=camera,previousMode='orbit',lastHUD=0,pressed=new Set();
  const routeMaterial=new THREE.LineDashedMaterial({color:'#efaa6b',dashSize:.13,gapSize:.15,transparent:true,opacity:.86,depthWrite:false});
  const routeLine=new THREE.Line(new THREE.BufferGeometry(),routeMaterial);routeLine.visible=false;scene.add(routeLine);
  const destinationRing=new THREE.Mesh(new THREE.RingGeometry(.24,.34,40),new THREE.MeshBasicMaterial({color:'#efaa6b',side:THREE.DoubleSide,transparent:true,opacity:.85,depthWrite:false}));
  destinationRing.rotation.x=-Math.PI/2;destinationRing.visible=false;scene.add(destinationRing);
  const clearRoute=()=>{walker.path=[];walker.destination=-1;routeLine.visible=false;destinationRing.visible=false;dirty=true};
  const publishHUD=()=>{let p=walker,remaining=0;for(const next of walker.path){remaining+=dist(p,next);p=next}setWalkHUD({x:walker.x,z:walker.z,yaw:walker.yaw,near:nearRoom(walker),route:walker.destination,remaining:Math.ceil(remaining),failed:walker.failed})};
  const startRoute=i=>{
    const path=planWalk(walker,i);if(!path.length){walker.failed=true;clearRoute();publishHUD();return}
    walker.path=path;walker.destination=i;walker.failed=false;
    const pts=[new THREE.Vector3(walker.x,.055,walker.z),...path.map(p=>new THREE.Vector3(p.x,.055,p.z))];
    routeLine.geometry.dispose();routeLine.geometry=new THREE.BufferGeometry().setFromPoints(pts);routeLine.computeLineDistances();routeLine.visible=true;
    const end=path[path.length-1];destinationRing.position.set(end.x,.065,end.z);destinationRing.visible=true;dirty=true;publishHUD();
  };
  const updateWalkCamera=()=>{walkCamera.position.set(walker.x,1.62,walker.z);const cy=Math.cos(walker.pitch);walkCamera.lookAt(walker.x+Math.sin(walker.yaw)*cy,1.62+Math.sin(walker.pitch),walker.z-Math.cos(walker.yaw)*cy)};
  function moveWalker(dx,dz){const nx=walker.x+dx,nz=walker.z+dz;if(walkable(nx,nz)&&along(walker,{x:nx,z:nz})){walker.x=nx;walker.z=nz;return true}let moved=false;if(walkable(nx,walker.z)&&along(walker,{x:nx,z:walker.z})){walker.x=nx;moved=true}if(walkable(walker.x,nz)&&along(walker,{x:walker.x,z:nz})){walker.z=nz;moved=true}return moved;}
  const size=()=>{const w=host.clientWidth||700,h=host.clientHeight||520;let span=Math.max(w<600?12.6:13.9,9.2*w/h);camera.left=-span;camera.right=span;camera.top=span*h/w;camera.bottom=-span*h/w;camera.updateProjectionMatrix();walkCamera.aspect=w/h;walkCamera.updateProjectionMatrix();renderer.setSize(w,h,false);dirty=true};const resize=new ResizeObserver(size);resize.observe(host);size();
  engine.current={focus:()=>renderer.domElement.focus({preventScroll:true}),routeTo:startRoute,hold:(q,on)=>{if(on){pressed.add(q);walker.failed=false;clearRoute();dirty=true}else pressed.delete(q)},zoom:n=>{if(latest.current.mode!=='orbit')return;manual=true;camera.zoom=THREE.MathUtils.clamp(camera.zoom*n,orbit.minZoom,orbit.maxZoom);camera.updateProjectionMatrix();dirty=true},cancel:()=>{walker.failed=false;clearRoute();publishHUD()}};
  updateWalkCamera();
  const model=new THREE.Group();scene.add(model);let root=null,hasDrawn=false;const pickable=[],figures=[],rings=[],roomGroups=[],beacons=[];
  const cylinder=(r1,r2,h,color)=>new THREE.Mesh(new THREE.CylinderGeometry(r1,r2,h,7),new THREE.MeshStandardMaterial({color,roughness:.83,flatShading:true}));
  const character=(room)=>{
    const g=new THREE.Group();g.position.set(room.x,room.y+.035,room.z+room.agentOffset);g.rotation.y=.14+room.index*.35;model.add(g);
    const outfit=cylinder(.19,.28,.50,room.color);outfit.position.y=.62;g.add(outfit);
    const head=new THREE.Mesh(new THREE.IcosahedronGeometry(.20,0),new THREE.MeshStandardMaterial({color:['#dcae8c','#94654f','#e6bb90','#af8369'][room.index%4],flatShading:true,roughness:.93}));head.position.y=1.03;g.add(head);const hat=cylinder(.2,.24,.12,room.index%2===0?'#34352f':'#d4c39d');hat.position.y=1.18;g.add(hat);
    const arms=[];[-1,1].forEach(x=>{const a=cylinder(.075,.095,.33,room.color);a.position.set(x*.245,.68,.0);a.rotation.z=x*-.35;g.add(a);arms.push(a);const leg=cylinder(.085,.1,.26,'#373e3d');leg.position.set(x*.10,.24,0);g.add(leg);const shoe=new THREE.Mesh(new THREE.BoxGeometry(.18,.12,.25),new THREE.MeshStandardMaterial({color:'#242723'}));shoe.position.set(x*.10,.08,.05);g.add(shoe)});
    g.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true;o.userData.room=room.index;pickable.push(o)}});return {g,arms,head,isFallback:true}
  };
  const loader=new GLTFLoader();loader.load(assetURL('studio-world.glb'),gltf=>{if(dead){gltf.scene.traverse(o=>{o.geometry?.dispose();o.material?.dispose?.()});return}
    root=gltf.scene;model.add(root);
    // Preserve procedural map detail but give textured materials coherent albedo
    // even on devices where a texture is sampled at a very low mip.
    root.traverse(o=>{if(o.isMesh){for(const m of Array.isArray(o.material)?o.material:[o.material]){if(!m?.map)continue;if(m.name.includes('volcanic slate'))m.color.setRGB(.12,.13,.14);else if(m.name.includes('Smoked oak'))m.color.setRGB(.39,.25,.16);else if(m.name.includes('Warm porcelain'))m.color.setRGB(.72,.65,.56);m.needsUpdate=true;}}});
    renderer.shadowMap.needsUpdate=true;dirty=true;
    ROOMS.forEach(room=>{
      const rg=root.getObjectByName('room_'+room.key);roomGroups[room.index]=rg;
      rg?.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true;o.userData.room=room.index;pickable.push(o)}});
      const f=root.getObjectByName('worker_'+room.key);figures[room.index]=f?{g:f,arms:[],head:null,isFallback:false,baseY:f.position.y,baseR:f.rotation.y}:character(room);
      const mesh=new THREE.Mesh(new THREE.RingGeometry(.42,.49,40),new THREE.MeshBasicMaterial({color:room.color,transparent:true,opacity:0,side:THREE.DoubleSide,depthWrite:false}));mesh.rotation.x=-Math.PI/2;mesh.position.set(room.x,room.y+.08,room.z+room.agentOffset);scene.add(mesh);rings[room.index]=mesh;
      // A tiny physical shift-status fixture at each threshold, using neutral light on standby.
      // Amber is fed only by actual worker jobs or explicitly labelled read-only simulation.
      const post=new THREE.Group();const p=FOOTPRINTS[room.index];post.position.set(room.x-(p.r?p.r*.5:p.w*.65),.035,room.z+(p.r?p.r*.80:p.d*.90));
      const stand=new THREE.Mesh(new THREE.BoxGeometry(.16,.43,.16),new THREE.MeshStandardMaterial({color:'#393c3e',metalness:.75,roughness:.38}));stand.position.y=.215;post.add(stand);
      const cap=new THREE.Mesh(new THREE.BoxGeometry(.20,.075,.20),new THREE.MeshStandardMaterial({color:'#b6aaa0',metalness:.25,roughness:.53,emissive:'#000000'}));cap.position.y=.45;post.add(cap);beacons[room.index]=cap;
      post.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true;o.userData.room=room.index;pickable.push(o)}});model.add(post);
    });
    loader.load(assetURL('studio-workers.glb'),workerGLTF=>{
      if(dead)return;model.add(workerGLTF.scene);renderer.shadowMap.needsUpdate=true;dirty=true;
      ROOMS.forEach(room=>{const f=workerGLTF.scene.getObjectByName('worker_'+room.key);if(!f)return;
       f.position.set(room.x,room.y+.035,room.z+room.agentOffset);f.rotation.y=room.agentOffset<0?Math.PI:0;const old=figures[room.index];if(old?.isFallback){old.g.visible=false;old.g.traverse(o=>{const i=pickable.indexOf(o);if(i!==-1)pickable.splice(i,1)})}
       const arms=[workerGLTF.scene.getObjectByName(room.key+'_arm_L'),workerGLTF.scene.getObjectByName(room.key+'_arm_R')].filter(Boolean);
       figures[room.index]={g:f,arms,baseArms:arms.map(a=>a.rotation.x),head:workerGLTF.scene.getObjectByName(room.key+'_head'),isFallback:false,baseY:f.position.y,baseR:f.rotation.y};
       f.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true;o.userData.room=room.index;pickable.push(o)}});
      })
    },undefined,()=>{});
    dirty=true;
  },undefined,()=>{if(!dead)setState('unavailable')});
  const point=new THREE.Vector2(),ray=new THREE.Raycaster();let down=null,hovered=-1,lastHover=0;
  const canvas=renderer.domElement;
  function hitAt(e){const r=canvas.getBoundingClientRect();point.set((e.clientX-r.left)/r.width*2-1,-(e.clientY-r.top)/r.height*2+1);ray.setFromCamera(point,activeCamera);return ray.intersectObjects(pickable,false)[0];}
  const onDown=e=>{down={x:e.clientX,y:e.clientY,id:e.pointerId,travel:0};if(latest.current.mode==='walk'){canvas.setPointerCapture?.(e.pointerId);canvas.focus({preventScroll:true})}};
  const onMove=e=>{
   const q=latest.current;
   if(q.mode==='walk'&&down?.id===e.pointerId){
    const dx=e.clientX-down.x,dy=e.clientY-down.y;down.travel+=Math.hypot(dx,dy);down.x=e.clientX;down.y=e.clientY;
    walker.yaw=wrapAngle(walker.yaw+dx*.0047);walker.pitch=THREE.MathUtils.clamp(walker.pitch-dy*.0045,-.67,.58);dirty=true;return
   }
   if(!down&&e.pointerType!=='touch'&&e.timeStamp-lastHover>75){
    lastHover=e.timeStamp;const hit=hitAt(e);const h=hit?.object.userData.room??-1;if(h!==hovered){hovered=h;canvas.style.cursor=h>=0?'pointer':q.mode==='walk'?'grab':'grab';dirty=true}
   }
  };
  const onUp=e=>{const old=down;down=null;if(!old)return;if(old.travel>6||Math.hypot(e.clientX-old.x,e.clientY-old.y)>6)return;const hit=hitAt(e);if(hit)latest.current.onSelect(hit.object.userData.room)};
  const onCancel=()=>{down=null;pressed.clear()};const onLeave=()=>{hovered=-1;canvas.style.cursor='grab';dirty=true};
  const keyMap={w:'forward',arrowup:'forward',s:'back',arrowdown:'back',a:'left',arrowleft:'left',d:'right',arrowright:'right',q:'turnLeft',r:'turnRight'};
  const onKey=e=>{if(latest.current.mode!=='walk')return;const key=e.key.toLowerCase();if(key==='e'){e.preventDefault();const i=nearRoom(walker);if(i>=0)latest.current.onSelect(i);return}if(key==='escape'){e.preventDefault();setMode('orbit');return}const action=keyMap[key];if(action){e.preventDefault();if(!pressed.has(action)){pressed.add(action);clearRoute();walker.failed=false;dirty=true}}};
  const keyUp=e=>{const action=keyMap[e.key.toLowerCase()];if(action)pressed.delete(action)};
  canvas.addEventListener('pointerdown',onDown);canvas.addEventListener('pointermove',onMove);canvas.addEventListener('pointerup',onUp);canvas.addEventListener('pointercancel',onCancel);canvas.addEventListener('pointerleave',onLeave);canvas.addEventListener('keydown',onKey);window.addEventListener('keyup',keyUp);window.addEventListener('blur',onCancel);
  let last=performance.now(),prev=-2,prevReset=-2;const target=new THREE.Vector3(),desired=home.clone(),tmp=new THREE.Vector3(),screen=new THREE.Vector3();
  function frame(t){if(dead)return;raf=requestAnimationFrame(frame);const elapsed=(t-last)/1000,dt=Math.min(.07,elapsed),walkDt=Math.min(.24,elapsed);last=t;const q=latest.current;if(document.hidden)return;const busyKeys=q.workers.filter(w=>w.is_working).map(w=>w.name).concat(q.simKeys).join(',');if(busyKeys!==previousBusy){previousBusy=busyKeys;dirty=true;}const animate=busyKeys.length>0;
   if(previousMode!==q.mode){previousMode=q.mode;pressed.clear();orbit.enabled=q.mode==='orbit';activeCamera=q.mode==='walk'?walkCamera:camera;dirty=true;if(q.mode==='walk'){walker.failed=false;publishHUD();canvas.style.cursor='grab';updateWalkCamera()}else{clearRoute();manual=false}}
   if(prev!==q.selected||prevReset!==q.reset){const resetChanged=prevReset!==q.reset&&prevReset!==-2;prev=q.selected;prevReset=q.reset;manual=false;dirty=true;let room=ROOMS[q.selected];target.set(room?room.x*.87:0,room?room.y+.75:.65,room?room.z*.86:0);desired.copy(home).add(tmp.set(room?room.x*.85:0,room?room.y+.2:0,room?room.z*.85:0));if(resetChanged&&q.mode==='walk'){clearRoute();walker.x=START.x;walker.z=START.z;walker.yaw=0;walker.pitch=-.03;walker.failed=false;updateWalkCamera();publishHUD()}}
   if(q.mode==='walk'){
     let moving=false;
     if(pressed.size){
       if(pressed.has('turnLeft')){walker.yaw=wrapAngle(walker.yaw-1.65*walkDt);moving=true}
       if(pressed.has('turnRight')){walker.yaw=wrapAngle(walker.yaw+1.65*walkDt);moving=true}
       const f=(pressed.has('forward')?1:0)-(pressed.has('back')?1:0),r=(pressed.has('right')?1:0)-(pressed.has('left')?1:0),k=Math.hypot(f,r);
       if(k){const speed=2.8*walkDt/k;moving=moveWalker((Math.sin(walker.yaw)*f+Math.cos(walker.yaw)*r)*speed,(-Math.cos(walker.yaw)*f+Math.sin(walker.yaw)*r)*speed)||moving}
     }else if(walker.path.length){
       const next=walker.path[0],d=dist(walker,next),speed=2.6*walkDt;
       if(d<Math.max(.07,speed)){walker.x=next.x;walker.z=next.z;walker.path.shift();moving=true;if(!walker.path.length){const goal=ROOMS[walker.destination];if(goal)walker.yaw=heading(walker,goal);walker.pitch=-.04;clearRoute();publishHUD()}}
       else{walker.yaw=wrapAngle(walker.yaw+wrapAngle(heading(walker,next)-walker.yaw)*easing(walkDt,4));walker.pitch=THREE.MathUtils.lerp(walker.pitch,-.035,easing(dt));moving=moveWalker((next.x-walker.x)/d*speed,(next.z-walker.z)/d*speed)}
     }
     if(moving||dirty){dirty=true;updateWalkCamera();if(t-lastHUD>90){lastHUD=t;publishHUD()}}
   }
   if(q.mode==='orbit'&&!manual&&(camera.position.distanceToSquared(desired)>.0001||orbit.target.distanceToSquared(target)>.0001||Math.abs(camera.zoom-(q.selected>=0?2.05:1))>.001)){camera.position.lerp(desired,easing(dt));orbit.target.lerp(target,easing(dt));camera.zoom=THREE.MathUtils.lerp(camera.zoom,q.selected>=0?2.05:1,easing(dt));camera.updateProjectionMatrix();dirty=true}if(q.mode==='orbit')orbit.update();if(!dirty&&!animate&&t-renderedAt<750)return;if(t-renderedAt<(quality==='high'?33:50))return;
   ROOMS.forEach((room,i)=>{const worker=q.workers.find(w=>w.name===room.key),busy=worker?.is_working===true||q.simKeys.includes(room.key),f=figures[i],sel=q.selected===i;const ring=rings[i];
    if(ring)ring.material.color.set(busy?'#e98743':'#ddc2a3');if(ring)ring.material.opacity=THREE.MathUtils.lerp(ring.material.opacity,sel?.95:busy?.6:hovered===i?.42:0,easing(dt));
    const beacon=beacons[i];if(beacon){beacon.material.color.set(busy?'#eea66d':'#b6aaa0');beacon.material.emissive.set(busy?'#e36d31':'#000000');beacon.material.emissiveIntensity=busy?.48:0;}
    if(f){if(f.isFallback){f.arms.forEach((a,j)=>a.rotation.x=THREE.MathUtils.lerp(a.rotation.x,busy?-0.6+Math.sin(t*.005+j)*.26:0,easing(dt,8)));f.head.rotation.y=THREE.MathUtils.lerp(f.head.rotation.y,busy?.12:0,easing(dt));}
     else{f.arms.forEach((a,j)=>a.rotation.x=THREE.MathUtils.lerp(a.rotation.x,(f.baseArms?.[j]||0)+(busy?-0.3+Math.sin(t*.005+j)*.15:0),easing(dt,8)));f.g.rotation.y=THREE.MathUtils.lerp(f.g.rotation.y,(f.baseR||0)+(busy?Math.sin(t*.003)*.09:0),easing(dt,6))}}
    const label=labels.current[i];if(label){screen.set(room.x,q.mode==='walk'?Math.min(room.labelY,2.32):room.labelY,room.z+(q.mode==='walk'?.15:-.15)).project(activeCamera);const x=(screen.x*.5+.5)*host.clientWidth,y=(-screen.y*.5+.5)*host.clientHeight;label.style.transform='translate('+x+'px,'+y+'px) translate(-50%,-50%)';label.style.visibility=(q.mode==='walk'?dist(walker,room)<6.5&&(sel||busy||nearRoom(walker)===i):host.clientWidth>480||sel||busy||q.selected<0)&&screen.z>-1&&screen.z<1&&x>12&&x<host.clientWidth-12&&y>(q.mode==='walk'?70:42)&&y<host.clientHeight-(q.mode==='walk'?58:30)?'visible':'hidden';label.style.zIndex=sel?40:5+Math.round(y/50);}
   });
   if(animate)renderer.shadowMap.needsUpdate=true;renderer.render(scene,activeCamera);renderedAt=t;dirty=false;if(root&&!hasDrawn){hasDrawn=true;setState('ready');dirty=true;}
  }
  raf=requestAnimationFrame(frame);
  return()=>{dead=true;cancelAnimationFrame(raf);resize.disconnect();orbit.dispose();canvas.removeEventListener('pointerdown',onDown);canvas.removeEventListener('pointermove',onMove);canvas.removeEventListener('pointerup',onUp);canvas.removeEventListener('pointercancel',onCancel);canvas.removeEventListener('pointerleave',onLeave);canvas.removeEventListener('keydown',onKey);window.removeEventListener('keyup',keyUp);window.removeEventListener('blur',onCancel);engine.current=null;scene.traverse(o=>{o.geometry?.dispose();if(o.material)for(const m of Array.isArray(o.material)?o.material:[o.material])m.dispose()});envTex.dispose();gen.dispose();renderer.dispose();renderer.domElement.remove()};
 },[quality]);
 const nearby=ROOMS[walkHUD.near],nearWorker=nearby&&workers.find(w=>w.name===nearby.key),nearSim=nearby&&simKeys.includes(nearby.key),nearJob=nearWorker?.is_working&&nearWorker.active_jobs?.[0];
 const nearStatus=nearSim?'Read-only simulation':nearJob?.frames_total>0?'Render '+nearJob.frames_rendered+'/'+nearJob.frames_total+' frames':nearJob?.action?String(nearJob.action).replaceAll('_',' '):nearWorker?.is_working?'Working':'Standby';
 const compass=['N','NE','E','SE','S','SW','W','NW'][((Math.round(walkHUD.yaw/(Math.PI/4))%8)+8)%8];
 const pressDirection=(direction,Icon,label)=><button aria-label={label} title={label} className={'walk-direction '+direction} onPointerDown={e=>{e.currentTarget.setPointerCapture(e.pointerId);hold(direction,true)}} onPointerUp={()=>hold(direction,false)} onPointerCancel={()=>hold(direction,false)} onLostPointerCapture={()=>hold(direction,false)} onBlur={()=>hold(direction,false)} onKeyDown={e=>{if(e.key===' '||e.key==='Enter'){e.preventDefault();hold(direction,true)}}} onKeyUp={e=>{if(e.key===' '||e.key==='Enter'){e.preventDefault();hold(direction,false)}}}><Icon size={20}/></button>;
 return <div className={'world '+(mode==='walk'?'walking-world':'')} ref={el} aria-label="Interactive 3D studio city">
 {state!=='ready'&&<div className="world-loading"><img src={new URL('./campus-preview.png',import.meta.url).href} alt="Native Blender architectural render of the Storyline studio campus"/><span>{state==='loading'?'Opening the interactive studio…':'3D unavailable · use the room selector'}</span></div>}
 {state==='ready'&&<>
  {ROOMS.map((room,i)=>{const worker=workers.find(w=>w.name===room.key),busy=worker?.is_working||simKeys.includes(room.key);return <button key={room.key} ref={e=>labels.current[i]=e} title={room.title} aria-label={'Focus '+room.title} className={'world-label '+(selected===i?'focused':'')} onClick={()=>onSelect(i)} style={{'--room':room.color}}><span>{['Research','Writers','Storyboard','Cinema','Render','Schedule','Publish','Analytics'][i]}</span><b>{room.title}</b><i className={busy?'busy':''}/></button>})}
  <div className="world-camera-toolbar" role="group" aria-label="Campus camera">
    <button className={mode==='orbit'?'selected':''} onClick={()=>switchMode('orbit')} aria-pressed={mode==='orbit'} title="Orbit overview"><Orbit size={15}/> Orbit</button>
    <button className={mode==='walk'?'selected':''} onClick={()=>switchMode('walk')} aria-pressed={mode==='walk'} title="Walk through the campus"><Footprints size={15}/> Walk</button>
  </div>
  {mode==='orbit'?<div className="world-zoom" role="group" aria-label="Camera zoom"><button aria-label="Zoom in" title="Zoom in" onClick={()=>engine.current?.zoom(1.22)}><Plus size={19}/></button><button aria-label="Zoom out" title="Zoom out" onClick={()=>engine.current?.zoom(1/1.22)}><Minus size={19}/></button></div>:<>
    <div className="world-minimap" aria-label="Room destinations">
      <div className="world-minimap-top"><span>CAMPUS</span><b>{compass}</b></div>
      <div className="world-minimap-grid">
        {ROOMS.map((r,i)=><button key={r.key} title={'Walk to '+r.title} aria-label={'Walk to '+r.title} className={walkHUD.route===i?'destination':''} style={{left:(r.x-WALK_BOUNDS.xmin)/(WALK_BOUNDS.xmax-WALK_BOUNDS.xmin)*100+'%',top:(r.z-WALK_BOUNDS.zmin)/(WALK_BOUNDS.zmax-WALK_BOUNDS.zmin)*100+'%','--room':r.color}} onClick={()=>routeTo(i)}>{['R','W','S','C','F','P','V','A'][i]}</button>)}
        <span className="world-player" style={{left:(walkHUD.x-WALK_BOUNDS.xmin)/(WALK_BOUNDS.xmax-WALK_BOUNDS.xmin)*100+'%',top:(walkHUD.z-WALK_BOUNDS.zmin)/(WALK_BOUNDS.zmax-WALK_BOUNDS.zmin)*100+'%',transform:'translate(-50%,-50%) rotate('+walkHUD.yaw+'rad)'}} aria-hidden="true">▲</span>
      </div>
    </div>
    <div className="walk-pad" role="group" aria-label="Walk controls">{pressDirection('forward',ChevronUp,'Walk forward')}{pressDirection('left',ChevronLeft,'Walk left')}{pressDirection('back',ChevronDown,'Walk back')}{pressDirection('right',ChevronRight,'Walk right')}</div>
    <div className="walk-crosshair" aria-hidden="true"/>
    <div className="walk-context" aria-live="polite">
      {walkHUD.route>=0?<><Navigation size={14}/><span><small>{walkHUD.remaining} m remaining</small><b>{ROOMS[walkHUD.route].title}</b></span><button onClick={()=>engine.current?.cancel()} aria-label="Cancel route"><X size={15}/></button></>:walkHUD.failed?<span>No clear route. Move onto a path and try again.</span>:nearby?<><MapPin size={15}/><span><b>{nearby.title}</b><small>{nearStatus}</small></span><button className="walk-inspect" onClick={()=>onSelect(nearby.index)}>Inspect <kbd>E</kbd></button></>:<span className="walk-instructions"><b>Explore the campus</b><small>WASD · drag to look · select a map room</small></span>}
    </div>
   </>}
 </>}
 </div>
}
