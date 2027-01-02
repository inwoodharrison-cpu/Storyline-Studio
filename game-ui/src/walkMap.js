// The city map (M): a lit 3D model of Storyline, floating in space, with a model of every place.
// Hover to light a place up, click to go there. Everything on it is made here.
import * as THREE from 'three';
import {EffectComposer,RenderPass,EffectPass,Effect,BloomEffect,SMAAEffect,ToneMappingEffect,ToneMappingMode,VignetteEffect} from 'postprocessing';
import {N8AOPostPass} from 'n8ao';
import {Reflector} from 'three/addons/objects/Reflector.js';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {mat} from './walkDeck.js';
import {path} from './walkTrackPath.js';
import {LEVELS} from './walkPlaces.js';
import './walkMap.css';

const {PI,sin,cos,min,max,hypot,floor}=Math,TAU=PI*2,V=(x,y,z)=>new THREE.Vector3(x,y,z);
const WHITE='#f3f1ec',BLUE='#1e7bff',ORANGE='#ff7a1a',GLOW='#46b4ff';
const H=-PI/2;

// Every place: its spot on the map, and where fast travel puts you (world, x, z, the way you face).
const gate=i=>{const a=(i-2.5)*.5,g=sin(a),c=cos(a),x=g*29,z=5-c*29;return{at:[g*3.8,.5-c*3.5],to:['backlot',x-g*6,z+c*6,a*-1+0]}};
export const PLACES_ON_MAP=[
  {id:'plaza',name:'Spawn plaza',say:'The middle of the city',color:GLOW,at:[0,.4],to:['backlot',0,18,0],r:1.2},
  {id:'factory',name:'The Factory',say:'Where everything gets made',color:ORANGE,at:[1,-9.4],to:['factory'],r:2},
  {id:'tower',name:'The Tower',say:'The factory yard and the spiral',color:GLOW,at:[-4.2,-10.9],to:['backlot',-18,-80,.6],r:1.1},
  {id:'cafe',name:'Cafe',say:'Sit down for a coffee',color:'#ffb45e',at:[-2.9,-6],to:['backlot',-27,-49,0]},
  {id:'wardrobe',name:'Costume House',say:'Outfits for the cast',color:'#ff5fa8',at:[-.5,-6.1],to:['backlot',-5,-49,0]},
  {id:'props',name:'Prop Store',say:'Everything the sets need',color:'#ffd23f',at:[6.7,-2.9],to:['backlot',56,-28,H]},
  {id:'games',name:'Games Room',say:'Play something',color:'#9b7bff',at:[6.6,1.3],to:['backlot',53,13,H]},
  {id:'arena',name:'Storyline Arena',say:'5 against 5 team deathmatch',color:'#ff7a1a',at:[5.6,5.4],to:['arena'],r:1.1},
  {id:'cinema',name:'Cinema',say:'Watch your finished clips',color:'#ff5a4d',at:[1.5,6.2],to:['backlot',14,50,PI]},
  {id:'post',name:'Post Room',say:'Send your videos out',color:'#4fe0c0',at:[-2.5,6.2],to:['backlot',-24,50,PI]},
  {id:'shop',name:'Shop',say:'Boards, trails and boosts',color:'#ff9b3d',at:[-6.3,-1.8],to:['backlot',-52,-18,-H]},
  ...LEVELS.map((l,i)=>({id:l.key,name:l.title,say:l.say,color:l.color,...gate(i),r:.65,level:i})),
  {id:'football',name:'Football pitch',say:'Score for ten coins',color:'#7cf29a',at:[3.6,2.5],to:['backlot',28,22,H]},
  {id:'climb',name:'Reel Climb',say:'Up the film cans to the lookout',color:'#b8c4dd',at:[-3.7,1.9],to:['backlot',-25,22,-H]},
  {id:'race',name:'Ring Race',say:'Fly through every ring',color:'#ffd21f',at:[1.3,3.9],to:['backlot',7.8,33,0]},
];
// Gates face the middle, so you arrive looking at the one you picked.
for(const p of PLACES_ON_MAP)if(p.level!=null){const a=(p.level-2.5)*.5;p.to[3]=-a}

// ---------- noise, textures ----------
const hash=(x,y)=>{const h=sin(x*127.1+y*311.7)*43758.5453;return h-floor(h)};
const noise=(x,y)=>{const xi=floor(x),yi=floor(y),xf=x-xi,yf=y-yi,u=xf*xf*(3-2*xf),v=yf*yf*(3-2*yf);return(hash(xi,yi)*(1-u)+hash(xi+1,yi)*u)*(1-v)+(hash(xi,yi+1)*(1-u)+hash(xi+1,yi+1)*u)*v};
const fbm=(x,y)=>noise(x,y)*.5+noise(x*2.1,y*2.1)*.3+noise(x*4.3,y*4.3)*.2;

// An HDR sky made from noise: deep blue, two nebulae, stars and one very bright sun.
function sky(){
  const W=1024,Hh=512,d=new Float32Array(W*Hh*4),sun=V(-.5,.62,.6).normalize();
  for(let y=0;y<Hh;y++){const lat=(y/(Hh-1)-.5)*PI,cl=cos(lat),sl=sin(lat);
    for(let x=0;x<W;x++){const lon=x/W*TAU,dx=cos(lon)*cl,dz=sin(lon)*cl,n=fbm(dx*2.3+sl*1.7+9,dz*2.3-sl+4),m=fbm(dx*3.1-sl*2+31,dz*3.1+17),hor=Math.pow(1-min(1,Math.abs(sl)),5);
      const a=max(0,n-.48)*2.4,b=max(0,m-.54)*2.6,star=hash(x*.91,y*1.37)>.9975?hash(x,y)*2.4:0,s=max(0,dx*sun.x+sl*sun.y+dz*sun.z),light=Math.pow(s,900)*38+Math.pow(s,18)*.9;
      const i=(y*W+x)*4;d[i]=.008+a*.05+b*.55+hor*.16+star+light;d[i+1]=.012+a*.18+b*.16+hor*.2+star+light*.86;d[i+2]=.04+a*.6+b*.06+hor*.52+star+light*.7;d[i+3]=1}}
  const t=new THREE.DataTexture(d,W,Hh,THREE.RGBAFormat,THREE.FloatType);t.mapping=THREE.EquirectangularReflectionMapping;t.minFilter=t.magFilter=THREE.LinearFilter;t.needsUpdate=true;return t
}
// The ground: armour plates with seams, each a slightly different finish, and lit boulevards set into them.
const B={x0:-10,x1:12,z0:-13.4,z1:9.6};
function ground(){
  const N=2048,W=B.x1-B.x0,D=B.z1-B.z0,make=()=>{const c=document.createElement('canvas');c.width=c.height=N;return c},col=make(),rou=make(),nor=make(),em=make();
  const Ht=new Float32Array(N*N),a=col.getContext('2d').createImageData(N,N),r=rou.getContext('2d').createImageData(N,N);
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){const wx=x/N*W,wz=y/N*D,row=floor(wz/.72),off=(row%2)*.5,u=wx/1.18+off,v=wz/.72,cx=floor(u),fu=u-cx,fv=v-row,edge=min(min(fu,1-fu)*1.18,min(fv,1-fv)*.72),seam=edge<.014?1:0,bevel=min(1,max(0,(edge-.014)/.03));
    const id=hash(cx,row),grain=fbm(wx*26,wz*26),wear=max(0,fbm(wx*1.3,wz*1.3)-.5)*2,i=y*N+x,k=i*4;
    Ht[i]=bevel*.9+grain*.12-(hash(cx+7,row)>.8&&((fu*14)|0)%2&&fv>.3&&fv<.7&&fu>.6&&fu<.9?.5:0);
    const t=(id-.5)*.22+(grain-.5)*.2-wear*.08;
    a.data[k]=seam?8:max(0,min(255,34*(1+t*1.4)));a.data[k+1]=seam?10:max(0,min(255,42*(1+t*1.4)));a.data[k+2]=seam?18:max(0,min(255,66*(1+t*1.2)));a.data[k+3]=255;
    const ro=seam?.9:.24+id*.2+wear*.3+(grain-.5)*.1;r.data[k]=r.data[k+1]=r.data[k+2]=max(0,min(255,ro*255));r.data[k+3]=255}
  col.getContext('2d').putImageData(a,0,0);rou.getContext('2d').putImageData(r,0,0);
  const n=nor.getContext('2d').createImageData(N,N),at=(x,y)=>Ht[((y+N)%N)*N+(x+N)%N];
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){const dx=(at(x+1,y)-at(x-1,y))*2.4,dy=(at(x,y+1)-at(x,y-1))*2.4,l=hypot(dx,dy,1),k=(y*N+x)*4;n.data[k]=(-dx/l*.5+.5)*255;n.data[k+1]=(dy/l*.5+.5)*255;n.data[k+2]=(1/l*.5+.5)*255;n.data[k+3]=255}
  nor.getContext('2d').putImageData(n,0,0);
  const g=em.getContext('2d'),X=x=>(x-B.x0)/W*N,Z=z=>(z-B.z0)/D*N,S=N/W;g.fillStyle='#000';g.fillRect(0,0,N,N);g.lineCap='round';
  const line=(pts,c,w,dash)=>{g.strokeStyle=c;g.lineWidth=w*S;g.setLineDash(dash||[]);g.beginPath();pts.forEach(([x,z],i)=>i?g.lineTo(X(x),Z(z)):g.moveTo(X(x),Z(z)));g.stroke()};
  const ring=(x,z,rr,c,w,dash)=>{g.strokeStyle=c;g.lineWidth=w*S;g.setLineDash(dash||[]);g.beginPath();g.ellipse(X(x),Z(z),rr*S,rr*N/D,0,0,TAU);g.stroke()};
  // A boulevard from the plaza to every place, bent like a circuit trace.
  for(const p of PLACES_ON_MAP){if(p.id==='plaza')continue;const[x,z]=p.at,pts=p.id==='factory'||p.id==='tower'||p.id==='cafe'||p.id==='wardrobe'?[[0,.4],[0,-4.4],[x,z+.9]]:[[0,.4],Math.abs(x)>Math.abs(z)?[x*.5,.4]:[0,z*.5],[x,z]];line(pts,'#0b2a55',.2);line(pts,p.color,.022,[.22*S,.14*S])}
  for(const[rr,c,w]of[[1.35,BLUE,.07],[1.75,ORANGE,.025],[2.3,GLOW,.012],[8.55,BLUE,.05],[8.2,GLOW,.012]])ring(0,.4,0+rr,c,w);
  ring(0,.4,5.2,'#123e7a',.03,[.5*S,.2*S]);
  for(const p of PLACES_ON_MAP)if(p.id!=='plaza'){const rr=(p.r||.95)*.86;ring(p.at[0],p.at[1],rr,p.color,.028);ring(p.at[0],p.at[1],rr+.1,'#17335e',.012,[.08*S,.08*S])}
  const tex=(c,srgb)=>{const t=new THREE.CanvasTexture(c);t.anisotropy=16;if(srgb)t.colorSpace=THREE.SRGBColorSpace;return t};
  return{map:tex(col,true),roughnessMap:tex(rou),normalMap:tex(nor),emissiveMap:tex(em,true)}
}
const windows=(cols,rows,lit)=>{const c=document.createElement('canvas');c.width=256;c.height=256;const g=c.getContext('2d');g.fillStyle='#000';g.fillRect(0,0,256,256);
  for(let y=0;y<rows;y++)for(let x=0;x<cols;x++){const h=hash(x+cols,y+rows);if(h<.35)continue;g.fillStyle=h>.9?ORANGE:lit;g.globalAlpha=.45+h*.55;g.fillRect(x*256/cols+3,y*256/rows+5,256/cols-6,256/rows-10)}
  const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;return t};

