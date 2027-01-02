// The small things that make a place look used: paint, stains, litter, pallets, sacks, pipes, lamps and netting.
import * as THREE from 'three';
const{PI,sin,cos,max,min,abs,floor}=Math;

export function detail(k){
  const{group,geos,mats,hash,mesh,deco,rod,solid,plain,M,ticks,X,Z}=k;
  const canvasMat=(id,w,h,draw,o={})=>{if(mats[id])return mats[id];const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;t.userData.made=true;
    return mats[id]=new THREE.MeshStandardMaterial({map:t,roughness:.75,...o})};
  const flatGeo=(w,d)=>{const g=new THREE.PlaneGeometry(w,d);g.rotateX(-PI/2);geos.push(g);return g};
  // A picture laid on the ground.
  const decal=(m,x,z,w,d,ry=0,y=.02)=>{const o=mesh(flatGeo(w,d),m,x,y+hash(x,z)*.004,z);o.rotation.y=ry;o.castShadow=false;return o};
  const over={transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2};
  const stain=(x,z,r,dark=.55,y=.02)=>decal(canvasMat('stain'+dark,256,256,(g)=>{for(let i=0;i<70;i++){const a=hash(i,1)*6.28,d=hash(i,2)**.7*90,rr=12+hash(i,3)*40,px=128+cos(a)*d,py=128+sin(a)*d,gr=g.createRadialGradient(px,py,0,px,py,rr);gr.addColorStop(0,`rgba(16,13,10,${dark*.28})`);gr.addColorStop(1,'rgba(16,13,10,0)');g.fillStyle=gr;g.beginPath();g.arc(px,py,rr,0,7);g.fill()}},{...over,roughness:.35}),x,z,r*2,r*2,hash(x,z)*6,y);
  // Worn road paint: a bar, dashes, an arrow, a parking bay or stencilled words.
  const worn=(g,w,h)=>{g.globalCompositeOperation='destination-out';for(let i=0;i<w*h/90;i++){g.globalAlpha=hash(i,9)*.8;g.fillRect(hash(i,4)*w,hash(i,5)*h,1+hash(i,6)*5,1+hash(i,7)*3)}g.globalAlpha=1;g.globalCompositeOperation='source-over'};
  const paint=(x,z,w,d,color='#d9d4c4',ry=0,y=.022)=>decal(canvasMat('bar'+color+(w>d*3?'l':w*3<d?'t':'s'),w>d*3?512:64,w*3<d?512:64,(g,W,H)=>{g.fillStyle=color;g.fillRect(0,0,W,H);worn(g,W,H)},over),x,z,w,d,ry,y);
  const words=(text,x,z,w,d,ry=0,color='#d9d4c4',y=.025)=>decal(canvasMat('w'+text+color,512,Math.max(64,Math.round(512*d/w)),(g,W,H)=>{g.fillStyle=color;g.font=`900 ${Math.floor(H*.82)}px "Arial Narrow",Impact,sans-serif`;g.textAlign='center';g.textBaseline='middle';g.fillText(text,W/2,H*.54,W*.96);worn(g,W,H)},over),x,z,w,d,ry,y);
  const stripes=(x,z,w,d,ry=0,y=.02)=>decal(canvasMat('stripes',512,64,(g,W,H)=>{g.fillStyle='#c79d1c';g.fillRect(0,0,W,H);g.fillStyle='#17140f';for(let i=-1;i<10;i++){g.beginPath();g.moveTo(i*64,H);g.lineTo(i*64+32,H);g.lineTo(i*64+64,0);g.lineTo(i*64+32,0);g.fill()}worn(g,W,H)},over),x,z,w,d,ry,y);
  // A board on a wall or a post, facing +z until turned.
  const sign=(text,x,y,z,w,h,{bg='#1d3f6e',fg='#f2efe6',ry=0,glow=0}={})=>{const m=canvasMat('s'+text+bg+w,512,Math.round(512*h/w),(g,W,H)=>{g.fillStyle=bg;g.fillRect(0,0,W,H);g.strokeStyle=fg;g.lineWidth=6;g.strokeRect(10,10,W-20,H-20);g.fillStyle=fg;g.font=`900 ${Math.floor(H*.56)}px "Arial Narrow",Impact,sans-serif`;g.textAlign='center';g.textBaseline='middle';g.fillText(text,W/2,H*.54,W*.86);for(let i=0;i<500;i++){g.fillStyle=`rgba(40,25,10,${hash(i,3)*.18})`;g.fillRect(hash(i,1)*W,hash(i,2)*H,2+hash(i,4)*8,2+hash(i,5)*14)}});
    if(glow){m.emissive.set('#ffffff');m.emissiveMap=m.map;m.emissiveIntensity=glow}const g=new THREE.PlaneGeometry(w,h);geos.push(g);const o=mesh(g,m,x,y,z);o.rotation.y=ry;return o};
  // Grit, chips and litter, drawn in one go.
  const debris=(n=1400,y=0,ax=X-.5,az=Z-.5,cx=0,cz=0,tint='#8d857a')=>{const make=(geo,color,count,lo,hi,flat,seed)=>{geos.push(geo);const inst=new THREE.InstancedMesh(geo,plain(color,.95,0),count),o=new THREE.Object3D();
      for(let i=0;i<count;i++){const x=cx+(hash(i,seed)*2-1)*ax,z=cz+(hash(i,seed+1)*2-1)*az;if(!k.onGround(x,z)){o.scale.setScalar(0)}else{o.position.set(x,y+.012,z);o.rotation.set(flat?0:hash(i,seed+2)*3,hash(i,seed+3)*6,flat?0:hash(i,seed+4)*3);o.scale.setScalar(lo+hash(i,seed+5)**3*(hi-lo))}o.updateMatrix();inst.setMatrixAt(i,o.matrix)}
      inst.castShadow=!flat;inst.receiveShadow=true;group.add(inst)};
    make(new THREE.DodecahedronGeometry(1,0),tint,n,.012,.09,false,11);make(new THREE.BoxGeometry(1,.05,1.4),'#c9c3b4',floor(n/14),.08,.24,true,31);make(new THREE.BoxGeometry(3,.18,.4),'#5d452c',floor(n/22),.06,.2,false,51)};
  k.onGround=(x,z)=>!k.voids.some(v=>x>v.x0-.2&&x<v.x1+.2&&z>v.z0-.2&&z<v.z1+.2);
  const pallet=(x,z,ry=0,n=1,y=0)=>{for(let i=0;i<n;i++){const g=new THREE.Group();group.add(g);g.position.set(x+hash(i,x)*.06,y+i*.16,z);g.rotation.y=ry+hash(i,z)*.12;
      for(const dz of[-.5,0,.5]){const a=deco(M('planks'),0,0,dz,1.25,.09,.12);group.remove(a);g.add(a)}for(let j=0;j<7;j++){const a=deco(M('planks','#d8c3a0'),-.54+j*.18,.09,0,.14,.04,1.14);group.remove(a);g.add(a)}}solid(x,y,z,1.25,n*.16,1.14)};
  // Sacks of cement, slumped on a pallet.
  const sacks=(x,z,ry=0,rows=3)=>{pallet(x,z,ry);const label=canvasMat('sack',256,128,(g,W,H)=>{g.fillStyle='#b9ad93';g.fillRect(0,0,W,H);g.fillStyle='#8c2f22';g.fillRect(0,40,W,34);g.fillStyle='#f0e8d8';g.font='900 30px "Arial Narrow",sans-serif';g.textAlign='center';g.fillText('CEMENT 25KG',W/2,68);for(let i=0;i<900;i++){g.fillStyle=`rgba(70,60,45,${hash(i,1)*.3})`;g.fillRect(hash(i,2)*W,hash(i,3)*H,3,3)}},{roughness:.95});
    const g=new THREE.SphereGeometry(1,14,10),p=g.attributes.position;for(let i=0;i<p.count;i++){const v=[p.getX(i),p.getY(i),p.getZ(i)];p.setXYZ(i,...v.map((c,j)=>Math.sign(c)*abs(c)**(j===1?.8:.35)))}g.computeVertexNormals();geos.push(g);
    for(let r=0;r<rows;r++)for(let i=0;i<4-r;i++){const o=mesh(g,label,0,0,0);o.scale.set(.27,.11,.46);const a=ry,dx=(i-(3-r)/2)*.55;o.position.set(x+cos(a)*dx,.27+r*.2,z-sin(a)*dx);o.rotation.y=a+(hash(i,r)-.5)*.2}solid(x,.13,z,1.6,rows*.2+.1,1.1)};
  const pipes=(x,z,ry=0,len=5,r=.24,color='#7c4a2c')=>{const m=plain(color,.5,.7),g=new THREE.CylinderGeometry(r,r,len,18,1,true);geos.push(g);m.side=THREE.DoubleSide;const holder=new THREE.Group();holder.position.set(x,0,z);holder.rotation.y=ry;group.add(holder);
    for(let row=0;row<3;row++)for(let i=0;i<4-row;i++){const o=mesh(g,m,0,0,0);group.remove(o);o.rotation.z=PI/2;o.position.set(0,r+row*r*1.74,(i-(3-row)/2)*r*2.04);holder.add(o)}
    const c=abs(cos(ry)),s=abs(sin(ry));solid(x,0,z,len*c+r*8*s,r*5,len*s+r*8*c)};
  const reel=(x,z,ry=0,r=.7)=>{const wood=M('planks'),holder=new THREE.Group();holder.position.set(x,r,z);holder.rotation.y=ry;group.add(holder);const add=(g,m,px)=>{geos.push(g);const o=mesh(g,m,0,0,0);group.remove(o);o.rotation.z=PI/2;o.position.x=px;holder.add(o)};
    for(const s of[-1,1])add(new THREE.CylinderGeometry(r,r,.09,24),wood,s*.38);add(new THREE.CylinderGeometry(r*.55,r*.55,.68,20),plain('#1b1b1d',.6,.3),0);solid(x,0,z,1.1,r*2,1.1)};
  const cone=(x,z,y=0)=>{const orange=plain('#d8561b',.6,0),g=new THREE.CylinderGeometry(.035,.17,.62,14),b=new THREE.CylinderGeometry(.087,.112,.12,14);geos.push(g,b);mesh(g,orange,x,y+.34,z);mesh(b,plain('#e9e6dc',.5,0),x,y+.34,z);deco(plain('#1b1a18',.9,0),x,y,z,.42,.04,.42)};
  // A lamp tower; its lamps glow.
  const flood=(x,z,h=6,ry=0)=>{const pole=plain('#55595d',.4,.85);for(const[a,b]of[[-.5,-.4],[.5,-.4],[0,.5]])rod(pole,x+a,0,z+b,x,1.3,z,.04);rod(pole,x,1,z,x,h,z,.07);const lamp=plain('#fff2d0',.2,0);lamp.emissive.set('#ffe6b0');lamp.emissiveIntensity=3;
    const g=new THREE.Group();g.position.set(x,h,z);g.rotation.y=ry;group.add(g);for(const dx of[-.42,0,.42]){const a=deco(plain('#222427',.6,.5),dx,0,0,.36,.3,.22),b=deco(lamp,dx,.03,.115,.3,.23,.02);group.remove(a,b);g.add(a,b)}solid(x,0,z,.4,h,.4)};
  // Orange builder's netting along a line.
  const net=(x0,z0,x1,z1,y=0,h=1.1,color='#e0661c')=>{const len=Math.hypot(x1-x0,z1-z0),m=canvasMat('net'+color,128,128,(g,W,H)=>{g.strokeStyle=color;g.lineWidth=5;for(let i=-128;i<256;i+=16){g.beginPath();g.moveTo(i,0);g.lineTo(i+128,128);g.moveTo(i+128,0);g.lineTo(i,128);g.stroke()}g.fillStyle=color;g.fillRect(0,0,W,8);g.fillRect(0,H-8,W,8)},{transparent:true,alphaTest:.35,side:THREE.DoubleSide,roughness:.8});
    const g=new THREE.PlaneGeometry(len,h,24,2),p=g.attributes.position,uv=g.attributes.uv;for(let i=0;i<p.count;i++){p.setZ(i,sin(p.getX(i)*2.3)*.05*(1-abs(p.getY(i))/h));uv.setX(i,uv.getX(i)*len/h)}m.map.wrapS=THREE.RepeatWrapping;g.computeVertexNormals();geos.push(g);const o=mesh(g,m,(x0+x1)/2,y+h/2,(z0+z1)/2);o.rotation.y=-Math.atan2(z1-z0,x1-x0);for(let i=0;i<=len/2.4;i++){const t=min(1,i*2.4/len);rod(plain('#4b4f52',.45,.85),x0+(x1-x0)*t,y,z0+(z1-z0)*t,x0+(x1-x0)*t,y+h+.08,z0+(z1-z0)*t,.03)}};
  const cable=(points,r=.035,color='#121214')=>{const g=new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points.map(p=>new THREE.Vector3(p[0],p[2]??.04,p[1]))),80,r,6);geos.push(g);mesh(g,plain(color,.55,.1),0,0,0)};
  // Dust hanging in the light.
  const motes=(n=500,color='#ffe8c0')=>{const a=new Float32Array(n*3);for(let i=0;i<n;i++)a.set([(hash(i,91)*2-1)*X,hash(i,92)*7,(hash(i,93)*2-1)*Z],i*3);const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(a,3));geos.push(g);
    const m=mats.motes=new THREE.PointsMaterial({color,size:.035,transparent:true,opacity:.5,depthWrite:false}),p=new THREE.Points(g,m);p.frustumCulled=false;group.add(p);ticks.push(t=>{p.position.set(sin(t*.07)*1.5,sin(t*.23)*.25,cos(t*.05)*1.5)})};

  const dressSkyline=()=>{
    for(const[z0,z1]of[[-8,-1.5],[1.5,8]]){for(const x of[-4.45,4.45])stripes(x,(z0+z1)/2,z1-z0+.9,.4,PI/2);for(const z of[z0-.45,z1+.45])stripes(0,z,8.5,.4)}
    words('LEVEL 42',-12.5,0,6,1.5,PI/2,'#d6b13a');words('LEVEL 42',11,-2,6,1.5,-PI/2,'#d6b13a');words('DANGER  OPEN SHAFT',0,0,7,.8,0,'#c9442e');
    for(let x=-18;x<=18;x+=2.6)paint(x,-6.2+(x<-8?-6:0),1.5,.12);
    for(const[x,z,r,d]of[[-14,8,2.6,.7],[10,9,2,.5],[-8,-12,3,.6],[6,-8,1.5,.8],[17,13,2.4,.5],[-22,3,2,.6],[2,10,3.2,.4],[-11,-2,1.6,.7],[24,-11,2.2,.6],[12,0,1.8,.5]])stain(x,z,r,d);
    sacks(-16,-10,0);sacks(15,9.5,PI/2,2);sacks(3.5,16,0,2);pallet(-16,14,.2,6);pallet(21,-11,-.1,4);pallet(-6,-6,.5,2);
    pipes(-8,10.5,0,4.6);pipes(23,-14,PI/2,4,.2,'#3f6b8a');pipes(-26,-15.5,0,3.6,.18,'#8a8d90');
    reel(-3,-6,.6);reel(-2.1,-7.3,1.7,.55);reel(17,11,.3);
    for(const[x,z]of[[-5,-1],[-5,.2],[5,-9],[5,1],[-4.8,9],[4.8,9],[14,-14],[15,-14.4],[-22,6],[9,6]])cone(x,z);
    flood(-27,-17,6.5,.8);flood(27,17,6.5,-2.4);flood(-27,17,6.5,2.3);flood(27,-17,6.5,-.8);
    net(-X,6,-X,15);net(X,-15,X,-6);net(-13,Z,-3,Z,6.2,1,'#2f7a4a');net(8,Z,20,Z,0,1.1);net(-22,-Z,-12,-Z);
    cable([[-27,-17],[-18,-11],[-9,-10],[-6,-3],[-6,7],[-9,14]]);cable([[27,17],[20,12],[12,8],[9,3],[12,-6],[22,-12],[27,-17]],.045,'#c98f12');
    sign('DANGER  NO EDGE PROTECTION',0,.75,-Z+.02,5,.7,{bg:'#b3261e'});sign('HARD HATS MUST BE WORN',-9,.75,-Z+.02,4.4,.7);sign('SITE OFFICE',-20,4.4,-.36,2.6,.6,{bg:'#14322a'});sign('HARLOW & PIKE BUILDERS',19,6,7.45,6,.8,{bg:'#c9a227',fg:'#16130e'});
    debris(1800);motes();
  };
  return{canvasMat,decal,stain,paint,words,stripes,sign,debris,pallet,sacks,pipes,reel,cone,flood,net,cable,motes,dressSkyline};
}
