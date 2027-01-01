// Two powers each. A power only ever talks to `g`, the running game, so it works the same in every world.
import * as THREE from 'three';
import {piece} from './walkKit.js';

export const POWERS=[
  [{name:'Action!',say:'Call it through your headset. The blast knocks out anything in front of you',icon:'Megaphone',cool:3},{name:'Cut!',say:'Freeze the whole world for five seconds while you keep moving',icon:'Clapperboard',cool:14}],
  [{name:'Ear flap',say:'A gust that blows glitches away, then glide on those ears',icon:'Bird',cool:6},{name:'Super hearing',say:'Pulls in every coin nearby and stuns glitches',icon:'Ear',cool:10}],
  [{name:'Turbo slippers',say:'A blazing dash straight through glitches',icon:'Flame',cool:2.6},{name:'Noodle stretch',say:'Grow twice as tall and jump much higher',icon:'MoveVertical',cool:11}],
  [{name:'Head slam',say:'Jump, then drop like a piano',icon:'ArrowDownToLine',cool:3.2},{name:'Head-copter',say:'Spin your hair and take off',icon:'Fan',cool:9}],
  [{name:'Pineapple bomb',say:'Throw it. It bounces, then it goes off',icon:'Bomb',cool:2},{name:'Puff up',say:'Inflate the jacket and bounce off everything',icon:'CircleDot',cool:10}],
  [{name:'Stick tornado',say:'Spin and drag every glitch into the stick',icon:'Tornado',cool:4.5},{name:'Frog leap',say:'One enormous leap with a splat at the end',icon:'Rabbit',cool:5}]
];
const HUE=['#ffc24b','#ff9a2e','#ff4d9d','#ff6a5c','#4f8cff','#7ee04a'];

