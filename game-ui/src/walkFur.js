// Soft pile, the way games grow it: many thin copies of the surface stacked outwards, each keeping
// only the dots where a strand passes through. Any material named pile_* in a model gets it.
import * as THREE from 'three';

const PILE={pile_frog:{length:.027,density:112},pile_belly:{length:.013,density:150}};

function pileMaterial(base,style,scale,offset,layers){
  const m=base.clone();
  m.onBeforeCompile=shader=>{
    Object.assign(shader.uniforms,{furScale:{value:scale},furOffset:{value:offset},furLength:{value:style.length},furDensity:{value:style.density},furLayers:{value:layers}});
    shader.vertexShader=shader.vertexShader
      .replace('#include <common>','#include <common>\nuniform vec3 furScale,furOffset;uniform float furLength,furLayers;varying vec3 vFur;varying float vHigh;')
      .replace('#include <begin_vertex>',`#include <begin_vertex>
        vHigh=(float(gl_InstanceID)+1.)/furLayers;
        vFur=position*furScale+furOffset;
        vec3 grow=normalize(objectNormal)*furLength*vHigh;
        grow.y-=furLength*.55*vHigh*vHigh;
        transformed+=grow/furScale;`);
    shader.fragmentShader=shader.fragmentShader
      .replace('#include <common>',`#include <common>
        uniform float furDensity;varying vec3 vFur;varying float vHigh;
        vec3 furHash(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.xxy+p.yxx)*p.zyx);}`)
      .replace('#include <color_fragment>',`#include <color_fragment>
        vec3 q=vFur*furDensity;
        q+=sin(q.yzx*.9+vHigh*5.)*.28*vHigh;        // each tuft curls a little as it rises
        vec3 cell=floor(q),rnd=furHash(cell);
        float reach=.45+.55*rnd.x;
        float d=length(fract(q)-.5-(rnd-.5)*.35);
        if(vHigh>reach||d>.72*(1.-.6*vHigh/reach))discard;
        diffuseColor.rgb*=mix(.66,1.08,vHigh)*(.9+.2*rnd.y);
        diffuseColor.rgb+=.025*vHigh*vHigh;          // the tips catch the light`);
  };
  m.customProgramCacheKey=()=>'pile';
  return m;
}

export function addPile(root,layers=24){
  const meshes=[];
  root.updateMatrixWorld(true);
  const toModel=new THREE.Matrix4().copy(root.matrixWorld).invert();
  root.traverse(o=>{if(o.isMesh&&PILE[o.material.name])meshes.push(o)});
  for(const mesh of meshes){
    const at=new THREE.Vector3(),turn=new THREE.Quaternion(),scale=new THREE.Vector3();
    new THREE.Matrix4().multiplyMatrices(toModel,mesh.matrixWorld).decompose(at,turn,scale);
    const shells=new THREE.InstancedMesh(mesh.geometry,pileMaterial(mesh.material,PILE[mesh.material.name],scale,at,layers),layers);
    const still=new THREE.Matrix4();for(let i=0;i<layers;i++)shells.setMatrixAt(i,still);
    shells.position.copy(mesh.position);shells.quaternion.copy(mesh.quaternion);shells.scale.copy(mesh.scale);
    shells.receiveShadow=true;shells.frustumCulled=false;shells.userData.pile=true;shells.userData.of=mesh.material.name;
    mesh.parent.add(shells);
  }
}
