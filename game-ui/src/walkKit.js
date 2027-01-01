// The art department: surfaces, sky, water, grass and clouds shared by every world.
// Detail is projected from three sides (triplanar), so nothing stretches and no piece needs its own texture layout;
// shade toward the bottom of each piece is baked into its corners; still pieces are merged in 40 m chunks so
// anything off screen is skipped; leaves and grass sway in the vertex shader.
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';

// Shared by every surface. arm is how far the camera is behind you: whatever gets in that gap dissolves.
export const shared={arm:{value:0},time:{value:0},feet:{value:new THREE.Vector3()}};
const rnd=seed=>{let s=seed;return()=>(s=(s*16807)%2147483647)/2147483647};

const DRAW={
  plain(){},
  // Soft blotches and brush strokes.
  paint(g,W,r){for(let i=0;i<260;i++){g.fillStyle='hsla(0,0%,'+(r()>.5?100:0)+'%,.05)';g.beginPath();g.ellipse(r()*W,r()*W,20+r()*60,8+r()*22,r()*3,0,7);g.fill()}for(let i=0;i<1400;i++){g.fillStyle='hsla(0,0%,'+(r()>.5?100:0)+'%,.07)';g.fillRect(r()*W,r()*W,2,2)}},
  grass(g,W,r){for(let i=0;i<5200;i++){g.strokeStyle='hsla(0,0%,'+(r()>.5?100:0)+'%,'+(.06+r()*.09)+')';g.lineWidth=1.5+r()*1.5;const x=r()*W,y=r()*W;g.beginPath();g.moveTo(x,y);g.lineTo(x+r()*8-4,y-5-r()*9);g.stroke()}},
  plank(g,W,r){for(let i=0;i<8;i++){const y=i*W/8;g.fillStyle='hsla(0,0%,'+(r()>.5?100:0)+'%,.07)';g.fillRect(0,y,W,W/8);for(let k=0;k<7;k++){g.strokeStyle='#0001';g.lineWidth=1+r()*2;const gy=y+r()*W/8;g.beginPath();g.moveTo(0,gy);g.bezierCurveTo(W*.3,gy+r()*9-4,W*.7,gy+r()*9-4,W,gy);g.stroke()}g.fillStyle='#0005';g.fillRect(0,y,W,3)}},
  brick(g,W,r){const h=W/8,w=W/4;g.fillStyle='#0003';g.fillRect(0,0,W,W);for(let y=0;y<8;y++)for(let x=-1;x<4;x++){g.fillStyle='hsl(0,0%,'+(88+r()*12)+'%)';g.beginPath();g.roundRect(x*w+(y%2)*w/2+2,y*h+2,w-4,h-4,5);g.fill()}},
  tile(g,W){const n=4,s=W/n;g.fillStyle='#0003';g.fillRect(0,0,W,W);for(let y=0;y<n;y++)for(let x=0;x<n;x++){const d=g.createLinearGradient(x*s,y*s,x*s+s,y*s+s);d.addColorStop(0,'#fff');d.addColorStop(1,'#e4e4e4');g.fillStyle=d;g.beginPath();g.roundRect(x*s+2,y*s+2,s-4,s-4,8);g.fill()}},
  crumb(g,W,r){for(let i=0;i<900;i++){g.fillStyle=r()>.45?'#0000001a':'#ffffff26';g.beginPath();g.ellipse(r()*W,r()*W,2+r()*8,2+r()*6,r()*3,0,7);g.fill()}},
  knit(g,W){const n=20,s=W/n;for(let y=0;y<n;y++)for(let x=0;x<n;x++){g.strokeStyle='#0002';g.lineWidth=s*.2;g.beginPath();g.moveTo(x*s+2,y*s+2);g.lineTo(x*s+s/2,y*s+s*.8);g.lineTo(x*s+s-2,y*s+2);g.stroke()}}
};
const maps=new Map();
function detail(name){
  if(maps.has(name))return maps.get(name);
  const c=document.createElement('canvas'),W=512;c.width=c.height=W;const g=c.getContext('2d');g.fillStyle='#fff';g.fillRect(0,0,W,W);DRAW[name](g,W,rnd(name.length*977+5));
  const t=new THREE.CanvasTexture(c);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=8;t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;maps.set(name,t);return t;
}
const SIZE={plain:.1,paint:.16,grass:.28,plank:.3,brick:.28,tile:.25,crumb:.3,knit:.5};

