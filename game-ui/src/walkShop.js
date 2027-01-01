// The shop: a building you ride into. Boards on the wall you can buy or switch to, a counter, shelves of things and
// a fitting corner. The roof and the top of the front lift away while you are inside, so you can see the room.
import * as THREE from 'three';
import {piece,shared} from './walkKit.js';
import {sign} from './walkWorld.js';
import {BOARDS,createBoard} from './walkBoard.js';

export const SHOP={x:-20,z:31.5,w:12,d:9};
const WOOD='#8a5a34',CREAM='#fff1d6',PLUM='#3a2a86',PINK='#ff4d9d',TEAL='#37d6ff';

export function buildShop(p){
  const q=p.k,{x,z,w,d}=SHOP,x0=x-w/2,x1=x+w/2,z0=z-d/2,z1=z+d/2,H=4.4,DOOR=3.4,side=(w-DOOR)/2;
  const wall=(cx,cz,ww,dd)=>{q.with({tex:'brick',rough:.85}).box('#c9655a',ww,H,dd,cx,H/2,cz,0,.06);q.with({tex:'plank',rough:.55}).box(WOOD,ww+.1,1,dd+.1,cx,.5,cz,0,.04);p.solid(cx,0,cz,ww,H,dd,false)};
  wall(x,z1,w,.35);
  // The deck runs across the front of the room, so each side wall stops short of it and has a lit frame over the gap.
  for(const[i,sx]of[x0,x1].entries()){const b=z-1.05;wall(sx,(b+z1)/2,.35,z1-b);q.with({tex:'brick',rough:.85}).box('#c9655a',.35,H-3.6,b-z0,sx,(H+3.6)/2,(z0+b)/2,0,.05);q.with({rough:.3,metal:.6}).box(i?TEAL:PINK,.6,.12,b-z0,sx,3.62,(z0+b)/2,0,.04)}
  // The front is low walls and big glass, so you can see in from the street.
  for(const s of[-1,1]){const cx=x+s*(DOOR/2+side/2);q.with({tex:'brick',rough:.85}).box('#c9655a',side,1,.35,cx,.5,z0,0,.06);p.solid(cx,0,z0,side,H,.35,false)}
  q.with({tex:'plank',rough:.5});for(const s of[-1,1]){q.box(PLUM,.28,H,.45,x+s*DOOR/2,H/2,z0,0,.06);q.box(PLUM,.28,H,.45,s<0?x0:x1,H/2,z0,0,.06)}
  // Floor, a rug and the path up to the door.
  q.with({tex:'plank',rough:.45}).box('#b9875a',w,.08,d,x,.03,z,0,.01);q.with({tex:'knit',rough:1}).box(PLUM,5.4,.03,3.6,x,.085,z-.6,0,.01);q.box(PINK,4.8,.02,3,x,.105,z-.6,0,.01);q.with({tex:'brick',rough:.8}).box('#d9b98c',DOOR,.1,3,x,.015,z0-1.5,0,.04);
  // Counter and till.
  q.with({tex:'plank',rough:.4}).box(WOOD,3.6,1.05,.9,x,.53,z1-2,0,.08);q.with({tex:'tile',rough:.25}).box(CREAM,3.9,.12,1.15,x,1.12,z1-2,0,.04);q.with({rough:.3,metal:.6}).box('#2b2f3a',.6,.34,.45,x+1.2,1.35,z1-2,0,.06);q.box(TEAL,.42,.22,.03,x+1.2,1.62,z1-2.12,0,.01);p.solid(x,0,z1-2,3.8,1.15,1,false);
  // Shelves down the side walls, each holding scanned things.
  const things=['alarm','megaphone','teaset','projector','pot','treasure'];
  for(let r=0;r<3;r++){q.with({tex:'plank',rough:.5}).box(WOOD,.6,.09,3.6,x0+.5,1.2+r*.95,z+1.3,0,.02);for(let i=0;i<4;i++){const n=things[(r*4+i)%things.length];q.prop(n,x0+.5,1.25+r*.95,z+i*.85,{r:.55,ry:1.57})}}
  p.solid(x0+.55,0,z+1.3,.8,3.4,3.7,false);
  // The fitting corner: a rail of outfits in real cloth and a standing mirror.
  q.with({rough:.25,metal:.9}).cyl('#c9ced8',.04,.04,3.4,x1-.8,2.25,z+1,Math.PI/2);for(const s of[-1,1]){q.cyl('#c9ced8',.04,.04,2.25,x1-.8,1.12,z+1+s*1.7)}
  ['#ff4d9d','#37d6ff','#ffc83d','#5fd47a','#8f7bff','#ff7a1a','#f4f1ea'].forEach((c,i)=>{const cz=z-.4+i*.47;q.with({tex:i%2?'denim':'knit',rough:1}).box(c,.75,.95,.13,x1-.8,1.62,cz,0,.06);for(const s of[-1,1])q.box(c,.16,.6,.11,x1-.8+s*.44,1.76,cz,0,.05,0,s*.4);q.with({rough:.3,metal:.8}).ring('#c9ced8',.07,.012,x1-.8,2.2,cz,0,Math.PI/2)});
  p.solid(x1-.8,0,z+1,1.1,2.4,3.5,false);
  q.with({tex:'plank',rough:.4}).box(WOOD,1.3,2.5,.12,x1-1.1,1.3,z1-.45,-.5,.05);q.with({rough:.02,metal:1}).box('#dfe8f5',1.05,2.2,.14,x1-1.13,1.33,z1-.5,-.5,.01);
  // Back wall: the boards, each lit, with its price under it.
  const shown=BOARDS.map((skin,i)=>{const b=createBoard({lamp:false});b.dress(skin.key);const bx=x-4.2+i*1.68,by=3.05;b.g.position.set(bx,by,z1-.5);b.g.rotation.x=-Math.PI/2;b.g.scale.setScalar(.82);p.group.add(b.g);
    q.with({rough:.3,metal:.4}).box(PLUM,.9,.09,.2,bx,1.93,z1-.3,0,.03);const tag=sign(1.45,.46,130);tag.position.set(bx,1.62,z1-.22);tag.rotation.y=Math.PI;tag.userData.write([skin.title+(skin.cost?'  '+skin.cost:'')],skin.glow);p.group.add(tag);
    p.uses.push({kind:'board',key:skin.key,x:bx,z:z1-.9,r:.95,say:skin.title+(skin.cost?', '+skin.cost+' coins':''),color:skin.glow});return b});
  p.uses.push({kind:'shop',x:x,z:z1-3.1,r:1.7,say:'Talk to the counter',color:PINK});
  // Lamps that hang over the room.
  for(const[lx,lz]of[[-3,-.5],[3,-.5]]){q.with({rough:.3,metal:.6}).cyl('#2b2f3a',.015,.015,.9,x+lx,H-.45,z+lz);q.cone(PINK,.45,.4,x+lx,H-1,z+lz);const bulb=new THREE.Mesh(new THREE.SphereGeometry(.13,18,14),new THREE.MeshBasicMaterial({color:'#fff2cf',toneMapped:false}));bulb.position.set(x+lx,H-1.18,z+lz);const l=new THREE.PointLight('#ffd9a0',9,9,1.8);l.position.copy(bulb.position);p.group.add(bulb,l)}
  // Roof and shop sign come off while you are inside.
  const lid=new THREE.Group(),top=piece(k=>{k.with({tex:'crumb',rough:.9});for(let i=0;i<3;i++)k.box(i%2?'#7a3f8f':'#8f4fa3',w+1.1-i*.9,.4,d+1.1-i*.9,0,H+.18+i*.36,0,0,.1);k.with({rough:.4});for(let i=0;i<12;i++)k.box(i%2?'#fff':PINK,w/12,.14,1.5,-w/2+w/24+i*w/12,3.55,-d/2-.55,0,.04,-.4);k.with({tex:'brick',rough:.85}).box('#c9655a',w,.9,.35,0,3.95,-d/2,0,.06)});
  top.position.set(x,0,z);const name=sign(6.4,1,120);name.position.set(x,4.75,z0-.4);name.rotation.y=Math.PI;name.userData.write(['STORYLINE SUPPLY'],PINK);lid.add(top,name);p.group.add(lid);
  p.ticks.push(t=>{const f=shared.feet.value;lid.visible=!(f.x>x0-.6&&f.x<x1+.6&&f.z>z0-3.2&&f.z<z1+.6&&f.y<H);shown.forEach((b,i)=>{b.flip.rotation.z=Math.sin(t*.8+i)*.22;b.glow(t,.15)})});
}
