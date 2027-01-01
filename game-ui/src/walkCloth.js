// What things are made of, close up: knit, weave, twill, leather grain, pores, hair strands, brushed metal.
// Nothing is a picture. Each material gets a height it is bumped by, colour that is never quite even, and uneven shine,
// all worked out from where that spot is on the model, so it stays put while the character moves.
import * as THREE from 'three';

// period is the size of one thread or grain in the model's own units, deep how far it stands up,
// tone how much the colour wanders, rough the base shine (null keeps it), fuzz the soft edge cloth has against the light.
const KINDS={
  knit:{period:.05,deep:.009,tone:.3,rough:.95,fuzz:.5},
  weave:{period:.022,deep:.003,tone:.2,rough:.88,fuzz:.35},
  twill:{period:.024,deep:.0035,tone:.3,rough:.9,fuzz:.3},
  silk:{period:.02,deep:.0015,tone:.16,rough:.34,fuzz:.25},
  leather:{period:.032,deep:.004,tone:.22,rough:.42,fuzz:0},
  quilt:{period:.15,deep:.028,tone:.16,rough:.52,fuzz:.4},
  skin:{period:.018,deep:.0016,tone:.12,rough:.56,fuzz:.2},
  hair:{period:.017,deep:.005,tone:.5,rough:.45,fuzz:.25},
  metal:{period:.03,deep:.0012,tone:.18,rough:null,fuzz:0},
  paint:{period:.03,deep:.002,tone:.14,rough:.45,fuzz:0},
  peel:{period:.07,deep:.014,tone:.35,rough:.6,fuzz:0},
  // one scanned skin for the whole body: cloth is woven, but anything flesh or wood coloured is left as fine grain
  mixed:{period:.022,deep:.003,tone:.18,rough:.8,fuzz:.25}
};
const ORDER=Object.keys(KINDS);
const BY=[[/^(black_knit|knit|cardigan|fluff)/,'knit'],[/^(denim)/,'twill'],[/^(silk)/,'silk'],[/^(coat|boot|sole|clog|sneaker|trainer)/,'leather'],[/^(puffer)/,'quilt'],
  [/^skin/,'skin'],[/^(hair|ginger|afro|brow)/,'hair'],[/^(gold|metal|button)/,'metal'],[/^(fruit|leaf)/,'peel'],[/^(tee|cream|red|suit|trousers|shorts)/,'weave'],[/^Material/,'mixed']];

const HEIGHT=`
  float h_(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}
  float n_(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h_(i),h_(i+vec3(1,0,0)),f.x),mix(h_(i+vec3(0,1,0)),h_(i+vec3(1,1,0)),f.x),f.y),mix(mix(h_(i+vec3(0,0,1)),h_(i+vec3(1,0,1)),f.x),mix(h_(i+vec3(0,1,1)),h_(i+vec3(1,1,1)),f.x),f.y),f.z);}
  float pattern_(vec3 q){float u=q.x+q.z*.8,v=q.y;
    #if KIND==0
      float row=v*6.2832,col=u*6.2832;return abs(sin(col*.5+abs(fract(v*.5)-.5)*3.2))*.75+.25*abs(sin(row*.5));
    #elif KIND==1
      return .5+.3*sin(u*6.2832)*sin(v*6.2832)+(n_(q*.9)-.5)*.5;
    #elif KIND==2
      return .5+.4*sin((u+v)*6.2832)+(n_(q*.8)-.5)*.6;
    #elif KIND==3
      return n_(vec3(q.x*.35,q.y*2.2,q.z*.35));
    #elif KIND==4
      float a=n_(q),b=n_(q*2.3+7.);return 1.-abs(a-.5)*1.6-abs(b-.5)*.9;
    #elif KIND==5
      float seam=abs(sin(v*3.1416));return pow(seam,.35)*.85+(n_(q*5.)-.5)*.22+(n_(q*14.)-.5)*.08;
    #elif KIND==6
      return n_(q)*.6+n_(q*2.7+3.)*.4;
    #elif KIND==7
      return n_(vec3(q.x,q.y*.09,q.z))*.65+n_(vec3(q.x*2.6,q.y*.24,q.z*2.6))*.35;
    #elif KIND==8
      return n_(vec3(q.x*.18,q.y*3.,q.z*.18))*.6+n_(q*.5)*.4;
    #elif KIND==9
      return n_(q)*.5+n_(q*3.1)*.5;
    #elif KIND==11
      return .5+.3*sin(u*6.2832)*sin(v*6.2832)+(n_(q*.9)-.5)*.5;
    #else
      vec2 d=fract(vec2(u+v,u-v))-.5;return 1.-length(d)*1.3+(n_(q*3.)-.5)*.2;
    #endif
  }`;

