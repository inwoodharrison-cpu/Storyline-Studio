// The town: a high street of buildings you can walk or ride into, the roads that join everything, and what is inside
// each one. Doors face +z (towards the plaza). A roof lifts off while you are inside, so you can see the room.
import * as THREE from 'three';
import {piece,shared} from './walkKit.js';
import {sign} from './walkWorld.js';

const WOOD='#8a5a34',CREAM='#fff1d6',PLUM='#3a2a86',INK='#241a4d',PINK='#ff4d9d',TEAL='#37d6ff',GOLD='#ffc83d',STEEL='#c9ced8';
const H=4.8,DOOR=3.6,STREET=-37,AVENUE=54;

// True where a road or building stands, so nothing is planted there.
export const built=(x,z,m=0)=>(Math.abs(z-STREET)<6+m&&Math.abs(x)<58)||(z<-40&&z>-57-m&&Math.abs(x)<47+m)||(Math.abs(Math.abs(x)-AVENUE)<3.5+m&&z>-41&&z<32)||(Math.abs(x)<3+m&&z<-8&&z>STREET);

function lamp(p,x,y,z,color=PINK){
  const q=p.k;q.with({rough:.3,metal:.6}).cyl('#2b2f3a',.015,.015,.8,x,y+.5,z);q.cone(color,.42,.38,x,y,z);
  const bulb=new THREE.Mesh(new THREE.SphereGeometry(.13,18,14),new THREE.MeshBasicMaterial({color:'#fff2cf',toneMapped:false}));bulb.position.set(x,y-.18,z);p.group.add(bulb);
}
function board(p,text,color,x,y,z,w=5,h=.9){const s=sign(w,h,110);s.position.set(x,y,z);s.userData.write([text],color);p.group.add(s);return s}

