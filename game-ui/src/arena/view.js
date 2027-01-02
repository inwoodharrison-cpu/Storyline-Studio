// What you see of yourself: gloved hands, the gun, and every way it moves.
import * as THREE from 'three';
import {mat} from '../walkDeck.js';
import {KNIVES,inspectPose,swingPose} from './knives.js';
import {base} from './weapons.js';

const{PI,sin,cos,min,max,abs,hypot}=Math;
const damp=(a,b,k,dt)=>a+(b-a)*(1-Math.exp(-k*dt));

export function createHands(team){
  const ops=document.body.classList.contains('smackops');
  const glove=mat('leather',ops?'#17181b':'#2b2f45',{repeat:3,coat:.35,bump:1.4}),cuff=mat('paint',ops?'#202228':team,{coat:1,bump:.6}),sleeve=mat('weave',ops?'#2b2f38':team==='#1e7bff'?'#1c3f86':'#9a4710',{repeat:5,bump:1.8}),trim=mat('brass',ops?'#3c3f46':'#d7a854',{metal:1}),
    light=new THREE.MeshStandardMaterial({color:'#05070d',emissive:'#46b4ff',emissiveIntensity:2.4});
  const V=(x,y,z)=>new THREE.Vector3(x,y,z);
  const limb=(to,m,a,b,r0,r1=r0)=>{const d=V(...b).sub(V(...a)),len=d.length(),o=new THREE.Mesh(new THREE.CylinderGeometry(r1,r0,len,14),m);o.position.copy(V(...a)).addScaledVector(d,.5);o.quaternion.setFromUnitVectors(V(0,1,0),d.normalize());o.castShadow=o.receiveShadow=true;to.add(o);
    for(const[p,r]of[[a,r0],[b,r1]]){const s=new THREE.Mesh(new THREE.SphereGeometry(r,12,10),m);s.position.set(...p);to.add(s)}return o};
  // side: +1 is the trigger hand (comes in from your right), -1 the support hand (from your left).
  const hand=(side)=>{const g=new THREE.Group(),s=side;
    limb(g,glove,[-.028,-.035,s*.012],[.012,-.035,s*.014],.027);                       // palm
    for(let i=0;i<4;i++){const y=-.012-i*.017,x=s>0?.022:.03;limb(g,glove,[x,y,s*.026],[x+.012,y,-s*.006],.0085);limb(g,glove,[x+.012,y,-s*.006],[x-.006,y,-s*.026],.0078)}
    limb(g,glove,[-.02,-.012,s*.024],[.02,.004,s*.018],.0105,.0085);                   // thumb
    const wrist=[-.062,-.07,s*.03],cuffEnd=[-.098,-.096,s*.046],elbow=s>0?[-.3,-.22,.17]:[-.27,-.25,.2];
    if(s<0)elbow[2]=-.2,wrist[2]=-.03,cuffEnd[2]=-.046;
    limb(g,glove,[-.02,-.045,s*.012],wrist,.029,.031);limb(g,cuff,wrist,cuffEnd,.037,.04);limb(g,sleeve,cuffEnd,elbow,.042,.062);
    limb(g,trim,[wrist[0]-.004,wrist[1]-.003,wrist[2]],[wrist[0]-.012,wrist[1]-.009,wrist[2]+s*.003],.0405);
    const led=new THREE.Mesh(new THREE.BoxGeometry(.018,.006,.012),light);led.position.set((wrist[0]+cuffEnd[0])/2,(wrist[1]+cuffEnd[1])/2+.04,(wrist[2]+cuffEnd[2])/2);g.add(led);return g};
  // A fist wrapped round a knife handle (which runs back along -x), and the forearm that carries it.
  const fist=new THREE.Group();
  for(let i=0;i<4;i++){const f=new THREE.Mesh(new THREE.TorusGeometry(.022,.0095,10,22,PI*1.65),glove);f.rotation.y=PI/2;f.rotation.x=-.5;f.position.x=-.032-i*.019;f.castShadow=true;fist.add(f)}
  limb(fist,glove,[-.092,-.022,.008],[-.028,-.026,.006],.017,.016);limb(fist,glove,[-.06,.012,.026],[-.012,.022,.012],.012,.0095);
  const arm=new THREE.Group(),bit=(m,r0,r1,from,to)=>{const o=new THREE.Mesh(new THREE.CylinderGeometry(r1,r0,to-from,16),m);o.position.y=(from+to)/2;o.castShadow=true;arm.add(o)};
  bit(glove,.026,.03,0,.07);bit(cuff,.038,.041,.06,.13);bit(trim,.0415,.0415,.065,.077);bit(sleeve,.043,.066,.13,.5);
  return{right:hand(1),left:hand(-1),fist,arm};
}

