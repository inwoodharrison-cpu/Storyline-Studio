import {cloth} from './walkCloth.js';
// The walk-around factory: a hall big enough to explore, one place for every stop on the real line.
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {makeToy} from './walkToys.js';
import {atmosphere,rimLight} from './walkGfx.js';
import {dissolve,kit,prepare,surface} from './walkKit.js';
import {loadProps} from './walkAssets.js';

// The chunky face used on every board. Signs drawn before it arrives are drawn again.
export const signFont=()=>document.fonts.load('820 40px "Mona Sans Variable"').catch(()=>{});

export const HALL={x:34,z:24};
// Where each stop stands, in the order the work goes. face is the way its front looks.
export const PLACES=[[-22,-14,1],[-7.5,-14,1],[7.5,-14,1],[22,-14,1],[22,9,-1],[7.5,9,-1],[-7.5,9,-1],[-22,9,-1]];
export const NORTH_BELT=-19.6,SOUTH_BELT=14.6,EAST_BELT=29.5;

const V=(x,y,z)=>new THREE.Vector3(x,y,z);
// Everything that never moves is gathered by colour and drawn in one go per colour.
function builder(){
  const buckets=new Map(),m=new THREE.Matrix4(),q=new THREE.Quaternion(),e=new THREE.Euler();
  let base=new THREE.Matrix4();
  const put=(geo,color,x,y,z,rx=0,ry=0,rz=0,sx=1,sy=1,sz=1,glow=false)=>{
    const g=geo.index?geo.toNonIndexed():geo.clone();g.deleteAttribute('uv');
    g.applyMatrix4(m.compose(V(x,y,z),q.setFromEuler(e.set(rx,ry,rz)),V(sx,sy,sz)));g.applyMatrix4(base);
    const key=(glow?'g':y>5?'h':'s')+color;if(!buckets.has(key))buckets.set(key,[]);buckets.get(key).push(g);geo.dispose()};
  return{
    at(x,z,ry=0){base=new THREE.Matrix4().makeRotationY(ry).setPosition(x,0,z)},home(){base=new THREE.Matrix4()},
    box:(color,w,h,d,x,y,z,ry=0,round=.06,rz=0,rx=0)=>put(new RoundedBoxGeometry(w,h,d,2,Math.min(round,w/2.05,h/2.05,d/2.05)),color,x,y,z,rx,ry,rz),
    flat:(color,w,h,d,x,y,z,ry=0,glow=false)=>put(new THREE.BoxGeometry(w,h,d),color,x,y,z,0,ry,0,1,1,1,glow),
    cyl:(color,r0,r1,h,x,y,z,rx=0,rz=0,seg=18)=>put(new THREE.CylinderGeometry(r0,r1,h,seg),color,x,y,z,rx,0,rz),
    ball:(color,r,x,y,z,sx=1,sy=1,sz=1,glow=false)=>put(new THREE.SphereGeometry(r,18,12),color,x,y,z,0,0,0,sx,sy,sz,glow),
    ring:(color,r,t,x,y,z,rx=Math.PI/2,glow=true)=>put(new THREE.TorusGeometry(r,t,8,40),color,x,y,z,rx,0,0,1,1,1,glow),
    finish(scene,made){
      for(const[key,list]of buckets){const color=key.slice(1),mat=key[0]==='g'?new THREE.MeshBasicMaterial({color,toneMapped:false}):surface({...SURFACE[color]||{tex:'paint',rough:.55},colour:color});
        const mesh=new THREE.Mesh(mergeGeometries(list),mat);mesh.castShadow=key[0]==='s';mesh.receiveShadow=key[0]!=='g';list.forEach(g=>g.dispose());mesh.matrixAutoUpdate=false;scene.add(mesh);made.push(mesh)}
      buckets.clear()}};
}

