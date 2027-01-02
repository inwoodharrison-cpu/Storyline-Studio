// Everything you can throw or plant: seven lethals, seven tacticals, how each flies and what it does.
import * as THREE from 'three';
const{PI,sin,cos,max,hypot,random}=Math,TAU=PI*2;
export const COUNT={frag:2,sticky:2,axe:1,blade:1,molotov:1,remote:2,mine:2,flash:2,smoke:2,shock:2,stun:2,stim:2,decoy:2,mark:1};
export const ITEM={frag:'Frag',sticky:'Splice Charge',axe:'Cutting Axe',blade:'Trim Blade',molotov:'Hot Lamp',remote:'Remote Reel',mine:'Tripwire',flash:'Flash',smoke:'Fog Machine',shock:'Static Charge',stun:'Boom Mic',stim:'Second Wind',decoy:'Playback',mark:'Your Mark'};
// speed, gravity, fuse seconds, glow
const FLY={frag:[15,22,2.4,'#ff7a1a'],sticky:[16,22,2.2,'#ff2bd0'],axe:[25,17,20,'#46b4ff'],blade:[36,8,20,'#f3f1ec'],molotov:[15,22,6,'#ff7a1a'],remote:[13,22,60,'#ffd23f'],mine:[2,22,60,'#ff3b30'],
  flash:[15,22,1.5,'#ffffff'],smoke:[15,22,1.5,'#b9c2de'],shock:[17,22,14,'#46f0ff'],stun:[15,22,1.3,'#b48bff'],decoy:[14,22,9,'#35ffb0'],mark:[2,22,90,'#35ffb0']};