export function createViewModel(team){
  const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(52,1,.02,8),rig=new THREE.Group();scene.add(rig);scene.add(camera);
  const sun=new THREE.DirectionalLight('#ffffff',2.2);sun.position.set(.8,1.4,.6);sun.castShadow=true;sun.shadow.mapSize.set(1024,1024);Object.assign(sun.shadow.camera,{left:-.9,right:.9,top:.9,bottom:-.9,near:.1,far:4});sun.shadow.bias=-.0004;sun.shadow.radius=4;scene.add(sun,new THREE.HemisphereLight('#bcd4ff','#2a1c30',.9));
  const flashLight=new THREE.PointLight('#ffb050',0,3,2);rig.add(flashLight);
  const c=document.createElement('canvas');c.width=c.height=128;const g=c.getContext('2d');g.translate(64,64);for(let i=0;i<9;i++){g.rotate(PI*2/9);const gr=g.createLinearGradient(0,0,i%3?40:62,0);gr.addColorStop(0,'rgba(255,245,210,1)');gr.addColorStop(1,'rgba(255,120,20,0)');g.fillStyle=gr;g.beginPath();g.moveTo(0,-9);g.lineTo(i%3?40:62,0);g.lineTo(0,9);g.fill()}
  const flare=new THREE.CanvasTexture(c);flare.colorSpace=THREE.SRGBColorSpace;
  const flash=new THREE.Sprite(new THREE.SpriteMaterial({map:flare,color:new THREE.Color(3,2.4,1.6),transparent:true,blending:THREE.AdditiveBlending,depthWrite:false,depthTest:false}));flash.visible=false;flash.renderOrder=9;rig.add(flash);
  const hands=createHands(team);
  // The knife rides in its own rig: the fist stays put while the blade spins and flips.
  const blade=new THREE.Group(),held=new THREE.Group();blade.visible=held.visible=false;held.add(hands.fist);scene.add(blade,held,hands.arm);hands.arm.visible=false;
  let knife=null,drawn=0;const UP=new THREE.Vector3(0,1,0),wrist=new THREE.Vector3(),elbow=new THREE.Vector3(.34,-.46,-.12),turn=new THREE.Euler(),spot=new THREE.Vector3();
  function knifeFrame(dt,s){
    const swing=s.melee>0,on=!!s.knife&&(swing||s.flip>0);
    if(s.knife!==knife){if(knife)blade.remove(knife.root);knife=s.knife||null;if(knife){blade.add(knife.root);knife.root.traverse(o=>{if(o.isMesh)o.frustumCulled=false})}}
    drawn=on?min(1,drawn+dt*(swing?30:7)):0;blade.visible=held.visible=hands.arm.visible=on;if(!on)return false;
    const loop=KNIVES[knife.key].loop,p=swing?swingPose(knife,s.melee):inspectPose(knife,(s.flip%loop)/loop),low=(1-drawn)*(1-drawn);
    const bob=min(1,(s.speed||0)/7)*(s.grounded?1:0),dx=Math.cos(S.bob)*.008*bob,dy=-abs(sin(S.bob))*.01*bob+sin(s.t*1.7)*.002-low*.22;
    blade.position.set(p[0]+dx,p[1]+dy,p[2]);blade.rotation.set(p[3],p[4],p[5],'YZX');
    // The fist holds the knife's base line, without the show-off moves.
    const q=swing?p:[.04,-.09,-.4,0,2.5,.4];turn.set(swing?p[3]:0,q[4],q[5],'YZX');held.position.set(q[0]+dx,q[1]+dy,q[2]);held.rotation.copy(turn);
    wrist.copy(spot.set(-.085,-.012,.01).applyEuler(turn)).add(held.position);
    hands.arm.position.copy(wrist);hands.arm.quaternion.setFromUnitVectors(UP,spot.copy(elbow).sub(wrist).normalize());
    knife.tick(s.t,dt);return true}
  let gun=null,two=null,flashT=0,s0=true;const S={ads:0,sprint:0,sway:[0,0],bob:0,kick:0,rise:0,reload:0,bolt:0,swap:0,inspect:0,melee:0,throw:0,land:0,lower:0};
  return{
    scene,camera,S,flare,
    get gun(){return gun},
    hold(g,g2){if(gun){rig.remove(gun.root);gun.root.remove(hands.right,hands.left)}if(two){rig.remove(two.root);two.root.remove(hands.left);two=null}gun=g;rig.add(g.root);g.root.traverse(o=>{if(o.isMesh)o.frustumCulled=false});g.root.add(hands.right,hands.left);
      const len=g.spec.length,small=base(g.key)==='pistol';if(g2){two=g2;rig.add(g2.root);g2.root.add(hands.left)}hands.left.position.set(small?-.012:len*.3,small?-.022:-.008,0);S.swap=s0?1:0;s0=false},
    fired(quiet){S.kick=min(1.6,S.kick+1);S.rise=min(1,S.rise+.55);flashT=quiet?0:.05;flash.material.rotation=Math.random()*6;flash.scale.setScalar(.13+Math.random()*.08)},
    // s: {ads, sprint, sliding, speed, grounded, look:[dx,dy], reload (0..1), bolt (0..1), inspect, melee, throw, landed, t, side}
    update(dt,s,aspect){
      if(!gun)return;camera.aspect=aspect;camera.fov=aspect<1?68:52;camera.updateProjectionMatrix();
      S.ads=s.ads;S.sprint=damp(S.sprint,s.sprint&&!s.ads?1:0,10,dt);S.kick=damp(S.kick,0,14,dt);S.rise=damp(S.rise,0,7,dt);S.swap=damp(S.swap,0,11,dt);S.land=damp(S.land,0,9,dt);if(s.landed)S.land=min(1,s.landed/9);
      for(const k of[0,1])S.sway[k]=damp(S.sway[k],max(-1,min(1,s.look[k]*.02)),9,dt);
      S.bob+=dt*(s.grounded?s.speed*1.75:0);
      const raw=s.ads,a=raw*raw*(3-2*raw),lead=min(1,raw*1.25),ax=lead*lead*(3-2*lead),free=1-a,k=gun.sight,small=base(gun.key)==='pistol';
      const hip=small?[.13,-.135,-.36]:base(gun.key)==='sniper'||gun.key==='marksman'?[.15,-.17,-.34]:[.14,-.155,-.34];
      const aim=[-k.z,-k.y-(gun.eye||base(gun.key)==='sniper'?0:.016),small?-.34:-.27];
      const p=[0,1,2].map(i=>hip[i]+(aim[i]-hip[i])*(i?a:ax));
      // The gun swings in to the middle, dips a touch, then rises into the sight.
      p[1]-=sin(raw*PI)*.018;
      const amp=min(1,s.speed/7)*(free*.9+.08)*(s.grounded?1:0);
      p[0]+=cos(S.bob)*.011*amp-S.sway[0]*.018*free;p[1]+=-abs(sin(S.bob))*.014*amp+sin(s.t*1.7)*.0022*free+S.sway[1]*.014*free-S.land*.045-S.swap*.28-S.lower*.3;p[2]+=S.kick*.035*(1-a*.5)+sin(s.t*1.1)*.001;
      let rx=S.rise*.09*(1-a*.6)+S.sway[1]*.05*free+S.land*.08,ry=PI/2+S.sway[0]*.07*free,rz=0,rl=(s.side||0)*-.05*free+sin(raw*PI)*.07;
      // Sprinting carries it across the body; sliding rolls it.
      p[0]-=S.sprint*.07;p[1]-=S.sprint*.035;ry+=S.sprint*.72;rx-=S.sprint*.18;rl+=S.sprint*.32+(s.sliding?.26*free:0);
      const part=gun.parts,home=gun.home;for(const n in part)if(n!=='spin')part[n].position.copy(home[n]);
      const L=gun.spec.length;hands.left.position.set(two?0:small?-.012:L*.3,two?0:small?-.022:-.008,0);if(part.mag)part.mag.visible=true;
      if(s.reload>0){
        // Tip it in, drop the old magazine, bring the new one up, slap it home, and rack it if it ran dry.
        const r=s.reload,ease=x=>{x=max(0,min(1,x));return x*x*(3-2*x)},end=s.empty?.9:.76,tilt=ease(r/.14)*(1-ease((r-end)/(1-end))),
          drop=ease((r-.16)/.18),rise=ease((r-.42)/.24),slap=r>.66&&r<.76?sin((r-.66)/.1*PI):0,rack=s.empty&&r>.76&&r<.94?sin((r-.76)/.18*PI):0,big=base(gun.key)==='sniper'||gun.key==='marksman';
        p[0]-=tilt*.035;p[1]+=tilt*(small?.015:-.045)+slap*.022-rack*.01;p[2]+=rack*.03;
        rl+=tilt*(small?.35:big?.95:.72)-rack*.35;rx+=tilt*(small?.5:.26)+slap*.09-rack*.06;ry+=tilt*.1;
        const off=r<.38?drop:1-rise;
        if(part.mag){part.mag.position.y-=off*(r<.38?.3:.22)/gun.k;part.mag.visible=!(r>.34&&r<.43)}
        const grab=ease((r-.06)/.1)*(1-ease((r-.74)/.1));
        hands.left.position.x+=((small?-.012:L*.06)-hands.left.position.x)*grab;hands.left.position.y-=grab*(.05+off*.17);
        if(rack>0){hands.left.position.set(small?.02:L*.12,.075,small?0:-.03);if(part.bolt)part.bolt.position.x-=rack*.07/gun.k;if(part.slide)part.slide.position.x-=rack*.045/gun.k}}
      // Putting one gun away and drawing the next.
      if(s.holster>0){const h=s.holster*s.holster*(3-2*s.holster);p[1]-=h*.24;p[0]+=h*.03;rx-=h*.6;rl+=h*.55;ry-=h*.25}
      if(s.bolt>0){const b=s.bolt,pull=b<.25?0:b<.5?(b-.25)/.25:b<.72?1:b<.9?1-(b-.72)/.18:0;if(part.bolt)part.bolt.position.x-=pull*.06/gun.k;rl+=sin(b*PI)*.2*(1-a*.7);rx+=sin(b*PI)*.04}
      else if(part.bolt&&s.cycle)part.bolt.position.x-=s.cycle*.03/gun.k;
      const F=s.flourish;if(F){const k=F.k,e=k*k*(3-2*k),h=sin(k*PI);
        if(F.kind==='roll'){rl+=PI*2*e;p[1]+=h*.05}else if(F.kind==='flip'){rx+=PI*2*e;p[1]+=h*.07}else if(F.kind==='twist'){rl+=h*2.6;ry+=sin(k*PI*2)*.35}else if(F.kind==='catwalk'){rl+=sin(k*PI*2)*.9;p[0]-=h*.06}else{rx+=h*.22;rl-=h*.35;p[1]-=h*.03}}
      if(s.inspect>0){const i=sin(min(1,min(s.inspect,1-s.inspect)*5)*PI/2),turn=sin(s.inspect*PI*2);p[0]-=i*.12;p[1]+=i*.035;p[2]+=i*.02;ry+=i*(.9+turn*.5);rl+=i*turn*.9;rx+=i*.15}
      if(s.melee>0){const m=sin(s.melee*PI);p[0]-=m*.16;p[2]-=m*.24;ry+=m*.9;rl+=m*1.1}
      if(s.throw>0){const h=sin(s.throw*PI);p[1]-=h*.2;rx-=h*.5;rl+=h*.4}
      rig.position.set(p[0],p[1],p[2]);rig.rotation.set(0,0,0);gun.root.position.set(0,0,0);gun.root.rotation.set(rl,ry,rx,'YZX');
      if(two){two.root.position.set(-.29,0,0);two.root.rotation.set(-rl,ry,rx,'YZX');two.muzzle&&two.tick(s.t,dt)}
      const out=knifeFrame(dt,s);rig.visible=!out;if(out)S.swap=.6;
      flashT-=dt;const m=gun.muzzle,at=new THREE.Vector3(m.x+.03,m.y,m.z).applyEuler(gun.root.rotation);flash.position.copy(at);flashLight.position.copy(at);flash.visible=flashT>0;flashLight.intensity=flashT>0?6:0;
    },
    dispose(){flare.dispose();scene.traverse(o=>o.geometry?.dispose())}
  };
}
