// The ways in: warp gates. One shared heart (a window into the world, with a vortex round it) and a different
// piece of architecture for every world, so no two gates look alike.
import * as THREE from 'three';
import {piece,shared} from './walkKit.js';
import {PEARL,BLUE,GLOW,BOLT} from './walkTheme.js';

const H=Math.PI/2,T=Math.PI*2,DARK='#2a2f52',STEEL='#aab1d0',CY=3,R=2.45;
const skin=(q,rough=.3,metal=.82)=>q.with({tex:'metal',rough,metal});
// A run of blocks along an arc, each turned to follow it: ribs, petals and crescents.
const arc=(q,c,r,from,to,n,x,y,z,w,d,glow)=>{for(let i=0;i<n;i++){const a=from+(to-from)*(i+.5)/n,len=Math.abs(to-from)*r/n+.06,taper=1-Math.abs(i/(n-1)-.5)*.7,X=x+Math.cos(a)*r,Y=y+Math.sin(a)*r;glow?q.flat(c,len,w*taper,d,X,Y,z,0,true,0,a+H):q.box(c,len,w*taper,d*taper,X,Y,z,0,.05,a+H)}};

// Each design: make() is the fixed building; live() adds whatever moves; posts are the parts you bump into.
const DESIGNS={
  // The mill gate: the way between the factory and outside. Raked buttresses and two turning reels.
  backlot:{posts:[[-3.3,0,1],[3.3,0,1]],top:6.9,make(q){for(const s of[-1,1]){skin(q).box(PEARL,.8,5,1.1,s*3.3,2.5,0,0,.16);q.box(DARK,.5,4.6,.5,s*4,2.1,-.5,0,.08,s*.24);q.box(BLUE,.86,.5,1.16,s*3.3,4.7,0,0,.1);q.flat(GLOW,.1,3.9,.06,s*3.05,2.4,.58,0,true);for(let i=0;i<5;i++)q.cyl(BOLT,.09,.09,.08,s*3.5,.6+i,.58,H,0,10,true)}
      q.box(PEARL,7.4,.55,.9,0,5.9,-.2,0,.14);q.box(DARK,5.4,.22,1,0,6.28,-.2,0,.06);q.flat(BOLT,6.6,.07,.06,0,5.75,.27,0,true)},
    live(add){for(const s of[-1,1])add(k=>{skin(k).ring(PEARL,.72,.15,0,0,0,0);for(let i=0;i<5;i++){const a=i*T/5;k.box(STEEL,.62,.13,.14,Math.cos(a)*.34,Math.sin(a)*.34,0,0,.03,a)}k.cyl(BOLT,.17,.17,.22,0,0,0,H,0,12,true)},[s*3.3,5.9,.35],(m,t)=>m.rotation.z=t*.8*s)}},
  // Breakfast Bay: a toaster reactor, two tall heating blades and stacked coils, toast slabs of light rising.
  breakfast:{posts:[[-3.55,0,1.1],[3.55,0,1.1]],top:7.2,make(q){for(const s of[-1,1]){skin(q,.25,.9).box(PEARL,1.1,1,1.6,s*3.55,.5,0,0,.35);q.cyl(DARK,.3,.42,4.6,s*3.55,3,0,0,0,12);for(let i=0;i<6;i++)q.ring(i%2?'#ffd23a':BOLT,.55-i*.02,.09,s*3.55,1.5+i*.62,0,H,0,true);q.box(PEARL,.34,3.4,1.2,s*3.1,3.6,-.55,0,.17,-s*.14);q.box(PEARL,.34,2.2,.9,s*2.5,5.7,-.55,0,.17,s*.55);q.ball('#ffd23a',.28,s*3.55,5.55,0,1,1,1,true)}},
    live(add){for(const[s,o]of[[-1,0],[1,1.7]])add(k=>{k.with({rough:.3}).flat('#ffb03a',.9,.95,.16,0,0,0,0,true);k.flat('#fff0c8',.6,.6,.18,0,-.05,0,0,true)},[s*1.5,6.2,-.4],(m,t)=>{m.position.y=5.9+Math.sin(t*1.6+o)*.45;m.rotation.y=t*.9*s})}},
  // Big Garden: a bio-dome flower of machined petals with light veins and seed drones in orbit.
  garden:{posts:[[-3.5,-.3,1],[3.5,-.3,1]],top:7.6,make(q){for(const a of[.04,.22,.4,.6,.78,.96]){const A=a*Math.PI,s=Math.cos(A)>0?1:-1;skin(q,.28,.6).box(PEARL,2,.62,.22,Math.cos(A)*3.45,CY+Math.sin(A)*3.45,-.45,0,.28,A);q.box('#2bbd6a',1.5,.38,.2,Math.cos(A)*4.5,CY+Math.sin(A)*4.5,-.62,0,.19,A+s*.16);q.flat('#7cff9a',2.2,.06,.05,Math.cos(A)*3.75,CY+Math.sin(A)*3.75,-.28,0,true,0,A)}
      for(const s of[-1,1]){skin(q).cyl(DARK,.34,.6,1.9,s*3.5,.95,-.3,0,0,8);q.ring('#7cff9a',.5,.07,s*3.5,1.6,-.3,H,0,true)}},
    live(add){add(k=>{for(let i=0;i<5;i++){const a=i*T/5,x=Math.cos(a)*3.05,y=Math.sin(a)*3.05;k.with({rough:.2,metal:.7}).ball(PEARL,.19,x,y,0);k.ball('#7cff9a',.11,x,y,.16,1,1,1,true)}},[0,CY,.25],(m,t)=>m.rotation.z=t*.35)}},
  // Pillow Heights: an anti-gravity lift, discs hanging in the air under a crescent.
  pillows:{posts:[[-3.6,0,1],[3.6,0,1]],top:7.4,make(q){for(const s of[-1,1]){skin(q).cyl(DARK,.65,.85,.6,s*3.6,.3,0,0,0,14);q.ring('#8fb8ff',.62,.09,s*3.6,.64,0,H,0,true)}skin(q,.3,.55);arc(q,PEARL,3.35,.16*Math.PI,.84*Math.PI,17,0,CY,-.3,.85,.6);arc(q,'#8fb8ff',2.98,.2*Math.PI,.8*Math.PI,17,0,CY,.02,.1,.06,true)},
    live(add){for(const s of[-1,1])for(let i=0;i<4;i++)add(k=>{skin(k,.25,.7).cyl(i%2?'#8fb8ff':PEARL,.68-i*.07,.52-i*.06,.4,0,0,0,0,0,18);k.ring(GLOW,.55-i*.07,.05,0,-.23,0,H,0,true)},[s*3.6,1.3+i*1.05,0],(m,t)=>{m.position.y=1.3+i*1.05+Math.sin(t*1.4-i*.7+(s>0?1.5:0))*.16;m.rotation.y=t*.4*(i%2?1:-1)})}},
  // Laundry Day: a water turbine, sixteen blades spinning behind the window, fed by two pressure tanks.
  laundry:{posts:[[-3.9,0,1.3],[3.9,0,1.3]],top:7,make(q){for(const s of[-1,1]){skin(q,.2,.9).cyl(PEARL,.65,.65,2.8,s*3.9,1.6,0,0,0,18);q.ball(PEARL,.65,s*3.9,3,0,1,.65,1);q.cyl(DARK,.75,.85,.3,s*3.9,.15,0,0,0,18);for(const y of[.9,1.7,2.5])q.ring('#37d6ff',.67,.05,s*3.9,y,0,H,0,true);q.cyl(STEEL,.16,.16,1.9,s*3.9,4.2,0,0,0,10);q.cyl(STEEL,.16,.16,1.5,s*3.2,5.1,0,0,H,10);q.ball(BOLT,.23,s*3.9,5.1,0,1,1,1,true)}skin(q).box(DARK,1.6,.7,.7,0,6.2,-.5,0,.2);q.flat('#37d6ff',1.2,.12,.06,0,6.2,-.12,0,true)},
    live(add){add(k=>{skin(k,.22,.9).ring(PEARL,3.35,.16,0,0,0,0);for(let i=0;i<16;i++){const a=i*T/16;k.box(i%4?STEEL:'#37d6ff',.95,.34,.1,Math.cos(a)*2.88,Math.sin(a)*2.88,0,0,.04,a+.5)}},[0,CY,-.5],(m,t)=>m.rotation.z=-t*1.3)}},
  // Night Shift: a slice of skyline, unmatched towers with lit floors, sign bars and aerials.
  neon:{posts:[[-3.55,0,1.2],[3.7,0,1.3]],top:7.7,make(q){for(const[x,w,h]of[[-3.55,1.15,6.6],[3.7,1.3,5]]){skin(q,.2,.9).box('#1b1f45',w,h,1.1,x,h/2,-.1,0,.08);for(let i=0;i<Math.floor(h/.52)-1;i++)q.flat((i*7+w*10|0)%3?GLOW:'#ff4d9d',w*(.45+(i*37%10)/22),.13,.05,x+(i%2?.1:-.1),.6+i*.52,.47,0,true);q.box(PEARL,w+.25,.18,1.3,x,h+.08,-.1,0,.05)}
      q.cyl(STEEL,.04,.09,1.5,-3.55,7.4,-.1,0,0,6);q.ball('#ff4d9d',.14,-3.55,8.15,-.1,1,1,1,true);q.box(DARK,4.6,.2,.5,.4,6,-.5,0,.06,-.07);q.flat('#ff4d9d',4.4,.07,.06,.4,5.86,-.24,0,true,0,-.07);q.ring('#ff4d9d',.62,.08,3.7,5.9,0,0,0,true)},
    live(add){for(const s of[-1,1])for(let i=0;i<3;i++)add(k=>{k.flat(i%2?'#ff4d9d':GLOW,.75-i*.14,.16,.07,0,0,0,0,true)},[s*2.75,1.2+i*.55,.75],(m,t)=>{m.scale.x=.55+.45*Math.abs(Math.sin(t*2.2+i*1.3+s));m.position.y=1.2+i*.55+Math.sin(t+i)*.08})}},
  // The Deadline: a war clock, twelve teeth, two blade hands and horn spires.
  boss:{posts:[[-3.8,-.2,1.3],[3.8,-.2,1.3]],top:8.6,make(q){for(let i=0;i<12;i++){const a=i*T/12,x=Math.cos(a)*3.25,y=CY+Math.sin(a)*3.25;if(y<.4)continue;skin(q,.25,.85).box(i%3?DARK:'#ff4d4d',i%3?.55:.95,.42,.65,x,y,-.25,0,.08,a);q.flat(i%3?'#ff4d4d':'#ffd23a',.2,.14,.06,x,y,.09,0,true,0,a)}
      for(const s of[-1,1]){skin(q).box(DARK,1.1,3.2,1.2,s*3.8,1.6,-.2,0,.14);q.box('#ff4d4d',.55,2.6,.6,s*4.15,4,-.2,0,.1,-s*.18);q.box(DARK,.36,2.2,.4,s*4.15,6,-.2,0,.08,s*.16);q.box(PEARL,.16,1.5,.2,s*3.65,7.4,-.2,0,.05,s*.4);q.flat('#ff4d4d',.1,2.4,.06,s*3.45,1.7,.42,0,true);q.ball('#ffd23a',.2,s*3.8,3.4,.1,1,1,1,true)}},
    live(add){for(const[len,speed]of[[1.5,.5],[1.05,.045]])add(k=>{skin(k).box(PEARL,.2,len,.12,0,len/2+2.75,0,0,.05);k.flat('#ff4d4d',.08,len*.8,.04,0,len/2+2.75,.08,0,true);k.ball('#ffd23a',.16,0,2.75,0,1,1,1,true)},[0,CY,-.05+speed*.2],(m,t)=>m.rotation.z=-t*speed)}}
};
DESIGNS.factory=DESIGNS.backlot;DESIGNS.arena=DESIGNS.backlot;