// Dissolve whatever stands between the camera and you, or is right on the lens. Floors are left alone.
export const DISSOLVE=`{vec3 up_=(viewMatrix*vec4(0.,1.,0.,0.)).xyz;if(arm>1.&&dot(normalize(vNormal),up_)<.75){float d_=vViewPosition.z,r_=length(vViewPosition.xy);
  float k_=min(smoothstep(.7,2.2,length(vViewPosition)),max(smoothstep(.8,1.7,r_),smoothstep(arm-1.1,arm-.5,d_)));
  if(fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))>k_)discard;}}`;
export function dissolve(mat){const was=mat.onBeforeCompile;mat.onBeforeCompile=(s,r)=>{was?.call(mat,s,r);s.uniforms.arm=shared.arm;s.fragmentShader='uniform float arm;\n'+s.fragmentShader.replace('#include <map_fragment>',DISSOLVE+'\n#include <map_fragment>')};mat.customProgramCacheKey=()=>'dissolve';return mat}

export function surface({tex='paint',rough=.7,metal=0,wind=0,emissive}={}){
  const m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:rough,metalness:metal,...emissive?{emissive}:{}});
  m.onBeforeCompile=s=>{
    Object.assign(s.uniforms,{arm:shared.arm,time:shared.time,detail:{value:detail(tex)}});
    s.vertexShader='varying vec3 vAt,vFace;uniform float time;\n'+s.vertexShader
      .replace('#include <begin_vertex>','#include <begin_vertex>\nvec3 w_=(modelMatrix*vec4(transformed,1.)).xyz;'+(wind?'float sway_='+wind.toFixed(2)+'*max(0.,w_.y)*.05;transformed.x+=(sin(time*1.6+w_.x*.35+w_.z*.2)+.4*sin(time*3.7+w_.z))*sway_;transformed.z+=cos(time*1.3+w_.z*.4)*sway_;':'')+'vAt=position;vFace=normalize(objectNormal);');
    s.fragmentShader='varying vec3 vAt,vFace;uniform float arm;uniform sampler2D detail;\n'+s.fragmentShader.replace('#include <map_fragment>',DISSOLVE+`
      {vec3 b_=pow(abs(vFace),vec3(4.));b_/=b_.x+b_.y+b_.z;vec3 p_=vAt*${SIZE[tex].toFixed(3)};
       vec3 t_=texture2D(detail,p_.zy).rgb*b_.x+texture2D(detail,p_.xz).rgb*b_.y+texture2D(detail,p_.xy).rgb*b_.z;diffuseColor.rgb*=t_;}`)};
  m.customProgramCacheKey=()=>'surface'+tex+wind;return m;
}

const V=(x,y,z)=>new THREE.Vector3(x,y,z),col=new THREE.Color();
// Gathers still pieces, paints each corner with its colour and baked shade, and merges them by surface and chunk.
export function kit(){
  const buckets=new Map(),m=new THREE.Matrix4(),q=new THREE.Quaternion(),e=new THREE.Euler();let base=new THREE.Matrix4(),tex='paint',rough=.7,wind=0,metal=0;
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
    finish(into){const mats=new Map();
      for(const[key,list]of buckets){const[t,r,me,w]=key.split('|'),mk=[t,r,me,w].join('|');if(!mats.has(mk))mats.set(mk,t==='glow'?new THREE.MeshBasicMaterial({vertexColors:true,toneMapped:false}):surface({tex:t,rough:+r,metal:+me,wind:+w}));
        const mesh=new THREE.Mesh(mergeGeometries(list),mats.get(mk));mesh.castShadow=mesh.receiveShadow=t!=='glow';mesh.matrixAutoUpdate=false;list.forEach(g=>g.dispose());into.add(mesh)}
      buckets.clear();return into}
  };return k;
}
// One moving piece made from the same kit.
export const piece=fn=>{const k=kit(),g=new THREE.Group();fn(k);k.finish(g);return g};

