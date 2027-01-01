// The art department: surfaces, sky, water, grass and clouds shared by every world.
// Detail is projected from three sides (triplanar), so nothing stretches and no piece needs its own texture layout;
// shade toward the bottom of each piece is baked into its corners; still pieces are merged in 40 m chunks so
// anything off screen is skipped; leaves and grass sway in the vertex shader.
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {Reflector} from 'three/addons/objects/Reflector.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {bounds,picks,prop,skyImage,skyInfo,texture} from './walkAssets.js';
import CARDS from './tree-cards.json';

// Shared by every surface. arm is how far the camera is behind you: whatever gets in that gap dissolves.
export const shared={arm:{value:0},time:{value:0},feet:{value:new THREE.Vector3()},sunDir:{value:new THREE.Vector3(.4,.7,-.5)},sunTint:{value:new THREE.Color('#fff')},mirror:{value:1}};
const rnd=seed=>{let s=seed;return()=>(s=(s*16807)%2147483647)/2147483647};

// Which scanned surface each material name uses, and how many metres one tile covers.
const LOOK={paint:['paint',3.2],plain:null,grass:['grass',3],soil:['soil',3],plank:['plank',2.2],deck:['deck',2.6],brick:['brick',2.6],pave:['pave',3],path:['path',3],tile:['tile',2.4],crumb:['bread',1.6],knit:['knit',1.4],towel:['towel',1.3],gingham:['gingham',3.4],denim:['denim',3],concrete:['concrete',3.4],metal:['metal',2],roof:['roof',2.6],parquet:['parquet',4],sand:['sand',4],rock:['rock',3.6],asphalt:['asphalt',4],bark:['bark',1.6],velvet:['velvet',1.6]};

// Dissolve whatever stands between the camera and you, or is right on the lens. Floors are left alone.
export const DISSOLVE=`{vec3 up_=(viewMatrix*vec4(0.,1.,0.,0.)).xyz;if(arm>1.&&dot(normalize(vNormal),up_)<.75){float d_=vViewPosition.z,r_=length(vViewPosition.xy);
  float k_=min(smoothstep(.7,2.2,length(vViewPosition)),max(smoothstep(.8,1.7,r_),smoothstep(arm-1.1,arm-.5,d_)));
  if(fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))>k_)discard;}}`;
// Light passing through thin things, like a leaf with the sun behind it, and the soft red edge where light wraps into skin.
const THROUGH=`uniform vec3 sunDir,sunTint;uniform float through;
  float sat_(float x){return clamp(x,0.,1.);}
  vec3 passing(vec3 n,vec3 c,vec3 v){vec3 l=normalize((viewMatrix*vec4(sunDir,0.)).xyz);float back=pow(sat_(dot(v,-normalize(l+n*.35))),3.),wrap=sat_((dot(n,l)+.55)/1.55)-sat_(dot(n,l));return c*sunTint*(back*1.3+wrap*.3)*through;}`;
const addThrough=(s,k)=>{Object.assign(s.uniforms,{sunDir:shared.sunDir,sunTint:shared.sunTint,through:{value:k}});s.fragmentShader=THROUGH+'\n'+s.fragmentShader.replace('#include <opaque_fragment>','outgoingLight+=passing(normal,diffuseColor.rgb,normalize(vViewPosition));\n#include <opaque_fragment>')};
export function dissolve(mat,{through=0,wind=0,key=''}={}){mat.onBeforeCompile=s=>{s.uniforms.arm=shared.arm;s.uniforms.time=shared.time;s.fragmentShader='uniform float arm;\n'+s.fragmentShader.replace('#include <map_fragment>',DISSOLVE+'\n#include <map_fragment>');if(through)addThrough(s,through);
    if(wind)s.vertexShader='uniform float time;\n'+s.vertexShader.replace('#include <project_vertex>',`vec4 mvPosition=vec4(transformed,1.);
      #ifdef USE_INSTANCING
      mvPosition=instanceMatrix*mvPosition;
      #endif
      {float s_=${wind.toFixed(3)}*max(0.,mvPosition.y)*.06;mvPosition.x+=(sin(time*1.5+mvPosition.x*.3+mvPosition.z*.2)+.35*sin(time*3.9+mvPosition.z*1.3))*s_;mvPosition.z+=cos(time*1.2+mvPosition.z*.35)*s_;}
      mvPosition=modelViewMatrix*mvPosition;gl_Position=projectionMatrix*mvPosition;`)};
  mat.customProgramCacheKey=()=>'dissolve'+through+wind+key;return mat}

