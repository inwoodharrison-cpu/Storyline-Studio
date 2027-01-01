// The town's architecture. No boxes: every building is a lofted shell with its own plan, its own skyline and its own
// working part. The same lacquered plate, dark glass and lines of light tie them into one world.
import * as THREE from 'three';
import {ParametricGeometry} from 'three/addons/geometries/ParametricGeometry.js';
import {piece,surface} from './walkKit.js';
import {reel,PEARL,BLUE,GLOW,BOLT} from './walkTheme.js';

const T=Math.PI*2,S=Math.sin,A_=Math.abs,DARK='#2a2f52',STEEL='#aab1d0',V=(x,y,z)=>new THREE.Vector3(x,y,z),mix=(a,b,t)=>a+(b-a)*t,frac=v=>v-Math.floor(v);

// side and back: how far the walls swell past the floor. wall(u): the ragged height of the wall top from one end of
// the U to the other. apex: height of the roof's spine at the front and the back.
const FORM={
  // A flower: round plan, six curling petals.
  cafe:{accent:'#5fffb0',skin:PEARL,side:1.7,back:2.4,wall:u=>3.5+1.7*A_(S(u*Math.PI*6))**.6,flare:1.1,apex:[6,7.4],bulge:1.6,parts:6,gap:.22,curl:2.4},
  // A twisted horn, striped like wound cloth.
  wardrobe:{accent:'#b085ff',skin:PEARL,side:1.2,back:1.8,scallop:7,wall:u=>3.4+2.8*u,flare:.5,apex:[7,11],bulge:.6,twist:1.25,parts:12,stripes:true},
  // Three sails stacked like an opera house round a great lens.
  screening:{accent:'#ff4d9d',skin:PEARL,side:1.3,back:3,wall:u=>3.6+2.4*S(u*Math.PI)**2,flare:.9,apex:[6.5,7.5],bulge:2,sails:3},
  // A leaning faceted keep.
  props:{accent:'#ffc83d',skin:STEEL,side:1.5,back:2,angular:true,wall:u=>[4,6,4.8,6.8,4.4,5.4][Math.min(5,Math.floor(u*6))],flare:-.45,apex:[6,9.5],bulge:0,facets:7,lean:.32},
  // A crown of crystal shards.
  games:{accent:'#37f0ff',skin:DARK,side:1.6,back:2.6,zig:6,wall:u=>3.5+3*A_(frac(u*5)-.5)*2,flare:.7,apex:[6,8],bulge:.4,facets:14,spikes:3.2},
  // A hull with its prow thrown up over the door.
  post:{accent:BOLT,skin:PEARL,side:.8,back:3.6,point:true,wall:u=>3.4+3.2*(1-A_(2*u-1)),flare:1.2,apex:[12,6],bulge:1.2},
  // One rolling wave.
  shop:{accent:GLOW,skin:PEARL,side:1.4,back:2.2,wall:u=>3.6+1.2*S(u*Math.PI*3),flare:.8,apex:[5.6,7],bulge:.8,wave:1.1}
};

const mats=new Map();
export const skin=(colour,rough=.24,metal=.72,tex='metal')=>{const k=[colour,rough,metal,tex].join();if(!mats.has(k)){const m=surface({tex,rough,metal,colour});m.side=THREE.DoubleSide;mats.set(k,m)}return mats.get(k)};
export const lit=c=>{const k='lit'+c;if(!mats.has(k))mats.set(k,new THREE.MeshBasicMaterial({color:c,toneMapped:false}));return mats.get(k)};
export const add=(to,geo,mat,cast=true)=>{const m=new THREE.Mesh(geo,mat);m.castShadow=m.receiveShadow=cast;to.add(m);return m};
export const tube=(to,pts,r,mat,n=32)=>add(to,new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts),n,r,8),mat,false);
// A smooth sheet from f(u,v). out says which way is outside, so the light falls on the right face.
export function sheet(to,f,nu,nv,mat,out,flat){
  let g=new ParametricGeometry((u,v,t)=>t.copy(f(u,v)),nu,nv);
  const p=g.attributes.position,i=Math.floor((nv/2|0)*(nu+1)+nu/3),at=V(p.getX(i),p.getY(i),p.getZ(i));g.computeVertexNormals();
  const n=V(g.attributes.normal.getX(i),g.attributes.normal.getY(i),g.attributes.normal.getZ(i));
  if(n.dot(at.sub(out))<0){const ix=g.index.array;for(let k=0;k<ix.length;k+=3){const t=ix[k+1];ix[k+1]=ix[k+2];ix[k+2]=t}}
  if(flat)g=g.toNonIndexed();g.computeVertexNormals();return add(to,g,mat);
}