// A dome that is darkest overhead, with a sun or a moon and, at night, stars.
export function sky([top,mid,low],{sun='#fff3c8',at=[.4,.45,-.8],stars=0,size=.9985}={}){
  const m=new THREE.Mesh(new THREE.SphereGeometry(170,32,20),new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,fog:false,
    uniforms:{top:{value:new THREE.Color(top)},mid:{value:new THREE.Color(mid)},low:{value:new THREE.Color(low)},sun:{value:new THREE.Color(sun)},dir:{value:V(...at).normalize()},stars:{value:stars},size:{value:size},time:shared.time},
    vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:`uniform vec3 top,mid,low,sun,dir;uniform float stars,size,time;varying vec3 d;
      float h(vec3 p){return fract(sin(dot(p,vec3(12.99,78.23,37.72)))*43758.5);}
      void main(){vec3 n=normalize(d);vec3 c=mix(low,mid,smoothstep(-.12,.22,n.y));c=mix(c,top,smoothstep(.15,.85,n.y));float k=dot(n,dir);
      c+=sun*(pow(max(k,0.),10.)*.22+pow(max(k,0.),90.)*.35);c=mix(c,sun*1.25,smoothstep(size,size+.0006,k));
      if(stars>0.){vec3 g=floor(n*90.);float s=h(g);vec3 f=fract(n*90.)-.5;c+=stars*step(.985,s)*smoothstep(.34,.0,length(f))*(.6+.4*sin(time*2.+s*400.))*smoothstep(0.,.3,n.y);}
      gl_FragColor=vec4(c,1.);}`}));m.renderOrder=-10;m.frustumCulled=false;return m;
}

// Three summed waves, a Fresnel edge toward the sky colour, and foam on the crests and round the shore.
export function water({y=-3,deep='#1274c9',light='#4fd0f5',foam='#ffffff',sky:edge='#bfeaff',shore=0,high=.35,size=340}={}){
  const g=new THREE.PlaneGeometry(size,size,110,110);g.rotateX(-Math.PI/2);
  const m=new THREE.Mesh(g,new THREE.ShaderMaterial({fog:false,uniforms:{time:shared.time,deep:{value:new THREE.Color(deep)},light:{value:new THREE.Color(light)},foam:{value:new THREE.Color(foam)},edge:{value:new THREE.Color(edge)},shore:{value:shore},high:{value:high}},
    vertexShader:`uniform float time,high;varying vec3 w,n;varying float up;
      vec3 wave(vec2 p,vec2 d,float l,float a,float s){float k=6.2832/l,f=k*dot(d,p)+time*s;return vec3(a*sin(f),d*a*k*cos(f));}
      void main(){vec4 q=modelMatrix*vec4(position,1.);vec3 s=wave(q.xz,normalize(vec2(1.,.4)),17.,high,1.3)+wave(q.xz,normalize(vec2(-.5,1.)),9.,high*.45,1.9)+wave(q.xz,normalize(vec2(.7,-.8)),5.,high*.22,2.6);
      q.y+=s.x;up=s.x/max(high,.01);w=q.xyz;n=normalize(vec3(-s.y,1.,-s.z));gl_Position=projectionMatrix*viewMatrix*q;}`,
    fragmentShader:`uniform vec3 deep,light,foam,edge;uniform float time,shore;varying vec3 w,n;varying float up;
      float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5);}float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
      void main(){vec3 v=normalize(cameraPosition-w);float fr=pow(1.-max(dot(v,normalize(n)),0.),3.);float s=ns(w.xz*.55+time*.25)+.5*ns(w.xz*1.3-time*.3);
      vec3 c=mix(deep,light,smoothstep(-1.,1.3,up+s*.35-.3));c=mix(c,edge,fr*.75);float f=smoothstep(.86,1.,up*.55+s*.42);
      if(shore>0.){float d=length(w.xz)-shore+ns(w.xz*.4+time*.2)*2.2;f=max(f,smoothstep(2.6,1.4,d));f=max(f,smoothstep(.5,0.,abs(d-4.5-sin(time*.8)*.8))*.7);}
      vec3 r=reflect(-v,normalize(n+vec3(s*.12-.08,0.,s*.1-.07)));f=max(f,smoothstep(.985,.995,dot(r,normalize(vec3(.4,.6,-.7))))*.8);
      float far=smoothstep(70.,165.,length(w.xz-cameraPosition.xz));gl_FragColor=vec4(mix(mix(c,foam,f),edge,far),1.);}`}));
  m.position.y=y;m.frustumCulled=false;return m;
}