// The one material everything is built from. The scanned surface is laid on from three sides (triplanar), so it never
// stretches: its colour, its bumps, how rough each bit is, and the shade down in its cracks. Slow procedural noise over the
// top hides the repeat and adds wear.
export function surface({tex='paint',rough=.7,metal=0,wind=0,through=0,colour}={}){
  const look=LOOK[tex],m=new THREE.MeshStandardMaterial({vertexColors:!colour,roughness:rough,metalness:metal,...colour?{color:colour}:{}}),size=look?1/look[1]:.3;
  m.onBeforeCompile=s=>{
    Object.assign(s.uniforms,{arm:shared.arm,time:shared.time,...look?{tC:{value:texture(look[0]+'-c',true)},tN:{value:texture(look[0]+'-n')},tR:{value:texture(look[0]+'-r')}}:{}});
    s.vertexShader='varying vec3 vAt,vFace;uniform float time;\n'+s.vertexShader
      .replace('#include <begin_vertex>','#include <begin_vertex>\nvec3 w_=(modelMatrix*vec4(transformed,1.)).xyz;'+(wind?'float sway_='+wind.toFixed(2)+'*max(0.,w_.y)*.05;transformed.x+=(sin(time*1.6+w_.x*.35+w_.z*.2)+.4*sin(time*3.7+w_.z))*sway_;transformed.z+=cos(time*1.3+w_.z*.4)*sway_;':'')+'vAt=position;vFace=normalize(objectNormal);');
    let f='varying vec3 vAt,vFace;uniform float arm;'+(look?'uniform sampler2D tC,tN,tR;uniform mat3 normalMatrix;':'')+`
      float h_(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}
      float noise_(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h_(i),h_(i+vec3(1,0,0)),f.x),mix(h_(i+vec3(0,1,0)),h_(i+vec3(1,1,0)),f.x),f.y),mix(mix(h_(i+vec3(0,0,1)),h_(i+vec3(1,0,1)),f.x),mix(h_(i+vec3(0,1,1)),h_(i+vec3(1,1,1)),f.x),f.y),f.z);}
      vec3 b_,p_,arm_=vec3(1.,.8,0.);float wear_;\n`+s.fragmentShader;
    f=f.replace('#include <map_fragment>',DISSOLVE+`
      b_=pow(abs(vFace),vec3(6.));b_/=b_.x+b_.y+b_.z;p_=vAt*${size.toFixed(4)};wear_=noise_(vAt*.11)*.6+noise_(vAt*.43)*.28+noise_(vAt*1.9)*.12;
      `+(look?`{vec3 t_=texture2D(tC,p_.zy).rgb*b_.x+texture2D(tC,p_.xz).rgb*b_.y+texture2D(tC,p_.xy).rgb*b_.z;arm_=texture2D(tR,p_.zy).rgb*b_.x+texture2D(tR,p_.xz).rgb*b_.y+texture2D(tR,p_.xy).rgb*b_.z;diffuseColor.rgb*=t_*2.;}`:'')+`diffuseColor.rgb*=mix(.8,1.16,wear_);`)
      .replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=clamp(roughnessFactor*'+(look?'arm_.g*1.35':'1.')+'*mix(.85,1.15,wear_),.06,1.);');
    if(look)f=f.replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
      {vec2 x_=texture2D(tN,p_.zy).xy*2.-1.,y_=texture2D(tN,p_.xz).xy*2.-1.,z_=texture2D(tN,p_.xy).xy*2.-1.;vec3 g_=vec3(0.,x_.y,x_.x)*b_.x+vec3(y_.x,0.,y_.y)*b_.y+vec3(z_.x,z_.y,0.)*b_.z;normal=normalize(normalMatrix*normalize(normalize(vFace)+g_*1.15));}`)
      .replace('#include <aomap_fragment>','#include <aomap_fragment>\nreflectedLight.indirectDiffuse*=mix(1.,arm_.r,.9);reflectedLight.indirectSpecular*=mix(1.,arm_.r,.7);');
    s.fragmentShader=f;if(through)addThrough(s,through)};
  m.customProgramCacheKey=()=>'surface'+tex+wind+through+(colour?'c':'');return m;
}
export const prepare=(m,name)=>{const leaf=m.userData.leaf||/sunflower|butterfly/.test(name);m.envMapIntensity=1;if(m.isMeshStandardMaterial)dissolve(m,{through:leaf?1:/food|apple|kiwi|lemon|cake|croissant|pancake|donut|mushroom|toadstool|bolete|duck/.test(name)?.45:0,wind:leaf&&!/butterfly/.test(name)?.5:0,key:name});return m};

const V=(x,y,z)=>new THREE.Vector3(x,y,z),col=new THREE.Color();
// Gathers still pieces, paints each corner with its colour and baked shade, and merges them by surface and chunk.
export function kit(){
  const placed=new Map(),buckets=new Map(),m=new THREE.Matrix4(),q=new THREE.Quaternion(),e=new THREE.Euler();const trees=[];let base=new THREE.Matrix4(),tex='paint',rough=.7,wind=0,metal=0;
  const put=(geo,color,x,y,z,rx=0,ry=0,rz=0,sx=1,sy=1,sz=1,glow=false)=>{
    const g=geo.index?geo.toNonIndexed():geo;if(g!==geo)geo.dispose();g.deleteAttribute('uv');g.applyMatrix4(m.compose(V(x,y,z),q.setFromEuler(e.set(rx,ry,rz)),V(sx,sy,sz)));g.applyMatrix4(base);
    g.computeBoundingBox();const b=g.boundingBox,p=g.attributes.position,n=g.attributes.normal,c=new Float32Array(p.count*3),tall=Math.max(.001,b.max.y-b.min.y);col.set(color);
    for(let i=0;i<p.count;i++){const up=n.getY(i),k=glow?1:Math.min(1.05,.66+.34*Math.pow((p.getY(i)-b.min.y)/tall,.7)+Math.max(0,up)*.08-Math.max(0,-up)*.14);c[i*3]=col.r*k;c[i*3+1]=col.g*k;c[i*3+2]=col.b*k}
    g.setAttribute('color',new THREE.BufferAttribute(c,3));
    const key=[glow?'glow':tex,glow?0:rough,glow?0:metal,glow?0:wind,Math.floor((b.min.x+b.max.x)/80),Math.floor((b.min.z+b.max.z)/80)].join('|');if(!buckets.has(key))buckets.set(key,[]);buckets.get(key).push(g)};
  const k={
    with(o){tex=o.tex??'paint';rough=o.rough??.7;wind=o.wind??0;metal=o.metal??0;return k},
    at(x,y,z,ry=0){base=new THREE.Matrix4().makeRotationY(ry).setPosition(x,y,z);return k},home(){base=new THREE.Matrix4();return k},
    box:(c,w,h,d,x,y,z,ry=0,round=.12,rz=0,rx=0)=>put(new RoundedBoxGeometry(w,h,d,3,Math.min(round,w/2.05,h/2.05,d/2.05)),c,x,y,z,rx,ry,rz),
    flat:(c,w,h,d,x,y,z,ry=0,glow=false,rx=0,rz=0)=>put(new THREE.BoxGeometry(w,h,d),c,x,y,z,rx,ry,rz,1,1,1,glow),
    cyl:(c,r0,r1,h,x,y,z,rx=0,rz=0,seg=28,glow=false)=>put(new THREE.CylinderGeometry(r0,r1,h,seg),c,x,y,z,rx,0,rz,1,1,1,glow),
    ball:(c,r,x,y,z,sx=1,sy=1,sz=1,glow=false,fine=22)=>put(new THREE.SphereGeometry(r,fine,Math.round(fine*.7)),c,x,y,z,0,0,0,sx,sy,sz,glow),
    ring:(c,r,t,x,y,z,rx=Math.PI/2,ry=0,glow=false)=>put(new THREE.TorusGeometry(r,t,14,44),c,x,y,z,rx,ry,0,1,1,1,glow),
    cone:(c,r,h,x,y,z,rx=0,rz=0,seg=18)=>put(new THREE.ConeGeometry(r,h,seg),c,x,y,z,rx,0,rz),
    lathe:(c,points,x,y,z,sx=1,sz=1)=>put(new THREE.LatheGeometry(points.map(([a,b])=>new THREE.Vector2(a,b)),36),c,x,y,z,0,0,0,sx,1,sz),
    // A chunk of floating ground: flat on top, ragged underneath.
    isle:(top,under,r,x,y,z,deep=6)=>{put(new THREE.CylinderGeometry(r,r*.97,.7,56),top,x,y-.35,z);const g=new THREE.ConeGeometry(r*.95,deep,40,6),p=g.attributes.position,R=rnd(71);for(let i=0;i<p.count;i++){const a=Math.atan2(p.getZ(i),p.getX(i)),j=1+.12*Math.sin(a*5)+.07*Math.sin(a*11+p.getY(i));p.setX(i,p.getX(i)*j);p.setZ(i,p.getZ(i)*j)}g.computeVertexNormals();put(g,under,x,y-.65-deep/2,z,Math.PI)},
    // A scanned model standing at x, y, z. Give it a height (h), a longest side (r) or an exact size (fit:[w,h,d]); top:true hangs it
    // from its upper face, which is how platforms use it; part picks one piece out of a set. Returns its finished size.
    prop(name,x,y,z,{h,r,fit,ry=0,rx=0,rz=0,part,top,lift=0}={}){
      const b=bounds(name,part),s=b.getSize(new THREE.Vector3()),c=b.getCenter(new THREE.Vector3()),u=fit?[fit[0]/s.x,fit[1]/s.y,fit[2]/s.z]:Array(3).fill(h?h/s.y:r?r/Math.max(s.x,s.z):1);
      const M=base.clone().multiply(new THREE.Matrix4().compose(V(x,y+lift,z),new THREE.Quaternion().setFromEuler(new THREE.Euler(rx,ry,rz)),V(...u))).multiply(new THREE.Matrix4().makeTranslation(-c.x,-(top?b.max.y:b.min.y),-c.z)),at=new THREE.Vector3().setFromMatrixPosition(M);
      prop(name).list.forEach((q,i)=>{if(!picks(q,part))return;const key=[name,i,Math.floor(at.x/80),Math.floor(at.z/80)].join('|');if(!placed.has(key))placed.set(key,{q,all:[]});placed.get(key).all.push(M.clone().multiply(q.at))});
      return{w:s.x*u[0],h:s.y*u[1],d:s.z*u[2]}},
    // The scanned tree: its real trunk, and crowns of leaf cards photographed from the full-detail scan.
    tree(x,z,tall=6,ry=0){k.prop('treewood',x,0,z,{h:tall*.97,ry});const q=tall/19.3,c=Math.cos(ry),n=Math.sin(ry);trees.push(...CARDS.map(([a,b,d],i)=>({x:x+(a*c+d*n)*q,y:b*q,z:z+(d*c-a*n)*q,s:5.6*q,i,cx:x,cy:12*q,cz:z})))},
    finish(into){const mats=new Map();
      for(const[tag,{q,all}]of placed){const im=new THREE.InstancedMesh(q.geo,q.mat,all.length);im.name=tag.split("|")[0];all.forEach((a,i)=>im.setMatrixAt(i,a));im.castShadow=!q.glass&&!/dandelion|gazania|fern/.test(im.name);im.receiveShadow=!q.glass;im.computeBoundingSphere();into.add(im)}placed.clear();
      if(trees.length){into.add(crowns(trees));trees.length=0}
      for(const[key,list]of buckets){const[t,r,me,w]=key.split('|'),mk=[t,r,me,w].join('|');if(!mats.has(mk))mats.set(mk,t==='glow'?new THREE.MeshBasicMaterial({vertexColors:true,toneMapped:false}):surface({tex:t,rough:+r,metal:+me,wind:+w}));
        const mesh=new THREE.Mesh(mergeGeometries(list),mats.get(mk));mesh.castShadow=mesh.receiveShadow=t!=='glow';mesh.matrixAutoUpdate=false;list.forEach(g=>g.dispose());into.add(mesh)}
      buckets.clear();return into}
  };return k;
}
// One moving piece made from the same kit.
export const piece=fn=>{const k=kit(),g=new THREE.Group();fn(k);k.finish(g);return g};

// Two crossed cards for every clump of leaves, all lit as one round crown so it shades like a real tree.
function crowns(list){
  const pos=[],nor=[],uv=[],idx=[],r=rnd(5),e=new THREE.Euler(),v=V(0,0,0);let n=0;
  for(const t of list)for(let j=0;j<2;j++){e.set((r()-.5)*.7,r()*3.14+j*1.57,(r()-.5)*.6);const c=(t.i+j)%4,cu=c%2*.5,cv=(c>>1)*.5,s=t.s*(.85+r()*.4);
    for(const[a,b]of[[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]]){v.set(a*s,b*s,0).applyEuler(e);const X=t.x+v.x,Y=t.y+v.y,Z=t.z+v.z;pos.push(X,Y,Z);v.set(X-t.cx,(Y-t.cy)*1.3+t.s*.4,Z-t.cz).normalize();nor.push(v.x,v.y,v.z);uv.push(cu+(a+.5)*.5,cv+(b+.5)*.5)}idx.push(n,n+1,n+2,n,n+2,n+3);n+=4}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(nor,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setIndex(idx);
  const map=texture('leaf',true),mat=dissolve(new THREE.MeshStandardMaterial({map,alphaTest:.42,side:THREE.DoubleSide,roughness:.75,color:'#d9f0b8'}),{through:1.1,wind:.35,key:'crown'});
  // Both faces of a card use the crown's own outward normal.
  const was=mat.onBeforeCompile;mat.onBeforeCompile=s=>{was(s);s.fragmentShader=s.fragmentShader.replace('#include <normal_fragment_begin>','#include <normal_fragment_begin>\nnormal=normalize(vNormal);')};
  const mesh=new THREE.Mesh(g,mat);mesh.castShadow=mesh.receiveShadow=true;return mesh}

// A photographed sky, turned so its sun sits where the world wants it. Below the horizon it fades into the haze.
export function sky(key,{at,bright=1}={}){
  const i=skyInfo(key),turn=Math.atan2(at[0],-at[2]),m=new THREE.Mesh(new THREE.SphereGeometry(200,48,32),new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,fog:false,
    uniforms:{map:{value:null},turn:{value:i.u-turn/6.2832-.5},haze:{value:new THREE.Color(i.fog)},bright:{value:bright},ready:{value:0}},
    vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:`uniform sampler2D map;uniform vec3 haze;uniform float turn,bright,ready;varying vec3 d;void main(){vec3 n=normalize(d);float y=asin(clamp(abs(n.y),0.,1.))/3.14159;vec2 u=vec2(atan(n.x,-n.z)/6.2832+.5+turn,.5+max(y,.004));
      vec3 c=mix(haze,textureLod(map,u,0.).rgb,ready);c=mix(haze,c,smoothstep(-.03,.1,n.y));float l=dot(c,vec3(.3,.6,.1));gl_FragColor=vec4(c*bright*(1.+smoothstep(.8,1.,l)*1.4),1.);}`}));
  skyImage(key).then(t=>{m.material.uniforms.map.value=t;m.material.uniforms.ready.value=1});m.renderOrder=-10;m.frustumCulled=false;return m}

// Three summed waves and three sizes of ripple. It reflects the real scene, drawn again from under the surface, and that reflection
// stretches and breaks with the ripples and is strongest at a shallow angle. Light glows through the thin tops of the waves.
export function water({y=-3,deep='#0d5f9e',light='#3fb6dc',foam='#ffffff',milk=0,shore=0,high=.3,size=360}={}){
  const g=new THREE.PlaneGeometry(size,size,120,120),m=new Reflector(g,{textureWidth:small_()?256:1024,textureHeight:small_()?256:1024,multisample:0,clipBias:.02,shader:{name:'sea',uniforms:{color:{value:null},tDiffuse:{value:null},textureMatrix:{value:null},time:{value:0},deep:{value:new THREE.Color(deep)},light:{value:new THREE.Color(light)},foam:{value:new THREE.Color(foam)},haze:{value:new THREE.Color('#cde')},sun:{value:new THREE.Vector3()},sunTint:{value:new THREE.Color()},shore:{value:shore},high:{value:high},milk:{value:milk},mirror:{value:1}},
    vertexShader:`uniform float time,high;uniform mat4 textureMatrix;varying vec3 w,n;varying vec4 q;varying float up;
      vec3 wave(vec2 p,vec2 d,float l,float a,float s){float k=6.2832/l,f=k*dot(d,p)+time*s;return vec3(a*sin(f),d*a*k*cos(f));}
      void main(){q=textureMatrix*vec4(position,1.);vec4 p=modelMatrix*vec4(position,1.);vec3 s=wave(p.xz,normalize(vec2(1.,.4)),17.,high,1.3)+wave(p.xz,normalize(vec2(-.5,1.)),9.,high*.45,1.9)+wave(p.xz,normalize(vec2(.7,-.8)),5.,high*.22,2.6);
      p.y+=s.x;up=s.x/max(high,.01);w=p.xyz;n=normalize(vec3(-s.y,1.,-s.z));gl_Position=projectionMatrix*viewMatrix*p;}`,
    fragmentShader:`uniform sampler2D tDiffuse;uniform vec3 deep,light,foam,haze,sun,sunTint;uniform float time,shore,milk,mirror;varying vec3 w,n;varying vec4 q;varying float up;
      float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5);}float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
      float rip(vec2 p){return ns(p*.5+time*.22)+.5*ns(p*1.3-time*.31)+.25*ns(p*3.1+time*.5);}
      void main(){vec3 v=normalize(cameraPosition-w);float far=length(w.xz-cameraPosition.xz),fine=mix(1.,.15,smoothstep(20.,90.,far));float e=.12,r0=rip(w.xz);vec2 dr=vec2(rip(w.xz+vec2(e,0.))-r0,rip(w.xz+vec2(0.,e))-r0)/e;
      vec3 N=normalize(n+vec3(-dr.x,0.,-dr.y)*mix(.3,.08,milk)*fine);float fr=.03+.97*pow(1.-max(dot(v,N),0.),5.);
      vec2 u=q.xy/q.w+N.xz*vec2(.06,.1)*mix(1.,.5,milk);vec3 mir=mix(haze*1.05,texture2D(tDiffuse,u).rgb,mirror);
      float thin=smoothstep(.1,1.3,up+r0*.4-.3),back=pow(max(dot(-v,normalize(sun*vec3(1.,-.2,1.))),0.),3.);
      vec3 c=mix(deep,light,thin*.75)*(.55+.45*max(dot(N,sun),0.));c+=light*sunTint*back*thin*.5;c=mix(c,mir,fr*mix(.95,.5,milk));
      float f=smoothstep(.9,1.05,up*.5+r0*.42)*(1.-milk);if(shore>0.){float d=length(w.xz)-shore+ns(w.xz*.4+time*.2)*2.2;f=max(f,smoothstep(2.6,1.4,d)*.9);f=max(f,smoothstep(.5,0.,abs(d-4.5-sin(time*.8)*.8))*.6);}
      f*=.55+.45*ns(w.xz*4.+time*.3);vec3 H=normalize(v+sun);c+=sunTint*pow(max(dot(N,H),0.),mix(420.,90.,milk))*mix(3.,.5,milk);c=mix(c,foam,clamp(f,0.,1.));
      gl_FragColor=vec4(mix(c,haze,smoothstep(70.,175.,far)),1.);}`}});
  m.rotation.x=-Math.PI/2;m.position.y=y;m.frustumCulled=false;m.material.uniforms.time=shared.time;m.material.uniforms.sun=shared.sunDir;m.material.uniforms.sunTint=shared.sunTint;m.material.uniforms.mirror=shared.mirror;
  // Fast graphics skip the second drawing of the scene and reflect the haze alone.
  const draw=m.onBeforeRender;m.onBeforeRender=function(...a){if(shared.mirror.value>.5)draw.apply(this,a)};return m;
}
const small_=()=>matchMedia('(pointer:coarse)').matches;

// Thousands of blades in one draw call. They lean with the wind and out of your way.
export function meadow(spots,{low='#57a03c',high='#a4d95f',tall=.5,wide=1}={}){
  // Four blades to a tuft, all lit as if they were the ground, so they blend into it instead of standing out dark.
  const g=mergeGeometries([0,1,2,3].map(i=>{const b=new THREE.ConeGeometry(.055,1-i*.13,3,2,true),a=i*1.571;b.translate(0,(1-i*.13)/2,0);b.rotateZ((i?.34:0)*Math.cos(a));b.rotateX((i?.34:0)*Math.sin(a));b.translate(Math.cos(a)*.09*(i?1:0),0,Math.sin(a)*.09*(i?1:0));return b}));{const n=g.attributes.normal;for(let i=0;i<n.count;i++)n.setXYZ(i,0,1,0)}
  const mat=new THREE.MeshStandardMaterial({roughness:.75});mat.onBeforeCompile=s=>{addThrough(s,.9);Object.assign(s.uniforms,{time:shared.time,feet:shared.feet,lowC:{value:new THREE.Color(low)},highC:{value:new THREE.Color(high)}});
    s.vertexShader='uniform float time;uniform vec3 feet;varying float vUp;\n'+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
      vUp=position.y;{vec3 o_=vec3(instanceMatrix[3]);float k_=position.y*position.y;float a_=sin(time*1.7+o_.x*.3+o_.z*.22)*.22+sin(time*4.1+o_.x)*.06;vec2 away_=o_.xz-feet.xz;float d_=length(away_);vec2 push_=normalize(away_+.001)*smoothstep(1.5,.2,d_)*step(abs(feet.y-o_.y),1.2)*.9;
      transformed.x+=(a_+push_.x)*k_/max(.1,length(instanceMatrix[0].xyz));transformed.z+=(a_*.4+push_.y)*k_/max(.1,length(instanceMatrix[0].xyz));}`);
    s.fragmentShader='uniform vec3 lowC,highC;varying float vUp;\n'+s.fragmentShader.replace('#include <map_fragment>','diffuseColor.rgb=mix(lowC,highC,vUp);')};
  const mesh=new THREE.InstancedMesh(g,mat,spots.length),m=new THREE.Matrix4(),q=new THREE.Quaternion(),e=new THREE.Euler(),r=rnd(33);
  spots.forEach(([x,y,z],i)=>mesh.setMatrixAt(i,m.compose(V(x,y,z),q.setFromEuler(e.set((r()-.5)*.3,r()*6,(r()-.5)*.3)),V((1+r())*wide,tall*(.6+r()*.8),(1+r())*wide))));if(matchMedia('(pointer:coarse)').matches)mesh.count=Math.ceil(spots.length*.45);mesh.receiveShadow=true;mesh.computeBoundingSphere();return mesh;
}

export function clouds(n,{color='#ffffff',shade='#cfe2ff',spread=120,low=18,high=46,seed=9}={}){
  const r=rnd(seed),k=kit(),mixed='#'+new THREE.Color(color).lerp(new THREE.Color(shade),.35).getHexString();k.with({tex:'plain',rough:1});for(let i=0;i<n;i++){const a=r()*6.28,d=45+r()*(spread-45),x=Math.cos(a)*d,z=Math.sin(a)*d,y=low+r()*(high-low),s=2+r()*3.2;const turn=a+1.57+(r()-.5)*.6,cx=Math.cos(turn),cz=Math.sin(turn);for(const[u,v,b,g]of[[-1.5,0,.62,0],[-.75,.34,.95,1],[.15,.62,1.2,0],[.95,.3,.9,1],[1.65,0,.6,0],[-.3,-.05,1.05,1],[.6,-.08,1,0]])k.ball(g?color:mixed,s*b,x+cx*u*s,y+v*s,z+cz*u*s+(r()-.5)*s*.5,1,.8,1,false,16)}
  const g=new THREE.Group();k.finish(g);g.traverse(o=>{o.castShadow=o.receiveShadow=false;o.frustumCulled=false});return g;
}
export const random=rnd;
