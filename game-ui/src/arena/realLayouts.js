// Five more of Smack Ops' own maps. Each has one landmark you can't mistake, three ways through, and high places to jump from.
const{PI,sin,cos,max,min,abs,floor}=Math;

const tools=k=>{const{THREE,group,geos,mesh,plain,M,solid,hash}=k;
  const shape=(g,m,x,y,z,rx=0,ry=0,rz=0)=>{geos.push(g);const o=mesh(g,m,x,y,z);o.rotation.set(rx,ry,rz);return o};
  const cyl=(m,x,y,z,r0,r1,h,o={})=>shape(new THREE.CylinderGeometry(r0,r1,h,o.seg||24,1,o.open||false),m,x,y,z,o.rx,o.ry,o.rz);
  const ball=(m,x,y,z,r,sx=1,sy=1,sz=1)=>{const o=shape(new THREE.SphereGeometry(r,24,16),m,x,y,z);o.scale.set(sx,sy,sz);return o};
  const glass=()=>{const m=plain('#9fc3d4',.04,.9);m.transparent=true;m.opacity=.28;m.depthWrite=false;return m};
  const floorOf=(m,x,z,w,d,y=0)=>{const o=k.deco(m,x,y-.5,z,w,.5,d);o.castShadow=false;return o};
  // Water that moves: a dark mirror with ripples.
  const sea=(y,color='#14384a',size=600)=>{const c=document.createElement('canvas');c.width=c.height=256;const g=c.getContext('2d'),d=g.createImageData(256,256);const H=(x,y)=>sin(x/256*PI*2*5+sin(y/256*PI*2*3)*2)*.5+sin((x+y)/256*PI*2*9)*.3+sin((x*2-y)/256*PI*2*7)*.2;
    for(let j=0;j<256;j++)for(let i=0;i<256;i++){const dx=H(i+1,j)-H(i-1,j),dy=H(i,j+1)-H(i,j-1),n=[-dx*2.2,-dy*2.2,1],L=Math.hypot(...n),a=(j*256+i)*4;d.data.set([(n[0]/L*.5+.5)*255,(n[1]/L*.5+.5)*255,(n[2]/L*.5+.5)*255,255],a)}g.putImageData(d,0,0);
    const t=new THREE.CanvasTexture(c);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(size/14,size/14);const m=k.mats['sea'+color]=new THREE.MeshStandardMaterial({color,roughness:.09,metalness:.75,normalMap:t});t.userData.made=true;
    const o=shape(new THREE.PlaneGeometry(size,size),m,0,y,0,-PI/2);o.castShadow=false;k.ticks.push(s=>{t.offset.set(s*.012,s*.018)});return o};
  const palm=(x,z,h=5,y=0)=>{const bark=M('planks','#9a7c58'),leaf=plain('#2f5a26',.8,0);leaf.side=THREE.DoubleSide;let px=x;for(let i=0;i<7;i++){px=x+sin(i/7*1.4)*.35;cyl(bark,px,y+(i+.5)*h/7,z,.13-i*.006,.16-i*.006,h/7+.02,{seg:10})}
    for(let i=0;i<9;i++){const g=new THREE.PlaneGeometry(2.6,.6,10,2),p=g.attributes.position;for(let j=0;j<p.count;j++){const u=(p.getX(j)+1.3)/2.6;p.setY(j,p.getY(j)*sin(u*PI*.92+.1)*(j%2?1:.65));p.setZ(j,-u*u*1.3+u*.5)}g.translate(1.3,0,0);g.rotateX(-PI/2);g.computeVertexNormals();shape(g,leaf,px,y+h,z,0,i*.7,.12*(i%2))}solid(x,y,z,.4,h,.4)};
  // A walkable hollow building: four walls with doorways, and a roof you can stand on.
  const house=(x,z,w,d,h,m,trim,{y=0,doors='ns',windows=true}={})=>{const t=.3,side=(cx,cz,len,alongX,door)=>{if(!door){k.block(m,cx,y,cz,alongX?len:t,h,alongX?t:len)}else{const gap=1.5,seg=(len-gap)/2;for(const s of[-1,1])k.block(m,cx+(alongX?s*(gap+seg)/2:0),y,cz+(alongX?0:s*(gap+seg)/2),alongX?seg:t,h,alongX?t:seg);k.block(m,cx,y+2.3,cz,alongX?gap:t,h-2.3,alongX?t:gap);for(const s of[-1,1])k.deco(trim,cx+(alongX?s*gap/2:0),y,cz+(alongX?0:s*gap/2),alongX?.12:t+.08,2.3,alongX?t+.08:.12)}
      if(windows&&h>2.6)for(const s of[-1,1]){const off=s*len*.33,wx=cx+(alongX?off:0),wz=cz+(alongX?0:off),out=alongX?Math.sign(cz-z):Math.sign(cx-x);const pane=plain('#1b2a35',.08,.85);k.deco(trim,wx+(alongX?0:out*.16),y+1,wz+(alongX?out*.16:0),alongX?1.1:.08,1.15,alongX?.08:1.1);k.deco(pane,wx+(alongX?0:out*.19),y+1.1,wz+(alongX?out*.19:0),alongX?.9:.05,.95,alongX?.05:.9);k.deco(trim,wx+(alongX?0:out*.22),y+.92,wz+(alongX?out*.22:0),alongX?1.3:.18,.08,alongX?.18:1.3)}};
    side(x,z-d/2+t/2,w,true,doors.includes('n'));side(x,z+d/2-t/2,w,true,doors.includes('s'));side(x-w/2+t/2,z,d-2*t,false,doors.includes('w'));side(x+w/2-t/2,z,d-2*t,false,doors.includes('e'));
    k.block(k.concrete,x,y+h,z,w+.3,.22,d+.3,{roof:true});k.deco(trim,x,y+h-.12,z,w+.4,.12,d+.4);k.perches.push({x,y:y+h+.22,z})};
  return{shape,cyl,ball,glass,floorOf,sea,palm,house};
};