// Thousands of blades in one draw call. They lean with the wind and out of your way.
export function meadow(spots,{low='#57a03c',high='#a4d95f',tall=.5}={}){
  // Four blades to a tuft, all lit as if they were the ground, so they blend into it instead of standing out dark.
  const g=mergeGeometries([0,1,2,3].map(i=>{const b=new THREE.ConeGeometry(.055,1-i*.13,3,2,true),a=i*1.571;b.translate(0,(1-i*.13)/2,0);b.rotateZ((i?.34:0)*Math.cos(a));b.rotateX((i?.34:0)*Math.sin(a));b.translate(Math.cos(a)*.09*(i?1:0),0,Math.sin(a)*.09*(i?1:0));return b}));{const n=g.attributes.normal;for(let i=0;i<n.count;i++)n.setXYZ(i,0,1,0)}
  const mat=new THREE.MeshStandardMaterial({roughness:.9});mat.onBeforeCompile=s=>{Object.assign(s.uniforms,{time:shared.time,feet:shared.feet,lowC:{value:new THREE.Color(low)},highC:{value:new THREE.Color(high)}});
    s.vertexShader='uniform float time;uniform vec3 feet;varying float vUp;\n'+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
      vUp=position.y;{vec3 o_=vec3(instanceMatrix[3]);float k_=position.y*position.y;float a_=sin(time*1.7+o_.x*.3+o_.z*.22)*.22+sin(time*4.1+o_.x)*.06;vec2 away_=o_.xz-feet.xz;float d_=length(away_);vec2 push_=normalize(away_+.001)*smoothstep(1.5,.2,d_)*step(abs(feet.y-o_.y),1.2)*.9;
      transformed.x+=(a_+push_.x)*k_/max(.1,length(instanceMatrix[0].xyz));transformed.z+=(a_*.4+push_.y)*k_/max(.1,length(instanceMatrix[0].xyz));}`);
    s.fragmentShader='uniform vec3 lowC,highC;varying float vUp;\n'+s.fragmentShader.replace('#include <map_fragment>','diffuseColor.rgb=mix(lowC,highC,vUp);')};
  const mesh=new THREE.InstancedMesh(g,mat,spots.length),m=new THREE.Matrix4(),q=new THREE.Quaternion(),e=new THREE.Euler(),r=rnd(33);
  spots.forEach(([x,y,z],i)=>mesh.setMatrixAt(i,m.compose(V(x,y,z),q.setFromEuler(e.set((r()-.5)*.3,r()*6,(r()-.5)*.3)),V(1+r(),tall*(.6+r()*.8),1+r()))));if(matchMedia('(pointer:coarse)').matches)mesh.count=Math.ceil(spots.length*.45);mesh.receiveShadow=true;mesh.computeBoundingSphere();return mesh;
}

export function clouds(n,{color='#ffffff',shade='#cfe2ff',spread=120,low=18,high=46,seed=9}={}){
  const r=rnd(seed),k=kit(),mixed='#'+new THREE.Color(color).lerp(new THREE.Color(shade),.35).getHexString();k.with({tex:'plain',rough:1});for(let i=0;i<n;i++){const a=r()*6.28,d=45+r()*(spread-45),x=Math.cos(a)*d,z=Math.sin(a)*d,y=low+r()*(high-low),s=2+r()*3.2;const turn=a+1.57+(r()-.5)*.6,cx=Math.cos(turn),cz=Math.sin(turn);for(const[u,v,b,g]of[[-1.5,0,.62,0],[-.75,.34,.95,1],[.15,.62,1.2,0],[.95,.3,.9,1],[1.65,0,.6,0],[-.3,-.05,1.05,1],[.6,-.08,1,0]])k.ball(g?color:mixed,s*b,x+cx*u*s,y+v*s,z+cz*u*s+(r()-.5)*s*.5,1,.8,1,false,16)}
  const g=new THREE.Group();k.finish(g);g.traverse(o=>{o.castShadow=o.receiveShadow=false;o.frustumCulled=false});return g;
}
export const random=rnd;