export function createPowers(g){
  const{fx,player,sound,scene}=g,ready=[0,0],on=[];
  const st={fast:1,fall:99,safe:0,sx:1,sy:1,spin:0,head:0,ears:1,pose:null,k:0,jump:1,freeze:0,magnet:0,bounce:0,push:null,tip:0};
  const rest=()=>Object.assign(st,{fast:1,fall:99,sx:1,sy:1,ears:1,pose:null,jump:1,bounce:0,push:null,tip:0});
  const go=(len,tick,end)=>{const a={t:0,len,tick,end};on.push(a);return a};
  const ahead=d=>({x:player.x+Math.sin(player.face)*d,z:player.z+Math.cos(player.face)*d});
  const bombs=[...Array(3)].map(()=>{const b=piece(k=>{k.with({tex:'knit',rough:.5}).ball('#f2b53a',.3,0,0,0,1,1.25,1);for(let i=0;i<7;i++){const a=i*.9;k.with({rough:.6}).cone('#3fa855',.07,.42,Math.cos(a)*.1,.5,Math.sin(a)*.1,Math.sin(a)*.5,-Math.cos(a)*.5,6)}});b.visible=false;scene.add(b);return{b,on:false}});
  const chop=piece(k=>{for(let i=0;i<3;i++)k.with({rough:.4}).box('#d8532f',2.5,.07,.3,0,.04,0,i*1.047,.03);k.ball('#d8532f',.2,0,.04,0)});{const blur=new THREE.Mesh(new THREE.CircleGeometry(1.25,40),new THREE.MeshBasicMaterial({color:'#ff8a6a',transparent:true,opacity:.35,depthWrite:false,side:THREE.DoubleSide}));blur.rotation.x=-Math.PI/2;chop.add(blur)}chop.visible=false;scene.add(chop);
  const wind=new THREE.Mesh(new THREE.CylinderGeometry(2.5,.7,2.8,36,6,true),new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,toneMapped:false,uniforms:{time:{value:0},tint:{value:new THREE.Color('#b9ff8a')},k:{value:0}},vertexShader:'varying vec2 u;uniform float time;void main(){u=uv;vec3 p=position;p.x+=sin(time*9.+uv.y*6.)*.16*uv.y;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}',fragmentShader:'varying vec2 u;uniform float time,k;uniform vec3 tint;void main(){float s=sin((u.x*5.+u.y*2.4-time*2.8)*6.2832)*.5+.5;float a=smoothstep(.55,.95,s)*(1.-abs(u.y-.5)*1.7);gl_FragColor=vec4(mix(tint,vec3(1.),s*.5),a*k*.85);}'}));wind.visible=false;scene.add(wind);

  const USE=[
    [()=>{st.safe=Math.max(st.safe,.3);sound.shout();g.shake(.55);go(.5,a=>{st.pose='shout';st.k=Math.min(1,a.t*12,(a.len-a.t)*8)});
        for(let i=0;i<3;i++)go(.01+i*.09,()=>{},()=>{const p=ahead(1.2+i*1.5);fx.ring(p.x,player.y+1.3,p.z,{color:i?'#fff':'#ffc24b',flat:false,yaw:player.face,from:.3+i*.5,to:1.7+i*1.3,life:.5})});
        const p=ahead(3.6);fx.burst(p.x,player.y+1.2,p.z,20,{color:['#ffc24b','#fff2c9'],speed:9});g.blast(p.x,player.y+.8,p.z,4.8,1)},
     ()=>{st.freeze=5;sound.clap();g.shake(.35);fx.ring(player.x,player.y+.2,player.z,{color:'#ffffff',to:26,life:.9});fx.ring(player.x,player.y,player.z,{color:'#8fb8ff',to:16,life:.8,dome:true});go(.45,a=>{st.pose='cheer';st.k=Math.min(1,a.t*10)});g.say('Cut! Five seconds')}],
    [()=>{player.vy=9.5;player.grounded=false;sound.flap();g.blast(player.x,player.y+.5,player.z,4.2,1);fx.ring(player.x,player.y+.2,player.z,{color:'#ffe0b0',to:4.6,life:.45});fx.burst(player.x,player.y+.3,player.z,14,{color:['#fff','#ffe0b0'],speed:5});let beat=0;
        go(4,a=>{if(a.t>.5&&player.grounded){a.len=0;return}st.pose='glide';st.k=Math.min(1,a.t*8);st.fast=1.35;st.ears=1.55+Math.sin(a.t*(a.t<1?26:9))*.45;if(a.t>.35)st.fall=1.5;if((beat+=g.dt)>.07){beat=0;fx.trail(player.x,player.y+g.tall*.8,player.z,{color:['#fff','#ffe0b0'],spread:1.3,size:.7})}})},
     ()=>{st.magnet=6;sound.ping();for(let i=0;i<4;i++)go(.01+i*.22,()=>{},()=>fx.ring(player.x,player.y+.25,player.z,{color:i%2?'#fff':'#ff9a2e',to:15,life:.9}));g.stun(player.x,player.y,player.z,15,4.5);go(1,a=>{st.ears=1+Math.sin(a.t*30)*.35;st.pose='listen';st.k=Math.min(1,a.t*9,(1-a.t)*6)})}],
    [()=>{const yaw=g.heading();player.face=yaw;sound.dash();st.safe=.75;g.kick(13);g.shake(.25);player.vy=Math.max(player.vy,1.4);fx.ring(player.x,player.y+1,player.z,{color:'#ff4d9d',flat:false,yaw,to:2.6,life:.35});
        go(.42,()=>{st.push={x:Math.sin(yaw)*25,z:Math.cos(yaw)*25};st.pose='dash';st.k=1;st.fall=2;for(let i=0;i<3;i++)fx.trail(player.x,player.y+.25+Math.random()*.7,player.z,{color:['#ffd21f','#ff7a1a','#ff4d9d'],size:1.5,spread:.6});g.blast(player.x,player.y+.6,player.z,1.8,1)},()=>{st.push=null;st.fall=99})},
     ()=>{sound.grow();fx.burst(player.x,player.y+1,player.z,16,{color:['#ff4d9d','#ffd1e6']});go(6.5,a=>{const k=Math.min(1,a.t*5,(a.len-a.t)*4);const w=1+Math.sin(a.t*18)*.14*Math.max(0,1-a.t*1.6);st.sy=1+1.05*k*w;st.sx=1-.1*k;st.jump=1+.42*k;st.fast=1+.3*k},()=>sound.shrink())}],
    [()=>{if(player.y-g.floorY<2.2)player.vy=10.5;player.grounded=false;sound.jump();let down=false;
        go(3,a=>{st.safe=Math.max(st.safe,.2);if(a.t<.36){st.pose='tuck';st.k=1;st.spin=a.t/.36*6.283;return}st.spin=0;st.tip=Math.PI;if(!down){down=true;player.vy=-27}st.pose='star';st.k=.7;fx.trail(player.x,player.y+1.3,player.z,{color:['#ff6a5c','#fff'],size:1.2});if(player.grounded){a.len=0}},
        ()=>{st.tip=0;st.spin=0;sound.slam();g.shake(.95);fx.ring(player.x,player.y+.15,player.z,{color:'#ff6a5c',to:7,life:.5});fx.ring(player.x,player.y+.15,player.z,{color:'#fff',to:4.6,life:.4});fx.burst(player.x,player.y+.2,player.z,34,{color:['#ffd1a8','#ff6a5c','#fff'],speed:9,up:5});g.blast(player.x,player.y+.3,player.z,6.2,2);g.hitch(.07)})},
     ()=>{sound.copter();chop.visible=true;go(3,a=>{const k=Math.min(1,a.t*4);st.head+=g.dt*34*k;st.pose='hang';st.k=k;if(a.t<2.35)player.vy=g.damp(player.vy,3.7,6,g.dt);else st.fall=2.6;st.fast=1.25;player.grounded=false;chop.position.set(player.x,player.y+g.tall*1.06,player.z);chop.rotation.y+=g.dt*40;if(Math.random()<.5)fx.trail(player.x,player.y,player.z,{color:['#fff','#ffd1a8'],up:-3,spread:1.2})},()=>{chop.visible=false;st.head=0;st.fall=99})}],
    [()=>{const b=bombs.find(b=>!b.on)||bombs[0],yaw=g.aimYaw();player.face=yaw;const p=ahead(.8);sound.toss();Object.assign(b,{on:true,t:0,x:p.x,y:player.y+1.5,z:p.z,vx:Math.sin(yaw)*13+player.vx*.4,vy:5.4,vz:Math.cos(yaw)*13+player.vz*.4,hops:0});b.b.visible=true;go(.4,a=>{st.pose='throw';st.k=Math.min(1,(a.len-a.t)*7);st.throw=a.t/a.len})},
     ()=>{sound.grow();st.safe=5.4;fx.ring(player.x,player.y+1,player.z,{color:'#4f8cff',to:3,life:.4,flat:false,yaw:player.face});go(5.4,a=>{const k=Math.min(1,a.t*6,(a.len-a.t)*5);st.sx=1+.85*k+Math.sin(a.t*14)*.03;st.sy=1+.06*k;st.bounce=10.5;st.pose='star';st.k=k*.8;st.fall=7;st.safe=Math.max(st.safe,.1)},()=>sound.shrink())}],
    [()=>{sound.whirl();wind.visible=true;st.safe=1.9;let hit=0;go(1.8,a=>{const k=Math.min(1,a.t*6,(a.len-a.t)*5);st.spin+=g.dt*25*k;st.pose='spin';st.k=k;st.fast=1.25;wind.position.set(player.x,player.y+1.35,player.z);wind.material.uniforms.k.value=k;wind.material.uniforms.time.value+=g.dt;g.drag(player.x,player.y,player.z,9,g.dt*9);if((hit-=g.dt)<0){hit=.22;g.blast(player.x,player.y+.6,player.z,3.1,.5,true);fx.burst(player.x,player.y+.4,player.z,7,{color:['#7ee04a','#eaffd2'],speed:7})}},()=>{wind.visible=false;st.spin=0})},
     ()=>{const yaw=g.heading();player.face=yaw;sound.ribbit();player.vy=13.5;player.grounded=false;fx.burst(player.x,player.y+.1,player.z,20,{color:['#7ee04a','#2f8f43'],speed:6,up:3});let t=0;
        go(3,a=>{st.pose='frog';st.k=1;const k=1-Math.min(1,a.t/1.4)*.4;st.push={x:Math.sin(yaw)*10*k,z:Math.cos(yaw)*10*k};if((t+=g.dt)>.04){t=0;fx.trail(player.x,player.y+.4,player.z,{color:['#7ee04a','#eaffd2']})}if(a.t>.15&&player.grounded)a.len=0},()=>{st.push=null;sound.slam();g.shake(.5);fx.ring(player.x,player.y+.12,player.z,{color:'#7ee04a',to:4.8,life:.45});fx.burst(player.x,player.y+.2,player.z,20,{color:['#7ee04a','#fff'],speed:7});g.blast(player.x,player.y+.3,player.z,4.2,1)})}]
  ];
  return{st,ready,
    use(i){const w=g.who;if(ready[i]>0||g.busy)return false;ready[i]=POWERS[w][i].cool*(g.quick?.72:1);USE[w][i]();g.used(w,i);return true},
    // Worked out every frame from scratch, so nothing can be left stuck on.
    tick(dt){
      for(const i of[0,1])ready[i]=Math.max(0,ready[i]-dt);
      const spin=st.spin,head=st.head;rest();st.spin=spin;st.head=head;for(const k of['safe','freeze','magnet'])st[k]=Math.max(0,st[k]-dt);
      for(let i=on.length-1;i>=0;i--){const a=on[i];a.t+=dt;if(a.t<a.len)a.tick(a);if(a.t>=a.len){on.splice(i,1);a.end?.(a)}}
      if(!on.length){st.spin=0;st.head=0}
      for(const b of bombs){if(!b.on)continue;b.t+=dt;b.vy-=20*dt;b.x+=b.vx*dt;b.y+=b.vy*dt;b.z+=b.vz*dt;b.b.position.set(b.x,b.y,b.z);b.b.rotation.x+=dt*9;b.b.rotation.z+=dt*5;fx.trail(b.x,b.y,b.z,{color:['#f2b53a','#3fa855'],size:.7});
        const f=g.floorAt(b.x,b.y+.6,b.z),near=g.foeNear(b.x,b.y,b.z,1);if(!near&&b.y<f+.3&&b.vy<0){b.y=f+.3;b.vy*=-.55;b.vx*=.7;b.vz*=.7;b.hops++;sound.tick()}
        if(near||b.hops>2||b.t>2.2){b.on=false;b.b.visible=false;sound.boom();g.shake(.6);g.hitch(.05);fx.ring(b.x,b.y,b.z,{color:'#ffd21f',to:4.6,life:.5,dome:true});fx.ring(b.x,b.y,b.z,{color:'#fff',to:5,life:.45});fx.burst(b.x,b.y,b.z,46,{color:['#f2b53a','#ffe27a','#3fa855','#fff'],speed:11,size:1.5});g.blast(b.x,b.y,b.z,4.6,1.5)}}
    },
    stop(){on.splice(0).forEach(a=>{});rest();Object.assign(st,{spin:0,head:0,safe:0,freeze:0,magnet:0});ready[0]=ready[1]=0;chop.visible=wind.visible=false;bombs.forEach(b=>{b.on=false;b.b.visible=false})},
    colour:w=>HUE[w]};
}