// A sign in the menu's smoked purple glass, lit along the bottom in the station's colour. Redrawn only when its words change.
export function sign(w,h,px=128){
  const c=document.createElement('canvas');c.width=Math.round(w*px);c.height=Math.round(h*px);
  const map=new THREE.CanvasTexture(c);map.colorSpace=THREE.SRGBColorSpace;map.anisotropy=8;
  const mesh=new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({map,transparent:true,toneMapped:false}));
  let was='';
  mesh.userData.write=(lines,color='#37d6ff')=>{const key=JSON.stringify([lines,color]);if(key===was)return;was=key;
    const g=c.getContext('2d'),W=c.width,H=c.height,small=h<1,r=H*.22,rim=Math.max(2,H*.018);g.clearRect(0,0,W,H);
    const shape=(inset,rad)=>{g.beginPath();g.roundRect(inset,inset,W-inset*2,H-inset*2,rad)};
    const body=g.createLinearGradient(0,0,W*.35,H);body.addColorStop(0,'#4a3399');body.addColorStop(.55,'#27176a');body.addColorStop(1,'#1b0f55');shape(0,r);g.fillStyle=body;g.fill();
    g.save();shape(0,r);g.clip();
    const glow=g.createRadialGradient(W/2,H*1.15,0,W/2,H*1.15,W*.5);glow.addColorStop(0,color);glow.addColorStop(1,color+'00');g.globalAlpha=.6;g.fillStyle=glow;g.fillRect(0,0,W,H);g.globalAlpha=1;
    g.fillStyle=color;g.fillRect(0,H-H*.075,W,H*.075);
    const shine=g.createLinearGradient(0,0,0,H*.4);shine.addColorStop(0,'#ffffff2e');shine.addColorStop(1,'#ffffff00');g.fillStyle=shine;g.fillRect(0,0,W,H*.4);g.restore();
    shape(rim/2,r-rim/2);g.strokeStyle='#ffffff40';g.lineWidth=rim;g.stroke();
    const fit=(text,size,weight,wide,y,fill,lift)=>{const set=s=>{g.font=weight+' '+s+'px "Mona Sans Variable",system-ui,sans-serif';g.fontStretch=lift?'expanded':'normal'};let s=size;set(s);const m=g.measureText(text).width;if(m>wide){s*=wide/m;set(s)}
      if(lift){g.fillStyle='#12063c';g.fillText(text,W/2,y+s*.07)}g.fillStyle=fill;g.fillText(text,W/2,y)};
    g.textAlign='center';g.textBaseline='middle';
    if(small)fit(lines[0],H*.6,800,W*.8,H*.5,'#fff',true);
    else if(lines.length===1)fit(lines[0],H*.5,820,W*.9,H*.5,'#fff',true);
    else if(lines.length===2){fit(lines[0],H*.4,820,W*.88,H*.34,'#fff',true);fit(lines[1],H*.23,650,W*.86,H*.7,'#e4e0fb')}
    else{fit(lines[0],H*.38,820,W*.88,H*.29,'#fff',true);fit(lines[1],H*.23,700,W*.86,H*.61,'#fff');fit(lines[2],H*.15,600,W*.86,H*.81,'#c6c1ec')}
    map.needsUpdate=true};
  return mesh;
}

const WOOD='#b9774a',DARK='#2a2348',PAPER='#fbf7ee',STEEL='#aab4d4',GOLD='#f4b93a',BLACK='#1c1926',GREEN='#43a552';

// What each colour in the hall is made of.
const SURFACE={[WOOD]:{tex:'plank',rough:.6},'#8a5330':{tex:'plank',rough:.6},[DARK]:{tex:'metal',rough:.5,metal:.5},[STEEL]:{tex:'metal',rough:.35,metal:.85},[GOLD]:{tex:'metal',rough:.3,metal:.9},[BLACK]:{tex:'paint',rough:.35},[PAPER]:{tex:'paint',rough:.9},
  '#6a4fa8':{tex:'brick',rough:.85},'#4a3580':{tex:'concrete',rough:.75},'#8f86c9':{tex:'concrete',rough:.7},'#4f3f93':{tex:'metal',rough:.7},'#f0d9b8':{tex:'concrete',rough:.55},'#a4243b':{tex:'velvet',rough:.95},'#3a2f6b':{tex:'denim',rough:.95},'#3b3563':{tex:'asphalt',rough:.6},'#2fbf5b':{tex:'towel',rough:.95}};
