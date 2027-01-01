// The town: a high street of buildings you can walk or ride into, the roads that join everything, and what is inside
// each one. Doors face +z (towards the plaza). A roof lifts off while you are inside, so you can see the room.
import * as THREE from 'three';
import {piece,shared,surface} from './walkKit.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {sign} from './walkWorld.js';
import {buildHQ} from './walkHQ.js';
import {buildTrack} from './walkTrack.js';
import {path} from './walkTrackPath.js';
import {kit} from './walkKit.js';

const WOOD='#8a5a34',CREAM='#fff1d6',PLUM='#3a2a86',INK='#241a4d',PINK='#ff4d9d',TEAL='#37d6ff',GOLD='#ffc83d',STEEL='#c9ced8';
const H=4.8,DOOR=3.6;

// Where each building stands on the circuit: its own plan (drawn facing +z round a home spot) set down somewhere and
// turned, so the deck runs through its front hall from one side wall to the other.
const Q=Math.PI/2;
export const SITES={cafe:{from:[-8,-49],to:[-27,-57.9],ry:0,w:10,d:11},wardrobe:{from:[-20,-49],to:[-5,-57.9],ry:0,w:13,d:11},
  props:{from:[8,-49],to:[65.9,-28],ry:-Q,w:12,d:11},games:{from:[23,-49],to:[62.3,13],ry:-Q,w:14,d:11},
  screening:{from:[-36,-49],to:[14,59.9],ry:Q*2,w:15,d:11},post:{from:[39,-49],to:[-24,59.9],ry:Q*2,w:13,d:11},
  shop:{from:[-20,31.5],to:[-61.1,-18],ry:-Q,w:12,d:9}};
const turned=o=>Math.abs(Math.sin(o.ry))>.5;
export const built=(x,z,m=0)=>z<-57-m||Math.hypot(x-47.5,z-44)<15+m||path.near(x,z,m+.5)||Object.values(SITES).some(o=>Math.abs(x-o.to[0])<(turned(o)?o.d:o.w)/2+1+m&&Math.abs(z-o.to[1])<(turned(o)?o.w:o.d)/2+1+m);
// Builds something in its own plan and sets it down at its site: pieces, solids, places to use and what it watches.
export function site(p,o,build){
  const group=new THREE.Group(),k=kit(),[fx,fz]=o.from,[tx,tz]=o.to,c=Math.round(Math.cos(o.ry)),n=Math.round(Math.sin(o.ry));
  const out=(x,z)=>[tx+(x-fx)*c+(z-fz)*n,tz-(x-fx)*n+(z-fz)*c];
  group.rotation.y=o.ry;group.position.set(tx-(fx*c+fz*n),0,tz-(-fx*n+fz*c));p.group.add(group);
  const feet=new THREE.Vector3(),local={group,k,
    solid(x,y,z,w,h,d,step,opts){const[X,Z]=out(x,z);return p.solid(X,y,Z,n?d:w,h,n?w:d,step,opts)},
    uses:{push:u=>{const[x,z]=out(u.x,u.z);p.uses.push({...u,x,z})}},
    ticks:{push:fn=>p.ticks.push((t,dt)=>{const world=shared.feet.value,dx=world.x-tx,dz=world.z-tz;shared.feet.value=feet.set(fx+dx*c-dz*n,world.y,fz+dx*n+dz*c);fn(t,dt);shared.feet.value=world})}};
  build(local);k.finish(group);
  if(local.screens)p.screens=local.screens;if(local.quiet)p.quiet=local.quiet;
}

function lamp(p,x,y,z,color=PINK){
  const q=p.k;q.with({rough:.3,metal:.6}).cyl('#2b2f3a',.015,.015,.8,x,y+.5,z);q.cone(color,.42,.38,x,y,z);
  const bulb=new THREE.Mesh(new THREE.SphereGeometry(.13,18,14),new THREE.MeshBasicMaterial({color:'#fff2cf',toneMapped:false}));bulb.position.set(x,y-.18,z);p.group.add(bulb);
}
function board(p,text,color,x,y,z,w=5,h=.9){const s=sign(w,h,110);s.position.set(x,y,z);s.userData.write([text],color);p.group.add(s);return s}