// ---------------------------------------------------------------- the airport
function departures(k){
  const{X,Z,M,plain,block,deco,rod,solid,stairs,rail,pad,prop,perches,concrete,wall,steel,dark,yellow}=k,t=tools(k);
  const apron=M('asphalt','#b9bcc0'),white=plain('#d9dde0',.28,.35),blue=plain('#123f6b',.3,.5),engine=plain('#8c9298',.22,.95),glass=t.glass(),tile=M('floor','#c9c4b8');
  t.floorOf(apron,0,6,X*2,Z*2-12);t.floorOf(tile,0,-Z+6,X*2,12);
  // The airliner: the landmark. Fuselage along x, wings you can walk.
  const fz=9,fy=3.1;t.cyl(white,-1,fy,fz,2,2,26,{rz:PI/2,seg:40});t.ball(white,12,fy,fz,2,2.1,1,1);t.cyl(white,-17,fy+.5,fz,1.9,.5,6,{rz:PI/2-.1});
  solid(-1,1.3,fz,26,3.6,3.4);solid(13,1.6,fz,2.6,3,2.8);solid(-16,2.2,fz,4,2.4,2);
  deco(blue,-1,fy-.35,fz+2.0,25,.45,.06);deco(blue,-1,fy-.35,fz-2.0,25,.45,.06);
  for(let x=-12;x<=10;x+=1.05)for(const s of[-1,1])deco(plain('#0d1b27',.05,.9),x,fy+.35,fz+s*1.97,.42,.52,.06);
  for(const s of[-1,1])deco(plain('#0d1b27',.05,.9),13.2,fy+.35,fz+s*1.05,1.3,.6,.4);
  // Tail fin and planes.
  {const g=new k.THREE.Shape();g.moveTo(0,0);g.lineTo(4.4,0);g.lineTo(1.4,5);g.lineTo(-.4,5);g.closePath();const e=new k.THREE.ExtrudeGeometry(g,{depth:.25,bevelEnabled:false});t.shape(e,blue,-19,4.6,fz-.12)}
  for(const s of[-1,1])deco(white,-17,3.9,fz+s*3,2,.18,4.4);
  for(const s of[-1,1]){block(white,1,2.35,fz+s*4.6,4.6,.25,5.6,{roof:true});deco(steel,-1.1,2.34,fz+s*4.6,.3,.27,5.6);
    const ez=fz+s*4.4;t.cyl(engine,2,1.5,ez,.85,.75,2.8,{rz:PI/2,open:true,seg:28});t.cyl(dark,2.2,1.5,ez,.62,.62,2.2,{rz:PI/2});t.ball(engine,3.45,1.5,ez,.22,1.6,1,1);rod(steel,2,2.35,ez,2,2.3,ez,.15);solid(2,.65,ez,2.8,1.7,1.7);perches.push({x:1,y:2.6,z:fz+s*6})}
  for(const[x,z]of[[9,fz],[-2,fz-1.6],[-2,fz+1.6]]){rod(steel,x,0,z,x,1.6,z,.13);t.cyl(dark,x,.42,z,.42,.42,.5,{rx:PI/2});solid(x,0,z,.6,1.2,.6)}
  // Boarding stairs up to the wing and over the top.
  stairs(1,fz-7.4-.42*8,0,1,2.6,1.4);pad(-9,fz-5,14,0,2);
  // The terminal: a long glass hall with a roof you can fight from.
  const h=4.6;for(let x=-X+2;x<=X-2;x+=6){block(white,x,0,-Z+12,.45,h,.45);block(white,x,0,-Z+.4,.45,h,.45)}
  for(let x=-X+5;x<X-3;x+=6){if(abs(x)<4||abs(abs(x)-20)<4)continue;deco(glass,x,.9,-Z+12,5.5,h-.9,.06);block(wall,x,0,-Z+12,5.55,.9,.2);for(const yy of[.9,2.6,h-.08])deco(steel,x,yy,-Z+12,5.55,.08,.12)}
  block(M('iron','#c7ccd1'),0,h,-Z+6.2,X*2-2,.3,12.4,{roof:true});rail(-X+1,-Z+12.3,X-1,-Z+12.3,h+.3);perches.push({x:-14,y:h+.3,z:-Z+7},{x:14,y:h+.3,z:-Z+7});
  stairs(-X+1.2,-Z+16+.42*0,1,0,h+.3,1.5);deco(concrete,-X+1.2+.42*16.5,h,-Z+14.6,2.4,.3,4.6);solid(-X+1.2+.42*16.5,h,-Z+14.6,2.4,.3,4.6);
  k.sign('DEPARTURES',0,h-.6,-Z+12.25,9,1.1,{bg:'#0d2038',fg:'#ffd23c',glow:.6});k.sign('GATE 14',-20,3.6,-Z+12.25,3,.7,{glow:.5});k.sign('GATE 15',20,3.6,-Z+12.25,3,.7,{glow:.5});
  // Inside: check-in desks, a baggage belt, security arches, seats.
  for(const x of[-18,-14,-10,10,14,18]){block(M('plaster','#dfe3e6'),x,0,-Z+3.4,2.2,1.05,1);deco(blue,x,1.05,-Z+3.4,2.3,.06,1.1);k.sign('CHECK IN',x,2.9,-Z+1,2,.5,{glow:.5})}
  block(dark,0,0,-Z+5.4,9,.6,2);deco(engine,0,.6,-Z+5.4,9.1,.06,2.1);for(const[x,c]of[[-3,'#8c2f22'],[-1,'#23508c'],[1.6,'#1f1f22'],[3.4,'#3d6b3a']]){block(plain(c,.6,0),x,.66,-Z+5.4,.9,.62,.5);deco(dark,x,1.28,-Z+5.4,.4,.14,.06)}
  for(const x of[-23,23]){for(const s of[-.8,.8])block(engine,x,0,-Z+8+s,.25,2.3,.2);deco(engine,x,2.3,-Z+8,.3,.2,1.8)}
  for(const x of[-7,7])for(let i=0;i<4;i++){deco(plain('#2a3542',.6,.2),x-1.2+i*.8,.45,-Z+9,.7,.08,.6);deco(plain('#2a3542',.6,.2),x-1.2+i*.8,.5,-Z+9.32,.7,.6,.08);if(!i)solid(x,0,-Z+9.1,3.2,.9,.7)}
  // Baggage carts, cargo tins and a fuel truck on the apron.
  for(const[x,z]of[[-18,0],[-15,0],[17,-1],[20,-1]]){block(M('iron','#8f969c'),x,.45,z,2.4,1.5,1.6);for(const a of[-.9,.9])for(const b of[-.7,.7])t.cyl(dark,x+a,.3,z+b,.3,.3,.2,{rx:PI/2});solid(x,0,z,2.4,.45,1.6)}
  block(plain('#c9a227',.4,.5),-24,0,13,2.4,2.3,2.4);t.cyl(engine,-19.6,1.7,13,1.2,1.2,5.6,{rz:PI/2});solid(-19.6,.4,13,5.6,2.6,2.4);perches.push({x:-19.6,y:3,z:13});
  k.container(23,12,6,2.6,'#3b5f86');k.container(23,12,3,2.6,'#8a8f92',2.5);stairs(23-3-.42*9+0,14.2,1,0,2.5,1.2);k.container(8,-2.5,2.6,4,'#a5522f');k.container(-8,-2.5,2.6,4,'#5e6b52');
  for(const[x,z]of[[-3,-2],[-2,-2.6],[12,1],[-12,3],[26,2],[-27,-2]])prop('crate',x,0,z,1.1,{ry:k.hash(x,z)});
  for(const[x,z]of[[15,16],[16,16.4],[-14,17],[28,-4]])prop('barrel',x,0,z,1.15);
  for(let x=-X+3;x<X;x+=4)k.paint(x,2.5,2.2,.18,'#e2b21c');k.words('14',-14,16,4,3,0,'#e2b21c');k.words('NO STEP',1,fz+6.8,2.6,.6,0,'#222',2.63);k.words('STAND 15',14,17,7,1.4,0,'#d9d4c4');
  for(const[x,z]of[[6,fz-7],[7,fz-7],[-14,fz+2],[15,fz+4],[16,fz-3]])k.cone(x,z);
  for(const[x,z]of[[2,fz-4],[2,fz+5],[-22,11],[18,0]])k.stain(x,z,2.6,.7);
  k.flood(-X+1,Z-1,8,PI*.75);k.flood(X-1,Z-1,8,-PI*.75);k.net(-X,Z,-6,Z,0,1.4,'#c9a227');k.net(6,Z,X,Z,0,1.4,'#c9a227');
  for(const s of[-1,1])for(let z=-Z+3;z<Z;z+=6)block(wall,s*(X+.15),0,z,.3,1.4,6);block(wall,0,0,-Z-.15,X*2,h,.3);block(wall,0,0,Z+.15,X*2,1.4,.3);
  k.debris(500);k.motes(200,'#dfe8f0');
  const far=t.floorOf(M('asphalt','#8f9499'),0,0,420,420,-.6);far.receiveShadow=false;
}

