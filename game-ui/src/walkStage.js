// The character select, in the factory itself: six podiums on a turning ring.
import * as THREE from 'three';
import {animate} from './walkAnim.js';
const damp=(a,b,rate,dt)=>a+(b-a)*(1-Math.exp(-rate*dt));
const turn=(a,b,rate,dt)=>a+Math.atan2(Math.sin(b-a),Math.cos(b-a))*(1-Math.exp(-rate*dt));
const STEP=Math.PI/3,TOP=.24;

export function createStage(scene,camera,all,picks,at){
  const made=new THREE.Group();scene.add(made);
  const disc=new THREE.CylinderGeometry(.74,.86,TOP,48),rim=new THREE.TorusGeometry(.76,.035,10,64),glow=new THREE.RingGeometry(.86,1.2,64),
    column=new THREE.CylinderGeometry(.75,1.05,3.6,40,1,true),dark=new THREE.MeshStandardMaterial({color:'#251566',roughness:.3,metalness:.35});
  const spots=all.map((c,i)=>{const color=new THREE.Color(picks[i].color),g=new THREE.Group();
    const base=new THREE.Mesh(disc,dark);base.position.y=TOP/2;base.receiveShadow=true;
    const lip=new THREE.Mesh(rim,new THREE.MeshBasicMaterial({color}));lip.rotation.x=Math.PI/2;lip.position.y=TOP;
    const halo=new THREE.Mesh(glow,new THREE.MeshBasicMaterial({color,transparent:true,opacity:0,depthWrite:false,blending:THREE.AdditiveBlending}));halo.rotation.x=-Math.PI/2;halo.position.y=.1;
    // Light rising from the podium of whoever is picked or pointed at.
    const beam=new THREE.Mesh(column,new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,uniforms:{tint:{value:color},power:{value:0}},
      vertexShader:'varying float h;varying float e;void main(){h=uv.y;vec4 p=modelViewMatrix*vec4(position,1.);e=abs(dot(normalize(normalMatrix*normal),normalize(-p.xyz)));gl_Position=projectionMatrix*p;}',
      fragmentShader:'uniform vec3 tint;uniform float power;varying float h;varying float e;void main(){gl_FragColor=vec4(tint,pow(1.-h,1.8)*e*power);}'}));beam.position.y=1.8+TOP;
    g.add(base,lip,halo,beam);made.add(g);return{g,halo,beam,lift:0,front:0,wave:0,since:9,age:0}});
  const ray=new THREE.Raycaster(),ndc=new THREE.Vector2(),box=new THREE.Box3(),hitAt=new THREE.Vector3(),mouse={x:0,y:0},look=new THREE.Vector2();
  const aim=new THREE.Vector3(),want=new THREE.Vector3();
  let picked=0,hovered=-1,fromMenu=-1,rot=0,spin=0,age=0,placed=false,active=false;
  const over=()=>fromMenu>=0?fromMenu:hovered;
  return{
    aim,
    open(i){active=true;made.visible=true;made.position.y=0;picked=i;rot=-i*STEP;age=0;spin=0;placed=false;hovered=fromMenu=-1;
      all.forEach((c,k)=>{c.g.visible=true;spots[k].age=0;spots[k].since=9});spots[i].since=0},
    choose(i){picked=i;spin=0;spots[i].since=0},
    hover(i){fromMenu=i},
    spin(d){spin+=d},
    // Which one is under the pointer.
    point(e,canvas){if(!e){hovered=-1;return -1}const r=canvas.getBoundingClientRect();ndc.set((e.clientX-r.left)/r.width*2-1,-(e.clientY-r.top)/r.height*2+1);mouse.x=ndc.x;mouse.y=ndc.y;
      ray.setFromCamera(ndc,camera);let best=-1,near=1e9;
      all.forEach((c,i)=>{const p=spots[i].g.position,h=c.t.info.height+TOP+.25;box.min.set(p.x-.62,0,p.z-.62);box.max.set(p.x+.62,h,p.z+.62);
        if(ray.ray.intersectBox(box,hitAt)){const d=hitAt.distanceTo(ray.ray.origin);if(d<near){near=d;best=i}}});
      return hovered=best},
    // Where to hang the name over whoever is pointed at.
    tag(w,h){const i=over();if(i<0||i===picked)return null;const c=all[i];hitAt.set(c.g.position.x,c.g.position.y+c.t.info.height+.3,c.g.position.z).project(camera);return{i,x:(hitAt.x+1)/2*w,y:(1-hitAt.y)/2*h}},
    frame(t,dt,w,h){
      age+=dt;const phone=w<760,R=phone?2.1:2.55;
      rot=turn(rot,-picked*STEP,6,dt);look.x=damp(look.x,mouse.x,4,dt);look.y=damp(look.y,mouse.y,4,dt);
      all.forEach((c,i)=>{const s=spots[i],a=i*STEP+rot,x=at.x+Math.sin(a)*R,z=at.z-R+Math.cos(a)*R,chosen=i===picked,pointed=i===over();
        s.since+=dt;s.front=damp(s.front,chosen?1:0,8,dt);s.lift=damp(s.lift,pointed&&!chosen?1:0,10,dt);
        // They drop onto their podiums one after another when the screen opens.
        const fall=Math.max(0,1-(age-i*.09)/.45),up=s.lift*.22;
        s.g.position.set(x,up,z);s.halo.material.opacity=.18+s.front*.6+s.lift*.45;s.halo.scale.setScalar(1+Math.sin(t*3+i)*.025+s.lift*.08);s.beam.material.uniforms.power.value=s.front*.16+s.lift*.24;
        const hop=chosen&&s.since<.55?Math.sin(s.since/.55*Math.PI):0;
        c.g.position.set(x,TOP+up+fall*fall*3.2+hop*.5,z);c.g.scale.setScalar(.9+s.front*.16+s.lift*.08);c.shade.position.y=.02-fall*fall*3.2-hop*.5;
        c.g.rotation.set(0,turn(c.g.rotation.y,chosen?spin+Math.sin(t*.7)*.18+look.x*.18:Math.sin(a)*.25,9,dt),0);
        const greet=pointed||(chosen&&s.since>.6&&s.since<2.4)?1:0;s.wave=damp(s.wave,greet,11,dt);
        const landed=Math.max(0,s.since-.55);
        animate(c.t,{t:t+i*1.3,p:0,speed:0,vy:hop>0?Math.cos(s.since/.55*Math.PI)*5:0,air:fall>0?1:hop*.8,wave:s.wave,squash:chosen&&s.since>.55?Math.max(0,.7-landed*4):0,cheer:0})});
      const tall=all[picked].t.info.height,far=(phone?7.4:5.5)+Math.max(0,tall-1.4)*1.5,eye=1.15+tall*.32;
      want.set(at.x+look.x*.5,eye+1.15+look.y*.3,at.z+far);
      if(!placed){camera.position.copy(want).add({x:0,y:1.6,z:3});aim.set(at.x,eye*.6,at.z-1);placed=true}
      camera.position.x=damp(camera.position.x,want.x,4,dt);camera.position.y=damp(camera.position.y,want.y,4,dt);camera.position.z=damp(camera.position.z,want.z,4,dt);
      aim.x=damp(aim.x,at.x,4,dt);aim.y=damp(aim.y,eye*.72,4,dt);aim.z=damp(aim.z,at.z-.7,4,dt);camera.lookAt(aim);
      camera.setViewOffset(w,h,phone?0:-w*.17,phone?h*.16:0,w,h);
      if(Math.abs(camera.fov-42)>.05){camera.fov=42;camera.updateProjectionMatrix()}
    },
    // Leaving for the floor: everyone back to normal size. Says which way the chosen one is facing.
    close(me){active=false;spots.forEach(s=>{s.lift=0});all.forEach(c=>c.g.scale.setScalar(1));me.shade.position.y=.09;return me.g.rotation.y},
    fade(k){if(active)return;made.visible=k>0.02;made.position.y=-(1-k)*.5;spots.forEach((s,i)=>{s.halo.material.opacity*=k;s.beam.material.uniforms.power.value*=k})},
    dispose(){scene.remove(made);disc.dispose();rim.dispose();glow.dispose();column.dispose();dark.dispose()}
  };
}
