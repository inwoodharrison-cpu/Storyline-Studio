// Bolted robot arms, a code-built skyline, self-spacing carts, moving lights,
// flames, shattering phones and movement blur for the factory floor.
import * as THREE from 'three';
import {ShaderPass} from 'three/addons/postprocessing/ShaderPass.js';

const rand=seed=>()=>(seed=(seed*16807)%2147483647)/2147483647;

function skyline(scene,end){
  const r=rand(7),c=document.createElement('canvas');c.width=64;c.height=128;const g=c.getContext('2d');
  g.fillStyle='#141a38';g.fillRect(0,0,64,128);
  for(let y=6;y<124;y+=10)for(let x=6;x<58;x+=12){g.fillStyle=r()<.38?(r()<.7?'#ffd08a':'#7fe4ff'):'#222b52';g.fillRect(x,y,6,5)}
  const map=new THREE.CanvasTexture(c);map.colorSpace=THREE.SRGBColorSpace;
  const count=Math.ceil((end+40)/1.9),mesh=new THREE.InstancedMesh(new THREE.BoxGeometry(1,1,1),new THREE.MeshBasicMaterial({map,fog:false,color:'#8d95b8'}),count),m=new THREE.Matrix4();
  for(let i=0;i<count;i++){const w=1.1+r()*1.2,h=3+r()*7;m.makeScale(w,h,1);m.setPosition(-20+i*1.9+r()*.5,h/2-.5,-12-r()*3);mesh.setMatrixAt(i,m)}
  scene.add(mesh);
}

// A two-part arm: the joint angles are solved so the claw lands on its target.
function robotArm(scene,x,color){
  const steel=new THREE.MeshStandardMaterial({color:'#8c96b4',metalness:.85,roughness:.3});
  const paint=new THREE.MeshStandardMaterial({color,metalness:.45,roughness:.35});
  const root=new THREE.Group();root.position.set(x,0,-.02);scene.add(root);
  const add=(parent,geometry,material,px=0,py=0,pz=0)=>{const o=new THREE.Mesh(geometry,material);o.position.set(px,py,pz);o.castShadow=true;parent.add(o);return o};
  add(root,new THREE.CylinderGeometry(.24,.3,.14,20),steel,0,.07);
  add(root,new THREE.CylinderGeometry(.09,.12,1.3,14),paint,0,.75);
  for(let i=0;i<6;i++)add(root,new THREE.SphereGeometry(.025,8,6),steel,Math.cos(i*1.047)*.25,.15,Math.sin(i*1.047)*.25);
  const shoulder=new THREE.Group();shoulder.position.y=1.45;root.add(shoulder);
  const L1=.8,L2=.75,upper=new THREE.Group(),lower=new THREE.Group();shoulder.add(upper);
  const link=(parent,length)=>{add(parent,new THREE.BoxGeometry(.13,.11,length),paint,0,0,length/2);add(parent,new THREE.CylinderGeometry(.085,.085,.17,16),steel).rotation.z=Math.PI/2;
    for(const z of[length*.25,length*.75])add(parent,new THREE.SphereGeometry(.022,8,6),steel,0,.062,z)};
  link(upper,L1);lower.position.z=L1;upper.add(lower);link(lower,L2);
  const claw=new THREE.Group();claw.position.z=L2;lower.add(claw);
  add(claw,new THREE.SphereGeometry(.07,12,10),steel);
  const fingers=[-1,1].map(s=>add(claw,new THREE.BoxGeometry(.035,.05,.18),steel,s*.07,0,.1));
  const v=new THREE.Vector3();
  return(target,grip)=>{
    v.copy(target).sub(root.position);v.y-=1.45;
    const flat=Math.hypot(v.x,v.z),d=Math.max(.15,Math.min(L1+L2-.02,Math.hypot(flat,v.y)));
    const bend=Math.acos(THREE.MathUtils.clamp((d*d-L1*L1-L2*L2)/(2*L1*L2),-1,1));
    const lift=Math.atan2(v.y,flat)+Math.atan2(L2*Math.sin(bend),L1+L2*Math.cos(bend));
    shoulder.rotation.y=Math.atan2(v.x,v.z);upper.rotation.x=-lift;lower.rotation.x=bend;
    fingers[0].position.x=-.04-.05*grip;fingers[1].position.x=.04+.05*grip;
  };
}