// What stands at each stop. Local space: front is +z, back wall at -z.
const PROPS=[
  // Research: shelves of books, a globe and a telescope.
  (b,c,solid)=>{for(const x of[-3.6,3.6]){b.box(WOOD,2.2,3,.7,x,1.5,-1.8);for(let row=0;row<3;row++)for(let i=0;i<8;i++)b.flat(['#e8486b','#37b6ff',GOLD,'#7cf29a','#b085ff'][(i+row*3)%5],.2,.62,.16,x-.8+i*.23,.62+row*.92,-1.4);solid(x,-1.8,2.2,.8,3)}
    b.cyl(DARK,.5,.6,.2,-1.6,.1,.2);b.cyl(STEEL,.06,.06,1,-1.6,.7,.2);b.ball('#2f7fe0',.75,-1.6,1.75,.2);for(let i=0;i<7;i++)b.ball(GREEN,.25,-1.6+Math.sin(i*2.1)*.6,1.75+Math.cos(i*1.7)*.45,.2+Math.cos(i*2.1)*.55);solid(-1.6,.2,1.4,1.4,2.4);
    b.cyl(STEEL,.28,.18,1.7,1.7,1.7,0,1.1,0);for(const a of[0,2.1,4.2])b.cyl(DARK,.05,.05,1.5,1.7+Math.sin(a)*.4,.7,Math.cos(a)*.4,Math.cos(a)*.5,-Math.sin(a)*.5);solid(1.7,0,1.1,1.1,2)},
  // Script: a huge desk, a typewriter and drifts of paper.
  (b,c,solid)=>{b.box(WOOD,5,.28,2,0,1.15,-.6);for(const x of[-2.2,2.2])b.box(DARK,.35,1,1.7,x,.5,-.6);solid(0,-.6,5,2,1.3);
    b.box(BLACK,1.5,.4,.9,-.6,1.5,-.5);for(let r=0;r<3;r++)for(let i=0;i<9;i++)b.cyl(PAPER,.055,.055,.08,-1.15+i*.14,1.73-r*.07,-.4+r*.17);b.cyl(STEEL,.12,.12,1.5,-.6,1.82,-.85,0,Math.PI/2);b.flat(PAPER,.9,.8,.03,-.6,2.2,-.9);
    for(let i=0;i<12;i++)b.flat(PAPER,.6,.025,.8,1.5,1.31+i*.028,-.6,(i%3-1)*.14);b.cyl(c,.22,.18,.45,.65,1.5,0);
    for(let i=0;i<40;i++){const a=i*2.4,r=1.8+((i*37)%17)/10;b.ball(PAPER,.14+((i*7)%5)/60,Math.cos(a)*r,.13,Math.sin(a)*r*.5+.7)}
    b.cyl(GOLD,.1,.1,3.4,3.6,1.7,-1.2,0,.12);b.cyl(PAPER,0,.1,.35,3.39,3.55,-1.2,0,.12)},
  // Storyboard: a wall of panels and an easel.
  (b,c,solid)=>{b.box(DARK,7.4,3.4,.3,0,1.9,-1.9);for(let r=0;r<2;r++)for(let i=0;i<4;i++){const x=-2.7+i*1.8,y=1.15+r*1.5;b.flat(PAPER,1.5,1.2,.06,x,y,-1.7);b.flat(['#8fd3ff','#ffd27a','#b7f0c0','#ffb3cf'][(i+r)%4],1.32,.72,.04,x,y+.12,-1.65);b.ball('#f2b193',.17,x-.3+((i*r)%3)*.25,y+.12,-1.62,1,1,.3);b.flat(DARK,1,.07,.03,x,y-.42,-1.65)}solid(0,-1.9,7.4,.5,3.6);
    for(const s of[-1,1])b.cyl(WOOD,.06,.06,2.4,2.6+s*.5,1.15,.5,0,s*.2);b.flat(PAPER,1.5,1.1,.08,2.6,1.6,.6);solid(2.6,.5,1.6,.5,2.2);
    for(let i=0;i<5;i++)b.cyl(['#e8486b','#37b6ff',GOLD,GREEN,'#b085ff'][i],.09,.09,1,-2.8+i*.28,.09,.9,0,Math.PI/2,10)},
  // Quality check: a little cinema.
  (b,c,solid)=>{b.box(BLACK,7,3.6,.3,0,2,-2);b.flat('#dfe8ff',6.2,2.9,.06,0,2.05,-1.82,0,true);solid(0,-2,7,.5,4);
    for(let i=0;i<5;i++){const x=-2.8+i*1.4;if(i===2)continue;b.box('#a4243b',1,.35,1,x,.55,.6);b.box('#a4243b',1,1.1,.3,x,1.15,1.15);b.cyl(DARK,.1,.14,.5,x,.25,.6);solid(x,.8,1.1,1.4,1.7)}
    b.flat(GREEN,.9,.22,.05,-1,2.4,-1.76,0,true);b.flat(GREEN,.22,.9,.05,-1.35,2.7,-1.76,0,true);b.flat('#e8486b',1.1,.22,.05,1.2,2.4,-1.76,0,true)},
  // Filming: green screen, camera on a dolly, lamps.
  (b,c,solid)=>{b.box('#2fbf5b',6.6,3.8,.2,0,1.9,-2.1);b.flat('#2fbf5b',6.6,.04,2.4,0,.08,-.9);solid(0,-2.1,6.6,.4,4);
    b.box(BLACK,1.1,.8,.7,-1.8,1.9,1,.5);b.cyl(BLACK,.22,.3,.55,-1.45,1.9,.55,Math.PI/2,0);for(const s of[-1,1])b.cyl(DARK,.3,.3,.16,-1.8+s*.3,2.5,1.1,0,Math.PI/2);b.cyl(STEEL,.07,.07,1.4,-1.8,.9,1);b.box(DARK,1.2,.2,1.2,-1.8,.2,1);solid(-1.8,1,1.3,1.3,2.6);
    for(const x of[-3.7,3.7]){b.cyl(DARK,.06,.06,2.8,x,1.4,0);b.cyl(BLACK,.28,.5,.5,x,2.9,0,Math.PI/2.6,0);b.ball('#fff2c2',.3,x,2.82,.2,1,1,.4,true);solid(x,0,.6,.6,3.2)}
    b.box(BLACK,1.2,.8,.08,2.2,1.5,1.1);for(let i=0;i<5;i++)b.flat(PAPER,.14,.22,.02,1.75+i*.24,1.82,1.15,.0);b.cyl(STEEL,.05,.05,1.1,2.2,.55,1.1)},
  // Your approval: the boss's podium and an enormous stamp.
  (b,c,solid)=>{b.cyl(DARK,2.4,2.6,.35,0,.17,-.6,0,0,32);b.ring(c,2.42,.07,0,.37,-.6);b.cyl(GOLD,.5,.75,1.5,0,1.1,-1);b.box(GOLD,1.9,.22,1.2,0,1.9,-1,0,.08,0,.25);solid(0,-1,2.2,1.4,2.2);
    b.cyl('#7c2030',1,1,.5,2.9,.5,-.4);b.cyl(WOOD,.22,.22,1.2,2.9,1.3,-.4);b.ball(WOOD,.55,2.9,2.1,-.4);solid(2.9,-.4,2,2,2.6);
    for(const x of[-3,-1.8]){b.cyl(GOLD,.09,.09,1.2,x,.6,1.4);b.ball(GOLD,.16,x,1.26,1.4);solid(x,1.4,.3,.3,1.3)}b.cyl('#a4243b',.06,.06,1.2,-2.4,1.08,1.4,0,Math.PI/2)},
  // Publish: a launch pad with a phone bigger than you.
  (b,c,solid)=>{b.box(BLACK,2.4,4.4,.35,-1.6,2.5,-1.4,0,.18);b.flat('#3a6fe0',2.1,3.9,.05,-1.6,2.55,-1.2,0,true);b.flat('#fff',.5,.5,.03,-1.6,2.7,-1.16,.0,true);b.ball('#ff3d9a',.18,-.85,1.9,-1.16,1,1,.3,true);b.ball(PAPER,.18,-.85,1.35,-1.16,1,1,.3,true);solid(-1.6,-1.4,2.6,.6,4.8);
    b.cyl(DARK,1.5,1.7,.3,2,.15,-.6);b.cyl(PAPER,.5,.5,2.2,2,1.7,-.6);b.cyl('#e8486b',0,.5,1,2,3.3,-.6);b.ball('#37b6ff',.22,2,2,-.14,1,1,.5);for(const a of[0,2.1,4.2])b.box('#e8486b',.12,.9,.8,2+Math.sin(a)*.6,.75,-.6+Math.cos(a)*.6,a);solid(2,-.6,1.8,1.8,4)},
  // Results: a podium for the best films and a shelf of cups.
  (b,c,solid)=>{[[-1.5,1.1,STEEL],[0,1.7,GOLD],[1.5,.75,'#c9844a']].forEach(([x,h,col])=>{b.box(col,1.4,h,1.3,x,h/2,-.8);b.cyl(GOLD,.34,.12,.55,x,h+.55,-.8);b.cyl(GOLD,.07,.2,.28,x,h+.14,-.8)});solid(0,-.8,4.5,1.4,2.4);
    b.box(WOOD,2,2.4,.5,3.5,1.2,-1.6);for(let r=0;r<2;r++)for(let i=0;i<3;i++){b.cyl(GOLD,.18,.07,.3,2.9+i*.6,.95+r*1,-1.28);b.cyl(GOLD,.1,.14,.1,2.9+i*.6,.74+r*1,-1.28)}solid(3.5,-1.6,2.1,.6,2.5)}
];

