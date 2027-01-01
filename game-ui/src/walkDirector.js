// The Director: "Happy Reel". A film reel for a head with a black glass face, pearl white shell, electric blue trim,
// orange joints, a barrel body wrapped in film, and an animated projector on a staff.
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {texture} from './walkAssets.js';

const FRAMES=['#ff4d9d','#37d6ff','#ffc83d','#5fd47a','#b085ff','#ff7a1a'];
const PI=Math.PI;

export function buildDirector(){
  const tile=(name,k)=>{const t=texture(name).clone();t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(k,k);return t};
  const skin=(color,o={})=>new THREE.MeshPhysicalMaterial({color,roughness:.3,metalness:.15,clearcoat:.8,clearcoatRoughness:.12,normalMap:tile('paint-n',3),normalScale:new THREE.Vector2(.25,.25),...o});
  const pearl=skin('#f4f2ee',{sheen:.4,sheenColor:new THREE.Color('#bfd8ff')}),blue=skin('#1565ee',{metalness:.45,roughness:.26}),
    orange=skin('#ff7412',{metalness:.55,roughness:.28,normalMap:tile('metal-n',2)}),steel=skin('#aeb6c6',{metalness:.9,roughness:.3,normalMap:tile('metal-n',2)}),
    rubber=skin('#242a40',{roughness:.7,clearcoat:.1,normalMap:tile('knit-n',5),normalScale:new THREE.Vector2(.7,.7)}),
    glass=new THREE.MeshPhysicalMaterial({color:'#04050c',roughness:.06,metalness:.4,clearcoat:1}),
    lit=c=>new THREE.MeshBasicMaterial({color:c,toneMapped:false}),neon=lit('#55bdff'),cells=FRAMES.map(lit),white=lit('#fff6da');
  pearl.name='pearl';blue.name='blue';orange.name='orange';
  const add=(parent,geo,mat,x=0,y=0,z=0,rx=0,ry=0,rz=0,sx=1,sy=1,sz=1)=>{const m=new THREE.Mesh(geo,mat);m.position.set(x,y,z);m.rotation.set(rx,ry,rz);m.scale.set(sx,sy,sz);m.castShadow=m.receiveShadow=!mat.isMeshBasicMaterial;parent.add(m);return m};
  const pivot=(parent,name,x,y,z)=>{const g=new THREE.Group();g.name=name;g.position.set(x,y,z);parent.add(g);return g};
  const ball=(r)=>new THREE.SphereGeometry(r,28,20),cyl=(a,b,h,s=32)=>new THREE.CylinderGeometry(a,b,h,s),tor=(r,t,arc=PI*2)=>new THREE.TorusGeometry(r,t,14,56,arc),box=(w,h,d,r)=>new RoundedBoxGeometry(w,h,d,4,r),cap=(r,l)=>new THREE.CapsuleGeometry(r,l,8,24);
  const bolt=(parent,x,y,z,r=.032,rx=0,rz=0)=>{add(parent,cyl(r,r,r*.9,6),orange,x,y,z,rx,0,rz)};

  const root=new THREE.Group(),HIP=.66;
  // Legs and the giant boots.
  for(const[name,s]of[['leg_n',-1],['leg_p',1]]){const leg=pivot(root,name,s*.21,HIP,0);
    add(leg,ball(.1),orange,0,0,0);add(leg,cap(.085,.12),pearl,0,-.16,0);add(leg,ball(.095),orange,0,-.29,0);add(leg,tor(.09,.022),steel,0,-.29,0,PI/2);
    add(leg,cyl(.12,.14,.17),pearl,0,-.39,0);add(leg,tor(.142,.035),blue,0,-.47,0,PI/2);
    add(leg,box(.31,.18,.44,.085),pearl,0,-.54,.07);add(leg,ball(.155),pearl,0,-.55,.18,0,0,0,1,.65,1);
    add(leg,box(.35,.07,.5,.034),blue,0,-.625,.085);add(leg,box(.33,.02,.47,.009),rubber,0,-.65,.085);
    add(leg,box(.2,.028,.02,.009),neon,0,-.575,.335);for(const e of[-1,1])bolt(leg,e*.158,-.53,.02,.028,0,PI/2)}

  // The barrel body.
  const body=pivot(root,'body',0,HIP,0);
  add(body,new THREE.LatheGeometry([[0,-.04],[.23,-.03],[.33,.04],[.4,.2],[.415,.34],[.39,.48],[.31,.61],[.18,.67],[0,.68]].map(([x,y])=>new THREE.Vector2(x,y)),48),pearl);
  add(body,tor(.335,.038),blue,0,.06,0,PI/2);add(body,tor(.31,.03),blue,0,.61,0,PI/2);add(body,tor(.17,.045),rubber,0,.68,0,PI/2);
  for(let i=0;i<12;i++){const a=i/12*PI*2;bolt(body,Math.sin(a)*.355,.105,Math.cos(a)*.355,.024,PI/2,-a)}
  add(body,box(.16,.1,.05,.02),blue,0,.52,.37,-.35);add(body,ball(.028),white,0,.52,.41);
  // A strip of film wound twice round the middle, with sprocket holes and lit frames.
  const film=pivot(body,'film',0,.29,0);film.rotation.set(0,0,.2);
  const strip=(parent,n,at)=>{const list=[];for(let i=0;i<n;i++){const{p,ry,tilt=0,w}=at(i),g=new THREE.Group();g.position.copy(p);g.rotation.set(0,ry,tilt,'YXZ');parent.add(g);
      add(g,new THREE.BoxGeometry(w*1.04,.17,.012),glass);const cell=add(g,new THREE.BoxGeometry(w*.74,.095,.018),cells[i%6],0,0,0);list.push(cell);
      for(const e of[-1,1])for(const u of[-1,1])add(g,new THREE.BoxGeometry(w*.18,.018,.02),white,u*w*.22,e*.066,0)}return list};
  const round=strip(film,44,i=>{const a=i/22*PI*2,r=.438;return{p:new THREE.Vector3(Math.sin(a)*r,(i/44-.5)*.2,Math.cos(a)*r),ry:a,w:2*PI*r/22}});
  // Loops of film fanned out behind.
  const fan=pivot(body,'fan',0,.4,-.34),loops=[];
  for(const[j,[lean,size]]of[[-1.15,.34],[-.55,.42],[.55,.42],[1.15,.34]].entries()){const loop=pivot(fan,'loop'+j,0,0,-j%2*.04);loop.rotation.z=lean;
    strip(loop,18,i=>{const a=i/18*PI*2;return{p:new THREE.Vector3(Math.sin(a)*size*.36,size*(1-Math.cos(a))*.72,-.05-size*.15*(1-Math.cos(a))),ry:0,tilt:Math.atan2(Math.sin(a)*.72,Math.cos(a)*.36),w:size*.24}});loops.push([loop,lean])}

  // Arms. The one on the right of the screen is free to wave; the other carries the staff.
  const hands={};
  for(const[name,fore,s]of[['arm_n','fore_n',-1],['arm_p','fore_p',1]]){const arm=pivot(body,name,s*.43,.5,0);
    add(arm,ball(.115),orange);add(arm,tor(.1,.025),steel,s*.06,0,0,0,PI/2);add(arm,cap(.075,.12),pearl,s*.02,-.15,0);
    const f=pivot(arm,fore,s*.03,-.29,0);add(f,ball(.085),orange);add(f,cyl(.095,.115,.2),pearl,0,-.14,0);add(f,tor(.115,.033),blue,0,-.24,0,PI/2);add(f,tor(.098,.018),blue,0,-.06,0,PI/2);
    const h=pivot(f,'hand',0,-.34,0);add(h,box(.17,.15,.15,.065),pearl);for(let i=0;i<3;i++){add(h,cap(.027,.05),pearl,(i-1)*.055,-.085,.035,.5);add(h,ball(.02),orange,(i-1)*.055,-.055,.07)}add(h,cap(.03,.05),pearl,-s*.095,-.02,.05,.3,0,-s*.6);hands[s]=h}

  // The head: a film reel seen face on.
  const head=pivot(body,'head',0,.7,0),H=pivot(head,'drum',0,.5,0);
  add(H,cyl(.53,.53,.4,56),pearl,0,0,-.03,PI/2);
  for(const z of[-.24,.17]){add(H,tor(.53,.058),pearl,0,0,z);add(H,tor(.535,.018),blue,0,0,z+(z>0?.05:-.05))}
  add(H,tor(.545,.014),neon,0,0,-.035);
  add(H,tor(.4,.055),blue,0,0,.2);
  for(let i=0;i<8;i++){const a=(i+.5)/8*PI*2;add(H,cyl(.036,.04,.035,6),orange,Math.sin(a)*.485,Math.cos(a)*.485,.22,PI/2)}
  // The back of the reel: spokes over the wound film.
  add(H,cyl(.4,.4,.02,48),glass,0,0,-.245,PI/2);for(let i=0;i<5;i++){const a=i/5*PI*2;add(H,box(.1,.36,.05,.02),pearl,Math.sin(a)*.2,Math.cos(a)*.2,-.27,0,0,-a)}add(H,cyl(.11,.11,.08,32),orange,0,0,-.28,PI/2);
  // Black glass, gently domed, with the face lit from behind it.
  const dome=new THREE.SphereGeometry(.62,56,28,0,PI*2,0,.665);dome.rotateX(PI/2);add(H,dome,glass,0,0,-.285);
  const pad=document.createElement('canvas');pad.width=pad.height=256;const g=pad.getContext('2d'),face=new THREE.CanvasTexture(pad);face.colorSpace=THREE.SRGBColorSpace;
  const draw=(open,blink)=>{g.clearRect(0,0,256,256);g.fillStyle='#ffab2e';g.strokeStyle='#ffab2e';g.shadowColor='#ff7412';g.shadowBlur=16;g.lineCap='round';
    for(const x of[84,172]){g.beginPath();g.ellipse(x,102,18,Math.max(3,28*(1-blink)),0,0,PI*2);g.fill()}
    g.beginPath();if(open>.08){g.moveTo(80,158);g.quadraticCurveTo(128,168,176,158);g.quadraticCurveTo(128,168+62*open+18,80,158);g.fill()}else{g.lineWidth=13;g.moveTo(80,158);g.quadraticCurveTo(128,204,176,158);g.stroke()}face.needsUpdate=true};
  draw(0,0);
  const front=new THREE.SphereGeometry(.626,48,32,0,PI*2,0,.6);front.rotateX(PI/2);
  {const p=front.attributes.position,uv=front.attributes.uv;for(let i=0;i<p.count;i++)uv.setXY(i,p.getX(i)/.72+.5,p.getY(i)/.72+.5)}
  const screen=add(H,front,new THREE.MeshBasicMaterial({map:face,transparent:true,depthWrite:false,toneMapped:false}),0,0,-.285);
  // Headset: band over the top, ear cups and a boom mic.
  add(H,tor(.6,.028,PI),blue,0,0,-.05);
  for(const s of[-1,1]){add(H,cyl(.13,.14,.12,32),blue,s*.575,0,-.04,0,0,PI/2);add(H,cyl(.085,.085,.14,32),orange,s*.585,0,-.04,0,0,PI/2)}
  add(H,new THREE.TubeGeometry(new THREE.CatmullRomCurve3([[.6,-.06,0],[.57,-.25,.2],[.42,-.34,.38],[.24,-.33,.42]].map(v=>new THREE.Vector3(...v))),24,.018,8),steel);
  add(H,box(.11,.07,.07,.03),rubber,.2,-.33,.42,0,.3);

  // The projector staff.
  const staff=pivot(hands[-1],'staff',-.07,0,.1);staff.rotation.set(.06,0,.3);
  add(staff,cyl(.028,.028,1.5,16),steel,0,.17,0);add(staff,ball(.05),blue,0,-.59,0);
  for(const y of[-.12,.12])add(staff,tor(.036,.016),orange,0,y,0,PI/2);add(staff,cyl(.04,.04,.2,16),rubber,0,0,0);
  const lamp=pivot(staff,'lamp',0,1,0);
  add(lamp,box(.23,.23,.3,.07),blue);add(lamp,cyl(.11,.13,.12),pearl,0,0,.2,PI/2);add(lamp,tor(.11,.022),orange,0,0,.27);
  const lens=pivot(lamp,'lens',0,0,.27);add(lens,cyl(.09,.09,.015),white,0,0,0,PI/2);for(let i=0;i<6;i++){const a=i/6*PI*2;add(lens,ball(.026),cells[i],Math.sin(a)*.065,Math.cos(a)*.065,.01)}
  const reels=[[-.02,.22,-.07,.12],[-.02,.2,.13,.09]].map(([x,y,z,r])=>{const w=pivot(lamp,'spool',x,y,z);add(w,tor(r,.018),pearl,0,0,0,0,PI/2);add(w,cyl(r*.7,r*.7,.03),rubber,0,0,0,0,0,PI/2);for(let i=0;i<3;i++){const a=i/3*PI*2;add(w,new THREE.BoxGeometry(.04,.025,r*2),steel,0,0,0,a)}return w});
  const beamMat=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,uniforms:{time:{value:0},power:{value:1}},
    vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:'uniform float time,power;varying vec2 u;void main(){float band=.75+.25*sin(u.y*38.-time*9.);vec3 c=.55+.45*cos(6.283*(u.x*2.+time*.12)+vec3(0.,2.1,4.2));gl_FragColor=vec4(mix(vec3(1.),c,.65),pow(u.y,1.7)*.48*band*power);}'});
  const beamGeo=new THREE.CylinderGeometry(.08,.36,1.1,32,1,true);beamGeo.rotateX(-PI/2);
  const beam=add(lamp,beamGeo,beamMat,0,0,.84);beam.castShadow=beam.receiveShadow=false;beam.userData.beam=true;

  // Everything that moves by itself: the face, the lens and spools, the beam's flicker and the film.
  let gape=0,shown='';
  screen.frustumCulled=false;
  screen.onBeforeRender=()=>{const now=root.userData.clock??performance.now()/1000,talking=(root.userData.talk||0)>now*1000;
    gape+=((talking?.25+.75*Math.abs(Math.sin(now*11)*Math.sin(now*4.3)):0)-gape)*.35;
    const u=now%3.4,blink=u<.14?1-Math.abs(u/.07-1):0,key=gape.toFixed(1)+blink.toFixed(1);if(key!==shown){shown=key;draw(gape,blink)}
    lens.rotation.z=now*5;reels[0].rotation.x=now*3;reels[1].rotation.x=now*4.2;beamMat.uniforms.time.value=now;beamMat.uniforms.power.value=.85+.15*Math.sin(now*31)*Math.sin(now*13);
    const step=Math.floor(now*5);round.forEach((c,i)=>{c.material=cells[(i+step)%6]});
    for(const[j,[loop,lean]]of loops.entries())loop.rotation.z=lean+Math.sin(now*1.6+j*1.4)*.08};
  return root;
}