const VERT='varying vec2 u;varying vec3 v;void main(){u=uv*2.-1.;v=(inverse(modelViewMatrix)*vec4(0.,0.,0.,1.)).xyz-position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}';
// A real window onto the world (it shifts as you walk past), with procedural-noise plasma winding round the rim.
const FRAG=`uniform sampler2D map;uniform vec3 tint;uniform float time,near,open;varying vec2 u;varying vec3 v;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
void main(){float r=length(u),a=atan(u.y,u.x);if(r>1.)discard;
 float tw=a+r*(2.6+near)-time*(.9+near);vec2 q=vec2(cos(tw),sin(tw))*2.2+r*4.-time*.6;float w=n(q)*.65+n(q*2.3+time)*.35;
 vec2 s=.5+u*.4-v.xy/max(abs(v.z),2.)*.1+(w-.5)*.06*smoothstep(.35,.85,r);
 vec3 c=texture2D(map,clamp(s,.01,.99)).rgb;float g=dot(c,vec3(.3,.6,.1));c=mix(vec3(g)*vec3(.34,.3,.5),c,open);
 vec3 col=open>.5?tint:vec3(.35,.32,.5);float rim=smoothstep(.55,.93,r+(w-.5)*.35);
 c=mix(c,col*(.45+1.7*pow(w,2.)),rim);c+=vec3(1.)*smoothstep(.72,.95,w)*rim*.8*open;c+=col*smoothstep(.93,1.,r)*1.6;
 gl_FragColor=vec4(c,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
}`;
const MOTES=`uniform float time;varying float a;void main(){float k=fract(position.z+time*(.18+position.y*.12));float ang=position.x*6.2832+time*.6+k*3.;float r=mix(3.7,.5,k);
 vec4 p=modelViewMatrix*vec4(cos(ang)*r,${CY}.+sin(ang)*r,mix(1.9,.1,k),1.);a=smoothstep(0.,.25,k)*(1.-smoothstep(.75,1.,k));gl_Position=projectionMatrix*p;gl_PointSize=70.*(.4+position.y)/-p.z;}`;