export function createWorld(scene,stations,actors=scene){
  const made=[],b=builder(),boxes=[];
  const solid=(x,z,w,d,h,step=false)=>boxes.push({x0:x-w/2,x1:x+w/2,z0:z-d/2,z1:z+d/2,h,step});
  // Floor: warm boards with a painted walkway.
  const floor=new THREE.Mesh(new THREE.PlaneGeometry(HALL.x*2,HALL.z*2),surface({tex:'parquet',rough:.38,colour:'#c98f5e'}));floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;scene.add(floor);made.push(floor);
  b.flat('#f0d9b8',60,.02,5,0,.012,-2.5);for(let x=-28;x<=28;x+=3)b.flat(GOLD,1.4,.025,.22,x,.018,-2.5);
  // Walls, windows, pillars and the roof beams.
  for(const[x,z,w,d]of[[0,-HALL.z,HALL.x*2,.8],[0,HALL.z,HALL.x*2,.8],[-HALL.x,0,.8,HALL.z*2],[HALL.x,0,.8,HALL.z*2]]){b.flat('#6a4fa8',w,10.4,d,x,5.2,z);b.flat('#4a3580',w+.1,1.2,d+.1,x,.6,z)}
  for(let x=-28;x<=28;x+=8)for(const s of[-1,1]){b.flat('#9fe2ff',4.4,2.6,.1,x,4.2,s*(HALL.z-.45),0,true);b.flat(PAPER,.14,2.6,.14,x,4.2,s*(HALL.z-.52));b.flat(PAPER,4.4,.14,.14,x,4.2,s*(HALL.z-.52))}
  for(const x of[-30,-15,0,15,30])for(const z of[-22.6,22.6]){b.box('#8f86c9',.6,10,.6,x,5,z);solid(x,z,.6,.6,10)}
  for(let x=-30;x<=30;x+=10){for(const z of[-9,5])  {b.cyl('#6a5aa8',.03,.03,4,x,8.2,z);b.cyl('#332a5c',.2,.75,.5,x,6.1,z);b.ball('#fff1c9',.3,x,5.86,z,1,.5,1,true)}}
  // A proper roof: panels, pale ribs and skylights, all close in tone so nothing flicks past as you run.
  b.flat('#4f3f93',HALL.x*2,.3,HALL.z*2,0,10.5,0,0,true);for(let x=-32;x<=32;x+=8)b.flat('#58479d',.7,.5,HALL.z*2,x,10.2,0,0,true);for(const z of[-16,-2,12])for(let x=-28;x<=28;x+=8)b.flat('#6f6fc4',5.4,.06,3.4,x,10.32,z,0,true);
  // Giant gears on the end walls.
  for(const[x,y,z,r]of[[-HALL.x+.5,4.2,-12,2],[-HALL.x+.5,2.9,-9,1.1],[HALL.x-.5,4,10,2.2]]){b.at(x,z,Math.PI/2);b.ring(GOLD,r,.22,0,y,0,0,false);for(let i=0;i<14;i++){const a=i/14*Math.PI*2;b.box(GOLD,.45,.6,.4,Math.cos(a)*(r+.35),y+Math.sin(a)*(r+.35),0,0,.06,a-Math.PI/2)}for(let i=0;i<3;i++)b.box(GOLD,r*2,.22,.22,0,y,0,0,.05,i*Math.PI/3);b.home()}
  // The conveyor: along the back of the north row, down the east side, back behind the south row.
  const runs=[[0,NORTH_BELT,EAST_BELT*2-7,1.6],[0,SOUTH_BELT,EAST_BELT*2-7,1.6],[EAST_BELT-2.7,(NORTH_BELT+SOUTH_BELT)/2,1.6,SOUTH_BELT-NORTH_BELT+1.6]];
  for(const[x,z,w,d]of runs){b.flat(DARK,w,.55,d,x,.45,z);b.flat('#3b3563',w-.1,.08,d-.2,x,.77,z);const long=w>d,len=long?w:d;
    for(let i=-len/2+.6;i<len/2;i+=1.2){const px=long?x+i:x,pz=long?z:z+i;for(const s of[-1,1])b.cyl(STEEL,.14,.14,.14,px+(long?0:s*.82),.5,pz+(long?s*.82:0),long?Math.PI/2:0,long?0:Math.PI/2,10)}solid(x,z,w,d,.82,true)}
  // The eight stops.
  const spots=[],signs=[],beacons=[],robots=[];
  stations.forEach(([key,title,,color],i)=>{
    const[x,z,face]=PLACES[i],ry=face>0?0:Math.PI;
    b.at(x,z,ry);
    b.box('#3a2f6b',10,.06,6.4,0,.03,-.1,0,.02);b.flat(color,10,.02,.18,0,.07,3.05,0,true);for(const s of[-1,1])b.flat(color,.18,.02,6.4,s*4.95,.07,-.1,0,true);
    b.box(DARK,.3,4.6,.3,-4.6,2.3,-2.9);b.box(DARK,.3,4.6,.3,4.6,2.3,-2.9);
    b.ring(color,1,.07,0,.09,2.5);
    PROPS[i](b,color,(lx,lz,w,d,h)=>solid(x+lx*face,z+lz*face,w,d,h));
    b.home();
    solid(x-4.6*face,z-2.9*face,.35,.35,4.6);solid(x+4.6*face,z-2.9*face,.35,.35,4.6);
    const s=sign(8.6,1.5,96);s.position.set(x,5.1,z-2.9*face+.1*face);s.rotation.y=ry;b.box(DARK,8.75,1.65,.16,x,5.1,z-2.9*face,0,.08);for(const dx of[-3.4,3.4])b.cyl(DARK,.035,.035,1.4,x+dx,6.6,z-2.9*face);scene.add(s);made.push(s);signs.push(s);
    spots.push({key,title,color,index:i,x,z:z+2.5*face,face});
    const beam=new THREE.Mesh(new THREE.CylinderGeometry(1,1,14,32,1,true),new THREE.MeshBasicMaterial({color,transparent:true,opacity:.22,depthWrite:false,side:THREE.DoubleSide}));
    beam.position.set(x,7,z+2.5*face);beam.visible=false;scene.add(beam);made.push(beam);beacons.push(beam);
    // The agent on duty.
    const bot=new THREE.Group(),mat=cloth(new THREE.MeshStandardMaterial({color,roughness:.35,metalness:.15}),'paint'),dark=cloth(new THREE.MeshStandardMaterial({color:BLACK,roughness:.2}),'leather'),eye=new THREE.MeshBasicMaterial({color:'#bff6ff',toneMapped:false});
    const part=(g,m,px,py,pz,parent=bot)=>{const o=new THREE.Mesh(g,m);o.position.set(px,py,pz);o.castShadow=o.receiveShadow=true;parent.add(o);return o};
    part(new THREE.CapsuleGeometry(.36,.4,6,14),mat,0,.7,0);const head=new THREE.Group();head.position.y=1.5;bot.add(head);
    part(new RoundedBoxGeometry(.85,.6,.6,3,.2),mat,0,0,0,head);part(new RoundedBoxGeometry(.66,.36,.08,2,.04),dark,0,.01,.31,head);
    for(const sx of[-.16,.16])part(new THREE.SphereGeometry(.07,10,8),eye,sx,.02,.35,head);part(new THREE.CylinderGeometry(.02,.02,.24,6),dark,0,.4,0,head);part(new THREE.SphereGeometry(.07,10,8),eye,0,.55,0,head);
    const arms=[-1,1].map(sd=>{const a=new THREE.Group();a.position.set(sd*.46,1,0);bot.add(a);part(new THREE.CapsuleGeometry(.09,.38,4,10),mat,0,-.24,0,a);return a});
    bot.position.set(x+(i===5?-1.6:i===7?-3.4:0)*face+(i===1?2.2*face:0)+(i===0?0:0),0,z+(i===1?.9:1)*face*(i===5?.6:1));bot.rotation.y=ry;rimLight(bot,color,.45);scene.add(bot);made.push(bot);
    solid(bot.position.x,bot.position.z,.8,.8,1.8);robots.push({bot,head,arms,agent:stations[i][2],home:ry,wave:0,due:0});
  });
  // The middle of the floor: the screening wall, a place to sit, crates and plants.
  b.at(-30.5,-2.5,Math.PI/2);b.box(BLACK,5.4,5.8,.4,0,3,0);b.box(DARK,6,.4,1.2,0,.2,.2);b.home();solid(-30.5,-2.5,.8,5.6,6);
  const screen=new THREE.Mesh(new THREE.PlaneGeometry(2.9,5.15),new THREE.MeshBasicMaterial({color:'#221a48',toneMapped:false}));screen.position.set(-30.27,3.1,-2.5);screen.rotation.y=Math.PI/2;scene.add(screen);made.push(screen);
  const monitorSign=sign(4.6,.85,90);monitorSign.position.set(-30.20,6.16,-2.5);monitorSign.rotation.y=Math.PI/2;monitorSign.userData.write(['SCREENING ROOM']);scene.add(monitorSign);made.push(monitorSign);
  solid(25.8,-2.5,2,4.2,1.5);solid(27,2.6,1.3,1.5,2.9);
  const CRATES=[[-15,-2.5,3],[15,-3.5,2],[-26,18,3],[27,19,2],[0,19,3],[-14,19.5,1],[13,18.6,2]],POTS=[[-31,-21],[31,-21],[-31,21],[31,21],[-14,-11],[14,-11],[-14,6],[14,6],[4,18]];
  for(const[x,z,n]of CRATES)for(let i=0;i<n;i++){const px=i===2?x+.75:x+(i%2)*1.5,pz=i===2?z:z+i*.2;solid(px,pz,1.3,1.3,i===2?2.6:1.3,true)}
  for(const[x,z]of POTS)solid(x,z,1,1,2);
  let dressed=null;const dress=()=>dressed??=loadProps(['sofa','vending','crate','crate2','pot','fern','shrub2','barrel','cinecam','floodlights'],prepare).then(()=>{const k=kit();
    k.prop('sofa',25.8,0,-2.5,{r:4,ry:-Math.PI/2});k.prop('vending',27,0,2.6,{h:2.9,ry:-Math.PI/2});
    for(const[x,z,n]of CRATES)for(let i=0;i<n;i++){const px=i===2?x+.75:x+(i%2)*1.5,pz=i===2?z:z+i*.2;k.prop(i%2?'crate2':'crate',px,i===2?1.3:0,pz,{fit:[1.3,1.3,1.3],ry:i*.2})}
    POTS.forEach(([x,z],i)=>{k.prop('pot',x,0,z,{h:.85});k.prop(i%2?'fern':'shrub2',x,.75,z,{r:1.6,part:i%2?i%4:undefined,ry:i})});
    k.prop('cinecam',-19,0,7,{h:1.9,ry:.6});k.prop('floodlights',19,0,6,{h:3.2,part:0,ry:-.7});solid(-19,7,1,1,1.9);solid(19,6,1,1,3);
    for(const[x,z]of[[-32.6,8],[32.6,-9],[-32.6,13]]){k.prop('barrel',x,0,z,{h:1.5});solid(x,z,1.2,1.2,1.5)}
    k.finish(scene);scene.traverse(o=>{if(o.isInstancedMesh&&!made.includes(o))o.userData.shared=true})});
  b.finish(scene,made);
  const title=sign(14,2.6,80);title.position.set(0,6,-HALL.z+.55);title.userData.write(['Storyline studios'],'#ff3d9a');scene.add(title);made.push(title);

  // One crate on the belt for every video really on the line, at its own stop.
  const crates=new Map(),crateGeo=new RoundedBoxGeometry(1.1,.8,1.1,2,.08),band=new THREE.BoxGeometry(1.14,.16,1.14);
  const crateAt=(i,n)=>{const[x,,face]=PLACES[i];return V(x+(n%5-2)*1.35*face,1.22+Math.floor(n/5)*.85,face>0?NORTH_BELT:SOUTH_BELT)};
  function crate(e,color){const g=new THREE.Group();g.add(new THREE.Mesh(crateGeo,surface({tex:'plank',rough:.6,colour:WOOD})),new THREE.Mesh(band,new THREE.MeshBasicMaterial({color,toneMapped:false})));
    const s=sign(.9,.5,90);s.position.set(0,.02,.57);const s2=s.clone();s2.position.z=-.57;s2.rotation.y=Math.PI;s.userData.write(['#'+e.id],color);g.add(s,s2);g.children[0].castShadow=g.children[0].receiveShadow=true;scene.add(g);return g}

  // Golden reels to find.
  const REELS=[[-31,-11],[-15,-21.6],[0,-12],[15,-21.6],[31.8,-21],[32,0],[31.8,21],[14,21],[-7,19.8],[-31,19],[-27,4],[0,-2.5]];
  const reelGeo=new THREE.TorusGeometry(.34,.12,10,24),reelMat=cloth(new THREE.MeshStandardMaterial({color:GOLD,roughness:.22,metalness:.7,emissive:'#7a4d00'}),'metal');
  const reels=REELS.map(([x,z],i)=>{const g=new THREE.Group();g.add(new THREE.Mesh(reelGeo,reelMat));for(let k=0;k<3;k++){const bar=new THREE.Mesh(new THREE.BoxGeometry(.66,.08,.08),reelMat);bar.rotation.z=k*Math.PI/3;g.add(bar)}g.position.set(x,1.1,z);scene.add(g);made.push(g);return{g,x,z,i}});

  // Soft dark circles under everything that walks.
  const soft=document.createElement('canvas');soft.width=soft.height=64;{const g=soft.getContext('2d'),d=g.createRadialGradient(32,32,4,32,32,31);d.addColorStop(0,'#000c');d.addColorStop(.55,'#0006');d.addColorStop(1,'#0000');g.fillStyle=d;g.fillRect(0,0,64,64)}
  const shadeMat=new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(soft),transparent:true,depthWrite:false,opacity:.45}),shadeGeo=new THREE.PlaneGeometry(1.5,1.2);
  function toy(source,i){const t=makeToy(source,i),g=new THREE.Group();rimLight(t.root,'#d7e4ff',.42);g.add(t.root);const s=new THREE.Mesh(shadeGeo,shadeMat);s.rotation.x=-Math.PI/2;s.position.y=.09;g.add(s);actors.add(g);made.push(g);return{t,g,shade:s}}

  const air=atmosphere(scene,{hall:HALL,lamps:[-30,-20,-10,0,10,20,30].flatMap(x=>[[x,-9],[x,5]]),
    pools:[...stations.map(([,,,color],i)=>[PLACES[i][0],PLACES[i][1],9,color,.17]),...[-20,-10,0,10,20].flatMap(x=>[[x,-2.5,6,'#ffcf8a',.16]])]});
  let data=null,videoId=null,video=null,videoTex=null,frameTex=null,frameImage=null,frameKey='',frameMode=false,dead=false,updatedAt=0,videoRequested=false;
  const clearFrame=()=>{frameKey='';if(frameImage){frameImage.onload=null;frameImage.onerror=null;frameImage.removeAttribute('src');frameImage=null}frameTex?.dispose();frameTex=null};
  const clearVideo=()=>{if(video){video.onloadeddata=null;video.pause();video.removeAttribute('src');video.load();video=null}videoTex?.dispose();videoTex=null;videoRequested=false};
  const showMap=map=>{if(screen.material.map===map)return;screen.material.map=map;screen.material.color.set(map?'#fff':'#221a48');screen.material.needsUpdate=true};
  const loadFrame=(e,key)=>{if(frameKey===key)return;clearFrame();frameKey=key;const img=frameImage=new Image();img.onload=()=>{if(dead||!frameMode||frameKey!==key)return;const tex=new THREE.Texture(img);tex.colorSpace=THREE.SRGBColorSpace;tex.needsUpdate=true;frameTex=tex;showMap(tex)};img.onerror=()=>{if(!dead&&frameKey===key){showMap(null);monitorSign.userData.write(['FRAME UNAVAILABLE'],'#ffb14f')}};img.src='/api/episodes/'+e.id+'/live.jpg?v='+encodeURIComponent(key)};
  const loadVideo=e=>{if(videoId===e.id&&video)return;showMap(null);clearVideo();videoId=e.id;const v=video=document.createElement('video');Object.assign(v,{src:'/api/episodes/'+e.id+'/video',muted:true,loop:true,playsInline:true,preload:'none',crossOrigin:'use-credentials'});videoTex=new THREE.VideoTexture(v);videoTex.colorSpace=THREE.SRGBColorSpace;v.onloadeddata=()=>{if(!dead&&!frameMode&&video===v)showMap(videoTex)}};
  return{dress,group:scene,boxes,spots,beacons,robots,signs,reels,toy,screen,
    // Everything that depends on the studio's own records.
    update(d,words){data=d;updatedAt=performance.now();
      stations.forEach(([key,title,,color],i)=>{const[big,small]=words(key,title);signs[i].userData.write([title,big,small].filter(Boolean),color)});
      const seen=new Set(),count={};
      for(const e of d.episodes){if(e.approval==='rejected')continue;const i=stations.findIndex(s=>s[0]===e.station);if(i<0)continue;const n=count[i]=(count[i]??-1)+1;if(n>9)continue;
        let c=crates.get(e.id);if(!c){c={g:crate(e,stations[i][3]),i:-1};crates.set(e.id,c);c.g.position.copy(crateAt(i,n))}
        if(c.i!==i){c.g.children[1].material.color.set(stations[i][3]);c.i=i}c.to=crateAt(i,n);c.running=e.render_job?.work_active===true;seen.add(e.id)}
      for(const[id,c]of crates)if(!seen.has(id)){scene.remove(c.g);crates.delete(id)}
    },
    latest:()=>videoId,
    tick(t,dt,px,pz){
      air.tick(t);
      const near=!document.hidden&&Math.hypot(px+30,pz+2.5)<16,fresh=performance.now()-updatedAt<15000&&data?.worker_last_seen_seconds!=null&&data.worker_last_seen_seconds<120;
      const job=fresh&&data?.episodes?.find(e=>e.format==='world'&&e.render_job?.work_active===true&&e.render_job?.stage==='picture'&&e.render_job?.frames_rendered>0&&e.render_job?.pictures>0);
      if(job){frameMode=true;video?.pause();const j=job.render_job;monitorSign.userData.write(['LIVE FILM · '+j.frames_rendered+'/'+j.frames_total+' frames'],'#37d6ff');
        if(near){const key=job.id+'-'+j.frames_rendered+'-'+j.pictures;if(frameKey!==key){showMap(null);loadFrame(job,key)}}else if(frameKey){showMap(null);clearFrame()}}
      else{if(frameMode){frameMode=false;showMap(null);clearFrame()}const film=data?.episodes?.find(e=>e.video&&e.approval!=='rejected');
        monitorSign.userData.write([film?'SCREENING ROOM · FINISHED VIDEO':'SCREENING ROOM · NO VIDEO'],'#a693ed');
        if(near&&film){loadVideo(film);if(video&&video.paused&&!videoRequested){videoRequested=true;video.play().catch(()=>{}).finally(()=>{videoRequested=false})}if(video.readyState>=2)showMap(videoTex)}
        else if(video){video.pause();if(!film){showMap(null);clearVideo();videoId=null}}}
      for(const c of crates.values()){if(c.to)c.g.position.lerp(c.to,1-Math.exp(-dt*1.5));c.g.rotation.y=fresh&&c.running?t*1.5:0}
      robots.forEach((r,i)=>{const desk=data?.desk?.[r.agent],busy=!!(fresh&&desk?.doing&&desk.seconds<120)||!!(fresh&&r.agent==='renderer'&&data?.episodes?.some(e=>e.render_job?.work_active===true)),dx=px-r.bot.position.x,dz=pz-r.bot.position.z,near=Math.hypot(dx,dz)<7;
        const want=near?Math.atan2(dx,dz)-r.bot.rotation.y:busy?Math.sin(t*.5+i)*.5:0;
        if(r.due>0){r.due-=dt;if(r.due<=0)r.wave=2.2}r.wave=Math.max(0,r.wave-dt);const body=r.wave||r.due>0?Math.atan2(dx,dz):r.home;r.bot.rotation.y+=Math.atan2(Math.sin(body-r.bot.rotation.y),Math.cos(body-r.bot.rotation.y))*(1-Math.exp(-dt*7));r.head.rotation.y+=(Math.atan2(Math.sin(want),Math.cos(want))-r.head.rotation.y)*(1-Math.exp(-dt*5));
        r.bot.position.y=busy?Math.abs(Math.sin(t*5+i))*.07:0;r.arms.forEach((a,k)=>{const hi=r.wave&&k;a.rotation.x=!hi&&busy?-1.2+Math.sin(t*12+k*Math.PI)*.35:0;a.rotation.z+=((hi?2.5+Math.sin(t*11)*.38:0)-a.rotation.z)*(1-Math.exp(-dt*12))})})},
    // Everyone close enough to see you waves back.
    waveAt(px,pz){const seen=[];robots.forEach((r,i)=>{if(Math.hypot(px-r.bot.position.x,pz-r.bot.position.z)<8){r.due=.35+seen.length*.12;seen.push(i)}});return seen},
    dispose(){dead=true;showMap(null);clearFrame();clearVideo()
      scene.traverse(o=>{if(o.userData.shared)return;o.geometry?.dispose();for(const m of[].concat(o.material||[])){m.map?.dispose();m.dispose()}});}
  };
}