// The plan: a U from the left end of the deck opening, round the back, to the right end. It only ever swells
// outwards from the floor, so everything inside still fits.
function plan(F,{x,w,open,back}){
  const dir=Math.sign(back-open),D=A_(back-open),W=w,L=D*2+W,hw=w/2;
  return u=>{const s=u*L;let px,pz,nx,nz,k;
    if(s<D){px=-hw;pz=open+dir*s;nx=-1;nz=0;k=s/D}else if(s<D+W){px=-hw+(s-D);pz=back;nx=0;nz=dir;k=(s-D)/W}else{px=hw;pz=back-dir*(s-D-W);nx=1;nz=0;k=(s-D-W)/D}
    const rear=nz!==0,amt=rear?F.back:F.side;let b=F.angular?1-A_(frac(k*2)*2-1):F.point&&rear?1-A_(2*k-1):S(k*Math.PI)**.7;
    b=b*amt+.35;if(F.scallop)b+=.55*A_(S(u*Math.PI*F.scallop));if(F.zig)b+=1.1*A_(frac(u*F.zig)-.5)*2;
    // corners are rounded off
    const c=Math.max(0,1-Math.min(A_(s-D),A_(s-D-W))/2.2);if(c>0){const cx=s<D+W/2?-1:1;nx=mix(nx,cx*.707,c);nz=mix(nz,dir*.707,c);b=mix(b,.9,c*.5)}
    return{x:x+px+nx*b,z:pz+nz*b,nx,nz}};
}

