// What is in the air of each world: leaves, pollen, steam, feathers, bubbles, rain and embers. One draw call each.
// The flecks live in a box that travels with the camera, so there is always weather around you and never anywhere else.
import * as THREE from 'three';
import {shared} from './walkKit.js';

// fall is metres a second downward, drift sideways, sway how far each one wanders, size in metres, shape picks the drawing.
const KINDS={
  leaves:{n:220,box:[46,18,46],fall:.85,drift:[.9,.35],sway:1.3,size:.2,shape:1,colours:['#7f9c3a','#c9a23c','#b86a2b'],alpha:.95},
  pollen:{n:260,box:[36,12,36],fall:-.04,drift:[.25,.1],sway:.7,size:.055,shape:0,colours:['#fff1b0','#ffffff'],alpha:.75,glow:true},
  steam:{n:70,box:[44,14,44],fall:-.7,drift:[.2,0],sway:.6,size:1.9,shape:0,colours:['#fff8ec'],alpha:.09},
  feathers:{n:280,box:[44,20,44],fall:.5,drift:[.45,.2],sway:1.6,size:.22,shape:2,colours:['#ffffff','#ffe3ee'],alpha:.9},
  bubbles:{n:140,box:[40,18,40],fall:-.6,drift:[.3,.1],sway:.9,size:.26,shape:3,colours:['#ffffff','#d5f3ff'],alpha:.85},
  rain:{n:1500,box:[40,22,40],fall:16,drift:[1.4,.3],sway:0,size:.55,shape:4,colours:['#b9d4ff'],alpha:.42},
  embers:{n:320,box:[42,16,42],fall:-1.1,drift:[.5,0],sway:1.1,size:.12,shape:0,colours:['#ffb03a','#ff5a2e'],alpha:.95,glow:true}
};

export function air(kind){
  const k=KINDS[kind];if(!k)return null;
  const few=matchMedia('(pointer:coarse)').matches,n=Math.ceil(k.n*(few?.45:1)),seed=new Float32Array(n*3),tint=new Float32Array(n*3),c=new THREE.Color();
  let s=13;const r=()=>(s=(s*16807)%2147483647)/2147483647;
  for(let i=0;i<n;i++){seed.set([r(),r(),r()],i*3);c.set(k.colours[i%k.colours.length]);tint.set([c.r,c.g,c.b],i*3)}
  const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(seed,3));geo.setAttribute('tint',new THREE.BufferAttribute(tint,3));
  const m=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:k.glow?THREE.AdditiveBlending:THREE.NormalBlending,
    uniforms:{time:shared.time,box:{value:new THREE.Vector3(...k.box)},move:{value:new THREE.Vector3(k.drift[0],-k.fall,k.drift[1])},sway:{value:k.sway},size:{value:k.size},alpha:{value:k.alpha},high:{value:900}},
    vertexShader:`attribute vec3 tint;uniform float time,sway,size,high;uniform vec3 box,move;varying vec3 vT;varying float vA,vS;
      void main(){vec3 p=position*box+move*time*(.7+.6*fract(position.x*7.3));float a=time*(.6+position.y)+position.z*40.;p+=vec3(sin(a),sin(a*.7)*.4,cos(a*1.3))*sway;
        p=mod(p-cameraPosition,box)-box*.5+cameraPosition;vec4 mv=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;float d=max(.1,-mv.z);
        gl_PointSize=min(220.,size*(.6+.8*fract(position.z*13.1))*high*projectionMatrix[1][1]/d);vT=tint;vS=a;
        vec3 e=abs(p-cameraPosition)/(box*.5);vA=(1.-smoothstep(.7,1.,max(e.x,max(e.y,e.z))))*smoothstep(1.2,3.5,d);}`,
    fragmentShader:`uniform float alpha;varying vec3 vT;varying float vA,vS;
      void main(){vec2 q=gl_PointCoord-.5;float c=cos(vS),s=sin(vS),a;vec2 u=mat2(c,-s,s,c)*q;
        ${['a=smoothstep(.5,.08,length(q));',
          'a=smoothstep(.02,-.02,length(vec2(u.x*2.1,u.y))-.42);a*=1.-.35*smoothstep(.03,0.,abs(u.x));',
          'a=smoothstep(.06,0.,length(vec2(u.x*3.4,u.y+u.x*u.x*1.5))-.42)*(.75+.25*sin(u.y*60.));',
          'float l=length(q);a=smoothstep(.5,.44,l)*(.12+smoothstep(.34,.48,l)*.8)+smoothstep(.1,.02,length(q-vec2(-.14,-.16)));',
          'a=smoothstep(.022,0.,abs(q.x-q.y*.09))*smoothstep(.5,.1,abs(q.y));'][k.shape]}
        a*=alpha*vA;if(a<.01)discard;gl_FragColor=vec4(vT,a);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`});
  const points=new THREE.Points(geo,m);points.frustumCulled=false;points.renderOrder=5;
  points.onBeforeRender=renderer=>{const t=renderer.getRenderTarget();m.uniforms.high.value=(t?t.height:renderer.domElement.height)*.5};
  return points;
}

// Fountain jets: drops thrown from the rim toward the middle, each on its own arc.
export function jets({count=8,from=3.9,to=2.1,rise=1.7,each=70}={}){
  const few=matchMedia('(pointer:coarse)').matches,per=few?30:each,n=count*per,seed=new Float32Array(n*3);let s=7;const r=()=>(s=(s*16807)%2147483647)/2147483647;
  for(let i=0;i<n;i++)seed.set([(i%count)/count*6.2832,r(),r()],i*3);
  const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(seed,3));
  const m=new THREE.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{time:shared.time,a:{value:from},b:{value:to},h:{value:rise},high:{value:900}},
    vertexShader:`uniform float time,a,b,h,high;varying float vA;void main(){float t=fract(time*.9+position.y),an=position.x+(position.z-.5)*.05*(1.+t*2.);float rad=mix(a,b,t);vec3 p=vec3(cos(an)*rad,h*4.*t*(1.-t)+(position.z-.5)*.12*t,sin(an)*rad);
      vec4 mv=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;gl_PointSize=min(40.,(.07+.09*t*position.z)*high*projectionMatrix[1][1]/max(.1,-mv.z));vA=.9-.35*t;}`,
    fragmentShader:`varying float vA;void main(){float a=smoothstep(.5,.15,length(gl_PointCoord-.5))*vA;if(a<.02)discard;gl_FragColor=vec4(.82,.94,1.,a);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`});
  const points=new THREE.Points(geo,m);points.frustumCulled=false;points.renderOrder=5;
  points.onBeforeRender=renderer=>{const t=renderer.getRenderTarget();m.uniforms.high.value=(t?t.height:renderer.domElement.height)*.5};
  return points;
}