// The roof every building shares with the Storyline works at the top of the street: a woven shell that rolls like a
// wave, lit along both lips, with domed tanks, banded chimneys and pipework standing behind it.
function works(lid,w,d,color,trim,style){
  const W=w+1.2,D=d+1,turns=1+style%3*.5,at=(u,v,up=0)=>new THREE.Vector3((u-.5)*W,H+.55+.42*Math.sin(u*Math.PI*2*turns+style)+1.05*Math.sin(v*Math.PI)+up,(v-.5)*D);
  const line=(pts,r,seg=24)=>new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts),seg,r,7);
  const span=(fn,n=16)=>Array.from({length:n+1},(_,i)=>fn(i/n));
  const add=(list,mat,shadow=true)=>{const m=new THREE.Mesh(mergeGeometries(list),mat);list.forEach(g=>g.dispose());m.castShadow=m.receiveShadow=shadow;lid.add(m)};
  const skin=new THREE.PlaneGeometry(1,1,48,20),P=skin.attributes.position;for(let i=0;i<P.count;i++){const v=at(P.getX(i)+.5,.5-P.getY(i));P.setXYZ(i,v.x,v.y,v.z)}skin.computeVertexNormals();
  const dark=surface({tex:'roof',rough:.5,metal:.25,colour:new THREE.Color(color).multiplyScalar(.55)});dark.side=THREE.DoubleSide;add([skin],dark);
  const ribs=[],n=Math.round(W/.75);for(let i=0;i<=n;i++)ribs.push(line(span(v=>at(i/n,v,.07)),.055));
  const m=Math.round(n/2);for(let i=-3;i<m;i++)for(const s of[1,-1]){const pts=span(v=>[(i+v*3)/m,v],12).filter(([u])=>u>=0&&u<=1);if(pts.length>2)ribs.push(line(pts.map(([u,v])=>at(s>0?u:1-u,v,.11)),.04,16))}
  add(ribs,surface({tex:'metal',rough:.35,metal:.55,colour:new THREE.Color('#efe6da')}));
  const glow=c=>new THREE.MeshBasicMaterial({color:c,toneMapped:false});
  add([line(span(u=>at(u,1,.05),40),.1,60)],glow(PINK),false);add([line(span(u=>at(u,0,.05),40),.1,60)],glow(TEAL),false);
  lid.add(piece(k=>{
    // Posts holding the shell, and the sign's own frame.
    k.with({tex:'metal',rough:.4,metal:.7});for(const s of[-1,1]){k.cyl('#c9ced8',.09,.09,1.2,s*(W/2-.5),H+.5,D/2-.6);k.cyl('#c9ced8',.07,.07,2.3,s*Math.min(w-2,8)*.42,H+1.3,d/2+.5);k.cyl('#c9ced8',.07,.07,2.3,s*(W/2-.5),H+.6,-D/2+.6)}
    for(const u of[-1,1]){const tx=u*(w/2-1.7),tz=-D/2-.15,h=H+2.6+(u>0?style%2:1-style%2)*.9;
      k.with({tex:'paint',rough:.3,metal:.45}).cyl('#e9dccb',1,1,h,tx,h/2,tz);k.ball(color,1.02,tx,h,tz,1,.75,1);k.with({tex:'metal',metal:.8,rough:.3});for(const y of[1.2,h*.55,h-.35])k.ring(trim,1.04,.07,tx,y,tz);k.ring(TEAL,1.06,.045,tx,h-.12,tz,Math.PI/2,0,true);k.cyl('#c9ced8',.05,.05,.9,tx,h+1.1,tz);k.ball('#ff4d4d',.1,tx,h+1.6,tz,1,1,1,true)}
    for(let i=0;i<3;i++){const cx=(i-1)*.95,h=H+3.5+(i===1?.9:0),cz=-D/2-.35;k.with({tex:'concrete',rough:.5}).cyl('#f1e7dc',.27,.34,h,cx,h/2,cz);for(const y of[h-.35,h-1])k.cyl(PINK,.3,.3,.3,cx,y,cz);k.ring('#2b2f3a',.28,.05,cx,h,cz)}
    // Pipes along the back with their flanges.
    k.with({tex:'metal',rough:.35,metal:.8});for(const[y,c]of[[1.4,'#ff7a1a'],[2.1,'#c9ced8'],[2.8,TEAL]]){k.cyl(c,.14,.14,w-2.6,0,y,-D/2+.2,0,Math.PI/2);for(let q=-w/2+2;q<w/2-1.6;q+=1.7)k.cyl('#6b7280',.2,.2,.14,q,y,-D/2+.2,0,Math.PI/2)}}));
}
// One building: walls, floor, doorway, windows, a roof of its own and its name over the door.
function house(p,{x,z,w,d=11,name,wall,trim,roof,floor='#b9875a',style=0,lane=3.9}){
  const q=p.k,x0=x-w/2,x1=x+w/2,z0=z-d/2,z1=z+d/2,side=(w-DOOR)/2;
  const solidWall=(cx,cz,ww,dd)=>{q.with({tex:'brick',rough:.85}).box(wall,ww,H,dd,cx,H/2,cz,0,.06);q.with({tex:'plank',rough:.55}).box(trim,ww+.1,1,dd+.1,cx,.5,cz,0,.04);q.with({rough:.5}).box(CREAM,ww+.16,.22,dd+.16,cx,H,cz,0,.06);p.solid(cx,0,cz,ww,H,dd,false)};
  solidWall(x,z0,w,.35);
  // Each side wall stops for the deck: a wall behind, a post at the front and a lit frame over the opening.
  const a=z+lane-1.9,b=z+lane+1.65;
  for(const[i,sx]of[x0,x1].entries()){solidWall(sx,(z0+a)/2,.35,a-z0);if(z1-b>.05)solidWall(sx,(b+z1)/2,.35,z1-b);
    q.with({tex:'brick',rough:.85}).box(wall,.35,H-3.6,b-a,sx,(H+3.6)/2,(a+b)/2,0,.05);q.with({rough:.3,metal:.6});for(const e of[a,b])q.box(trim,.55,3.6,.22,sx,1.8,e,0,.07);q.box(i?TEAL:PINK,.6,.12,b-a,sx,3.62,(a+b)/2,0,.04)}
  for(const s of[-1,1]){const cx=x+s*(DOOR/2+side/2);q.with({tex:'brick',rough:.85}).box(wall,side,1.05,.35,cx,.52,z1,0,.06);q.with({tex:'plank',rough:.4}).box(CREAM,side+.1,.12,.6,cx,1.1,z1,0,.03);p.solid(cx,0,z1,side,H,.35,false);
    q.box(trim,.3,H,.5,x+s*DOOR/2,H/2,z1,0,.06);q.box(trim,.3,H,.5,s<0?x0:x1,H/2,z1,0,.06);
    // Flower boxes under the glass.
    q.box(trim,side-.7,.28,.4,cx,.86,z1+.35,0,.08);for(let i=0;i<5;i++)q.ball([PINK,GOLD,'#fff'][i%3],.17,cx-(side-1.2)/2+i*(side-1.2)/4,1.08,z1+.35,1,1,1,false,8);
    // Side windows with light behind them.
    for(const u of[-d*.22]){const sx=s<0?x0:x1;q.box(CREAM,.16,1.6,1.9,sx+s*.18,2.8,z+u,0,.06);q.flat('#ffe9a0',.06,1.3,1.6,sx+s*.27,2.8,z+u,0,true)}}
  q.with({tex:'plank',rough:.45}).box(floor,w,.08,d,x,.03,z,0,.01);q.with({tex:'brick',rough:.8}).box('#d9b98c',DOOR+.6,.1,2.6,x,.015,z1+1.4,0,.04);
  const lid=new THREE.Group();
  lid.add(piece(k=>{k.with({tex:'brick',rough:.85}).box(wall,w,1,.4,0,H-.2,d/2,0,.08);k.with({rough:.4});const n=Math.round(w/1.1);for(let i=0;i<n;i++)k.box(i%2?'#fff':roof,w/n,.14,1.5,-w/2+w/n/2+i*w/n,H-.85,d/2+.6,0,.04,.4);}));
  works(lid,w,d,roof,trim,style);
  lid.position.set(x,0,z);lid.add(board(p,name,roof,0,H+2.25,d/2+.55,Math.min(w-2,8),1.15));p.group.add(lid);
  for(const s of[-1,1])lamp(p,x+s*w*.24,H-.9,z,roof);
  p.ticks.push(()=>{const f=shared.feet.value;lid.visible=!(f.x>x0-.6&&f.x<x1+.6&&f.z>z0-.6&&f.z<z1+3.4&&f.y<H)});
  return{x,z,w,d,x0,x1,z0,z1};
}