// Builds the whole shell. lid gets everything that lifts off while you are inside.
export function arch(p,lid,kind,{x,z,w,open,back,door,H,DOOR}){
  const F=FORM[kind],A=F.accent,at=plan(F,{x,w,open,back}),dir=Math.sign(back-open),mid=V(x,2,(open+back)/2);
  const top=u=>{const q=at(u),h=F.wall(u);return V(q.x+q.nx*F.flare,h,q.z+q.nz*F.flare)};
  const wall=(u,v)=>{const q=at(u),o=F.flare*Math.pow(v,2.2)+.25*S(v*Math.PI);return V(q.x+q.nx*o,v*F.wall(u),q.z+q.nz*o)};
  const group=p.group,N=F.angular||F.zig?60:72;
  sheet(group,wall,N,10,skin('#1b2050',.12,.9),mid);
  // A solid plinth, a belt of light and a lit coping that follows the skyline.
  sheet(group,(u,v)=>{const q=at(u),o=.22+.06*(1-v);return V(q.x+q.nx*o,v*.75,q.z+q.nz*o)},N,2,skin(F.skin),mid);
  const run=(f,n=90)=>Array.from({length:n+1},(_,i)=>f(i/n));
  tube(group,run(u=>{const q=at(u);return V(q.x+q.nx*.34,.78,q.z+q.nz*.34)}),.06,lit(A),140);
  tube(group,run(u=>top(u)),.16,skin(F.skin,.18,.8,'paint'),160);
  tube(group,run(u=>top(u).add(V(0,.2,0))),.045,lit(A),160);
  // Curved ribs climbing the walls.
  const ribs=F.facets?9:13;for(let i=0;i<=ribs;i++){const u=i/ribs;tube(group,Array.from({length:8},(_,j)=>{const v=j/7,q=at(u),o=F.flare*Math.pow(v,2.2)+.3*S(v*Math.PI)+.12;return V(q.x+q.nx*o,v*F.wall(u),q.z+q.nz*o)}),i%3?.09:.17,skin(F.skin),16);
    if(i<ribs){const m=u+.5/ribs;tube(group,Array.from({length:4},(_,j)=>wall(m,.22+j*.17).add(V(at(m).nx*.06,0,at(m).nz*.06))),.028,lit(i%2?GLOW:A),8)}}
  // You bump into the walls along their whole curve.
  for(let i=0;i<=56;i++){const q=at(i/56);p.solid(q.x,0,q.z,.62,H,.62,false)}
  // A floor that fills the shape.
  {const s=new THREE.Shape();run(at,60).forEach((q,i)=>i?s.lineTo(q.x,-q.z):s.moveTo(q.x,-q.z));const g=new THREE.ShapeGeometry(s,4);g.rotateX(-Math.PI/2);g.translate(0,.045,0);add(group,g,skin('#39406a',.2,.75),false).castShadow=false}

  // The roof: from the wall tops up to a spine that runs from above the door to the back.
  const spine=u=>{const k=S(u*Math.PI);return V(x+(F.lean?F.lean*w*.5:0),mix(F.apex[0],F.apex[1],k),mix(door-dir*.2,back-dir*2.4,k))};
  const roof=(u,v)=>{const a=top(u),b=spine(u),P=a.clone().lerp(b,v);
    P.y+=F.bulge*S(v*Math.PI);
    if(F.curl){const k=frac(Math.min(u,.9999)*F.parts);P.y+=F.curl*S(k*Math.PI)*v**3*.9}
    if(F.twist){const cx=x,cz=(door+back)/2,a_=v*v*F.twist,dx=P.x-cx,dz=P.z-cz,c=Math.cos(a_),n=S(a_);P.x=cx+dx*c-dz*n;P.z=cz+dx*n+dz*c}
    if(F.spikes){const i=Math.round(u*F.facets);if(i%2)P.y+=F.spikes*S(v*Math.PI)*(.5+(i%4===1?.6:0))}
    if(F.wave)P.y+=F.wave*S(u*Math.PI*3+v*4)*S(v*Math.PI);
    return P};
  const cover=V(x,0,(open+back)/2),put=(u0,u1,v0,v1,mat,lift=0,nu=16,nv=14)=>sheet(lid,(u,v)=>{const m=mix(v0,v1,v),P=roof(mix(u0,u1,u),m);P.y+=lift;return P},nu,nv,mat,cover,!!F.facets);
  if(F.sails){for(let i=0;i<F.sails;i++){const v0=i*.25,v1=Math.min(1,v0+.52);sheet(lid,(u,v)=>{const P=roof(u,mix(v0,v1,v));P.y+=i*.55+v*v*1.7*S(u*Math.PI);return P},56,12,skin(i===1?'#d9dcee':PEARL,.16,.5,'paint'),cover);
      tube(lid,run(u=>{const P=roof(u,v1);P.y+=i*.55+1.7*S(u*Math.PI);return P}),.08,lit(i===1?GLOW:A),120)}}
  else if(F.facets){put(0,1,0,1,skin(F.skin,.2,.85),0,F.facets,3);
    for(let i=0;i<=F.facets;i++)tube(lid,run(v=>roof(i/F.facets,v),6),.07,lit(i%2?GLOW:A),12);if(F.spikes)for(let i=1;i<F.facets;i+=2){const tip=roof(i/F.facets,.55);const s=add(lid,new THREE.OctahedronGeometry(.42),lit(i%4===1?A:'#ff4d9d'),false);s.position.copy(tip).y+=.9;s.scale.y=2.4}}
  else{const n=F.parts||1,g=F.gap||0;for(let i=0;i<n;i++){const u0=(i+g/2)/n,u1=(i+1-g/2)/n;put(u0,u1,0,1,skin(F.stripes&&i%2?'#7d5fe0':F.skin,.18,.55,'paint'),0,F.parts?8:64,16);
      for(const u of F.parts?[u0]:[.08,.22,.36,.5,.64,.78,.92])tube(lid,run(v=>roof(u,v).add(V(0,.06,0)),20),.05,lit(F.stripes&&i%2?GLOW:A),40)}
    // glass in the gaps between the petals
    if(F.gap)put(0,1,0,.96,skin('#1b2050',.08,.9),-.18,72,14)}
  tube(lid,run(u=>roof(u,1).add(V(0,.1,0))),.14,skin(F.skin,.18,.8,'paint'),80);

  // Flying arches: from the ground beside the door, over the deck, up to the spine.
  for(const s of[-1,1]){const foot=x+s*(w/2+.5),crest=spine(.5);
    for(const[fx,r,c]of[[foot,.24,F.skin],[x+s*DOOR/2,.15,STEEL]]){const pts=[V(fx,0,door),V(fx+s*.35,2.8,door+dir*.05),V(mix(fx,x,.35),F.apex[0]-.3,door+dir*.9),V(mix(x,crest.x,.6),mix(F.apex[0],crest.y,.5)+.5,mix(door,crest.z,.55))];
      tube(group.children.length?lid:group,pts.slice(1),r,skin(c,.2,.8),28);tube(group,[pts[0],V(fx+s*.15,1.4,door),pts[1]],r,skin(c,.2,.8),8);tube(lid,pts.slice(1).map(q=>q.clone().add(V(s*(r+.02),0,0))),.04,lit(A),28)}
    p.solid(foot,0,door,.6,H,.6,false);p.solid(x+s*DOOR/2,0,door,.34,H,.34,false);
    // curved glass balustrades either side of the way in
    const a=x+s*DOOR/2,b=foot,bow=u=>V(mix(a,b,u),0,door-dir*.55*S(u*Math.PI));
    sheet(group,(u,v)=>bow(u).add(V(0,v*1.05,0)),18,2,skin(F.skin),V(x,0,door+dir*5));tube(group,run(u=>bow(u).add(V(0,1.12,0)),18),.055,lit(A),30);
    for(let i=0;i<=4;i++){const q=bow((i+.5)/5);p.solid(q.x,0,q.z,(w/2+.5-DOOR/2)/5,1.15,.36,false)}}
  moving(p,lid,kind,{x,zc:(door+back)/2,front:door,F,roof,spine,A,w});
  return{accent:A};
}