function carts(scene,end){
  const span=end+16,list=[];
  for(let i=0;i<5;i++){
    const g=new THREE.Group();const color=['#ff3d9a','#37d6ff','#ffc24b','#7cf29a','#b085ff'][i];
    const add=(geometry,material,x,y,z)=>{const o=new THREE.Mesh(geometry,material);o.position.set(x,y,z);o.castShadow=true;g.add(o);return o};
    add(new THREE.BoxGeometry(.8,.2,.46),new THREE.MeshStandardMaterial({color:'#2a3154',metalness:.8,roughness:.3}),0,.2,0);
    add(new THREE.BoxGeometry(.4,.24,.36),new THREE.MeshStandardMaterial({color,metalness:.3,roughness:.5}),-.1,.42,0);
    for(const x of[-.28,.28])for(const z of[-.24,.24])add(new THREE.CylinderGeometry(.1,.1,.07,14),new THREE.MeshStandardMaterial({color:'#0b0d18'}),x,.1,z).rotation.x=Math.PI/2;
    for(const z of[-.14,.14])add(new THREE.SphereGeometry(.04,8,6),new THREE.MeshBasicMaterial({color:'#fff4d0'}),.41,.22,z);
    scene.add(g);list.push({g,x:i*span/5,v:.8+(i%3)*.45});
  }
  return(dt,focusX)=>{
    list.forEach(c=>{
      // Keep a gap to the cart ahead, and crawl past the station you are looking at.
      let gap=span;list.forEach(o=>{if(o!==c){const d=((o.x-c.x)%span+span)%span;if(d<gap)gap=d}});
      const near=Math.abs((c.x-8)-focusX)<2?.4:1;
      c.x=(c.x+dt*c.v*near*THREE.MathUtils.clamp(gap/1.8-.45,0,1))%span;
      c.g.position.set(c.x-8,0,2.75);
    });
  };
}

function flames(scene,x){
  const n=110,position=new Float32Array(n*3),age=new Float32Array(n),life=new Float32Array(n),r=rand(31);
  for(let i=0;i<n;i++){life[i]=.5+r()*.7;age[i]=r()*life[i]}
  const geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.BufferAttribute(position,3));geometry.setAttribute('heat',new THREE.BufferAttribute(new Float32Array(n),1));
  const material=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,
    vertexShader:'attribute float heat;varying float h;void main(){h=heat;vec4 p=modelViewMatrix*vec4(position,1.);gl_PointSize=(30.+110.*h)/-p.z*2.;gl_Position=projectionMatrix*p;}',
    fragmentShader:'varying float h;void main(){float d=length(gl_PointCoord-.5);float a=smoothstep(.5,0.,d)*h;gl_FragColor=vec4(mix(vec3(.8,.08,0.),vec3(1.,.7,.2),h),a*.55);}'});
  const points=new THREE.Points(geometry,material);points.frustumCulled=false;scene.add(points);
  const glow=new THREE.PointLight('#ff7a1e',0,6,1.8);glow.position.set(x,1.2,-.9);scene.add(glow);
  return(t,dt,on)=>{
    points.visible=on;glow.intensity=on?9+Math.sin(t*23)*2+Math.sin(t*9)*1.5:0;
    if(!on)return;
    const heat=geometry.attributes.heat.array;
    for(let i=0;i<n;i++){age[i]+=dt;if(age[i]>life[i]){age[i]=0;position.set([x+(r()-.5)*.5,.15,-.9+(r()-.5)*.3],i*3)}
      const k=age[i]/life[i];position[i*3+1]+=dt*(.7+k);position[i*3]+=Math.sin(t*6+i)*dt*.18;heat[i]=(1-k)*(1-k*.3)}
    geometry.attributes.position.needsUpdate=true;geometry.attributes.heat.needsUpdate=true;
  };
}