// ---------------------------------------------------------------- the hill town
function hillside(k){
  const{X,Z,M,plain,block,deco,rod,solid,stairs,pad,prop,perches,brick,wall,planks,steel,hash}=k,t=tools(k);
  t.floorOf(M('gravel','#a8896a'),0,0,X*2,Z*2);
  const colours=['#c85a3c','#3f8f8a','#d9a53c','#4d6fa8','#b7597a','#7c9a52','#e0ddd0'],paint=i=>M('plaster',colours[i%colours.length]),trim=plain('#efe8d8',.7,0);
  // Three terraces rise to the north; each is a solid step with houses on it.
  const terrace=(z0,z1,y)=>{block(brick,0,0,(z0+z1)/2,X*2-12,y,z1-z0);deco(wall,0,y-.12,z1+.06,X*2-12,.16,.2)};
  terrace(-Z,-13,4.2);terrace(-13,-6,2.1);
  for(const x of[-15,0,15]){stairs(x,-6+.42*6.5,0,-1,2.1,2.4);stairs(x+6,-13+.42*6.5,0,-1,2.1,2,2.1)}
  let n=0;for(const[x,y,z,w,d,h,doors]of[[-20,2.1,-10,5,4.6,3,'ns'],[-8,2.1,-10.2,4.4,4,2.8,'sw'],[9,2.1,-10,5.4,4.6,3.2,'se'],[20,2.1,-10.2,4,4,2.8,'sw'],[-14,4.2,-17,6,5,3.2,'se'],[2,4.2,-17.4,5,4.4,3,'sw'],[17,4.2,-17,6.4,5,3.4,'sw']]){t.house(x,z,w,d,h,paint(n++),trim,{y,doors})}
  // The bottom of the town: houses round a little pitch.
  for(const[x,z,w,d,h,doors]of[[-19,3,6,5,3.2,'nse'],[19,3,6,5,3.2,'nsw'],[-18,15,7,5,3,'ne'],[18,15,7,5,3,'nw'],[0,17.5,6,4.4,3,'nw']])t.house(x,z,w,d,h,paint(n++),trim,{doors});
  // Bridges and planks between the roofs.
  block(planks,-12.4,3.22,3,7.2,.12,1.2,{roof:true});block(planks,12.4,3.22,3,7.2,.12,1.2,{roof:true});stairs(-9+.42*11,3,-1,0,3.3,1.1);stairs(9-.42*11,3,1,0,3.3,1.1);
  stairs(-26.5,15+.42*5,0,-1,3.2,1.4);stairs(26.5,15+.42*5,0,-1,3.2,1.4);
  // The landmark: a red water tower with the town's name, on the top terrace.
  {const red=M('rust','#c4553a'),x=-25,z=-17,y=4.2;for(const a of[-1.4,1.4])for(const b of[-1.4,1.4])rod(steel,x+a,y,z+b,x+a*.6,y+7,z+b*.6,.1);for(const yy of[2.2,4.6])for(const[a,b,c,d]of[[-1,-1,1,-1],[1,-1,1,1],[1,1,-1,1],[-1,1,-1,-1]])rod(steel,x+a*1.2,y+yy,z+b*1.2,x+c*1.2,y+yy,z+d*1.2,.04);
    t.cyl(red,x,y+8.6,z,2,2,3.2);t.cyl(red,x,y+10.9,z,0,2.3,1.4);deco(planks,x,y+6.9,z,5,.14,5);solid(x,y+6.9,z,5,.14,5);solid(x,y+7,z,2.9,4,2.9);k.sign('VILA ALTA',x,y+8.6,z+2.06,3.2,1,{bg:'#f1e9d6',fg:'#8c2f22'});perches.push({x:x+2.1,y:y+7.1,z});pad(-25,-11,17,0,-2,2.1)}
  // The pitch.
  for(const[x,z,w,d]of[[0,1,14,.14],[0,11,14,.14],[-7,6,.14,10],[7,6,.14,10],[0,6,.14,10]])k.paint(x,z,w,d);
  for(const s of[-1,1]){const x=s*6.8;for(const z of[4.6,7.4])rod(trim,x,0,z,x,1.9,z,.06);rod(trim,x,1.9,4.6,x,1.9,7.4,.06);solid(x,0,4.6,.15,1.9,.15);solid(x,0,7.4,.15,1.9,.15);k.net(x+s*.8,4.6,x+s*.8,7.4,0,1.8,'#d8d4c8')}
  // Washing lines, roof tanks, dishes and cables overhead.
  for(const[x0,x1,y,z]of[[-15.8,-9,3.4,-1.5],[9,15.8,3.4,8.5],[-14,-5,5.6,-8]]){k.cable([[x0,z,y],[(x0+x1)/2,z,y-.35],[x1,z,y]],.012,'#222');for(let i=1;i<6;i++){const x=x0+(x1-x0)*i/6;deco(plain(colours[(i+2)%7],.9,0),x,y-1-(i%2)*.1,z,.55,.7,.03)}}
  for(const[x,y,z]of[[-21,3.42,4.5],[21,3.42,1.5],[-19,3.22,16],[10.5,5.52,-11],[-12,7.62,-18]]){t.cyl(plain('#2d6a9f',.45,.2),x,y+.6,z,.6,.65,1.1);solid(x,y,z,1.2,1.1,1.2)}
  for(const[x,y,z]of[[-17,3.9,2],[20,5.9,-9],[1,7.9,-18]]){rod(steel,x,y-.6,z,x,y,z,.03);t.shape(new k.THREE.SphereGeometry(.45,18,8,0,PI*2,0,.9),trim,x,y+.35,z,PI*.72)}
  for(const[x,z]of[[-4,-3],[4,-3],[-11,12],[11,12]]){block(brick,x,0,z,2.4,1.15,.4);deco(wall,x,1.15,z,2.5,.08,.5)}
  for(const[x,z]of[[-2,-4.6],[13,-2],[14,-2.4],[-24,8],[24,9]])prop('barrel',x,0,z,1.15,{ry:hash(x,z)*6});
  for(const[x,z]of[[-13,-2],[3,14],[-7,15],[25,-2]])prop('crate',x,0,z,1.1,{ry:hash(x,z)});
  for(let i=0;i<3;i++){prop('tyre',-9+i*.05,i*.34,18,.34,{lay:true,hit:false})}
  t.palm(-26,8,5.5);t.palm(26,-3,6);t.palm(10,17,4.6);
  k.sacks(-23,-3,PI/2,2);k.pallet(8,-4,.3,4);k.reel(24,18,.4);
  k.words('VILA ALTA FC',0,6,7,1.2,0,'#d9d4c4');for(const[x,z]of[[-12,6],[12,7],[0,-3],[-20,10]])k.stain(x,z,2,.6);
  pad(-3,14,14,0,-2);pad(25,-8,13,-2,0);
  for(const s of[-1,1])for(let z=-Z+3;z<Z;z+=6)block(wall,s*(X+.15),0,z,.3,z<-13?6:z<-6?4:2,6);block(wall,0,0,Z+.15,X*2,2,.3);block(wall,0,0,-Z-.15,X*2,6,.3);
  // The rest of the town, climbing away behind.
  for(let i=0;i<150;i++){const a=hash(i,3)*PI*2,r=38+hash(i,4)*60,x=cos(a)*r*1.15,z=sin(a)*r*.9;if(abs(x)<X+5&&abs(z)<Z+5)continue;const y=z<0?max(0,-z-Z)*.35:-1,w=3+hash(i,5)*4,h=3+hash(i,6)*4;const o=deco(paint(floor(hash(i,8)*7)),x,y-6,z,w,h+6,w*.8);o.castShadow=false;deco(wall,x,y+h,z,w+.3,.2,w*.8+.3).castShadow=false}
  const far=t.floorOf(M('gravel','#8a7256'),0,0,420,420,-6);far.receiveShadow=false;
  k.debris(1500,0,X-.5,Z-.5,0,0,'#93755a');k.motes(400);
}