// ---- what you see of yourself in first person ----
const HANDS=[
  {sleeve:'#f4f2ee',cuff:'#1565ee',skin:'#f4f2ee',hold:'projector'},{sleeve:'#ff9a2e',cuff:'#ffe27a',skin:'#f2b193'},{sleeve:'#ff2f86',cuff:'#ff8fbf',skin:'#f5b08c'},
  {sleeve:'#fff4ea',cuff:'#d8333f',skin:'#f2b193',stripe:'#d8333f'},{sleeve:'#2f6fff',cuff:'#1c4bd0',skin:'#c98a63',hold:'pineapple'},{sleeve:'#7ee04a',cuff:'#4fb02f',skin:'#f0b28f',hold:'stick'}];
export function createHands(camera){
  const all=HANDS.map((h,w)=>{const g=new THREE.Group(),arms=[-1,1].map(s=>{const a=piece(k=>{
      k.with({tex:w===1?'knit':'paint',rough:.8}).cyl(h.sleeve,.085,.12,.56,0,0,.36,Math.PI/2,0,22);if(h.stripe)for(let i=0;i<3;i++)k.cyl(h.stripe,.1+i*.007,.104+i*.007,.07,0,0,.22+i*.16,Math.PI/2,0,22);k.cyl(h.cuff,.105,.105,.07,0,0,.09,Math.PI/2,0,22);
      // A rounded toy hand: palm, four fingers curled, thumb.
      k.with({rough:.6}).ball(h.skin,.088,0,0,-.03,.95,.8,1.15);for(let i=0;i<4;i++){k.ball(h.skin,.036,-.056+i*.037,.03,-.115,1,1,1.35,false,12);k.ball(h.skin,.034,-.056+i*.037,-.012,-.145,1,1.15,1,false,12)}k.ball(h.skin,.038,-s*.085,.03,-.045,.95,.95,1.5,false,12)});g.add(a);return a});
    const held=h.hold==='projector'?piece(k=>{k.with({metal:.9,rough:.3}).cyl('#aeb6c6',.018,.018,.62,0,0,-.04,0,0,16);k.with({metal:.45,rough:.26});for(const y of[-.1,.1])k.ring('#ff7412',.026,.012,0,y,-.04);k.box('#1565ee',.15,.15,.2,0,.38,-.06,0,.05);k.cyl('#f4f2ee',.072,.085,.08,0,.38,-.19,Math.PI/2);k.ring('#ff7412',.072,.014,0,.38,-.235,0);k.cyl('#fff6da',.058,.058,.012,0,.38,-.235,Math.PI/2,0,24,true);for(const z of[-.1,.04]){k.ring('#f4f2ee',.065,.012,0,.52,z,0,Math.PI/2);k.cyl('#242a40',.046,.046,.02,0,.52,z,0,Math.PI/2)}}):h.hold==='stick'?piece(k=>{k.with({tex:'plank',rough:.8}).cyl('#8a4b25',.02,.026,.8,0,.05,-.06);for(let i=0;i<9;i++){const a=i*.7;k.ball('#8a4b25',.025,Math.cos(a)*(.085-i*.007)-.07,.47+Math.sin(a)*(.085-i*.007),-.06,1,1,1,false,8)}}):h.hold==='pineapple'?piece(k=>{k.with({tex:'knit',rough:.5}).ball('#f2b53a',.13,-.2,.1,-.12,1,1.3,1);for(let i=0;i<9;i++){const a=i*.7;k.cone('#3fa855',.03,.2,-.2+Math.cos(a)*.05,.33,-.12+Math.sin(a)*.05,Math.sin(a)*.5,-Math.cos(a)*.5,6)}}):null;
    if(h.hold==='projector')held.scale.setScalar(.55);if(held)arms[w===0?0:1].add(held);arms.forEach(a=>a.scale.setScalar(.86));g.visible=false;g.traverse(o=>{if(o.isMesh){o.castShadow=false;o.frustumCulled=false;o.renderOrder=5}});camera.add(g);return{g,arms,held}});
  let lagX=0,lagY=0,wasYaw=0,wasPitch=0;const ease={sprint:0,tac:0,slide:0,dive:0,crouch:0};
  return{tick(w,show,{t,dt,phase,speed,air,wave,st,yaw,pitch,ready,narrow,...move}){
    all.forEach((h,i)=>{h.g.visible=show&&i===w});if(!show)return;const h=all[w],go=Math.min(1,speed/8.6),step=Math.sin(phase),wide=narrow?.15:.3;
    // Hands trail behind a quick turn and settle back.
    lagX+=(Math.max(-.12,Math.min(.12,(yaw-wasYaw)*1.4))-lagX)*(1-Math.exp(-12*dt));lagY+=(Math.max(-.1,Math.min(.1,(pitch-wasPitch)*1.4))-lagY)*(1-Math.exp(-12*dt));wasYaw=yaw;wasPitch=pitch;
    for(const k in ease)ease[k]+=((move[k]?1:0)-ease[k])*(1-Math.exp(-14*(dt||0)));const climb=move.mantle?Math.sin(Math.PI*Math.min(1,move.mantle*1.1)):0,press=move.mantle>.55?(move.mantle-.55)/.45:0;
    h.arms.forEach((a,k)=>{const s=k?1:-1,swing=step*s;let x=s*wide+lagX,y=-.3+Math.sin(t*1.8+k)*.006+lagY-air*.04,z=-.52,rx=.28,ry=s*.16,rz=0;
      const gait=Math.min(1,speed/3);x-=s*go*.05;y+=Math.abs(Math.cos(phase))*.035*gait+swing*.07*gait;z-=swing*.19*gait;rx+=swing*.38*gait;rz+=swing*.05*s*gait;
      if(st.k&&st.pose){const p=st.pose,q=st.k;if(p==='glide'||p==='star'||p==='spin'){x+=s*.14*q;y+=.12*q;rz=-s*1*q;if(p==='spin')rz+=Math.sin(t*30)*.3}else if(p==='dash'){z-=.16*q;y+=.05*q}else if(p==='shout'&&!k){x+=.14*q;y+=.13*q;z-=.06*q}else if(p==='throw'&&k){z-=Math.sin((st.throw||0)*3.1)*.34;y+=.16*q}else if(p==='hang'||p==='cheer'){y+=.26*q;rx+=.9*q}else if(p==='listen'){x+=s*.02;y+=.2*q;rx+=.7*q}else if(p==='frog'){y+=.1*q;z-=.2*q}else if(p==='tuck')y-=.1*q}
      if(k&&wave>0){y+=.24*wave;x+=.02;rx+=1*wave;rz+=Math.sin(t*11)*.45*wave}
      // Sprinting pumps the arms hard; the tactical sprint throws the right hand up.
      x-=s*.04*ease.sprint;y+=(-.03+swing*.08)*ease.sprint;z-=swing*.09*ease.sprint;rx+=(.22+swing*.3)*ease.sprint;rz+=s*.18*ease.sprint;
      if(k){y+=.17*ease.tac;x-=.08*ease.tac;rx+=.95*ease.tac;rz-=.35*ease.tac}
      // Sliding braces one hand low and out; diving reaches for the floor.
      y-=(k?.01:.07)*ease.slide;x+=(k?0:-.06)*ease.slide;z+=(k?-.07:.02)*ease.slide;rz+=(k?.2:-.5)*ease.slide;
      z-=.17*ease.dive;y+=.07*ease.dive;x-=s*.07*ease.dive;rx-=.25*ease.dive;y-=.03*ease.crouch;
      // Mantling: up to the edge, then pushing it down past you.
      y+=.34*climb-.2*press;z-=.1*climb;rx+=.6*climb-.9*press;
      a.position.set(x,y,z);a.rotation.set(rx,ry,rz)});
    if(w===4&&h.held)h.held.visible=!(ready[0]>1.2);
  },dispose(){all.forEach(h=>camera.remove(h.g))}};
}
