import * as THREE from 'three';

// Binning an idea: a bin rolls up, the phone is tossed in, the lid slams and the XP comes off.
const LENGTH=3.6;
const clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v));
const ease=v=>{v=clamp(v);return v*v*(3-2*v)};
const pop=v=>{v=clamp(v);return 1+2.7*(v-1)**3+1.7*(v-1)**2};

function penalty(text,color='#ff4b3e'){
  const c=document.createElement('canvas');c.width=512;c.height=192;const x=c.getContext('2d');
  x.font='900 128px system-ui,sans-serif';x.textAlign='center';x.textBaseline='middle';x.lineJoin='round';
  x.lineWidth=30;x.strokeStyle='#14101c';x.strokeText(text,256,100);x.fillStyle=color;x.fillText(text,256,96);
  const map=new THREE.CanvasTexture(c);map.colorSpace=THREE.SRGBColorSpace;
  const s=new THREE.Sprite(new THREE.SpriteMaterial({map,transparent:true,depthTest:false,toneMapped:false}));s.renderOrder=20;return s;
}

export function createBin(scene,burst){
  const steel=new THREE.MeshStandardMaterial({color:'#2f9e6a',metalness:.35,roughness:.4}),dark=new THREE.MeshStandardMaterial({color:'#101820',roughness:.9,side:THREE.DoubleSide}),trim=new THREE.MeshStandardMaterial({color:'#d9e2ec',metalness:.6,roughness:.3});
  const parts=[],mesh=(g,m,y=0)=>{const o=new THREE.Mesh(g,m);o.position.y=y;o.castShadow=true;parts.push(g);return o};
  const bin=new THREE.Group();bin.visible=false;scene.add(bin);
  bin.add(mesh(new THREE.CylinderGeometry(.62,.48,1.25,36,1,true),steel,.65),mesh(new THREE.CylinderGeometry(.6,.46,1.24,36,1,true),dark,.65),mesh(new THREE.CircleGeometry(.47,36).rotateX(-Math.PI/2),dark,.05),mesh(new THREE.TorusGeometry(.62,.045,12,40).rotateX(Math.PI/2),trim,1.28));
  for(let i=0;i<10;i++){const a=i/10*Math.PI*2,r=mesh(new THREE.BoxGeometry(.05,1.05,.04),trim,.66);r.position.x=Math.sin(a)*.565;r.position.z=Math.cos(a)*.565;r.rotation.y=a;bin.add(r)}
  const lid=new THREE.Group();lid.position.set(0,1.3,-.62);bin.add(lid);
  const top=mesh(new THREE.CylinderGeometry(.6,.67,.1,36),steel,.05),knob=mesh(new THREE.TorusGeometry(.13,.035,10,24,Math.PI),trim,.1);top.position.z=knob.position.z=.62;const under=mesh(new THREE.CircleGeometry(.6,36).rotateX(Math.PI/2),dark,-.004);under.position.z=.62;lid.add(top,knob,under);
  // Approving: gold confetti and the XP going up.
  const cheers=[],gold=['#ffd21f','#7cf29a','#37d6ff','#ff3d9a'].map(color=>new THREE.MeshBasicMaterial({color,side:THREE.DoubleSide,toneMapped:false})),paper=new THREE.PlaneGeometry(.1,.16);parts.push(paper);
  const endCheer=c=>{scene.remove(c.tag,...c.bits.map(b=>b.o));c.tag.material.map.dispose();c.tag.material.dispose()};
  const queue=[];let now=null;
  const start=j=>{now={...j,age:0,slammed:false};now.from=j.phone.position.clone();now.at=new THREE.Vector3(j.phone.position.x+.15,0,2.35);now.tag=penalty(j.text);now.tag.visible=false;scene.add(now.tag);bin.position.copy(now.at)};
  const finish=()=>{if(!now)return;now.done();scene.remove(now.tag);now.tag.material.map.dispose();now.tag.material.dispose();bin.visible=false;now=null};
  return{
    // Seconds since the lid came down, so the crew can react; -1 when nothing is being binned.
    get sad(){return now&&now.slammed?now.age-1.75:-1},
    get glad(){return cheers.length?cheers[0].age:-1},
    cheer(at,text){
      const tag=penalty(text,'#ffd21f');scene.add(tag);
      const bits=Array.from({length:70},(_,i)=>{const o=new THREE.Mesh(paper,gold[i%4]);o.position.set(at.x,at.y+.5,at.z+.3);scene.add(o);return{o,v:new THREE.Vector3((Math.random()-.5)*4.4,2.4+Math.random()*3,(Math.random()-.2)*2.4),spin:Math.random()*10}});
      cheers.push({tag,bits,at:at.clone(),age:0});
    },
    add(phone,text,done){queue.push({phone,text,done})},
    update(dt){
      for(let i=cheers.length-1;i>=0;i--){const c=cheers[i];c.age+=dt;const k=pop(c.age/.3);
        c.tag.scale.set(1.7*k,1.7*.375*k,1);c.tag.position.set(c.at.x,c.at.y+.55+ease(c.age/1.8)*.55,c.at.z+.6);c.tag.material.opacity=1-ease((c.age-2.2)/.5);
        for(const b of c.bits){b.v.y-=5.2*dt;b.v.multiplyScalar(1-dt*.9);b.o.position.addScaledVector(b.v,dt);b.o.rotation.x+=b.spin*dt;b.o.rotation.y+=b.spin*.7*dt;if(b.o.position.y<.03)b.o.position.y=.03}
        if(c.age>3){endCheer(c);cheers.splice(i,1)}}
      if(!now){if(!queue.length)return;start(queue.shift())}
      now.age+=dt;const a=now.age,{phone,from,at,tag}=now;bin.visible=true;
      const up=pop(a/.45)*(1-ease((a-3.1)/.45));bin.scale.setScalar(Math.max(.001,up));
      const hit=Math.max(0,1-Math.abs(a-1.85)/.35)*(a>1.7?1:0);
      bin.rotation.z=Math.sin(a*42)*.07*hit;bin.scale.y*=1-hit*.14;
      lid.rotation.x=a<1.55?-1.95*ease((a-.2)/.35):-1.95*(1-clamp((a-1.55)/.17))+ -.12*Math.abs(Math.sin((a-1.72)*13))*Math.exp(-(a-1.72)*6)*(a>1.72?1:0);
      // Lift, wobble, then a spinning arc down into the bin.
      const lift=ease((a-.15)/.45),fly=clamp((a-.7)/.75);
      if(fly<=0)phone.position.set(from.x+Math.sin(a*38)*.03*lift,from.y+lift*.5,from.z);
      else phone.position.set(from.x+(at.x-from.x)*fly,(from.y+.5)*(1-fly)+.55*fly+Math.sin(fly*Math.PI)*1.15,from.z+(at.z-from.z)*fly);
      phone.rotation.x=-.12-fly*Math.PI*2;phone.rotation.z=fly*Math.PI*1.5;phone.scale.setScalar(1-.45*ease((fly-.35)/.65));phone.visible=fly<1;
      if(!now.slammed&&a>1.72){now.slammed=true;burst(new THREE.Vector3(at.x,1.45,at.z))}
      tag.visible=a>1.75;if(tag.visible){const k=pop((a-1.75)/.3),w=1.5*k;tag.scale.set(w,w*.375,1);tag.position.set(at.x,1.75+ease((a-1.75)/1.6)*.75,at.z);tag.material.opacity=1-ease((a-3)/.5)}
      if(a>=LENGTH)finish();
    },
    dispose(){finish();cheers.splice(0).forEach(endCheer);gold.forEach(m=>m.dispose());parts.forEach(g=>g.dispose());[steel,dark,trim].forEach(m=>m.dispose());scene.remove(bin)}
  };
}