// ---- inside each one ----
// Three tall screens showing the newest finished videos, with rows of velvet seats facing them.
function screening(p){
  const b=house(p,{x:-36,z:-49,w:15,name:'SCREENING ROOM',wall:'#5b2a55',trim:'#2a1740',roof:PINK,floor:'#6e4a36',style:4}),q=p.k;
  const screens=[-3.9,0,3.9].map((ox,i)=>{q.with({rough:.3,metal:.4}).box('#0f0b1f',2.35,3.9,.2,b.x+ox,2.35,b.z0+.35,0,.08);
    const m=new THREE.Mesh(new THREE.PlaneGeometry(2.1,3.65),new THREE.MeshBasicMaterial({color:'#171036',toneMapped:false}));m.position.set(b.x+ox,2.35,b.z0+.47);p.group.add(m);
    const empty=board(p,i?'Coming soon':'No video yet',TEAL,b.x+ox,2.35,b.z0+.49,1.9,.6);return{m,empty,id:0,video:null}});
  q.with({tex:'knit',rough:1});for(const s of[-1,1])for(let i=0;i<4;i++)q.cyl(i%2?'#a51f45':'#c22a55',.22,.22,4.2,b.x+s*(b.w/2-.55-i*.3),2.3,b.z0+.5);q.box('#c22a55',b.w-.6,.6,.35,b.x,4.45,b.z0+.5,0,.15);
  q.box(PLUM,2,.03,8,b.x,.085,b.z,0,.01);
  for(const[r,zz]of[[0,-.2],[1,1.4]])for(const ox of[-4.8,-3.3,-1.9,1.9,3.3,4.8]){const cx=b.x+ox,cz=b.z+zz;q.with({tex:'knit',rough:1}).box('#c22a55',1.05,.3,.9,cx,.55,cz,0,.14);q.box('#a51f45',1.05,1.05,.26,cx,1.05,cz+.52,0,.14);q.with({rough:.3,metal:.7});for(const s of[-1,1])q.box('#2b2f3a',.12,.62,.85,cx+s*.58,.4,cz+.1,0,.04)}
  for(const s of[-1,1])p.solid(b.x+s*3.35,0,b.z+.6,4.1,1.1,2.4,false);
  p.uses.push({kind:'film',x:b.x,z:b.z0+2.4,r:2.2,say:'Open the newest video',color:PINK});
  // Called with the real finished videos, newest first.
  p.screens=ids=>screens.forEach((s,i)=>{const id=ids[i]||0;if(id===s.id)return;s.id=id;s.video?.pause();s.video=null;s.empty.visible=!id;s.m.material.map=null;s.m.material.color.set('#171036');s.m.material.needsUpdate=true;if(!id)return;
    const v=document.createElement('video');Object.assign(v,{src:'/api/episodes/'+id+'/video',muted:true,loop:true,playsInline:true,preload:'metadata',crossOrigin:'use-credentials'});s.video=v;
    const tex=new THREE.VideoTexture(v);tex.colorSpace=THREE.SRGBColorSpace;v.addEventListener('loadeddata',()=>{s.m.material.map=tex;s.m.material.color.set('#fff');s.m.material.needsUpdate=true},{once:true})});
  p.ticks.push(()=>{const f=shared.feet.value,near=p.group.visible&&Math.hypot(f.x-b.x,f.z-b.z)<16;for(const s of screens)if(s.video){if(near&&s.video.paused)s.video.play().catch(()=>{});else if(!near&&!s.video.paused)s.video.pause()}});
  p.quiet=()=>screens.forEach(s=>s.video?.pause());
}
// Rails of costumes, dress forms and long mirrors.
function wardrobe(p){
  const b=house(p,{x:-20,z:-49,w:13,name:'COSTUME HOUSE',wall:'#7b6cc4',trim:PLUM,roof:'#8f7bff',floor:'#c49a72',style:2}),q=p.k,cols=[PINK,TEAL,GOLD,'#5fd47a','#8f7bff','#ff7a1a','#f4f1ea','#e5484d','#2d4f86'];
  for(const[s,row]of[[-1,0],[1,3]]){const rx=b.x+s*(b.w/2-1);q.with({rough:.25,metal:.9}).cyl(STEEL,.045,.045,7.4,rx,2.35,b.z-.6,Math.PI/2);for(const u of[-1,1])q.cyl(STEEL,.045,.045,2.35,rx,1.17,b.z-.6+u*3.7);
    for(let i=0;i<13;i++){const cz=b.z-3.9+i*.54,c=cols[(i+row)%cols.length],long=(i+row)%4===0;q.with({tex:i%3===1?'denim':'knit',rough:1}).box(c,.8,long?1.6:1,.15,rx,long?1.4:1.7,cz,0,.06);for(const u of[-1,1])q.box(c,.17,.62,.12,rx+u*.47,1.84,cz,0,.05,0,u*.4);q.with({rough:.3,metal:.8}).ring(STEEL,.07,.012,rx,2.3,cz,0,Math.PI/2)}
    p.solid(rx,0,b.z-.6,1.2,2.4,7.6,false)}
  for(let i=0;i<3;i++){const fx=b.x-2.4+i*2.4,fz=b.z0+1.5,c=cols[i*3];q.with({tex:'plank',rough:.4}).cyl(WOOD,.35,.45,.12,fx,.06,fz);q.cyl(WOOD,.05,.05,1,fx,.55,fz);q.with({tex:'knit',rough:1}).cyl(c,.28,.42,1,fx,1.5,fz);q.ball(c,.36,fx,2,fz,1.15,.7,.8);q.with({tex:'plank'}).ball('#c49a72',.18,fx,2.45,fz);q.with({rough:.35}).cyl(INK,.28,.3,.3,fx,2.72,fz);q.cyl(INK,.44,.44,.05,fx,2.58,fz);p.solid(fx,0,fz,.9,2.4,.9,false)}
  for(const s of[-1,1]){q.with({tex:'plank',rough:.4}).box(GOLD,1.5,3,.14,b.x+s*4.1,1.6,b.z0+.5,0,.08);q.with({rough:.02,metal:1}).box('#dfe8f5',1.22,2.72,.16,b.x+s*4.1,1.6,b.z0+.52,0,.01)}
  q.with({tex:'knit',rough:1}).box(PINK,3.2,.03,3.2,b.x,.085,b.z+.4,0,.01);q.box('#a51f45',2.6,.42,.9,b.x,.32,b.z+1.4,0,.18);p.solid(b.x,0,b.z+1.4,2.6,.55,.9);
}
// Somewhere for the cast to sit down.
function cafe(p){
  const b=house(p,{x:-8,z:-49,w:10,name:'THE TAKE FIVE CAFE',wall:'#d08a5a',trim:'#5a3a2a',roof:'#5fd47a',floor:'#d9b98c',style:3}),q=p.k;
  q.with({tex:'plank',rough:.4}).box(WOOD,6,1.1,.9,b.x,.55,b.z0+2,0,.1);q.with({tex:'tile',rough:.25}).box(CREAM,6.3,.12,1.15,b.x,1.17,b.z0+2,0,.04);p.solid(b.x,0,b.z0+2,6.2,1.2,1,false);
  for(const[n,ox,h]of[['cake',-2.2,.5],['teaset',-.7,.4],['croissant',.8,.24],['pancakes',2.2,.4]])q.prop(n,b.x+ox,1.23,b.z0+2,{h});
  q.with({rough:.3,metal:.7}).box('#c22a55',1.4,.9,.6,b.x-2.5,2.1,b.z0+.55,0,.12);for(const s of[-1,1])q.cyl(STEEL,.07,.07,.35,b.x-2.5+s*.3,1.6,b.z0+.75);
  q.with({tex:'plank',rough:.5}).box(WOOD,4.4,.1,.5,b.x+1.4,2.5,b.z0+.45,0,.02);for(let i=0;i<8;i++){q.with({rough:.25}).cyl([PINK,TEAL,GOLD,'#fff'][i%4],.14,.11,.28,b.x-.5+i*.52,2.72,b.z0+.45)}
  for(const[ox,oz]of[[-2.8,.5],[2.8,.5],[-2.6,7.4],[2.6,7.4]]){const tx=b.x+ox,tz=b.z+oz;q.with({tex:'tile',rough:.2}).cyl(CREAM,.75,.75,.08,tx,1,tz);q.with({rough:.3,metal:.8}).cyl('#2b2f3a',.07,.07,1,tx,.5,tz);q.cyl('#2b2f3a',.4,.45,.08,tx,.08,tz);q.with({rough:.3}).cyl('#fff',.11,.09,.18,tx+.2,1.13,tz);
    for(const s of[-1,1]){q.with({tex:'knit',rough:1}).cyl('#c22a55',.32,.32,.14,tx+s*1.05,.62,tz);q.with({rough:.3,metal:.8}).cyl('#2b2f3a',.05,.05,.55,tx+s*1.05,.3,tz)}p.solid(tx,0,tz,1.4,1.05,1.4,false)}
}
// The prop store: tall racking full of scanned things.
function props(p){
  const b=house(p,{x:8,z:-49,w:12,name:'PROP STORE',wall:'#6a7f9e',trim:'#33435c',roof:GOLD,floor:'#9a8a78',style:1}),q=p.k;
  const things=['alarm','megaphone','teaset','projector','pot','treasure','crate2','barrel','mug','lemon','apple','cake'];
  const rack=(cx,cz,len,alongX,from)=>{const W=alongX?len:1,D=alongX?1:len;q.with({rough:.35,metal:.7});for(const a of[-1,0,1])for(const s of[-1,1])q.box('#ff7a1a',.1,3.6,.1,cx+(alongX?a*len/2.05:s*.45),1.8,cz+(alongX?s*.45:a*len/2.05),0,.02);
    for(let r=0;r<3;r++){q.with({tex:'plank',rough:.55}).box(WOOD,W,.08,D,cx,.5+r*1.25,cz,0,.02);for(let i=0;i<Math.floor(len/1.15);i++){const o=-len/2+.75+i*1.15;q.prop(things[(from+r*5+i)%things.length],cx+(alongX?o:0),.55+r*1.25,cz+(alongX?0:o),{r:.75,ry:i})}}p.solid(cx,0,cz,W,3.6,D,false)};
  rack(b.x,b.z0+1,10,true,0);rack(b.x0+1,b.z-1,4.6,false,3);rack(b.x1-1,b.z-1,4.6,false,7);
  q.prop('cinecam',b.x-1.6,0,b.z+.4,{h:2.1,ry:2.4});p.solid(b.x-1.6,0,b.z+.4,1,2,1,false);q.prop('crate',b.x+1.8,0,b.z-.6,{h:1.2,ry:.5});p.solid(b.x+1.8,0,b.z-.6,1.2,1.2,1.2);q.prop('floodlights',b.x+2.4,0,b.z+.8,{h:2.6,ry:-2.4,part:0});p.solid(b.x+2.4,0,b.z+.8,1,2.4,1,false);
}
// Arcade cabinets, and the ring race starts from the desk.
function games(p){
  const b=house(p,{x:23,z:-49,w:14,name:'GAMES HALL',wall:'#2d2466',trim:'#1a1440',roof:TEAL,floor:'#3a2f6e',style:0}),q=p.k,glow=[PINK,TEAL,GOLD,'#5fd47a','#b085ff'];
  for(let i=0;i<5;i++){const cx=b.x-5+i*2.5,cz=b.z0+1,c=glow[i];q.with({rough:.3,metal:.3}).box('#15102e',1.5,2.7,1,cx,1.35,cz,0,.14);q.flat(c,.07,2.5,.06,cx-.72,1.35,cz+.5,0,true);q.flat(c,.07,2.5,.06,cx+.72,1.35,cz+.5,0,true);q.flat('#0d2b45',1.15,.85,.05,cx,1.9,cz+.52,0,true);for(let k=0;k<9;k++)q.flat(glow[(i+k)%5],.12,.1,.02,cx-.42+(k%3)*.42,1.65+Math.floor(k/3)*.24,cz+.56,0,true);
    q.with({rough:.3,metal:.4}).box(c,1.4,.14,.6,cx,1.25,cz+.65,0,.04);q.cyl(STEEL,.04,.04,.26,cx-.3,1.43,cz+.72);q.ball('#e5484d',.1,cx-.3,1.6,cz+.72);for(const s of[0,.25])q.cyl('#fff',.07,.07,.08,cx+.2+s,1.34,cz+.72);q.flat(c,1.3,.32,.06,cx,2.5,cz+.52,0,true);p.solid(cx,0,cz+.2,1.6,2.7,1.5,false)}
  const desk=b.z+1.2;q.with({tex:'plank',rough:.4}).box(WOOD,3,1,.9,b.x-3.8,.5,desk,0,.1);q.with({tex:'tile',rough:.2}).box(CREAM,3.2,.1,1.05,b.x-3.8,1.05,desk,0,.03);p.solid(b.x-3.8,0,desk,3.1,1.1,1,false);board(p,'RING RACE',GOLD,b.x-3.8,2.4,desk,2.6,.7);
  p.uses.push({kind:'race',x:b.x-3.8,z:desk+.9,r:1.9,say:'Start the ring race',color:GOLD});
  q.with({tex:'grass',rough:.9}).box('#2f8f5a',3.6,.14,2.1,b.x+3.4,1.05,b.z+1,0,.05);q.with({tex:'plank',rough:.4}).box(WOOD,3.9,.3,2.4,b.x+3.4,.86,b.z+1,0,.08);for(const s of[-1,1])for(const u of[-1,1])q.box(WOOD,.2,.75,.2,b.x+3.4+s*1.7,.37,b.z+1+u*.95,0,.05);q.flat('#fff',.05,.02,2,b.x+3.4,1.13,b.z+1);for(let i=0;i<6;i++)q.with({rough:.15}).ball(glow[i%5],.13,b.x+2.4+(i%3)*.5+i*.16,1.25,b.z+.6+(i%2)*.7);p.solid(b.x+3.4,0,b.z+1,3.9,1.2,2.4,false);
}
// Where finished videos are parcelled up with their cover and caption.
function post(p){
  const b=house(p,{x:39,z:-49,w:13,name:'POST HOUSE',wall:'#b9675a',trim:'#7a2f2f',roof:'#ff7a1a',floor:'#c49a72',style:2}),q=p.k,R=i=>(Math.sin(i*12.9898)*43758.5453%1+1)%1;
  q.with({tex:'plank',rough:.5}).box(WOOD,9,3.4,.5,b.x,1.9,b.z0+.45,0,.06);
  for(let r=0;r<4;r++)for(let i=0;i<10;i++){const cx=b.x-4.05+i*.9,cy=.65+r*.82;q.with({rough:.9}).box('#2a1740',.76,.66,.1,cx,cy,b.z0+.72,0,.03);if(R(r*11+i)>.35)q.with({tex:'crumb',rough:1}).box(['#c9a15c','#d9b98c','#b9875a'][(r+i)%3],.6,.2+R(i+r*7)*.3,.42,cx,cy-.18,b.z0+.8,R(i)*.3-.15,.05)}
  p.solid(b.x,0,b.z0+.5,9,3.6,.7,false);
  q.with({tex:'plank',rough:.4}).box(WOOD,4.6,1.05,1,b.x,.53,b.z0+3,0,.1);q.with({tex:'tile',rough:.25}).box(CREAM,4.9,.12,1.2,b.x,1.12,b.z0+3,0,.04);p.solid(b.x,0,b.z0+3,4.8,1.15,1.1,false);
  q.with({rough:.3,metal:.6}).box('#2b2f3a',.9,.12,.6,b.x-1.3,1.24,b.z0+3,0,.04);q.box(STEEL,.6,.06,.4,b.x-1.3,1.33,b.z0+3,0,.01);q.with({tex:'crumb',rough:1}).box('#c9a15c',.9,.55,.7,b.x+.6,1.46,b.z0+3,.2,.06);q.with({rough:.5}).box(PINK,.92,.57,.14,b.x+.6,1.46,b.z0+3,.2,.02);
  for(const[ox,oz,s]of[[-4.8,.6,1.1],[-4.2,-1.2,.8],[4.8,.2,1.3],[4.4,-1.4,.9],[4.9,1.4,.7]]){q.with({tex:'crumb',rough:1}).box('#b9875a',s,s,s,b.x+ox,s/2+.05,b.z+oz,ox,.08);q.with({rough:.5}).box(TEAL,s+.02,.12,s+.02,b.x+ox,s/2+.05,b.z+oz,ox,.01);p.solid(b.x+ox,0,b.z+oz,s,s,s)}
  p.uses.push({kind:'film',x:b.x,z:b.z0+4.6,r:2,say:'Open the newest video and its post kit',color:'#ff7a1a'});
}