// One building: walls, floor, doorway, windows, a roof of its own and its name over the door.
function house(p,{x,z,w,d=11,name,wall,trim,roof,floor='#b9875a',style=0}){
  const q=p.k,x0=x-w/2,x1=x+w/2,z0=z-d/2,z1=z+d/2,side=(w-DOOR)/2;
  const solidWall=(cx,cz,ww,dd)=>{q.with({tex:'brick',rough:.85}).box(wall,ww,H,dd,cx,H/2,cz,0,.06);q.with({tex:'plank',rough:.55}).box(trim,ww+.1,1,dd+.1,cx,.5,cz,0,.04);q.with({rough:.5}).box(CREAM,ww+.16,.22,dd+.16,cx,H,cz,0,.06);p.solid(cx,0,cz,ww,H,dd,false)};
  solidWall(x,z0,w,.35);solidWall(x0,z,.35,d);solidWall(x1,z,.35,d);
  for(const s of[-1,1]){const cx=x+s*(DOOR/2+side/2);q.with({tex:'brick',rough:.85}).box(wall,side,1.05,.35,cx,.52,z1,0,.06);q.with({tex:'plank',rough:.4}).box(CREAM,side+.1,.12,.6,cx,1.1,z1,0,.03);p.solid(cx,0,z1,side,H,.35,false);
    q.box(trim,.3,H,.5,x+s*DOOR/2,H/2,z1,0,.06);q.box(trim,.3,H,.5,s<0?x0:x1,H/2,z1,0,.06);
    // Flower boxes under the glass.
    q.box(trim,side-.7,.28,.4,cx,.86,z1+.35,0,.08);for(let i=0;i<5;i++)q.ball([PINK,GOLD,'#fff'][i%3],.17,cx-(side-1.2)/2+i*(side-1.2)/4,1.08,z1+.35,1,1,1,false,8);
    // Side windows with light behind them.
    for(const u of[-d*.22,d*.22]){const sx=s<0?x0:x1;q.box(CREAM,.16,1.6,1.9,sx+s*.18,2.8,z+u,0,.06);q.flat('#ffe9a0',.06,1.3,1.6,sx+s*.27,2.8,z+u,0,true)}}
  q.with({tex:'plank',rough:.45}).box(floor,w,.08,d,x,.03,z,0,.01);q.with({tex:'brick',rough:.8}).box('#d9b98c',DOOR+.6,.1,2.6,x,.015,z1+1.4,0,.04);
  const lid=new THREE.Group();
  lid.add(piece(k=>{k.with({tex:'brick',rough:.85}).box(wall,w,1,.4,0,H-.2,d/2,0,.08);k.with({rough:.4});const n=Math.round(w/1.1);for(let i=0;i<n;i++)k.box(i%2?'#fff':roof,w/n,.14,1.5,-w/2+w/n/2+i*w/n,H-.85,d/2+.6,0,.04,.4);
    if(style===0){k.box(CREAM,w+.6,.5,d+.6,0,H+.4,0,0,.14);k.with({tex:'plank',rough:.8}).cyl('#b9875a',1.2,1.2,1.9,w*.25,H+2,-2);k.cone(roof,1.45,1,w*.25,H+3.45,-2);for(const s of[-1,1])k.cyl(PLUM,.09,.09,1,w*.25+s*.8,H+.9,-2)}
    else if(style===1){for(let i=0;i<4;i++)k.box(i%2?roof:CREAM,w+.5-i*1.6,.45,d+.5-i*1.4,0,H+.4+i*.42,0,0,.12)}
    else if(style===2){k.box(roof,w+.5,.4,d+.5,0,H+.35,0,0,.12);for(let u=-2;u<=2;u++)k.box(CREAM,w/7,.9,.6,u*w/5.2,H+1,d/2,0,.22)}
    else if(style===3){k.with({tex:'crumb',rough:.9});for(let i=0;i<4;i++)k.box(i%2?trim:roof,w+.9-i*.5,.45,d+.9-i*2.6,0,H+.38+i*.42,0,0,.12);k.with({tex:'brick'}).box('#c96f4a',.9,2,.9,-w*.3,H+1.9,-2,0,.08)}
    else{k.box(CREAM,w+.6,.5,d+.6,0,H+.4,0,0,.14);k.with({rough:.25,metal:.4}).ball(roof,2.6,0,H+.5,-1,1.4,.8,1);k.cyl(GOLD,.06,.1,1.4,0,H+3,-1);k.ball(GOLD,.22,0,H+3.75,-1)}}));
  lid.position.set(x,0,z);lid.add(board(p,name,roof,0,H+.55,d/2+.42,Math.min(w-2,8),1));p.group.add(lid);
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
  for(const[r,zz]of[[0,.2],[1,2.3]])for(const ox of[-4.8,-3.3,-1.9,1.9,3.3,4.8]){const cx=b.x+ox,cz=b.z+zz;q.with({tex:'knit',rough:1}).box('#c22a55',1.05,.3,.9,cx,.55,cz,0,.14);q.box('#a51f45',1.05,1.05,.26,cx,1.05,cz+.52,0,.14);q.with({rough:.3,metal:.7});for(const s of[-1,1])q.box('#2b2f3a',.12,.62,.85,cx+s*.58,.4,cz+.1,0,.04)}
  for(const s of[-1,1])p.solid(b.x+s*3.35,0,b.z+1.6,4.1,1.1,3,false);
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
  for(const[ox,oz]of[[-2.8,.6],[2.8,.6],[-2.6,3.4],[2.6,3.4]]){const tx=b.x+ox,tz=b.z+oz;q.with({tex:'tile',rough:.2}).cyl(CREAM,.75,.75,.08,tx,1,tz);q.with({rough:.3,metal:.8}).cyl('#2b2f3a',.07,.07,1,tx,.5,tz);q.cyl('#2b2f3a',.4,.45,.08,tx,.08,tz);q.with({rough:.3}).cyl('#fff',.11,.09,.18,tx+.2,1.13,tz);
    for(const s of[-1,1]){q.with({tex:'knit',rough:1}).cyl('#c22a55',.32,.32,.14,tx+s*1.05,.62,tz);q.with({rough:.3,metal:.8}).cyl('#2b2f3a',.05,.05,.55,tx+s*1.05,.3,tz)}p.solid(tx,0,tz,1.4,1.05,1.4,false)}
}
// The prop store: tall racking full of scanned things.
function props(p){
  const b=house(p,{x:8,z:-49,w:12,name:'PROP STORE',wall:'#6a7f9e',trim:'#33435c',roof:GOLD,floor:'#9a8a78',style:1}),q=p.k;
  const things=['alarm','megaphone','teaset','projector','pot','treasure','crate2','barrel','mug','lemon','apple','cake'];
  const rack=(cx,cz,len,alongX,from)=>{const W=alongX?len:1,D=alongX?1:len;q.with({rough:.35,metal:.7});for(const a of[-1,0,1])for(const s of[-1,1])q.box('#ff7a1a',.1,3.6,.1,cx+(alongX?a*len/2.05:s*.45),1.8,cz+(alongX?s*.45:a*len/2.05),0,.02);
    for(let r=0;r<3;r++){q.with({tex:'plank',rough:.55}).box(WOOD,W,.08,D,cx,.5+r*1.25,cz,0,.02);for(let i=0;i<Math.floor(len/1.15);i++){const o=-len/2+.75+i*1.15;q.prop(things[(from+r*5+i)%things.length],cx+(alongX?o:0),.55+r*1.25,cz+(alongX?0:o),{r:.75,ry:i})}}p.solid(cx,0,cz,W,3.6,D,false)};
  rack(b.x,b.z0+1,10,true,0);rack(b.x0+1,b.z+.6,6.4,false,3);rack(b.x1-1,b.z+.6,6.4,false,7);
  q.prop('cinecam',b.x-1.6,0,b.z+.4,{h:2.1,ry:2.4});p.solid(b.x-1.6,0,b.z+.4,1,2,1,false);q.prop('crate',b.x+1.8,0,b.z-.6,{h:1.2,ry:.5});p.solid(b.x+1.8,0,b.z-.6,1.2,1.2,1.2);q.prop('floodlights',b.x+2.4,0,b.z+1.6,{h:2.6,ry:-2.4,part:0});p.solid(b.x+2.4,0,b.z+1.6,1,2.4,1,false);
}
// Arcade cabinets, and the ring race starts from the desk.
function games(p){
  const b=house(p,{x:23,z:-49,w:14,name:'GAMES HALL',wall:'#2d2466',trim:'#1a1440',roof:TEAL,floor:'#3a2f6e',style:0}),q=p.k,glow=[PINK,TEAL,GOLD,'#5fd47a','#b085ff'];
  for(let i=0;i<5;i++){const cx=b.x-5+i*2.5,cz=b.z0+1,c=glow[i];q.with({rough:.3,metal:.3}).box('#15102e',1.5,2.7,1,cx,1.35,cz,0,.14);q.flat(c,.07,2.5,.06,cx-.72,1.35,cz+.5,0,true);q.flat(c,.07,2.5,.06,cx+.72,1.35,cz+.5,0,true);q.flat('#0d2b45',1.15,.85,.05,cx,1.9,cz+.52,0,true);for(let k=0;k<9;k++)q.flat(glow[(i+k)%5],.12,.1,.02,cx-.42+(k%3)*.42,1.65+Math.floor(k/3)*.24,cz+.56,0,true);
    q.with({rough:.3,metal:.4}).box(c,1.4,.14,.6,cx,1.25,cz+.65,0,.04);q.cyl(STEEL,.04,.04,.26,cx-.3,1.43,cz+.72);q.ball('#e5484d',.1,cx-.3,1.6,cz+.72);for(const s of[0,.25])q.cyl('#fff',.07,.07,.08,cx+.2+s,1.34,cz+.72);q.flat(c,1.3,.32,.06,cx,2.5,cz+.52,0,true);p.solid(cx,0,cz+.2,1.6,2.7,1.5,false)}
  const desk=b.z+2.2;q.with({tex:'plank',rough:.4}).box(WOOD,3,1,.9,b.x-3.8,.5,desk,0,.1);q.with({tex:'tile',rough:.2}).box(CREAM,3.2,.1,1.05,b.x-3.8,1.05,desk,0,.03);p.solid(b.x-3.8,0,desk,3.1,1.1,1,false);board(p,'RING RACE',GOLD,b.x-3.8,2.4,desk,2.6,.7);
  p.uses.push({kind:'race',x:b.x-3.8,z:desk+1.4,r:1.9,say:'Start the ring race',color:GOLD});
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
  for(const[ox,oz,s]of[[-4.8,1,1.1],[-4.2,2.4,.8],[4.8,.4,1.3],[4.4,2,.9],[4.9,3.4,.7]]){q.with({tex:'crumb',rough:1}).box('#b9875a',s,s,s,b.x+ox,s/2+.05,b.z+oz,ox,.08);q.with({rough:.5}).box(TEAL,s+.02,.12,s+.02,b.x+ox,s/2+.05,b.z+oz,ox,.01);p.solid(b.x+ox,0,b.z+oz,s,s,s)}
  p.uses.push({kind:'film',x:b.x,z:b.z0+4.6,r:2,say:'Open the newest video and its post kit',color:'#ff7a1a'});
}