export function createGear(api){
  const steel=new THREE.MeshStandardMaterial({color:'#aab3c4',metalness:1,roughness:.25}),dark=new THREE.MeshStandardMaterial({color:'#262a36',metalness:.8,roughness:.45}),brass=new THREE.MeshStandardMaterial({color:'#d7a854',metalness:1,roughness:.3});
  const part=(g,geo,mat,x=0,y=0,z=0,rz=0,rx=0)=>{const o=new THREE.Mesh(geo,mat);o.position.set(x,y,z);o.rotation.set(rx,0,rz);o.castShadow=true;g.add(o);return o};
  function model(kind){
    const g=new THREE.Group(),glow=new THREE.MeshBasicMaterial({color:new THREE.Color(FLY[kind][3]).multiplyScalar(3)});
    if(kind==='axe'){part(g,new THREE.CylinderGeometry(.022,.028,.42,10),dark);const s=new THREE.Shape();s.moveTo(0,0);s.quadraticCurveTo(.07,.09,.17,.08);s.quadraticCurveTo(.13,-.02,.17,-.12);s.quadraticCurveTo(.07,-.09,0,-.06);
      part(g,new THREE.ExtrudeGeometry(s,{depth:.022,bevelSize:.007,bevelThickness:.006}),steel,.015,.19,-.011);part(g,new THREE.TorusGeometry(.03,.007,8,16),glow,0,.14,0,0,PI/2);part(g,new THREE.TorusGeometry(.028,.01,8,16),brass,0,-.2,0,0,PI/2)}
    else if(kind==='blade'){part(g,new THREE.ConeGeometry(.032,.22,4),steel,0,.12);part(g,new THREE.BoxGeometry(.08,.016,.03),brass);part(g,new THREE.CylinderGeometry(.018,.018,.11,10),dark,0,-.062);part(g,new THREE.SphereGeometry(.014,8,8),glow,0,-.125)}
    else if(kind==='molotov'){part(g,new THREE.CylinderGeometry(.06,.07,.16,16),new THREE.MeshStandardMaterial({color:'#ff9a3d',transparent:true,opacity:.75,emissive:'#ff5a00',emissiveIntensity:1.2}));part(g,new THREE.CylinderGeometry(.03,.05,.07,12),brass,0,.11);part(g,new THREE.SphereGeometry(.03,8,8),glow,0,.17)}
    else if(kind==='remote'){part(g,new THREE.BoxGeometry(.2,.06,.14),dark);for(const x of[-.05,.05])part(g,new THREE.TorusGeometry(.038,.012,8,20),brass,x,.04,0,0,PI/2);part(g,new THREE.SphereGeometry(.016,8,8),glow,0,.07)}
    else if(kind==='mine'){part(g,new THREE.BoxGeometry(.24,.13,.05),dark,0,.1);for(const x of[-.09,.09])part(g,new THREE.CylinderGeometry(.012,.012,.08,8),steel,x,.02);part(g,new THREE.BoxGeometry(.16,.012,.06),glow,0,.13)}
    else if(kind==='mark'){part(g,new THREE.CylinderGeometry(.09,.12,.05,20),dark);part(g,new THREE.TorusGeometry(.1,.01,8,32),glow,0,.04,0,0,PI/2);part(g,new THREE.CylinderGeometry(.012,.012,.7,8),glow,0,.38)}
    else{const ball=kind==='frag'||kind==='stun';part(g,ball?new THREE.IcosahedronGeometry(.11,1):new THREE.CylinderGeometry(.07,.07,.2,20),kind==='decoy'?brass:dark);part(g,new THREE.TorusGeometry(ball?.112:.072,.014,8,24),glow,0,0,0,0,ball?0:PI/2);
      if(kind==='shock')for(let i=0;i<3;i++)part(g,new THREE.ConeGeometry(.014,.09,6),steel,cos(i*TAU/3)*.06,-.13,sin(i*TAU/3)*.06,PI)}
    return g;
  }
  const drop=n=>{api.scene.remove(n.ball);const i=api.match.nades.indexOf(n);if(i>=0)api.match.nades.splice(i,1)};
  function toss(a,kind,cook,yaw,pitch){
    if(kind==='stim'){a.hp=100;a.stimmed=true;api.sfx.medal();return}
    const[v,grav,fuse,]=FLY[kind],p=api.eyeOf(a),ball=model(kind),low=kind==='mine'||kind==='mark';
    ball.position.set(p[0]-sin(yaw)*.5,low?a.y+.3:p[1]-.1,p[2]-cos(yaw)*.5);api.scene.add(ball);
    if(kind==='mark')a.mark={x:a.x,y:a.y,z:a.z,yaw:a.yaw};
    api.match.nades.push({kind,ball,grav,stuck:false,age:0,beat:0,vx:-sin(yaw)*cos(pitch)*v+(a.vx||0)*.5,vy:low?0:sin(pitch)*v+(a.vy||0)*.3,vz:-cos(yaw)*cos(pitch)*v+(a.vz||0)*.5,fuse:kind==='frag'?max(.25,fuse-cook):fuse,by:a});
  }
  const foes=n=>api.actors.filter(a=>a.alive&&a.team!==n.by.team&&!(a.safe>0));
  const inside=(a,p,extra=0)=>hypot(a.x-p.x,a.z-p.z)<.5+extra&&p.y>a.y-.2&&p.y<a.y+api.heightOf(a)+.2;
  function burst(n){
    const at=n.ball.position.clone();drop(n);
    if(n.kind==='flash')api.flash(at,n.by);else if(n.kind==='smoke')api.smoke(at);
    else if(n.kind==='stun'){api.fx.burst(at.x,at.y+.3,at.z,'#b48bff',60,8,.12,2,.5);api.sfx.boom(.4);for(const a of foes(n))if(hypot(a.x-at.x,a.z-at.z)<7){a.slow=3.5;if(n.by===api.me){api.hud.hit(false,false);api.xp('Stunned',25)}}}
    else if(n.kind==='molotov'){api.match.fires.push({x:at.x,y:at.y,z:at.z,t:5,beat:0,by:n.by});api.sfx.boom(.3)}
    else if(n.kind==='frag'||n.kind==='sticky'||n.kind==='remote'||n.kind==='mine')api.explode(at,n.kind==='frag'?6:5.4,n.kind==='frag'?160:190,n.by,ITEM[n.kind],n.kind==='sticky'?'#ff2bd0':undefined);
  }
  // The second press of a Remote Reel sets it off.
  function detonate(by){const list=api.match.nades.filter(n=>n.kind==='remote'&&n.by===by);for(const n of list)burst(n);return list.length>0}
  function tick(dt){
    const m=api.match,me=api.me;
    for(const n of[...m.nades]){
      if(!m.nades.includes(n))continue;const p=n.ball.position;n.fuse-=dt;n.age+=dt;const speed=hypot(n.vx,n.vy,n.vz),blade=n.kind==='axe'||n.kind==='blade';
      if(!n.stuck){n.vy-=n.grav*dt;const len=speed*dt;
        if(n.kind==='sticky')for(const a of foes(n))if(inside(a,p)){n.stuck=true;n.on=a;n.off=[p.x-a.x,p.y-a.y,p.z-a.z]}
        // A thrown edge kills whoever it meets while it is still flying.
        if(blade&&speed>6)for(const a of foes(n))if(inside(a,p,.1)){api.damage(a,250,n.by,{gun:ITEM[n.kind],key:n.kind,dist:hypot(a.x-n.by.x,a.z-n.by.z)});n.vx=n.vz=0;n.vy=1;n.spent=true;api.sfx.hit()}
        if(!n.stuck&&len>1e-4){const d=[n.vx*dt/len,n.vy*dt/len,n.vz*dt/len],w=api.trace([p.x,p.y,p.z],d,len+.11);
          if(w.hit){const f=w.hit.face;
            if(n.kind==='molotov'){burst(n);continue}
            if(n.kind==='sticky'||n.kind==='remote'||n.kind==='shock'||n.kind==='blade'){n.stuck=true;api.sfx.clink()}
            else{if(speed>4)api.sfx.clink();const k=n.kind==='axe'?.6:.45;if(f===0)n.vx*=-k;else if(f===1){n.vy*=-k;n.vx*=.7;n.vz*=.7;if(Math.abs(n.vy)<1){n.vy=0;if(n.kind==='axe'||n.kind==='mine'||n.kind==='mark'||n.kind==='decoy')n.stuck=true}}else n.vz*=-k}}
          else{p.x+=n.vx*dt;p.y+=n.vy*dt;p.z+=n.vz*dt}}
        if(blade)n.ball.rotation.set(0,Math.atan2(-n.vz,n.vx),n.ball.rotation.z-dt*(n.kind==='axe'?17:24));else if(n.kind!=='mine'&&n.kind!=='mark'){n.ball.rotation.x+=dt*8;n.ball.rotation.z+=dt*5}}
      if(n.on?.alive)p.set(n.on.x+n.off[0],n.on.y+n.off[1],n.on.z+n.off[2]);
      // Walk over your own axe or blade to take it back.
      if(blade&&n.age>.5&&(n.stuck||n.spent||speed<3)&&n.by===me&&me.alive&&hypot(me.x-p.x,me.z-p.z)<1.3&&Math.abs(me.y-p.y)<2){if(me.lethal===n.kind)me.nades++;api.sfx.swap();api.xp('Picked up',0);drop(n);continue}
      if(n.kind==='mine'&&n.age>1&&foes(n).some(a=>hypot(a.x-p.x,a.z-p.z)<2.2&&Math.abs(a.y-p.y)<2)){burst(n);continue}
      if(n.kind==='shock'&&n.stuck){const a=foes(n).find(a=>hypot(a.x-p.x,a.y+1-p.y,a.z-p.z)<3.2);if(a){for(let i=0;i<=6;i++){const k=i/6;api.fx.burst(p.x+(a.x-p.x)*k,p.y+(a.y+1-p.y)*k,p.z+(a.z-p.z)*k,'#46f0ff',5,1.5,.07,0,.35)}a.slow=3;api.sfx.flash(.2);api.damage(a,30,n.by,{gun:ITEM.shock,key:'shock',dist:0});if(n.by===me&&a!==me)api.xp('Shocked',25);drop(n);continue}}
      if(n.kind==='decoy'&&n.stuck){n.beat-=dt;if(n.beat<=0){n.beat=.25+random()*.5;const d=hypot(me.x-p.x,me.z-p.z);api.sfx.shot(random()<.5?'rifle':'smg',max(0,.5-d/80),0);api.fx.burst(p.x,p.y+.2,p.z,'#35ffb0',6,2,.05,4,.25);for(const a of foes(n))if(!a.you&&!a.ai.target){a.ai.last={x:p.x,z:p.z};a.ai.lastT=2}}}
      if(p.y<-12||(n.fuse<=0&&(blade||n.kind==='mine'||n.kind==='remote'||n.kind==='shock'||n.kind==='mark'||n.kind==='decoy'))){drop(n);continue}
      if(n.fuse<=0)burst(n);
    }
    for(let i=m.fires.length-1;i>=0;i--){const f=m.fires[i];f.t-=dt;f.beat-=dt;if(f.beat<=0){f.beat=.12;for(let k=0;k<3;k++){const a=random()*TAU,r=random()*2.3;api.fx.burst(f.x+cos(a)*r,f.y+.15,f.z+sin(a)*r,random()<.5?'#ff7a1a':'#ffd23f',5,.8,.16,-3,.5)}}
      for(const a of api.actors)if(a.alive&&!(a.safe>0)&&(a.team!==f.by.team||a===f.by)&&hypot(a.x-f.x,a.z-f.z)<2.4&&Math.abs(a.y-f.y)<1.5){a.burn=(a.burn||0)+dt;if(a.burn>.25){a.burn=0;api.damage(a,11,f.by,{gun:ITEM.molotov,key:'molotov',dist:0})}}
      if(f.t<=0)m.fires.splice(i,1)}
  }
  return{toss,tick,detonate};
}