// ---------- materials ----------
// Light that soaks into a surface and comes back out round the edges (subsurface scattering, done cheaply).
const sss=(m,color,k=1)=>{m.onBeforeCompile=s=>{s.uniforms.sssCol={value:new THREE.Color(color)};s.uniforms.sssK={value:k};
  s.fragmentShader='uniform vec3 sssCol;uniform float sssK;\n'+s.fragmentShader.replace('#include <opaque_fragment>','float rim=pow(1.-abs(dot(normalize(normal),normalize(vViewPosition))),2.);outgoingLight+=sssCol*(rim*.9+.12)*sssK;\n#include <opaque_fragment>')};m.customProgramCacheKey=()=>'sss';return m};

export function createMap(renderer,host,{onGo,onClose,level='high'}){
  const low=level==='low',scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(34,1,.5,260),tick=[],disposables=[];
  const env=sky(),pm=new THREE.PMREMGenerator(renderer);scene.environment=pm.fromEquirectangular(env).texture;pm.dispose();scene.background=env;scene.environmentIntensity=.9;scene.backgroundIntensity=.85;
  const M={white:mat('paint',WHITE,{repeat:1.5,coat:.7,bump:.6}),pearl:mat('paint','#d9dcec',{repeat:1,metal:.25,coat:1,bump:.5}),dark:mat('brushed','#2b3252',{metal:.75,repeat:1}),steel:mat('brushed','#aeb7cc',{metal:.9,repeat:1}),
    brass:mat('brass','#d7a854',{metal:1,repeat:1}),blue:mat('paint',BLUE,{coat:1,bump:.5}),orange:mat('paint',ORANGE,{coat:1,bump:.5}),velvet:sss(mat('weave','#9c1630',{repeat:2,bump:1.4}),'#ff3048',.25),
    leather:mat('leather','#8a4a2a',{repeat:1}),wood:mat('wood','#b27a48',{repeat:1}),
    glass:new THREE.MeshPhysicalMaterial({color:'#bfe4ff',roughness:.06,metalness:0,transparent:true,opacity:.34,clearcoat:1,envMapIntensity:1.6,depthWrite:false,side:THREE.DoubleSide})};
  const paint=c=>M['c'+c]||(M['c'+c]=mat('paint',c,{coat:.9,bump:.5}));
  const lit=(c,k=2.4)=>M['l'+c+k]||(M['l'+c+k]=new THREE.MeshStandardMaterial({color:'#05070d',emissive:c,emissiveIntensity:k,roughness:.3}));
  const soft=(c,k=.5)=>M['s'+c+k]||(M['s'+c+k]=sss(new THREE.MeshPhysicalMaterial({color:c,roughness:.35,clearcoat:1,clearcoatRoughness:.15}),c,k));
  const add=(to,geo,m,x=0,y=0,z=0,rx=0,ry=0,rz=0)=>{const o=new THREE.Mesh(geo,m);o.position.set(x,y,z);o.rotation.set(rx,ry,rz);o.castShadow=!m.transparent;o.receiveShadow=true;to.add(o);return o};
  const box=(to,m,w,h,d,x,y,z,r=.04,ry=0)=>add(to,new RoundedBoxGeometry(w,h,d,3,min(r,w/2.01,h/2.01,d/2.01)),m,x,y,z,0,ry);
  const cyl=(to,m,rt,rb,h,x,y,z,seg=40,rx=0,ry=0,rz=0)=>add(to,new THREE.CylinderGeometry(rt,rb,h,seg),m,x,y,z,rx,ry,rz);
  const tor=(to,m,r,t,x,y,z,rx=PI/2,ry=0,rz=0,arc=TAU)=>add(to,new THREE.TorusGeometry(r,t,14,72,arc),m,x,y,z,rx,ry,rz);
  const ball=(to,m,r,x,y,z,sy=1)=>{const o=add(to,new THREE.SphereGeometry(r,32,20),m,x,y,z);o.scale.y=sy;return o};
  const lathe=(to,m,pts,x=0,y=0,z=0,seg=48)=>add(to,new THREE.LatheGeometry(pts.map(([a,b])=>new THREE.Vector2(a,b)),seg),m,x,y,z);
  const town=(c,cols,rows,base='#dfe3f2')=>{const t=windows(cols,rows,c),m=mat('paint',base,{coat:.8,bump:.4});m.emissiveMap=t;m.emissive=new THREE.Color('#fff');m.emissiveIntensity=1.5;return m};
  const grp=(to,x=0,y=0,z=0)=>{const g=new THREE.Group();g.position.set(x,y,z);to.add(g);return g};

  // ----- light -----
  scene.add(new THREE.HemisphereLight('#a9c4ff','#2a1a30',.55));
  const sun=new THREE.DirectionalLight('#ffe2bd',2.6);sun.position.set(-11,15,10);sun.castShadow=true;sun.shadow.mapSize.setScalar(low?1024:4096);Object.assign(sun.shadow.camera,{left:-14,right:14,top:16,bottom:-16,near:1,far:48});sun.shadow.bias=-.00025;sun.shadow.normalBias=.015;sun.shadow.radius=4;sun.target.position.set(0,0,-2);scene.add(sun,sun.target);
  const rimL=new THREE.DirectionalLight('#4f8bff',1.3);rimL.position.set(12,6,-12);scene.add(rimL);
  const warm=new THREE.PointLight(ORANGE,14,9,2);warm.position.set(1,2.4,-8);scene.add(warm);
  const cool=new THREE.PointLight(GLOW,10,8,2);cool.position.set(0,2.2,.4);scene.add(cool);

  // ----- the platform, floating -----
  const floorTex=ground();
  const floorMat=new THREE.MeshPhysicalMaterial({...floorTex,metalness:.55,roughness:1,clearcoat:.5,clearcoatRoughness:.2,emissive:'#ffffff',emissiveIntensity:1.7,envMapIntensity:.8});floorMat.normalScale.set(.8,.8);
  const uvOf=(g,top)=>{const p=g.attributes.position,uv=g.attributes.uv;for(let i=0;i<p.count;i++){const x=p.getX(i),z=-p.getY(i);uv.setXY(i,(x-B.x0)/(B.x1-B.x0),1-(z-B.z0)/(B.z1-B.z0))}};
  const disc=new THREE.Shape();disc.absarc(0,-.4,8.8,0,TAU,false);
  const pier=new THREE.Shape();{const x0=-6,x1=10.4,y0=4,y1=12.9,r=1.4;pier.moveTo(x0+r,y0);pier.lineTo(x1-r,y0);pier.quadraticCurveTo(x1,y0,x1,y0+r);pier.lineTo(x1,y1-r);pier.quadraticCurveTo(x1,y1,x1-r,y1);pier.lineTo(x0+r,y1);pier.quadraticCurveTo(x0,y1,x0,y1-r);pier.lineTo(x0,y0+r);pier.quadraticCurveTo(x0,y0,x0+r,y0)}
  for(const[shape,dy]of[[disc,0],[pier,-.006]]){
    const top=new THREE.ShapeGeometry(shape,96);uvOf(top);add(scene,top,floorMat,0,dy,0,-PI/2).castShadow=false;
    const side=new THREE.ExtrudeGeometry(shape,{depth:.5,bevelEnabled:true,bevelThickness:.12,bevelSize:.12,bevelSegments:4,curveSegments:96});add(scene,side,M.dark,0,-.64+dy,0,-PI/2);
    const edge=shape.getSpacedPoints(160).map(p=>V(p.x,0,-p.y)),curve=new THREE.CatmullRomCurve3(edge,true,'catmullrom',.1);
    add(scene,new THREE.TubeGeometry(curve,320,.075,10,true),M.brass,0,-.03+dy,0);add(scene,new THREE.TubeGeometry(curve,320,.035,8,true),lit(GLOW,2.6),0,-.34+dy,0);
  }
  lathe(scene,M.dark,[[0,-4.4],[.9,-4],[1.6,-3],[4.4,-2.1],[6.6,-1.25],[8.4,-.6],[0,-.6]],0,0,.4,64);
  for(const[r,y,c]of[[4.5,-2.1,BLUE],[6.7,-1.25,GLOW],[1.7,-3,ORANGE]])tor(scene,lit(c,2.6),r,.05,0,y,.4);
  // ----- the sea beneath: a dark mirror with ripples -----
  if(!low){const sea=new Reflector(new THREE.CircleGeometry(90,64),{textureWidth:1024,textureHeight:1024,clipBias:.003,color:0x5a6c9c,shader:{name:'sea',uniforms:{color:{value:null},tDiffuse:{value:null},textureMatrix:{value:null},time:{value:0}},
      vertexShader:'uniform mat4 textureMatrix;varying vec4 vUv;varying vec2 w;void main(){vUv=textureMatrix*vec4(position,1.);w=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader:`uniform vec3 color;uniform sampler2D tDiffuse;uniform float time;varying vec4 vUv;varying vec2 w;
        float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
        void main(){vec2 r=vec2(n(w*.8+time*.35),n(w*.8+7.-time*.3))-.5+(vec2(n(w*2.6-time*.6),n(w*2.6+3.+time*.5))-.5)*.5;vec4 uv=vUv;uv.xy+=r*uv.w*.018;vec3 c=texture2DProj(tDiffuse,uv).rgb*color;
          float fade=smoothstep(70.,12.,length(w));gl_FragColor=vec4(mix(vec3(.004,.007,.02),c+vec3(.004,.01,.03),fade),1.);}`}});
    sea.rotation.x=-PI/2;sea.position.y=-5.2;scene.add(sea);tick.push(t=>sea.material.uniforms.time.value=t);disposables.push(sea)}

  // ----- the circuit, in the air where it is in the city -----
  {const S=path.S,at=s=>V(s.p.x/10,s.p.y/10+.13,s.p.z/10),pts=S.filter((_,i)=>i%3===0),curve=new THREE.CatmullRomCurve3(pts.map(at),true,'centripetal');
    add(scene,new THREE.TubeGeometry(curve,900,.075,10,true),M.dark);add(scene,new THREE.TubeGeometry(curve,900,.026,8,true),lit(BLUE,2.4),0,.07,0);
    for(let i=0;i<pts.length;i+=5){const p=at(pts[i]);if(p.y>.4)cyl(scene,M.steel,.022,.04,p.y,p.x,p.y/2,p.z,8)}
    const pods=[0,1,2,3,4,5].map(i=>{const g=grp(scene);ball(g,lit(i%2?ORANGE:GLOW,6),.09,0,0,0);return g});tick.push(t=>pods.forEach((g,i)=>{const u=(t*.035+i/6)%1;g.position.copy(curve.getPointAt(u));g.position.y+=.14}))}

  // ----- volumetric beams -----
  const beam=(to,color,rt,rb,h,x,y,z,k=.5)=>{const m=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,uniforms:{c:{value:new THREE.Color(color)},k:{value:k},time:{value:0},h:{value:h}},
      vertexShader:'varying vec3 n,v,p;void main(){p=position;vec4 mv=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);v=-mv.xyz;gl_Position=projectionMatrix*mv;}',
      fragmentShader:'uniform vec3 c;uniform float k,time,h;varying vec3 n,v,p;float r(vec2 q){return fract(sin(dot(q,vec2(12.9,78.2)))*43758.5);}float ns(vec2 q){vec2 i=floor(q),f=fract(q);f=f*f*(3.-2.*f);return mix(mix(r(i),r(i+vec2(1,0)),f.x),mix(r(i+vec2(0,1)),r(i+1.),f.x),f.y);}void main(){float f=pow(abs(dot(normalize(n),normalize(v))),2.2),u=p.y/h+.5,d=.65+.35*ns(vec2(atan(p.z,p.x)*5.,p.y*3.-time));gl_FragColor=vec4(c*f*d*k*pow(1.-u,1.6),1.);}'});
    const o=add(to,new THREE.CylinderGeometry(rt,rb,h,40,1,true),m,x,y+h/2,z);o.castShadow=o.receiveShadow=false;o.renderOrder=3;tick.push(t=>m.uniforms.time.value=t);return o};
  // ----- soft glowing dust (particles) -----
  const dot=(()=>{const c=document.createElement('canvas');c.width=c.height=64;const g=c.getContext('2d'),r=g.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,'#fff');r.addColorStop(.35,'rgba(255,255,255,.55)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,64,64);return new THREE.CanvasTexture(c)})();
  const motes=(to,n,color,size,spread,rise,speed=.2,x=0,y=0,z=0)=>{const pos=new Float32Array(n*3),seed=[...Array(n)].map((_,i)=>[(hash(i,1)-.5)*spread[0],hash(i,2),(hash(i,3)-.5)*spread[1],hash(i,4)]);
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));const p=new THREE.Points(g,new THREE.PointsMaterial({color,size,map:dot,transparent:true,opacity:.85,depthWrite:false,blending:THREE.AdditiveBlending}));p.position.set(x,y,z);p.frustumCulled=false;to.add(p);
    tick.push(t=>{seed.forEach((s,i)=>{const u=(s[1]+t*speed*(.5+s[3]))%1;pos[i*3]=s[0]+sin(t*.6+s[3]*9)*.12;pos[i*3+1]=u*rise;pos[i*3+2]=s[2]+cos(t*.5+s[3]*7)*.12});g.attributes.position.needsUpdate=true});return p};
  motes(scene,low?120:420,'#8fc4ff',.07,[22,24],5,.03,0,.1,-1.5);

  // ----- a model for every place -----
  const plinth=(g,c,r)=>{lathe(g,M.pearl,[[0,0],[r*.82,0],[r*.82,.05],[r*.76,.1],[r*.7,.12],[0,.12]]);tor(g,M.brass,r*.82,.025,0,.035,0);return tor(g,lit(c,1.4),r*.73,.018,0,.122,0)};
  const portal=(g,c,extra)=>{for(const s of[-1,1]){box(g,M.white,.16,.34,.24,s*.42,.28,-.12,.05);box(g,M.brass,.2,.05,.28,s*.42,.14,-.12,.02)}
    tor(g,M.white,.43,.07,0,.62,-.12,0);tor(g,M.brass,.51,.02,0,.62,-.12,0);tor(g,lit(c,3),.36,.022,0,.62,-.09,0);
    const m=new THREE.ShaderMaterial({transparent:true,side:THREE.DoubleSide,uniforms:{c:{value:new THREE.Color(c)},time:{value:0}},vertexShader:'varying vec2 u;void main(){u=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader:'uniform vec3 c;uniform float time;varying vec2 u;void main(){float r=length(u),a=atan(u.y,u.x);float s=.5+.5*sin(a*3.+r*11.-time*3.5);float f=.5+.5*sin(a*7.-r*19.+time*2.);gl_FragColor=vec4(c*(.18+s*f*1.5+pow(r,4.)*1.8),.93);}'});
    add(g,new THREE.CircleGeometry(.36,48),m,0,.62,-.12).castShadow=false;tick.push(t=>m.uniforms.time.value=t);extra(grp(g,0,.12,.3))};
  const MODELS={
    plaza(g){lathe(g,M.pearl,[[0,0],[1.15,0],[1.15,.08],[1.0,.08],[.98,.16],[.72,.16],[.7,.25],[0,.25]]);tor(g,M.brass,1.15,.035,0,.05,0);tor(g,lit(BLUE,2.6),.99,.022,0,.16,0);tor(g,lit(ORANGE,2.2),.71,.02,0,.255,0);
      lathe(g,M.brass,[[0,0],[.3,0],[.22,.1],[.1,.16],[.14,.24],[0,.26]],0,.25,0);const core=ball(g,soft('#bfe6ff',1.6),.2,0,.95,0);const rings=[[.38,M.brass,'x'],[.5,M.white,'z'],[.62,M.steel,'y']].map(([r,m,ax],i)=>{const h=grp(g,0,.95,0);tor(h,m,r,.028,0,0,0,0);tor(h,lit(i%2?ORANGE:GLOW,2),r,.008,0,0,.03,0);return[h,ax,i]});
      for(let i=0;i<4;i++){const a=i*PI/2+PI/4,x=cos(a)*.9,z=sin(a)*.9;lathe(g,M.white,[[0,0],[.09,0],[.06,.5],[.025,.75],[0,.78]],x,.1,z,6);ball(g,lit(GLOW,4),.035,x,.92,z)}
      beam(g,GLOW,.5,.16,3.6,0,.3,0,.75);motes(g,60,GLOW,.07,[1.1,1.1],2.2,.25,0,.25,0);
      tick.push(t=>{core.position.y=.95+sin(t*1.6)*.05;for(const[h,ax,i]of rings){h.rotation[ax]=t*(.5+i*.22);h.rotation[ax==='x'?'y':'x']=t*.31*(i+1)*.6;h.position.y=core.position.y}})},
    factory(g){const hall=town(GLOW,14,3),wing=town(ORANGE,6,4);box(g,M.dark,4.6,.14,2,0,.07,0,.05);box(g,hall,3.2,.85,1.3,0,.56,-.1,.08);
      for(let i=0;i<5;i++){const x=-1.28+i*.64,s=new THREE.Shape();s.moveTo(-.3,0);s.lineTo(.3,0);s.lineTo(.3,.36);s.quadraticCurveTo(-.05,.3,-.3,0);add(g,new THREE.ExtrudeGeometry(s,{depth:1.22,bevelThickness:.015,bevelSize:.015,bevelSegments:2}),M.white,x,.98,-.71);box(g,lit(GLOW,2),.018,.25,1.1,x+.31,1.14,-.1,.005)}
      for(const s of[-1,1]){box(g,wing,.72,1.15,1.05,s*1.95,.71,-.15,.16);lathe(g,M.pearl,[[0,0],[.36,0],[.3,.12],[0,.2]],s*1.95,1.28,-.15);cyl(g,lit(ORANGE,2.5),.012,.012,.5,s*1.95,1.7,-.15,8);ball(g,lit(ORANGE,6),.045,s*1.95,1.98,-.15)}
      for(const[x,h]of[[-.95,.95],[-.6,.75]]){lathe(g,M.steel,[[0,0],[.15,0],[.1,h*.5],[.13,h],[.1,h],[0,h-.05]],x,.95,-.62);tor(g,M.orange,.125,.02,x,.95+h*.86,-.62);motes(g,26,'#cfe2ff',.16,[.16,.16],.8,.22,x,.95+h,-.62)}
      const reel=grp(g,.0,1.02,.66);cyl(reel,M.brass,.52,.52,.09,0,0,0,48,PI/2);tor(reel,M.white,.52,.045,0,0,.05,0);for(let i=0;i<5;i++){const a=i*TAU/5;cyl(reel,M.dark,.125,.125,.03,cos(a)*.28,sin(a)*.28,.05,24,PI/2);tor(reel,lit(GLOW,1.6),.125,.01,cos(a)*.28,sin(a)*.28,.067,0)}cyl(reel,M.orange,.09,.09,.08,0,0,.07,20,PI/2);tick.push(t=>reel.rotation.z=-t*.5);
      box(g,M.white,1.05,.07,.4,0,.46,.72,.025);box(g,lit(ORANGE,2),.62,.3,.03,0,.28,.56,.01);
      const belt=[...Array(6)].map((_,i)=>box(g,paint(i%2?ORANGE:BLUE),.16,.13,.16,0,.24,.88,.025));box(g,M.steel,3.9,.06,.26,0,.16,.88,.02);tick.push(t=>belt.forEach((b,i)=>b.position.x=((t*.35+i/6)%1)*3.7-1.85));
      for(const s of[-1,1])beam(g,s<0?ORANGE:GLOW,.5,.06,2.4,s*1.95,1.9,-.15,.35)},
    tower(g){plinth(g,GLOW,1.1);lathe(g,town(GLOW,10,9,'#cfd6ea'),[[0,0],[.5,0],[.44,.4],[.3,1.5],[.34,2.15],[.24,2.3],[0,2.3]],0,.1,0,12);for(const y of[.7,1.35,2.25])tor(g,M.brass,y>2?.33:y>1?.34:.42,.025,0,y,0);
      lathe(g,M.white,[[0,0],[.34,0],[.28,.14],[.06,.24],[.02,.7],[0,.7]],0,2.4,0);const r=grp(g,0,2.85,0);tor(r,lit(ORANGE,3),.34,.014,0,0,0,PI/2.4);ball(g,lit(ORANGE,7),.05,0,3.12,0);tick.push(t=>r.rotation.y=t*1.2)},
    cafe(g){plinth(g,'#ffb45e',.9);lathe(g,M.white,[[0,0],[.62,0],[.72,.07],[.7,.11],[0,.09]],0,.12,0);lathe(g,paint('#e9e4da'),[[0,0],[.28,0],[.4,.1],[.46,.62],[.42,.62],[.37,.14],[0,.1]],0,.22,0);lathe(g,M.brass,[[.455,0],[.47,.03],[.455,.06]],0,.79,0);
      tor(g,M.white,.17,.045,.49,.55,0,0);const coffee=cyl(g,mat('leather','#5a2f17',{repeat:1,coat:1,bump:.3}),.415,.41,.03,0,.77,0,48);const art=tor(g,soft('#f2d6a8',.6),.2,.028,0,.79,0);tor(g,soft('#f2d6a8',.6),.09,.022,0,.79,0);
      for(let i=0;i<10;i++){const a=i/10*TAU;box(g,i%3?lit('#ffb45e',2.2):lit(GLOW,2),.06,.14,.02,sin(a)*.43,.48,cos(a)*.43,.008,a)}motes(g,30,'#ffe9cf',.15,[.4,.4],.8,.2,0,.85,0)},
    wardrobe(g){plinth(g,'#ff5fa8',.9);box(g,town('#ff5fa8',5,2),1.05,.5,.55,0,.37,-.25,.2);lathe(g,M.white,[[0,0],[.3,0],[.2,.1],[0,.16]],0,.62,-.25);
      const hang=grp(g,0,1.08,-.18);for(const s of[-1,1]){cyl(hang,M.brass,.028,.028,.66,s*.29,-.1,0,12,0,0,s*1.18)}cyl(hang,M.brass,.028,.028,.6,0,-.23,0,12,0,0,PI/2);tor(hang,M.brass,.1,.024,0,.14,0,0,0,-PI/4,PI*1.5);
      const rack=grp(g,0,.12,.3);tor(rack,M.steel,.4,.018,0,.5,0);cyl(rack,M.steel,.02,.02,.5,0,.25,0,12);['#ff5fa8',ORANGE,BLUE,'#7cf29a','#ffd23f','#9b7bff','#ffffff'].forEach((c,i)=>{const a=i/7*TAU,m=soft(c,.25);const d=lathe(rack,m,[[.03,.44],[.08,.36],[.06,.28],[.12,.08],[0,.08]],cos(a)*.4,0,sin(a)*.4,16);d.scale.z=.55;d.rotation.y=-a});tick.push(t=>rack.rotation.y=t*.35)},
    props(g){plinth(g,'#ffd23f',.9);for(const[x,y,z,s,r]of[[-.28,.34,.08,.44,.2],[.2,.3,.22,.36,-.35],[-.2,.72,.05,.32,.6],[.3,.28,-.26,.32,.1]]){box(g,M.wood,s,s,s,x,y,z,.025,r);box(g,M.brass,s*1.04,.035,s*1.04,x,y+s*.3,z,.006,r);box(g,M.brass,s*1.04,.035,s*1.04,x,y-s*.3,z,.006,r)}
      cyl(g,M.steel,.035,.05,1.35,.48,.78,-.1,16);const arm=grp(g,.48,1.45,-.1);box(arm,M.orange,.95,.07,.08,-.28,0,0,.02);box(arm,M.dark,.2,.18,.18,.25,-.02,0,.04);cyl(arm,M.steel,.008,.008,.45,-.66,-.24,0,8);cyl(arm,M.brass,.15,.15,.08,-.66,-.5,0,32,PI/2);tor(arm,M.dark,.08,.018,-.66,-.5,.05,0);tick.push(t=>arm.rotation.y=sin(t*.5)*.9)},
    games(g){plinth(g,'#9b7bff',.9);lathe(g,paint('#3b2f7a'),[[0,0],[.6,0],[.58,.16],[.42,.3],[0,.34]],0,.12,0);tor(g,lit('#9b7bff',3),.585,.022,0,.27,0);
      const stick=grp(g,-.14,.42,0);cyl(stick,M.steel,.05,.06,.55,0,.26,0,20);ball(stick,soft('#ff5a4d',.35),.17,0,.62,0);tick.push(t=>{stick.rotation.z=sin(t*1.7)*.22;stick.rotation.x=cos(t*1.3)*.18});
      [['#ffd23f',.24,.16],['#7cf29a',.36,-.06],[GLOW,.14,.34]].forEach(([c,x,z])=>{cyl(g,M.dark,.085,.085,.05,x,.44,z,24);ball(g,lit(c,1.8),.062,x,.48,z,.6)});
      const cubes=[0,1,2,3].map(i=>box(g,soft([GLOW,ORANGE,'#ff5fa8','#7cf29a'][i],.8),.1,.1,.1,0,0,0,.02));tick.push(t=>cubes.forEach((c,i)=>{const a=t*.8+i*PI/2;c.position.set(cos(a)*.68,.75+sin(t*2+i)*.12,sin(a)*.68);c.rotation.set(t+i,t*1.3,0)}))},
    arena(g){cyl(g,M.dark,1.05,1.15,.14,0,.07,0,8);for(const[x,c]of[[-.55,'#1e7bff'],[.55,'#ff7a1a']]){box(g,M.white,.34,.42,.7,x,.35,0,.1);box(g,lit(c,3),.36,.05,.72,x,.58,0,.01)}box(g,M.dark,.4,.26,.18,0,.27,.34,.06);box(g,M.dark,.4,.26,.18,0,.27,-.34,.06);const ring=tor(g,lit('#46b4ff',3),1,.025,0,.17,0);ring.rotation.x=PI/2;const bowl=cyl(g,M.glass||M.white,.98,.8,.34,0,.31,0,40);bowl.material=new THREE.MeshPhysicalMaterial({color:'#a9d8ff',transparent:true,opacity:.18,roughness:.05,side:THREE.DoubleSide,depthWrite:false})},
    cinema(g){box(g,M.dark,2.1,.12,1.4,0,.06,0,.04);box(g,town('#ff5a4d',9,2,'#e8e2ea'),1.75,.62,.62,0,.43,-.3,.12);const roof=cyl(g,M.white,.5,.5,1.72,0,.72,-.3,40,0,0,PI/2);roof.scale.z=.62;
      box(g,M.brass,1.35,.86,.07,0,1.05,.08,.03);const c=document.createElement('canvas');c.width=256;c.height=144;const x=c.getContext('2d'),tx=new THREE.CanvasTexture(c);tx.colorSpace=THREE.SRGBColorSpace;const scr=new THREE.MeshBasicMaterial({map:tx,color:new THREE.Color(1.5,1.5,1.5)});add(g,new THREE.PlaneGeometry(1.24,.74),scr,0,1.05,.12).castShadow=false;
      let was=-1;tick.push(t=>{const f=floor(t*8);if(f===was)return;was=f;const gr=x.createLinearGradient(0,0,256,144);gr.addColorStop(0,'hsl('+(215+sin(t*.4)*30)+',90%,45%)');gr.addColorStop(1,'hsl('+(25+sin(t*.6)*20)+',95%,55%)');x.fillStyle=gr;x.fillRect(0,0,256,144);x.fillStyle='rgba(255,255,255,.9)';x.beginPath();x.moveTo(108,46);x.lineTo(160,72);x.lineTo(108,98);x.fill();x.fillStyle='rgba(255,255,255,.18)';x.fillRect((t*90)%300-40,0,22,144);tx.needsUpdate=true});
      for(const s of[-1,1]){for(let i=0;i<4;i++)cyl(g,M.velvet,.055,.065,.86,s*(.76+i*.07),1.02,.1-Math.abs(i%2)*.05,16);box(g,M.velvet,.45,.13,.16,s*.5,1.46,.1,.06);const l=grp(g,s*.88,.12,.45);cyl(l,M.steel,.08,.1,.14,0,.07,0,20);const b=grp(l,0,.14,0);beam(b,'#ffe2c0',.34,.03,2.2,0,0,0,.4);tick.push(t=>{b.rotation.z=sin(t*.7+s)*.45;b.rotation.x=cos(t*.5+s*2)*.25})}
      for(let i=0;i<13;i++)ball(g,lit(i%2?ORANGE:'#fff2d0',3),.027,-.66+i*.11,.57,.42);box(g,M.velvet,.4,.025,.5,0,.135,.48,.008)},
    post(g){plinth(g,'#4fe0c0',.9);lathe(g,M.white,[[0,0],[.34,0],[.28,.1],[.3,.5],[.22,.62],[0,.66]],-.15,.12,-.1);for(let i=0;i<7;i++){const a=i/7*TAU;box(g,lit('#4fe0c0',2.2),.05,.18,.02,-.15+sin(a)*.295,.45,-.1+cos(a)*.295,.008,a)}
      const tube=new THREE.CatmullRomCurve3([V(-.15,.75,-.1),V(-.05,1.25,-.15),V(.35,1.3,0),V(.5,.9,.2),V(.45,.3,.3),V(.4,.16,.3)]);add(g,new THREE.TubeGeometry(tube,60,.085,16),M.glass);for(let i=0;i<=5;i++){const p=tube.getPointAt(i/5),d=tube.getTangentAt(i/5),o=tor(g,M.brass,.092,.014,p.x,p.y,p.z,0);o.quaternion.setFromUnitVectors(V(0,0,1),d)}
      const cap=cyl(g,lit(ORANGE,3),.045,.045,.14,0,0,0,16);tick.push(t=>{const u=(t*.4)%1;cap.position.copy(tube.getPointAt(u));cap.quaternion.setFromUnitVectors(V(0,1,0),tube.getTangentAt(u))});
      const plane=grp(g);const sh=new THREE.Shape();sh.moveTo(.18,0);sh.lineTo(-.12,.11);sh.lineTo(-.06,0);sh.lineTo(-.12,-.11);add(plane,new THREE.ExtrudeGeometry(sh,{depth:.012,bevelEnabled:false}),M.white,0,0,0,-PI/2);tick.push(t=>{const a=-t*.9;plane.position.set(cos(a)*.62,1.05+sin(t*1.8)*.1,sin(a)*.62);plane.rotation.y=-a-H*2+PI})},
    shop(g){plinth(g,'#ff9b3d',.9);box(g,town('#ff9b3d',4,2),1.0,.6,.6,0,.42,-.18,.14);box(g,lit('#ffd9a8',1.7),.62,.3,.02,0,.3,.125,.01);box(g,M.dark,.03,.32,.03,0,.3,.14,.005);
      for(let i=0;i<8;i++){const x=-.48+i*.137,m=i%2?M.white:M.orange;const a=cyl(g,m,.069,.069,.34,x,.64,.24,20,PI/2+.42);a.scale.z=.45;ball(g,m,.069,x,.555,.4,.55)}
      box(g,M.brass,.9,.17,.1,0,.82,-.18,.04);const b=grp(g,0,1.18,0);box(b,soft(BLUE,.3),.72,.05,.22,0,0,0,.11);box(b,M.orange,.5,.008,.08,0,.03,0,.004);for(const s of[-1,1]){cyl(b,lit(GLOW,3),.065,.04,.035,s*.22,-.05,0,20)}tick.push(t=>{b.rotation.y=t*.6;b.rotation.z=sin(t*1.4)*.12;b.position.y=1.18+sin(t*2)*.05})},
    football(g){box(g,M.dark,1.7,.08,1.15,0,.04,0,.03);box(g,paint('#123a80'),1.55,.03,1.0,0,.09,0,.01);const l=lit('#8fd0ff',1.5);for(const s of[-1,1]){box(g,l,1.46,.006,.016,0,.108,s*.45,.002);box(g,l,.016,.006,.9,s*.73,.108,0,.002);const p=grp(g,s*.72,.1,0);for(const z of[-1,1])cyl(p,M.white,.016,.016,.24,0,.12,z*.18,10);cyl(p,M.white,.016,.016,.36,0,.24,0,10,PI/2)}
      box(g,l,.016,.006,.9,0,.108,0,.002);tor(g,l,.17,.008,0,.108,0);const b=ball(g,M.white,.1,0,.2,0);tick.push(t=>{b.position.set(sin(t*.9)*.5,.2+Math.abs(sin(t*4))*.1,cos(t*1.4)*.25);b.rotation.set(t*3,t*2,0)});
      for(const[x,z]of[[-.8,-.52],[.8,-.52],[-.8,.52],[.8,.52]]){cyl(g,M.steel,.014,.02,.6,x,.35,z,8);ball(g,lit('#eaf6ff',5),.04,x,.68,z,.6)}},
    climb(g){plinth(g,'#b8c4dd',.9);[[-.34,.12,.24,.3],[0,-.3,.44,.26],[.36,-.05,.66,.24],[.15,.32,.88,.22],[-.22,.2,1.12,.23]].forEach(([x,z,h,r],i)=>{const m=[M.steel,M.brass,paint('#a9737f'),paint('#6f95a6'),M.steel][i];cyl(g,m,r,r,h,x,h/2+.1,z,40);tor(g,M.dark,r*.92,.02,x,h+.1,z);for(let j=0;j<5;j++){const a=j*TAU/5;cyl(g,M.dark,r*.18,r*.18,.012,x+cos(a)*r*.55,h+.108,z+sin(a)*r*.55,16)}});
      cyl(g,M.steel,.012,.012,.4,-.22,1.42,.2,8);const f=box(g,lit(ORANGE,2),.22,.12,.012,-.1,1.55,.2,.004);tick.push(t=>f.rotation.y=sin(t*3)*.3)},
    race(g){const rings=[[-.6,.45],[0,.62],[.6,.45]].map(([x,y],i)=>{cyl(g,M.steel,.015,.025,y-.2,x,(y-.2)/2,0,8);const m=lit('#ffd21f',1.5).clone();tor(g,M.brass,.25,.028,x,y,0,0,PI/2);tor(g,m,.205,.016,x,y,0,0,PI/2);return m});tick.push(t=>rings.forEach((m,i)=>m.emissiveIntensity=floor(t*3)%3===i?4.5:1));
      const o=ball(g,lit(GLOW,6),.06,0,.55,0);tick.push(t=>{const u=(t*.6)%1;o.position.set(u*1.8-.9,.45+sin(u*PI)*.17,0)})},
    breakfast(g){portal(g,'#ffb03a',e=>{cyl(e,M.white,.26,.22,.03,0,.015,0);for(let i=0;i<4;i++)lathe(e,mat('biscuit','#e09a45',{repeat:1}),[[0,0],[.18,0],[.2,.028],[.17,.056],[0,.06]],(i%2)*.015,.03+i*.056,0);box(e,soft('#ffe27a',.5),.09,.04,.09,0,.28,0,.012,.4)})},
    garden(g){portal(g,'#6fdc4c',e=>{for(const[x,z,h,r]of[[0,0,.3,.17],[-.24,.06,.19,.11],[.22,.04,.14,.09]]){lathe(e,soft('#e8ffd8',.35),[[0,0],[r*.3,0],[r*.2,h],[0,h]],x,0,z,20);const c=ball(e,soft('#63e6b0',.9),r,x,h,z,.62);for(let j=0;j<5;j++){const a=j*1.26;ball(e,lit('#f2fff0',2),r*.11,x+cos(a)*r*.65,h+r*.43,z+sin(a)*r*.65,.5)}}motes(e,18,'#b8ff9a',.06,[.6,.4],.6,.2)})},
    pillows(g){portal(g,'#8fb8ff',e=>{for(const[x,y,z,s,r]of[[-.1,.08,0,1,.2],[.14,.2,-.02,.8,-.4],[-.04,.34,0,.6,.7]]){const p=box(e,sss(mat('weave','#dfe8ff',{repeat:1,bump:.8}),'#8fb8ff',.25),.38*s,.15*s,.28*s,x,y,z,.075*s,r);tick.push(t=>p.position.y=y+sin(t*1.5+r*4)*.025)}})},
    laundry(g){portal(g,'#37d6ff',e=>{box(e,M.white,.42,.46,.34,0,.23,0,.07);const d=grp(e,0,.2,.18);tor(d,M.steel,.13,.028,0,0,0,0);add(d,new THREE.CircleGeometry(.13,32),lit(GLOW,.7),0,0,-.004);for(let i=0;i<3;i++)box(d,paint([ORANGE,'#ff5fa8','#fff'][i]),.06,.09,.02,cos(i*2.1)*.06,sin(i*2.1)*.06,.005,.01);tick.push(t=>d.rotation.z=t*4);for(let i=0;i<3;i++)cyl(e,M.brass,.022,.022,.03,-.11+i*.11,.41,.18,14,PI/2);motes(e,16,'#cdf4ff',.09,[.4,.3],.7,.25,0,.3,0)})},
    neon(g){portal(g,'#ff4d9d',e=>{[[-.18,.5,.17],[.04,.72,.15],[.22,.38,.16]].forEach(([x,h,w],i)=>{box(e,town(i%2?'#ff4d9d':GLOW,3,6,'#1c2040'),w,h,w,x,h/2,0,.02);box(e,lit(i%2?GLOW:'#ff4d9d',3),w+.015,.018,w+.015,x,h,0,.004);cyl(e,lit(ORANGE,3),.005,.005,.14,x,h+.08,0,6)})})},
    boss(g){portal(g,'#ff5a4d',e=>{const c=grp(e,0,.32,0);cyl(c,paint('#d8323c'),.23,.23,.14,0,0,0,40,PI/2);tor(c,M.brass,.215,.022,0,0,.075,0);cyl(c,M.white,.19,.19,.012,0,0,.077,40,PI/2);for(let i=0;i<12;i++){const a=i*TAU/12;box(c,M.dark,.012,.03,.006,sin(a)*.155,cos(a)*.155,.086,.002).rotation.z=-a}
        const hands=[[.1,.018,1],[.15,.012,6]].map(([l,w,sp])=>{const h=grp(c,0,0,.092);box(h,M.dark,w,l,.006,0,l/2,0,.002);return[h,sp]});for(const s of[-1,1]){const b=ball(c,M.brass,.085,s*.15,.23,0,.75);b.rotation.z=-s*.55;cyl(c,M.steel,.016,.016,.12,s*.13,-.24,0,8,0,0,s*.4)}tick.push(t=>{for(const[h,sp]of hands)h.rotation.z=-t*sp*.6;c.rotation.z=(t%3)<.6?sin(t*50)*.08:0})})},
  };
  const places=PLACES_ON_MAP.map(p=>{const root=grp(scene,p.at[0],0,p.at[1]),g=grp(root),model=grp(g);MODELS[p.id](model);model.scale.setScalar(p.id==='factory'?1.12:p.id==='tower'?1.1:p.level!=null?1.18:1.32);
    const r=(p.r||.95)*(p.level!=null?1.1:1.15),ringMat=new THREE.MeshBasicMaterial({color:new THREE.Color(p.color).multiplyScalar(2.6),transparent:true,opacity:0,depthWrite:false});const ring=add(root,new THREE.TorusGeometry(r*.95,.03,10,96),ringMat,0,.05,0,PI/2);ring.castShadow=false;
    const pillar=beam(root,p.color,r*.75,r*.9,3,0,0,0,0);
    const bb=new THREE.Box3().setFromObject(g),top=min(bb.max.y,p.id==='plaza'?2.2:p.id==='tower'?3.6:2.4),hit=new THREE.Mesh(new THREE.CylinderGeometry(r*.85,r*.85,top,12),new THREE.MeshBasicMaterial());hit.position.set(p.at[0],top/2,p.at[1]);hit.userData.id=p.id;hit.updateMatrixWorld();
    return{...p,root,g,ring,ringMat,pillar,hit,top,k:0}});

  // Slim towers filling the gaps, no two the same, kept off the roads and the places.
  {let made=0;const mats=[town(GLOW,4,8),town(ORANGE,3,7,'#c9cfe6'),town('#9b7bff',5,10,'#aab4d8'),town(GLOW,3,5,'#3a4268')];
    for(let i=0;i<2600&&made<(low?35:75);i++){const x=-9+hash(i,11)*19,z=-12.2+hash(i,12)*20.5;if(!(hypot(x,z-.4)<8.1||(x>-5.4&&x<9.8&&z<-4.6&&z>-12.4))||hypot(x,z-.4)<2.6||path.near(x*10,z*10,3)||PLACES_ON_MAP.some(p=>hypot(x-p.at[0],z-p.at[1])<(p.r||.95)+.55))continue;
      const h=.18+Math.pow(hash(i,13),2.2)*1.15,w=.09+hash(i,14)*.13,shape=(hash(i,15)*5)|0,m=mats[made%4];made++;
      if(shape===0){box(scene,m,w*1.7,h,w*1.4,x,h/2,z,.03,hash(i,16)*3);box(scene,M.brass,w*1.2,.025,w,x,h+.012,z,.006,hash(i,16)*3)}
      else if(shape===1){lathe(scene,m,[[0,0],[w,0],[w*.55,h*.6],[w*.8,h],[0,h+.08]],x,0,z,6+made%3);tor(scene,lit(made%2?GLOW:ORANGE,2.2),w*.72,.011,x,h*.82,z)}
      else if(shape===2){for(let j=0;j<3;j++)cyl(scene,m,w*(1.1-j*.28),w*(1.2-j*.28),h/3,x,h/6+j*h/3,z,8+j*6,0,j*.5);cyl(scene,M.steel,.006,.006,.2,x,h+.1,z,6);ball(scene,lit(ORANGE,5),.018,x,h+.2,z)}
      else if(shape===3){const s=lathe(scene,soft(made%2?'#9fd8ff':'#c4a8ff',.3),[[0,0],[w*.7,h*.35],[0,h]],x,.04,z,5);s.rotation.y=hash(i,17)*6;tor(scene,M.brass,w*.5,.012,x,.04,z)}
      else{const l=lathe(scene,m,[[0,0],[w*1.2,0],[w*1.15,h*.25],[w*.5,h*.5],[w*.95,h*.75],[0,h*.85]],x,0,z,32);l.scale.z=.7;l.rotation.y=hash(i,18)*6}}}
  // Flying cars on their own lanes.
  {const cars=[...Array(14)].map((_,i)=>{const g=grp(scene);box(g,i%3?M.white:M.orange,.2,.055,.1,0,0,0,.028);box(g,M.glass,.09,.04,.075,.015,.035,0,.018);box(g,lit(i%2?GLOW:ORANGE,5),.02,.02,.08,-.105,0,0,.006);return{g,r:2.4+hash(i,21)*6,y:1.6+hash(i,22)*1.3,v:(i%2?1:-1)*(.1+hash(i,23)*.14),a:hash(i,24)*TAU}});
    tick.push(t=>{for(const c of cars){const a=c.a+t*c.v;c.g.position.set(cos(a)*c.r,c.y+sin(t+c.a)*.06,.4+sin(a)*c.r*.95);c.g.rotation.y=-a-(c.v>0?PI/2:-PI/2)}})}
  // You are here.
  const here=grp(scene);{const m=lit(ORANGE,3.5);add(here,new THREE.ConeGeometry(.2,.42,4),m,0,.21,0,PI);add(here,new THREE.OctahedronGeometry(.13),M.white,0,.52,0);tor(here,m,.3,.015,0,.52,0);tick.push(t=>{here.children[0].rotation.y=t*2;here.position.y=here.userData.y+sin(t*3)*.08})}here.userData.y=1.9;

  // ----- the finish: ambient occlusion, bloom, motion blur, colour grade -----
  class Rush extends Effect{constructor(){super('Rush','uniform float amt;void mainImage(const in vec4 i,const in vec2 uv,out vec4 o){if(amt<.001){o=i;return;}vec2 d=(uv-.5)*amt;vec4 s=i;for(int k=1;k<10;k++)s+=texture2D(inputBuffer,uv-d*float(k)/9.);o=s/10.;}',{uniforms:new Map([['amt',new THREE.Uniform(0)]]),attributes:2})}}
  class Grade extends Effect{constructor(){super('MapGrade','uniform float seed;void mainImage(const in vec4 i,const in vec2 uv,out vec4 o){vec3 c=i.rgb;float l=dot(c,vec3(.3,.59,.11));c=mix(vec3(l),c,1.16);c*=mix(vec3(.93,.98,1.1),vec3(1.07,1.0,.92),smoothstep(.15,.8,l));c=mix(c,c*c*(3.-2.*c),.22);c+=(fract(sin(dot(uv,vec2(12.9898,78.233))+seed)*43758.5453)-.5)*.005;o=vec4(c,i.a);}',{uniforms:new Map([['seed',new THREE.Uniform(0)]])})}}
  const composer=new EffectComposer(renderer,{frameBufferType:THREE.HalfFloatType,multisampling:0}),rush=new Rush(),grade=new Grade();
  composer.addPass(new RenderPass(scene,camera));
  if(!low){const ao=new N8AOPostPass(scene,camera,1,1);Object.assign(ao.configuration,{aoRadius:.55,distanceFalloff:.7,intensity:2.4,halfRes:true,transparencyAware:false});ao.configuration.color=new THREE.Color('#060a1c');ao.setQualityMode('Medium');composer.addPass(ao)}
  composer.addPass(new EffectPass(camera,rush));
  composer.addPass(new EffectPass(camera,new BloomEffect({mipmapBlur:true,intensity:.85,luminanceThreshold:.9,luminanceSmoothing:.2,radius:.68}),new ToneMappingEffect({mode:ToneMappingMode.NEUTRAL}),grade,new VignetteEffect({darkness:.5,offset:.28})));
  composer.addPass(new EffectPass(camera,new SMAAEffect()));

  // ----- the words on top: names, one card, close -----
  host.innerHTML='';const el=(tag,cls,txt,to=host)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null)e.textContent=txt;to.appendChild(e);return e};
  const surf=el('div','atlas-touch'),labels=el('div','atlas-labels');
  el('h2','atlas-title','Storyline');const close=el('button','atlas-close','✕');close.setAttribute('aria-label','Close the map');
  const card=el('div','atlas-card'),cName=el('b','',null,card),cSay=el('span','',null,card),go=el('button','atlas-go','Teleport',card);card.setAttribute('role','status');
  for(const p of places){p.label=el('button','atlas-label',p.name,labels);p.label.style.setProperty('--c',p.color);p.label.tabIndex=-1}
  const youTag=el('i','atlas-you','You are here',labels);

  let open=false,sel=null,yaw=0,zoom=1,goalYaw=0,goalZoom=1,w=1,h=1,dist=30,age=0,dive=null,speed=0,hereId='plaza';
  const home=V(.5,0,-1.6),target=home.clone(),goal=home.clone(),glide=V(0,0,0),held=new Set(),look=V(0,0,0),prev=V(0,0,0),dir=V(0,0,0),v=V(0,0,0),ray=new THREE.Raycaster();
  const pitch=()=>w<h?1.17:.86;
  const aim=(d,y=yaw)=>{const p=pitch();camera.position.set(target.x+sin(y)*cos(p)*d,target.y+sin(p)*d,target.z+cos(y)*cos(p)*d);camera.lookAt(target);camera.updateMatrixWorld()};
  // Step back just far enough for every place to be on the screen, whatever its shape.
  const fit=()=>{let a=8,b=140;for(let i=0;i<22;i++){const m=(a+b)/2;aim(m,0);const ok=places.every(p=>[0,p.top].every(y=>{v.set(p.at[0],y,p.at[1]).project(camera);return Math.abs(v.x)<(w<h?.9:.88)&&v.y<(w<h?.8:.82)&&v.y>(w<h?-.62:-.74)}));if(ok)b=m;else a=m}dist=b};
  // Moving about: slide the ground by screen pixels, turn, and zoom towards what you point at.
  const clampGoal=()=>{goal.x=max(-11,min(11,goal.x));goal.z=max(-13,min(9,goal.z));goalZoom=max(.3,min(1.25,goalZoom))};
  const slide=(dx,dy)=>{const per=2*Math.tan(.2967)*dist*goalZoom/h,fwd=dy*per/Math.sin(pitch()),side=-dx*per;goal.x+=cos(goalYaw)*side-sin(goalYaw)*fwd;goal.z+=-sin(goalYaw)*side-cos(goalYaw)*fwd;clampGoal()};
  const zoomAt=(factor,x,y)=>{const was=goalZoom;goalZoom=max(.3,min(1.25,goalZoom*factor));if(x!=null){const r=surf.getBoundingClientRect(),k=1-goalZoom/was;slide(-(x-r.left-r.width/2)*k,-(y-r.top-r.height/2)*k)}};
  const select=p=>{if(sel===p)return;sel=p;for(const q of places)q.label.classList.toggle('on',q===p);card.classList.toggle('on',!!p);if(p){card.style.setProperty('--c',p.color);cName.textContent=p.name;cSay.textContent=p.say}surf.style.cursor=p?'pointer':'grab'};
  const travel=p=>{if(!p||dive)return;select(p);dive={p,t:0,from:camera.position.clone()}};
  const pick=(x,y)=>{const r=surf.getBoundingClientRect();ray.setFromCamera({x:(x-r.left)/r.width*2-1,y:-(y-r.top)/r.height*2+1},camera);const hit=ray.intersectObjects(places.map(p=>p.hit),false)[0];return hit?places.find(p=>p.id===hit.object.userData.id):null};
  let drag=null;const fingers=new Map();let pinch=0;
  surf.addEventListener('contextmenu',e=>e.preventDefault());
  surf.addEventListener('pointerdown',e=>{fingers.set(e.pointerId,e);surf.setPointerCapture?.(e.pointerId);glide.set(0,0,0);drag={x:e.clientX,y:e.clientY,lx:e.clientX,ly:e.clientY,moved:false,turn:e.button===2||e.shiftKey}});
  surf.addEventListener('pointermove',e=>{if(fingers.has(e.pointerId))fingers.set(e.pointerId,e);
    if(fingers.size===2){const[a,b]=[...fingers.values()],d=hypot(a.clientX-b.clientX,a.clientY-b.clientY);if(pinch)zoomAt(pinch/d,(a.clientX+b.clientX)/2,(a.clientY+b.clientY)/2);pinch=d;if(drag)drag.moved=true;return}
    if(drag){if(hypot(e.clientX-drag.x,e.clientY-drag.y)>6)drag.moved=true;const dx=e.clientX-drag.lx,dy=e.clientY-drag.ly;drag.lx=e.clientX;drag.ly=e.clientY;
      if(drag.moved){surf.style.cursor='grabbing';if(drag.turn)goalYaw-=dx*.006;else{const bx=goal.x,bz=goal.z;slide(dx,dy);glide.set(goal.x-bx,0,goal.z-bz);drag.at=performance.now()}}return}
    if(e.pointerType==='mouse')select(pick(e.clientX,e.clientY))});
  const lift=e=>{fingers.delete(e.pointerId);if(fingers.size<2)pinch=0};
  surf.addEventListener('pointercancel',e=>{lift(e);drag=null;glide.set(0,0,0)});
  surf.addEventListener('pointerup',e=>{lift(e);const d=drag;drag=null;if(!d)return;surf.style.cursor='grab';if(d.moved){if(performance.now()-(d.at||0)>80)glide.set(0,0,0);return}const p=pick(e.clientX,e.clientY);if(e.pointerType==='mouse'){if(p)travel(p)}else if(p&&p===sel)travel(p);else select(p)});
  surf.addEventListener('wheel',e=>{e.preventDefault();zoomAt(Math.exp(e.deltaY*.0012),e.clientX,e.clientY)},{passive:false});
  for(const p of places){p.label.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse')select(p)});p.label.addEventListener('click',e=>{if(e.pointerType&&e.pointerType!=='mouse'&&sel!==p)select(p);else travel(p)})}
  go.addEventListener('click',()=>travel(sel));close.addEventListener('click',()=>onClose());
  // Arrows and the controller step to the nearest place that way on the screen.
  const screenOf=p=>{v.set(p.at[0],p.top*.6,p.at[1]).project(camera);return{x:v.x*w/2,y:-v.y*h/2}};
  const move=(dx,dy)=>{if(!sel)return select(places.find(p=>p.id===hereId)||places[0]);const o=screenOf(sel);let best=null,bs=1e9;for(const p of places){if(p===sel)continue;const s=screenOf(p),x=s.x-o.x,y=s.y-o.y,f=x*dx+y*dy,side=Math.abs(x*dy-y*dx);if(f<=4)continue;const score=f+side*2.2;if(score<bs){bs=score;best=p}}if(best){select(best);if(goalZoom<.95){goal.set(best.at[0],0,best.at[1]);clampGoal()}}};
  const press=n=>{if(n==='left')move(-1,0);else if(n==='right')move(1,0);else if(n==='up')move(0,-1);else if(n==='down')move(0,1);else if(n==='a')travel(sel);else if(n==='b'||n==='back'||n==='start')onClose()};
  const KEY={ArrowLeft:'left',ArrowRight:'right',ArrowUp:'up',ArrowDown:'down',Enter:'a',Space:'a',KeyE:'a',KeyM:'b',Tab:'b',Escape:'b'};
  const MOVE=/^(Key[WASDQR])$/,unkey=e=>held.delete(e.code);
  const key=e=>{if(!open)return;if(MOVE.test(e.code)){e.preventDefault();held.add(e.code);return}const n=KEY[e.code];if(!n)return;e.preventDefault();if(!e.repeat||n.length>1)press(n)};
  const size=(W,Hh,ratio)=>{if(W===w&&Hh===h)return;w=W;h=Hh;camera.aspect=w/h;camera.fov=34;camera.updateProjectionMatrix();composer.setSize(w,h,false);host.classList.toggle('tall',w<h);host.classList.toggle('small',min(w,h)<560);fit()};

  return{
    scene,camera,press,places,settle(){age=9},
    get open(){return open},get selected(){return sel?.id},
    // at: where you are now, as {place, x, z}
    show(at){open=true;age=0;dive=null;yaw=goalYaw=0;zoom=goalZoom=1;target.copy(home);goal.copy(home);glide.set(0,0,0);held.clear();drag=null;fingers.clear();w=0;host.hidden=false;host.classList.remove('diving');
      const lv=places.find(p=>p.id===at.place);let x=at.x/10,z=max(-12,at.z/10);hereId='plaza';
      if(at.place==='factory'){const f=places.find(p=>p.id==='factory');x=f.at[0];z=f.at[1];hereId='factory'}else if(lv){x=lv.at[0];z=lv.at[1];hereId=lv.id}else{let bd=1.6;for(const p of places){const d=hypot(x-p.at[0],z-p.at[1]);if(d<bd){bd=d;hereId=p.id}}}
      const near=places.find(p=>p.id===hereId);here.position.set(x,0,z);here.userData.y=near&&hypot(x-near.at[0],z-near.at[1])<1?near.top+.25:.5;sel=undefined;select(null);addEventListener('keydown',key);addEventListener('keyup',unkey)},
    stick(lx,ly,rx,ry,dt){const dz=v=>Math.abs(v)<.15?0:v;if(dz(lx)||dz(ly))slide(-dz(lx)*dt*h*.9,-dz(ly)*dt*h*.9);goalYaw-=dz(rx)*dt*2;if(dz(ry))zoomAt(Math.exp(dz(ry)*dt*1.6))},
    hide(){open=false;drag=null;dive=null;held.clear();host.hidden=true;removeEventListener('keydown',key);removeEventListener('keyup',unkey)},
    frame(dt,t){
      size(host.clientWidth||1,host.clientHeight||1);age+=dt;
      for(const f of tick)f(t);
      {const ax=(held.has('KeyD')?1:0)-(held.has('KeyA')?1:0),ay=(held.has('KeyS')?1:0)-(held.has('KeyW')?1:0);if(ax||ay)slide(-ax*dt*h*.9,-ay*dt*h*.9);goalYaw+=((held.has('KeyQ')?1:0)-(held.has('KeyR')?1:0))*dt*1.8;
        if(!drag&&glide.lengthSq()>1e-6){goal.add(glide);glide.multiplyScalar(Math.exp(-dt*7));clampGoal()}
        const k=1-Math.exp(-dt*(drag?35:14));target.lerp(goal,k);yaw+=(goalYaw-yaw)*k;zoom+=(goalZoom-zoom)*k}
      for(const p of places){const on=p===sel?1:0;p.k+=(on-p.k)*min(1,dt*10);p.g.position.y=p.k*.22;p.g.scale.setScalar(1+p.k*.13);p.ringMat.opacity=p.k*(.75+sin(t*6)*.25);p.ring.scale.setScalar(1+p.k*(.05+sin(t*4)*.025));p.pillar.material.uniforms.k.value=p.k*.6;p.pillar.visible=p.k>.01}
      // Fly in when it opens, and dive at the place you picked.
      const u=min(1,age/.35),e=1-Math.pow(1-u,3);prev.copy(camera.position);aim(dist*zoom*(1.6-.6*e)*(w>h?.93:1),yaw+(1-e)*-.5+sin(t*.17)*.015);
      if(dive){dive.t+=dt;const k=min(1,dive.t/.22),c=k*k*k;look.set(dive.p.at[0],.4,dive.p.at[1]);dir.copy(dive.from).sub(look).setLength(3.4).add(look);camera.position.lerpVectors(dive.from,dir,c);v.copy(target).lerp(look,min(1,k*1.8));camera.lookAt(v);camera.updateMatrixWorld();host.classList.add('diving');
        if(k>=1){const p=dive.p;dive=null;onGo(p)}}
      speed=camera.position.distanceTo(prev)/max(dt,.001);rush.uniforms.get('amt').value=age<.05?0:min(.075,speed*.0016);grade.uniforms.get('seed').value=t%10;
      const tall=w<h||min(w,h)<560,placed=[];
      for(const p of places){v.set(p.at[0],p.top+.18+p.k*.3,p.at[1]).project(camera);const x=(v.x+1)/2*w,y=(1-v.y)/2*h,show=p===sel||(!tall&&p.level==null);p.label.style.display=show&&v.z<1?'':'none';if(show)p.label.style.transform=`translate(${x}px,${y}px) translate(-50%,-100%)`}
      v.copy(here.position);v.y+=.8;v.project(camera);youTag.style.transform=`translate(${(v.x+1)/2*w}px,${(1-v.y)/2*h}px) translate(-50%,-250%)`;youTag.style.display=sel?.id===hereId?'none':'';
    },
    render(dt){composer.render(dt)},
    dispose(){removeEventListener('keydown',key);composer.dispose();for(const d of disposables)d.dispose();scene.traverse(o=>{o.geometry?.dispose?.()});env.dispose();scene.environment.dispose();for(const t of Object.values(floorTex))t.dispose();host.innerHTML=''}
  };
}