// ---------------------------------------------------------------- the desert stop
function duststop(k){
  const{X,Z,M,plain,block,deco,rod,solid,stairs,rail,pad,prop,perches,wall,planks,rust,steel,dark,hash}=k,t=tools(k);
  const sand=M('gravel','#d2a76c'),cream=M('plaster','#e6d7b4'),red=plain('#b03a24',.4,.45),chrome=plain('#c9ced2',.15,1),glass=t.glass();
  const ground=t.floorOf(sand,0,0,X*2,Z*2);t.floorOf(M('asphalt','#a59a8c'),0,2,X*2,8,.012);for(let x=-X+2;x<X;x+=4)k.paint(x,2,2,.2,'#e2b21c');
  // The landmark: the petrol station canopy and its tall sign.
  for(const x of[-6,6])for(const z of[-10,-5])block(chrome,x,0,z,.4,4.2,.4);block(red,0,4.2,-7.5,15,.55,8,{roof:true});deco(cream,0,4.35,-3.45,15.1,.3,.08);perches.push({x:0,y:4.75,z:-7.5});
  k.sign('DUST STOP FUEL',0,4.5,-3.38,8,.6,{bg:'#b03a24',glow:.35});
  for(const x of[-3,3]){block(wall,x,0,-7.5,1.4,.25,3);for(const z of[-8.3,-6.7]){block(red,x,.25,z,.7,1.5,.45);deco(cream,x,1.75,z,.78,.35,.52);deco(dark,x,1.25,z+.24,.4,.32,.02);k.cable([[x+.38,z,1.3],[x+.75,z+.1,.5],[x+.45,z+.25,1]],.03)}}
  rod(steel,13,0,-3,13,10,-3,.22);k.sign('EAT',13,10.6,-3,3.4,1.6,{bg:'#f1e9d6',fg:'#b03a24',glow:.4});k.sign('GAS 2.19',13,8.9,-3,3.4,1,{bg:'#14322a',glow:.3});solid(13,0,-3,.5,10,.5);
  stairs(-7.6-.42*16,-7.5,1,0,4.75,1.4);
  // The diner, the garage and a motel row.
  t.house(15,-13,11,6,3.4,cream,red,{doors:'swe'});k.sign("ROSA'S DINER",15,4.1,-9.85,6,.8,{bg:'#1d3f6e',glow:.5});stairs(21+.42*11,-13,-1,0,3.62,1.2);
  for(let i=0;i<4;i++){const x=11.5+i*2.3;block(red,x,0,-14.6,1.5,.75,.6);block(chrome,x,0,-13.4,.9,.8,.9)}
  t.house(-18,-13,9,7,3.8,M('iron','#9a8a72'),rust,{doors:'sne',windows:false});k.sign('REPAIRS',-18,3.2,-9.4,4,.7,{bg:'#2b2b2e'});
  for(const[x,i]of[[-18,0],[-11,1],[11,2],[18,3]]){t.house(x,14,6,5,3,M('plaster',['#d8b48a','#a9c0b4'][i%2]),plain('#6e3a22',.7,0),{doors:'n'});k.sign('ROOM '+(i+1),x,2.6,11.45,1.6,.35)}
  block(planks,0,3.2,14,16,.14,1.4,{roof:true});for(const x of[-6,0,6])rod(planks,x,0,14,x,3.2,14,.1);
  // A broken bus across the road, a pickup and wrecks.
  const bus=(x,z,y=0)=>{const body=M('iron','#d39b1e');block(body,x,.7,z,9,1.2,2.6);deco(glass,x,1.9,z,8.6,.95,2.55);for(let i=-4;i<=4;i+=1.4)for(const s of[-1,1])deco(body,x+i,1.9,z+s*1.29,.14,.95,.06);block(body,x,2.85,z,9.1,.25,2.7,{roof:true});solid(x,1.9,z,8.6,.95,2.6);for(const a of[-3,3])for(const s of[-1,1])t.cyl(dark,x+a,.55,z+s*1.25,.55,.55,.4,{rx:PI/2});deco(dark,x+4.52,1.1,z,.04,.3,1.8);k.sign('SCHOOL BUS',x,1.35,z+1.33,3,.42,{bg:'#d39b1e',fg:'#14110c'});perches.push({x,y:3.1,z})};
  bus(-4,6);k.pallet(1.8,6,0,6);k.pallet(3.2,6,.1,3);
  for(const[x,z,c]of[[17,6,'#4b7d8c'],[-22,3,'#8c3a30']]){const body=plain(c,.45,.55);block(body,x,.45,z,4.4,.8,2);block(body,x-.5,1.25,z,1.8,.8,1.9);deco(glass,x-.5,1.35,z,1.85,.55,1.94);for(const a of[-1.5,1.5])for(const s of[-1,1])t.cyl(dark,x+a,.42,z+s,.42,.42,.35,{rx:PI/2})}
  // Wind pump, water tank, cacti, rocks and drums.
  {const x=-26,z=12;for(const a of[-1,1])for(const b of[-1,1])rod(rust,x+a,0,z+b,x+a*.25,8,z+b*.25,.07);const fan=new k.THREE.Group();k.group.add(fan);fan.position.set(x+.45,8.2,z);for(let i=0;i<12;i++){const a=deco(chrome,0,0,0,.04,1.5,.34);k.group.remove(a);a.position.set(0,sin(i*PI/6)*.9,cos(i*PI/6)*.9);a.rotation.x=PI/2-i*PI/6;fan.add(a)}k.ticks.push(s=>{fan.rotation.x=s*1.6});solid(x,0,z,2,8,2)}
  t.cyl(M('rust','#b8a488'),25,2.2,8,2,2,3);for(const[a,b]of[[-1.3,-1.3],[1.3,1.3],[-1.3,1.3],[1.3,-1.3]])rod(steel,25+a,0,8+b,25+a,.8,8+b,.12);solid(25,0,8,3.6,3.7,3.6);perches.push({x:25,y:3.75,z:8});stairs(25-.42*13-1.8,8,1,0,3.7,1.2);
  const cactus=plain('#4d6b33',.85,0),arm=(x,y,z,h,r)=>{t.cyl(cactus,x,y+h/2,z,r,r,h,{seg:12});t.ball(cactus,x,y+h,z,r)};
  for(const[x,z,h]of[[-28,-4,3],[27,-6,2.6],[-12,18,2.2],[5,-17,2.8],[28,17,3.2],[-8,-17,2]]){arm(x,0,z,h,.28);for(const s of[-1,1]){arm(x+s*.55,h*(.4+.1*s),z,h*.35,.17);rod(cactus,x,h*(.45+.1*s),z,x+s*.55,h*(.45+.1*s),z,.15)}solid(x,0,z,.7,h,.7)}
  for(let i=0;i<14;i++){const x=(hash(i,61)*2-1)*(X-3),z=(hash(i,62)>.5?1:-1)*(Z-1.5-hash(i,63)*2),r=.5+hash(i,64)*.8;t.shape(new k.THREE.DodecahedronGeometry(r,1),M('wall','#b98a5c'),x,r*.4,z,hash(i,1),hash(i,2),0);solid(x,0,z,r*1.4,r,r*1.4)}
  for(const[x,z]of[[-12,-4],[-12.8,-3.4],[9,9],[9.8,9.3],[22,-2],[-15,8]])prop('barrel',x,0,z,1.15,{ry:hash(x,z)*6});
  for(const[x,z]of[[-9,-2],[10,-2],[-2,10],[-24,-8],[8,17]])prop('crate',x,0,z,1.1,{ry:hash(x,z)});
  for(const[x,z]of[[-7,-1],[7,5],[23,-9]])prop('barrier',x,0,z,1.05,{ry:PI/2});
  k.stain(-3,-7.5,2.4,.85);k.stain(3,-7.5,2,.85);for(const[x,z]of[[-18,-7],[-4,8.4],[17,8]])k.stain(x,z,2.2,.7);
  k.container(23,-3.5,2.6,5,'#8a5230');pad(-26,-1,14,2,0);pad(26,0,14,-2,0);pad(0,-17,16,0,2);
  // Mesas and telegraph poles out to the horizon.
  for(let x=-90;x<=90;x+=18){rod(planks,x,0,Z+6,x,8,Z+6,.15);deco(planks,x,7.4,Z+6,.14,.14,2)}for(const dz of[-.8,.8])k.cable([[-90,Z+6+dz,7.5],[0,Z+6+dz,7.1],[90,Z+6+dz,7.5]],.02,'#222');
  for(let i=0;i<34;i++){const a=hash(i,3)*PI*2,r=90+hash(i,4)*110,h=10+hash(i,5)*30,w=10+hash(i,6)*22;t.cyl(M('wall',i%2?'#b5663c':'#a4552f'),cos(a)*r,h/2-2,sin(a)*r,w*.7,w,h,{seg:9}).castShadow=false}
  const far=t.floorOf(sand,0,0,500,500,-.05);far.receiveShadow=false;ground.receiveShadow=true;
  for(const s of[-1,1]){k.net(s*X,-Z,s*X,-3,0,1.3,'#8a5a30');k.net(s*X,7,s*X,Z,0,1.3,'#8a5a30')}
  k.debris(1900,0,X-.5,Z-.5,0,0,'#b08a60');k.motes(700,'#ffd9a0');
}