// Tarmac with kerbs and markings, joining the plaza, the street and the two avenues.
function roads(p){
  const q=p.k;
  const road=(cx,cz,len,alongX,wide=6)=>{const W=alongX?len:wide,D=alongX?wide:len;q.with({tex:'crumb',rough:1}).box('#5d5f70',W,.09,D,cx,alongX?.022:.026,cz,0,.02);
    for(const s of[-1,1])q.with({tex:'tile',rough:.5}).box('#e6e0d0',alongX?len:.35,.13,alongX?.35:len,cx+(alongX?0:s*wide/2),.03,cz+(alongX?s*wide/2:0),0,.04);
    for(let o=-len/2+2;o<len/2-1;o+=3.4)q.flat('#ffe9a0',alongX?1.6:.14,.02,alongX?.14:1.6,cx+(alongX?o:0),.085,cz+(alongX?0:o))};
  road(0,STREET,114,true,7);for(const s of[-1,1])road(s*AVENUE,-3,70,false);road(0,-21.5,25,false,5);
  q.with({tex:'brick',rough:.8}).box('#d9b98c',92,.1,3,0,.02,-41.8,0,.04);
  const post=(x,z,text,color)=>{q.with({rough:.3,metal:.6}).cyl('#2b2f3a',.09,.12,3.4,x,1.7,z);p.solid(x,0,z,.3,3.4,.3,false);const a=board(p,text,color,x,3.7,z+.02,3.2,.7),r=a.clone();r.rotation.y=Math.PI;r.position.z=z-.02;p.group.add(r)};
  post(4.2,-31.5,'HIGH STREET',PINK);post(-49,-32,'WEST AVENUE',TEAL);post(49,-32,'EAST AVENUE',GOLD);
  for(const x of[-46,-28,-14,14,30,46]){q.prop('streetlamp',x,0,-41.4,{h:4.4});p.solid(x,0,-41.4,.4,3.8,.4,false)}
  for(const s of[-1,1])for(const z of[-22,-4,14]){q.prop('streetlamp',s*(AVENUE+3.6),0,z,{h:4.4,ry:-s*1.57});p.solid(s*(AVENUE+3.6),0,z,.4,3.8,.4,false)}
}

export function buildTown(p){
  roads(p);screening(p);wardrobe(p);cafe(p);props(p);games(p);post(p);
  // One warm light that moves to whichever building you are in: a light in every room would slow the whole town.
  const warm=new THREE.PointLight('#ffd9a0',0,16,1.6);warm.position.set(0,H-1,-49);p.group.add(warm);
  p.ticks.push(()=>{const f=shared.feet.value,near=[-36,-20,-8,8,23,39].reduce((a,x)=>Math.abs(x-f.x)<Math.abs(a-f.x)?x:a),inside=f.z<-42&&f.z>-55&&Math.abs(f.x-near)<8;warm.position.x=near;warm.intensity=inside?16:0});
  // Where the cast spend their time when you are out in town: one in each building.
  p.residents=[{x:-33.5,z:-52,ry:.2},{x:-20,z:-49.5,ry:0},{x:-10.8,z:-46.6,ry:.6},{x:9.5,z:-49,ry:-.4},{x:20,z:-46,ry:.5},{x:42,z:-47,ry:-.5}];
}