export function buildTown(p){
  buildHQ(p);
  const rooms={screening,wardrobe,cafe,props,games,post};
  for(const[name,build]of Object.entries(rooms))site(p,SITES[name],build);
  buildTrack(p,(x,z)=>!Object.values(SITES).some(o=>Math.abs(x-o.to[0])<(turned(o)?o.d:o.w)/2+.7&&Math.abs(z-o.to[1])<(turned(o)?o.w:o.d)/2+.7));
  // One warm light that moves to whichever building you are in: a light in every room would slow the whole town.
  const warm=new THREE.PointLight('#ffd9a0',0,16,1.6);p.group.add(warm);
  p.ticks.push(()=>{const f=shared.feet.value;let best=null,bd=9;for(const o of Object.values(SITES)){const d=Math.hypot(f.x-o.to[0],f.z-o.to[1]);if(d<bd){bd=d;best=o}}warm.intensity=best?16:0;if(best)warm.position.set(best.to[0],H-1,best.to[1])});
  // Where the cast spend their time when you are out in town: one in each building.
  p.residents=[{x:14,z:62.5,ry:Math.PI},{x:-5,z:-58.4,ry:0},{x:-29.8,z:-55.5,ry:.6},{x:67.5,z:-28,ry:-Q},{x:64.5,z:10,ry:-Q},{x:-22,z:61.5,ry:Math.PI}];
}