// ---------------------------------------------------------------- the cliff villa
function clifftop(k){
  const{X,Z,M,plain,block,deco,rod,solid,stairs,rail,pad,prop,perches,voids,wall,planks,steel,dark,hash}=k,t=tools(k);
  const white=M('plaster','#eeebe4'),stone=M('wall','#cfc4b0'),deck=M('planks','#b98a5a'),glass=t.glass(),lawn=M('gravel','#6f8a4a'),tile=M('floor','#e6e0d2');
  const pool={x0:-6,x1:6,z0:3,z1:11};voids.push(pool);
  // The terrace around the pool.
  t.floorOf(tile,0,(-Z+pool.z0)/2,X*2,pool.z0+Z);t.floorOf(tile,0,(pool.z1+Z)/2,X*2,Z-pool.z1);t.floorOf(deck,(-X+pool.x0)/2,7,X+pool.x0,8);t.floorOf(deck,(X+pool.x1)/2,7,X-pool.x1,8);
  {const w=M('plaster','#2aa7b5');deco(w,0,-2.2,7,12,.2,8);for(const z of[3,11])deco(w,0,-2.2,z,12,2.2,.12);for(const x of[-6,6])deco(w,x,-2.2,7,.12,2.2,8);const water=plain('#36b6c9',.03,.35);water.transparent=true;water.opacity=.62;water.depthWrite=false;deco(water,0,-.35,7,11.9,.05,7.9);
    // A stepping stone over the water, and shallows you can stand in.
    block(tile,0,-.5,7,2,.5,8,{roof:true});voids.length=0;voids.push({x0:-6,x1:-1,z0:3,z1:11},{x0:1,x1:6,z0:3,z1:11});for(const x of[-1,1])deco(stone,x,0,7,.12,.04,8)}
  // The landmark: the white villa, two floors with a flat roof and glass rails.
  for(const x of[-14,-7,0,7,14])for(const z of[-16,-9])block(white,x,0,z,.4,3.4,.4);
  block(white,0,3.4,-12.5,30,.35,8.4,{roof:true});rail(-15,-8.4,-4,-8.4,3.75);rail(4,-8.4,15,-8.4,3.75);deco(glass,-9.5,3.8,-8.35,11,.9,.04);deco(glass,9.5,3.8,-8.35,11,.9,.04);
  for(const[x,w]of[[-10.5,7],[10.5,7]]){block(white,x,0,-16.2,w,3.4,.4);block(white,x,3.75,-16,w,3,.4);deco(glass,x,.4,-12.2,.06,2.8,5)}
  for(const x of[-14,-3,3,14])block(white,x,3.75,-14,.4,3,.4);block(white,0,6.75,-14.2,30,.35,4.8,{roof:true});deco(glass,0,4,-15.9,13,2.6,.05);for(let x=-6;x<=6;x+=3)deco(steel,x,3.75,-15.9,.08,3,.1);
  perches.push({x:-9,y:3.75,z:-10},{x:9,y:3.75,z:-10},{x:0,y:7.1,z:-14});
  stairs(-15.9-.42*13,-10,1,0,3.75,1.6);stairs(15.9+.42*13,-10,-1,0,3.75,1.6);stairs(-5.6+.42*0,-13.6,1,0,3.35,1.2,3.75);
  k.sign('CASA ALDERA',0,3.1,-8.9,4,.5,{bg:'#14110c',fg:'#e8c87a',glow:.3});
  // Sofas, a bar, loungers and umbrellas.
  for(const x of[-9,9]){block(plain('#3a4550',.9,0),x,0,-13,3,.45,1.2);block(plain('#3a4550',.9,0),x,.45,-13.45,3,.55,.3);deco(planks,x,.3,-11.4,1.4,.08,.7)}
  block(stone,0,0,-13.5,5,1.1,.9);deco(planks,0,1.1,-13.5,5.3,.08,1.1);for(let i=0;i<9;i++)t.cyl(plain(['#2f6b3a','#7a3322','#c9a227'][i%3],.15,.3),-1.8+i*.45,1.33,-13.6,.05,.08,.32,{seg:8});
  for(const[x,z]of[[-10,5],[-10,9],[10,5],[10,9]]){deco(plain('#e9e4d8',.8,0),x,.3,z,2,.12,.75);deco(planks,x,0,z,1.8,.3,.6);deco(plain('#e9e4d8',.8,0),x+(x<0?-.9:.9),.42,z,.4,.4,.72)}
  for(const[x,z,c]of[[-12,7,'#c85a3c'],[12,7,'#2d6a9f']]){rod(steel,x,0,z,x,2.6,z,.05);t.cyl(plain(c,.8,0),x,2.75,z,0,1.8,.55,{seg:12});solid(x,0,z,.2,2.6,.2)}
  // Planters, garden walls, olive trees and palms.
  const olive=(x,z)=>{t.cyl(M('planks','#7a6a4c'),x,.9,z,.14,.24,1.8,{seg:8});for(let i=0;i<9;i++)t.shape(new k.THREE.IcosahedronGeometry(.5+hash(i,x)*.3,1),plain(i%2?'#6d7f52':'#586b40',.9,0),x+(hash(i,1)-.5)*1.5,2+hash(i,2)*.9,z+(hash(i,3)-.5)*1.5);solid(x,0,z,.5,2,.5)};
  for(const[x,z]of[[-18,0],[18,0],[-22,14],[22,14]]){block(stone,x,0,z,2.6,.8,2.6);t.floorOf(lawn,x,z,2.3,2.3,.82);olive(x,z)}
  for(const[x,z,h]of[[-26,-15,6],[26,-15,6.5],[-26,16,5],[26,16,5.5],[-8,17,4.5],[8,17,5]])t.palm(x,z,h);
  for(const[x,z,w,d]of[[-10,-2,5,.5],[10,-2,5,.5],[0,15,6,.5],[-17,8,.5,6],[17,8,.5,6]]){block(stone,x,0,z,w,1.1,d);deco(tile,x,1.1,z,w+.12,.08,d+.12)}
  // A garage with a car, and a pergola.
  t.house(22,-2,7,6,3,white,plain('#3a3f45',.5,.5),{doors:'wn',windows:false});stairs(22,1+.42*10.5,0,-1,3.22,1.3);
  for(const x of[-25,-19])for(const z of[-4,2])rod(deck,x,0,z,x,2.9,z,.12);for(let z=-4;z<=2;z+=.75)deco(deck,-22,2.9,z,7,.12,.18);block(deck,-22,3.02,-1,7,.1,1.6,{roof:true});stairs(-22-3.5-.42*10,-1,1,0,3.1,1.1);
  pad(-2,-3,13,0,-2);pad(13,13,14,-1.5,-2);pad(-13,13,14,1.5,-2);
  for(const[x,z]of[[15,6],[-15,3],[3,-4],[-24,8]])prop('crate',x,0,z,1.1,{ry:hash(x,z)});prop('tub',24,0,9,.9);prop('barrel',20,0,8,1.1);
  // The edge: glass all round, the cliff below and the sea far down.
  for(const s of[-1,1]){rail(-X,s*Z,X,s*Z,0);rail(s*X,-Z,s*X,Z,0);deco(glass,0,.05,s*Z,X*2,.9,.03);deco(glass,s*X,.05,0,.03,.9,Z*2);solid(0,0,s*(Z+.1),X*2,1,.2);solid(s*(X+.1),0,0,.2,1,Z*2)}
  const rock=M('wall','#a58d6c');deco(rock,0,-30,0,X*2,29.5,Z*2).castShadow=false;
  for(let i=0;i<90;i++){const a=i/90*PI*2,x=cos(a)*(X+1),z=sin(a)*(Z+1),r=2.5+hash(i,8)*4;const o=t.shape(new k.THREE.DodecahedronGeometry(r,1),rock,max(-X-1,min(X+1,x*1.35)),-r-1-hash(i,9)*20,max(-Z-1,min(Z+1,z*1.35)),hash(i,1),hash(i,2),0);o.scale.y=1.9}
  t.sea(-30);for(let i=0;i<16;i++){const a=hash(i,3)*PI*2,r=110+hash(i,4)*130;t.cyl(M('wall','#6f7a5a'),cos(a)*r,-24,sin(a)*r,2,16+hash(i,5)*20,12+hash(i,6)*22,{seg:8}).castShadow=false}
  k.debris(350,0,X-.5,Z-.5,0,0,'#a59c8c');k.motes(200);
}