function shatterer(scene){
  const live=[],geometry=new THREE.TetrahedronGeometry(.11);
  return{
    burst(at){
      const material=new THREE.MeshStandardMaterial({color:'#9fb4ff',metalness:.7,roughness:.15,emissive:'#31418a'});
      const bits=Array.from({length:44},()=>{const o=new THREE.Mesh(geometry,material);o.position.copy(at).add(new THREE.Vector3((Math.random()-.5)*.6,(Math.random()-.5)*1.1,0));o.scale.set(.4+Math.random(),.4+Math.random(),.25);scene.add(o);
        return{o,v:new THREE.Vector3((Math.random()-.5)*3,1+Math.random()*2.6,(Math.random()-.3)*2.4),spin:new THREE.Vector3(Math.random()*9,Math.random()*9,Math.random()*9)}});
      live.push({bits,material,age:0});
    },
    update(dt){
      for(let i=live.length-1;i>=0;i--){const s=live[i];s.age+=dt;
        for(const b of s.bits){b.v.y-=9.8*dt;b.o.position.addScaledVector(b.v,dt);b.o.rotation.x+=b.spin.x*dt;b.o.rotation.y+=b.spin.y*dt;
          if(b.o.position.y<.05){b.o.position.y=.05;b.v.y*=-.38;b.v.x*=.72;b.v.z*=.72;b.spin.multiplyScalar(.6)}}
        if(s.age>3.2){s.bits.forEach(b=>scene.remove(b.o));s.material.dispose();live.splice(i,1)}}
    },
    dispose(){geometry.dispose()}
  };
}

// Smears the picture sideways only while the camera is travelling.
export function motionBlurPass(){
  return new ShaderPass({uniforms:{tDiffuse:{value:null},smear:{value:0}},
    vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:'uniform sampler2D tDiffuse;uniform float smear;varying vec2 vUv;void main(){vec4 c=vec4(0.);for(int i=0;i<9;i++)c+=texture2D(tDiffuse,vUv+vec2(smear*(float(i)/8.-.5),0.));gl_FragColor=c/9.;}'});
}

export function createFx(scene,{stations,gap,colors}){
  const end=gap*(stations-1);
  skyline(scene,end);
  const drive=carts(scene,end),burn=flames(scene,4*gap+1.55),shards=shatterer(scene);
  const arms=colors.map((color,i)=>({move:robotArm(scene,i*gap+1.25,color),x:i*gap+1.25}));
  const beacons=['#ff3b30','#2f7bff'].map(color=>{const l=new THREE.PointLight(color,0,6,1.7);scene.add(l);return l});
  const sweep=new THREE.SpotLight('#ffffff',26,12,.42,.6,1.4);scene.add(sweep,sweep.target);
  const target=new THREE.Vector3();
  return{
    burst:at=>shards.burst(at),
    update({t,dt,focusX,filming,phones,busy}){
      drive(dt,focusX);shards.update(dt);burn(t,dt,filming);
      arms.forEach((arm,i)=>{
        // Reach for a phone within range, otherwise tap away at the belt.
        let near=null;for(const p of phones)if(Math.abs(p.g.position.x-arm.x)<1.3){near=p.g.position;break}
        if(near)target.set(near.x,near.y+.72+Math.sin(t*4+i)*.05,near.z-.05);
        else target.set(arm.x+Math.sin(t*(busy[i]?1.9:.5)+i)*.55,1.35+Math.abs(Math.sin(t*(busy[i]?3.2:.8)+i))*.35,.75);
        arm.move(target,near?.25:.5+.5*Math.sin(t*3+i));
      });
      beacons.forEach((l,i)=>{const a=t*5+i*Math.PI;l.position.set(4*gap+Math.cos(a)*1.3,2.9,-1.4+Math.sin(a)*1.3);l.intensity=filming?14:0});
      sweep.position.set(focusX+Math.sin(t*.9)*3,5.2,2.2);sweep.target.position.set(focusX+Math.sin(t*.9+1.4)*2,0,.4);
      sweep.color.setHSL((t*.05)%1,.75,.62);
    },
    dispose:()=>shards.dispose()
  };
}