// The one thing on each building that never stops.
function moving(p,lid,kind,{x,zc,front,F,roof,spine,A,w}){
  const live=(draw,pos,move)=>{const m=piece(draw);m.position.copy(pos);lid.add(m);p.ticks.push(t=>move(m,t));return m},peak=spine(.5),crest=peak.clone().add(V(0,F.bulge*.2,0));
  if(kind==='screening'){for(const s of[-1,1])live(k=>reel(k,0,0,0,1.5,.5),V(x+s*1.7,F.apex[1]+4,zc-1),(m,t)=>m.rotation.z=t*.5*s);
    live(k=>{k.with({tex:'metal',rough:.2,metal:.85}).ring(PEARL,1.5,.3,0,0,0,0,0);k.ring(A,1.2,.09,0,0,.25,0,0,true);k.ball('#bfe6ff',1.15,0,0,.1,1,1,.3,true);k.cyl(DARK,.9,1.3,1.6,0,0,-.8,Math.PI/2)},V(x,F.apex[0]+1.6,front-.6),(m,t)=>m.rotation.y=S(t*.4)*.35)}
  if(kind==='cafe')live(k=>{k.with({tex:'metal',rough:.2,metal:.85}).lathe(PEARL,[[0,0],[1,.05],[2.5,.6],[2.8,.9],[2.6,1],[2.2,.75],[1,.45],[0,.4]],0,0,0);k.ring(A,2.75,.08,0,.88,0,Math.PI/2,0,true);k.ball('#1b2050',1,0,.85,0,1,.75,1);k.cyl(STEEL,.04,.1,1.4,0,2,0,0,0,8);k.ball(BOLT,.18,0,2.8,0,1,1,1,true);for(let i=0;i<6;i++)k.ball(i%2?A:GLOW,.16,Math.cos(i*1.047)*2,.3,S(i*1.047)*2,1,1,1,true)},crest.clone().add(V(0,2.4,0)),(m,t)=>{m.rotation.y=t*.3;m.position.y=crest.y+2.4+S(t*.9)*.3});
  if(kind==='wardrobe')live(k=>{const c=['#ff4d9d','#37d6ff','#ffc83d','#5fff9a','#b085ff','#ff7a1a'];k.with({rough:.4,metal:.2});for(let i=0;i<70;i++){const a=i*.3,r=3.6-i*.042;k.flat(c[Math.floor(i/12)%6],.9,.2,.05,Math.cos(a)*r,i*.11,S(a)*r,-a+Math.PI/2,true)}k.ball(A,.4,0,8,0,1,1,1,true)},V(x,F.apex[0]-1,zc),(m,t)=>m.rotation.y=-t*.55);
  if(kind==='props')live(k=>{k.with({tex:'metal',rough:.3,metal:.75}).box(A,6,.35,.35,2,0,0,0,.08);for(let i=0;i<9;i++)k.box(DARK,.08,.6,.08,-.6+i*.65,.4,0,0,.02,i%2?.6:-.6);k.box(STEEL,6,.12,.12,2,.7,0,0,.04);k.cyl(DARK,.025,.025,2,4.6,-1.1,0,0,0,6);k.box(BLUE,1.6,1,1.1,4.6,-2.5,0,0,.14);k.flat(GLOW,1.64,.08,1.14,4.6,-2.5,0,0,true);k.box(PEARL,1.1,.8,.9,-1.3,0,0,0,.2);k.cyl(STEEL,.14,.22,2,0,-.9,0,0,0,8)},crest.clone().add(V(0,2,0)),(m,t)=>m.rotation.y=t*.35);
  if(kind==='games')live(k=>{const a=1.25;for(const u of[-a,a])for(const v of[-a,a]){k.flat(A,2*a,.11,.11,0,u,v,0,true);k.flat(A,.11,2*a,.11,u,0,v,0,true);k.flat(A,.11,.11,2*a,u,v,0,0,true)}k.with({tex:'metal',rough:.2,metal:.85});for(const u of[-a,a])for(const v of[-a,a])for(const s of[-a,a])k.box(PEARL,.34,.34,.34,u,v,s,0,.1);k.ball('#ff4d9d',.55,0,0,0,1,1,1,true)},crest.clone().add(V(0,4.4,0)),(m,t)=>m.rotation.set(t*.31,t*.47,.4));
  if(kind==='post'){const a=roof(.5,.97),b=spine(0);
    live(k=>{k.with({tex:'metal',rough:.18,metal:.8}).cyl(PEARL,.4,.4,1.4,0,0,0,Math.PI/2,0,20);k.ball(A,.4,0,0,.75,1,1,1.6);k.ball('#bfe6ff',.3,0,0,-.85,1,1,1.8,true);k.ring(BLUE,.41,.07,0,0,0,0,0,true)},a,(m,t)=>{const u=(t%5)/5,go=u<.55?0:((u-.55)/.45)**2*2.4;m.position.lerpVectors(a,b,go).y+=.8;m.lookAt(lid.localToWorld(b.clone().add(V(0,1.6,8*Math.sign(b.z-a.z)))));m.visible=go<2.2})}
  if(kind==='shop')live(k=>{k.with({tex:'metal',rough:.2,metal:.9}).ring(PEARL,1.2,.2,0,0,0,0,0);k.ring(A,.97,.05,0,0,.1,0,0,true);for(let i=0;i<7;i++){const q=i*T/7;k.box(STEEL,1,.28,.07,Math.cos(q)*.52,S(q)*.52,0,0,.02,q+.5)}k.ball(BOLT,.22,0,0,0,1,1,1,true)},crest.clone().add(V(-w*.22,1.4,0)),(m,t)=>m.rotation.z=-t*2.4);
}