const loader=new THREE.TextureLoader();
export function gate(p,key,x,z,yaw,color,map_,sign,title){
  const D=DESIGNS[key],g=piece(q=>{D.make(q);skin(q,.34,.78).cyl('#cfd2e6',4.1,4.35,.08,0,.04,.35,0,0,8);q.cyl(DARK,3.2,3.35,.1,0,.08,.35,0,0,8);q.ring(color,3.55,.06,0,.12,.35,H,0,true);q.ring(GLOW,2.5,.04,0,.15,.35,H,0,true);
    for(let i=0;i<6;i++)q.flat(color,.16,.03,.65-i*.07,0,.15,1.4+i*.5,0,true);
    // The two rings every gate shares: a heavy machined collar and a lit inner lip.
    skin(q,.24,.9).ring(PEARL,R+.24,.24,0,CY,0,0);q.ring(color,R+.02,.07,0,CY,.16,0,0,true);for(let i=0;i<14;i++){const a=i*T/14;q.cyl(BOLT,.07,.07,.12,Math.cos(a)*(R+.24),CY+Math.sin(a)*(R+.24),.24,H,0,8,true)}});
  const map=loader.load(map_);map.colorSpace=THREE.SRGBColorSpace;map.anisotropy=8;
  const mat=new THREE.ShaderMaterial({uniforms:{map:{value:map},tint:{value:new THREE.Color(color)},time:{value:0},near:{value:0},open:{value:1}},vertexShader:VERT,fragmentShader:FRAG,side:THREE.DoubleSide});
  const view=new THREE.Mesh(new THREE.CircleGeometry(R,56),mat);view.position.y=CY;g.add(view);
  const dots=new THREE.BufferGeometry();dots.setAttribute('position',new THREE.Float32BufferAttribute(Array.from({length:210},(_,i)=>(Math.sin(i*91.7)*43758.5)%1*.5+.5),3));
  const moteMat=new THREE.ShaderMaterial({uniforms:{time:mat.uniforms.time,tint:mat.uniforms.tint},vertexShader:MOTES,fragmentShader:'uniform vec3 tint;varying float a;void main(){float d=length(gl_PointCoord-.5);gl_FragColor=vec4(tint*2.+.4,a*smoothstep(.5,.1,d));}',transparent:true,depthWrite:false,blending:THREE.AdditiveBlending});
  const motes=new THREE.Points(dots,moteMat);motes.frustumCulled=false;g.add(motes);
  const moving=[];D.live((draw,at,move)=>{const m=piece(draw);m.position.set(...at);g.add(m);moving.push([m,move])});
  const lock=piece(q=>{q.with({metal:.6,rough:.3}).ring('#c9d3ea',.5,.13,0,.6,0,0);q.with({rough:.35}).box('#ffc83d',1.5,1.2,.45,0,0,0,0,.18);q.cyl(DARK,.16,.16,.1,0,.1,.22,H);q.box(DARK,.14,.4,.1,0,-.16,.22,0,.03)});lock.position.set(0,CY-.1,.6);g.add(lock);
  const s=sign(4.8,1,100);s.position.set(0,D.top+.45,.15);s.userData.write([title],color);g.add(s);const back=s.clone();back.rotation.y=Math.PI;back.position.z=-.15;g.add(back);
  g.position.set(x,0,z);g.rotation.y=yaw;p.group.add(g);
  const c=Math.cos(yaw),n=Math.sin(yaw);if(p.solid)for(const[px,pz,w]of D.posts)p.solid(x+c*px+n*pz,0,z-n*px+c*pz,w,2.4,w,false);
  p.ticks.push(t=>{mat.uniforms.time.value=t;const f=shared.feet.value;mat.uniforms.near.value+=((Math.hypot(f.x-x,f.z-z)<7?1:0)-mat.uniforms.near.value)*.08;if(lock.visible)lock.rotation.z=Math.sin(t*2)*.05;for(const[m,move]of moving)move(m,t)});
  return{x,y:0,z,yaw,allow(on){mat.uniforms.open.value=on?1:0;lock.visible=!on}};
}