// Patches one material. size is how many of the model's units one unit of this mesh is.
export function cloth(mat,kind,size=1){
  const k=KINDS[kind],id=ORDER.indexOf(kind),m=mat.clone(),was=mat.onBeforeCompile,key=mat.customProgramCacheKey.bind(mat);
  if(k.rough!=null&&!m.map)m.roughness=k.rough;
  m.onBeforeCompile=(s,r)=>{was.call(m,s,r);
    s.uniforms.grain={value:size/k.period};
    s.vertexShader='varying vec3 vPart;uniform float grain;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvPart=position*grain;');
    let f='#define KIND '+id+'\nvarying vec3 vPart;\n'+HEIGHT+'\n'+s.fragmentShader;
    // fine fades the pattern out once a thread is smaller than a pixel, so it never shimmers
    f=f.replace('#include <map_fragment>',`#include <map_fragment>
      float fine_=clamp(1.6-length(fwidth(vPart))*1.3,0.,1.),tall_=mix(.5,pattern_(vPart),fine_),blot_=n_(vPart*.13)*.65+n_(vPart*.4)*.35;
      
      #if KIND==11
        tall_=mix(tall_,mix(.5,n_(vPart*1.3),fine_),smoothstep(1.04,1.18,diffuseColor.r/max(diffuseColor.g,.001)));
      #endif
      diffuseColor.rgb*=1.+(tall_-.5)*${k.tone.toFixed(3)}+(blot_-.5)*${(k.tone*.9).toFixed(3)};
      ${kind==='skin'?'diffuseColor.rgb*=mix(vec3(1.),vec3(1.06,.86,.84),smoothstep(.52,.8,n_(vPart*.07+11.))*.8);':''}`)
     .replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=clamp(roughnessFactor*mix(.72,1.3,blot_)-(tall_-.5)*.18,.08,1.);')
     .replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
      {vec3 sx_=dFdx(-vViewPosition),sy_=dFdy(-vViewPosition),r1_=cross(sy_,normal),r2_=cross(normal,sx_);float det_=dot(sx_,r1_),hv_=tall_*${k.deep.toFixed(4)}*fine_;
        vec3 g_=sign(det_)*(dFdx(hv_)*r1_+dFdy(hv_)*r2_);normal=normalize(abs(det_)*normal-g_);}`)
     .replace('#include <opaque_fragment>',`outgoingLight+=diffuseColor.rgb*pow(1.-saturate(dot(normal,normalize(vViewPosition))),3.)*${k.fuzz.toFixed(2)};\n#include <opaque_fragment>`);
    s.fragmentShader=f};
  m.customProgramCacheKey=()=>'cloth'+id+key();return m;
}

// Every part of a character, by what its material is called. Eyes, glints and lips stay glossy.
export function tailor(root){
  const done=new Map(),scale=new THREE.Vector3();root.updateMatrixWorld(true);
  root.traverse(o=>{if(!o.isMesh||o.userData.pile||o.userData.face||!o.material.isMeshStandardMaterial)return;
    const kind=BY.find(([re])=>re.test(o.material.name))?.[1];if(!kind)return;
    const size=o.isSkinnedMesh?(o.geometry.computeBoundingBox(),1.2/Math.max(.001,o.geometry.boundingBox.max.y-o.geometry.boundingBox.min.y)):o.getWorldScale(scale).x,id=o.material.uuid+size.toFixed(5);
    if(!done.has(id))done.set(id,cloth(o.material,kind,size));o.material=done.get(id)});
}