// ---------------------------------------------------------------- the carrier
function flightdeck(k){
  const{X,Z,M,plain,block,deco,rod,solid,stairs,rail,pad,prop,perches,voids,wall,steel,dark,yellow,rust,hash}=k,t=tools(k);
  const deck=M('asphalt','#7d848b'),hull=M('iron','#7b848c'),grey=M('wall','#8d969e'),jet=plain('#6f7b86',.34,.7),glass=plain('#16303f',.05,.9);
  // Two lift wells you can fall down.
  const lifts=[{x0:-18,x1:-11,z0:-4,z1:4},{x0:11,x1:18,z0:-4,z1:4}];voids.push(...lifts);
  for(const[x,w]of[[(-X-18)/2,X-18],[0,22],[(X+18)/2,X-18]])t.floorOf(deck,x,0,w,Z*2);for(const x of[-14.5,14.5])for(const s of[-1,1])t.floorOf(deck,x,s*(Z+4)/2,7,Z-4);
  for(const v of lifts){const cx=(v.x0+v.x1)/2;for(const z of[v.z0,v.z1])deco(grey,cx,-6,z,7,5.5,.2);for(const x of[v.x0,v.x1])deco(grey,x,-6,0,.2,5.5,8);k.stripes(cx,v.z0-.35,7.4,.45);k.stripes(cx,v.z1+.35,7.4,.45);k.stripes(v.x0-.35,0,8.4,.45,PI/2);k.stripes(v.x1+.35,0,8.4,.45,PI/2)}
  // Runway paint, catapults and numbers.
  for(let x=-X+3;x<X;x+=3.4){k.paint(x,6,2,.22,'#e8e4d6');k.paint(x,13,2,.22,'#e8e4d6')}for(const z of[-Z+.6,Z-.6])k.paint(0,z,X*2-2,.25,'#e2b21c');
  for(const z of[8.6,11]){deco(dark,2,0,z,50,.02,.16);deco(steel,2,.02,z-.14,50,.012,.05);deco(steel,2,.02,z+.14,50,.012,.05)}
  k.words('73',-26,6,6,4.5,-PI/2,'#e8e4d6');k.words('DANGER  JET BLAST',22,12,9,1,0,'#c9442e');k.words('FOUL LINE',0,3,6,.9,0,'#c9442e');
  // The landmark: the island, with its mast, radar and big number.
  block(grey,0,0,-13,12,3.6,6);block(grey,1,3.6,-13.4,8,3,5);block(grey,2,6.6,-13.6,5,2.4,4);perches.push({x:-4,y:3.6,z:-11.5},{x:-1.5,y:6.6,z:-12},{x:2,y:9,z:-13.6});
  for(const[y,x,w,z]of[[4.9,1,7.6,-10.86],[7.7,2,4.6,-11.56]]){deco(glass,x,y,z,w,.9,.06);for(let i=-w/2;i<=w/2;i+=.9)deco(steel,x+i,y,z+.04,.07,.9,.04);deco(dark,x,y+.9,z+.06,w+.3,.1,.3)}
  k.sign('73',-2,2,-9.95,2.6,2.2,{bg:'#8d969e',fg:'#14181c'});
  rod(steel,3,9,-14,3,15,-14,.18);for(const y of[10.6,12.4,14]){rod(steel,1.4,y,-14,4.6,y,-14,.06);t.ball(plain('#e9e6dc',.5,0),1.4,y+.2,-14,.22);t.ball(plain('#e9e6dc',.5,0),4.6,y+.2,-14,.22)}
  {const dish=new k.THREE.Group();k.group.add(dish);dish.position.set(3,15.2,-14);const a=deco(jet,0,0,0,2.8,.7,.16);k.group.remove(a);dish.add(a);k.ticks.push(s=>{dish.rotation.y=s*1.4})}
  rail(-6,-10,6,-10,3.6);stairs(-6-.42*12,-13,1,0,3.6,1.4);stairs(5+.42*10,-14.6,-1,0,3,1.2,3.6);
  // Jets parked along the deck; their wings make cover and perches.
  const plane=(x,z,ry,folded=false)=>{const g=new k.THREE.Group();g.position.set(x,0,z);g.rotation.y=ry;k.group.add(g);const take=o=>{k.group.remove(o);g.add(o);return o};
    take(t.cyl(jet,0,1.55,0,.62,.72,6.2,{rz:PI/2}));take(t.cyl(jet,4.1,1.55,0,0,.62,2,{rz:-PI/2}));const c=take(t.ball(glass,1.9,2.05,0,.55,1.9,.9,.85));
    const tri=(pts,y,m=jet,depth=.12)=>{const s=new k.THREE.Shape();s.moveTo(...pts[0]);for(const p of pts.slice(1))s.lineTo(...p);s.closePath();const e=new k.THREE.ExtrudeGeometry(s,{depth,bevelEnabled:false});return take(t.shape(e,m,0,y,0))};
    for(const s of[-1,1]){const w=tri([[1,s*.6],[-1.6,s*(folded?2:4.4)],[-2.6,s*(folded?2:4.4)],[-2.4,s*.6]],1.5);w.rotation.x=PI/2;const h=tri([[-2.4,s*.5],[-3.6,s*2.2],[-4.2,s*2.2],[-3.6,s*.5]],1.6);h.rotation.x=PI/2;
      const f=tri([[-1.8,0],[-3.5,0],[-3.9,1.9],[-3.1,1.9]],1.9,jet,.1);f.position.z=s*.55;f.rotation.x=s*.24;
      take(t.cyl(dark,-3.35,1.5,s*.34,.3,.36,.6,{rz:PI/2}));take(t.cyl(plain('#d9dde0',.4,.4),-.4,1.15,s*1.9,.12,.12,2.2,{rz:PI/2}));take(t.cyl(dark,-.8,.35,s*.9,.35,.35,.25,{rx:PI/2}));take(rod(steel,-.8,.35,s*.9,-.6,1.3,s*.5,.07))}
    take(t.cyl(dark,2.8,.28,0,.28,.28,.2,{rx:PI/2}));take(rod(steel,2.8,.28,0,2.6,1.2,0,.07));
    const cs=abs(cos(ry)),sn=abs(sin(ry));solid(x,.9,z,8*cs+1.4*sn,1.4,8*sn+1.4*cs);solid(x-cos(ry)*1.2,1.4,z+sin(ry)*1.2,2*cs+(folded?3.6:7.6)*sn,.24,2*sn+(folded?3.6:7.6)*cs,{roof:true});perches.push({x,y:2.35,z})};
  plane(-23,-11,-.5);plane(-14,-12,-.6,true);plane(15,-12,-2.5,true);plane(24,-11,-2.6);plane(20,14,PI);
  // A helicopter, tugs, ordnance and blast shields.
  {const x=-20,z=13,body=plain('#3f4a3c',.4,.55);t.ball(body,x,1.7,z,1.2,1.8,1,1);t.ball(glass,x+1.5,1.8,z,.9,1.2,.9,.95);t.cyl(body,x-3.4,2,z,.22,.5,4,{rz:PI/2});deco(body,x-5.4,2,z,.5,1.5,.12);rod(steel,x,2.7,z,x,3.4,z,.12);const rotor=new k.THREE.Group();rotor.position.set(x,3.4,z);k.group.add(rotor);for(const r of[0,PI/2]){const a=deco(dark,0,0,0,9,.06,.35);k.group.remove(a);a.rotation.y=r;rotor.add(a)}for(const s of[-1,1]){rod(steel,x-1.4,.15,z+s*1.1,x+1.6,.15,z+s*1.1,.07);rod(steel,x,.15,z+s*1.1,x,1,z+s*.6,.07)}solid(x,.5,z,4.4,2.2,2.4)}
  for(const[x,z]of[[-4,-5],[6,-6],[27,4]]){block(yellow,x,.35,z,2.4,.7,1.4);deco(dark,x-.5,1.05,z,.8,.6,1.1);for(const a of[-.8,.8])for(const s of[-1,1])t.cyl(dark,x+a,.35,z+s*.7,.35,.35,.28,{rx:PI/2});solid(x,0,z,2.4,.35,1.4)}
  for(const x of[-8,10]){const g=deco(hull,x,0,15.6,.25,2.4,3.6);solid(x,0,15.6,.25,2.4,3.6);g.rotation.z=.18;rod(steel,x+1.4,0,15.6,x+.2,1.6,15.6,.1)}
  k.container(-6,1,5.6,2.6,'#56616b');k.container(7,0,2.6,5,'#8c3a30');k.container(0,-2,2.6,2.6,'#c9a227');k.container(0,-2,2.6,2.6,'#56616b',2.5);stairs(-1.3-.42*9,-2,1,0,2.5,1.2);
  for(const[x,z]of[[-9,-6],[9,5],[10,5.4],[23,2],[-26,2],[3,15]])prop('crate',x,0,z,1.1,{ry:hash(x,z)});
  for(const[x,z]of[[-5,-8],[-5.8,-8.3],[25,8],[-24,-4],[13,-7]])prop('barrel',x,0,z,1.15,{ry:hash(x,z)*6});
  pad(-26,9,15,2,0);pad(27,-4,15,-2,0);pad(0,16,16,0,-2.5);
  for(const[x,z]of[[-14,9],[6,10],[20,8],[-4,12],[16,-8]])k.stain(x,z,2.6,.75);
  // The ship's sides, the deck-edge nets, and the sea.
  for(const s of[-1,1]){k.net(-X,s*(Z+.5),-12,s*(Z+.5),-.6,.6,'#3a4046');k.net(12,s*(Z+.5),X,s*(Z+.5),-.6,.6,'#3a4046');rail(-X,s*Z,-22,s*Z,0);rail(22,s*Z,X,s*Z,0);deco(hull,0,-9,s*(Z-.1),X*2,8.4,.3);deco(hull,s*(X-.1),-9,0,.3,8.4,Z*2);solid(s*(X+.1),0,0,.2,1.1,Z*2);deco(hull,s*(X+.1),0,0,.2,1.1,Z*2)}
  for(let x=-X+4;x<X;x+=8)for(const s of[-1,1])deco(yellow,x,0,s*(Z-.15),.5,.18,.25);
  t.sea(-11,'#173242');
  // Escort ships on the horizon.
  for(const[x,z]of[[-120,90],[140,-70],[60,150]]){const a=deco(hull,x,-11,z,34,4,7),b=deco(grey,x,-7,z,12,5,5);a.castShadow=b.castShadow=false;rod(steel,x,-2,z,x,8,z,.3)}
  k.debris(220,0,X-.5,Z-.5,0,0,'#5d646b');
}

export const LAYOUTS={departures,hillside,duststop,clifftop,flightdeck};
