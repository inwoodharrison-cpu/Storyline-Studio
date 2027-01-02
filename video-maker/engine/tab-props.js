import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
const m=(c,r=.65,metal=0)=>new THREE.MeshStandardMaterial({color:c,roughness:r,metalness:metal});
function box(g,w,h,d,x,y,z,c,r=.04,metal=0){let a=new THREE.Mesh(new RoundedBoxGeometry(w,h,d,2,Math.min(r,w*.49,h*.49,d*.49)),m(c,.58,metal));a.position.set(x,y,z);a.castShadow=true;a.receiveShadow=true;g.add(a);return a;}
function cyl(g,r,rb,h,x,y,z,c){let a=new THREE.Mesh(new THREE.CylinderGeometry(r,rb,h,24),m(c));a.position.set(x,y,z);a.castShadow=true;g.add(a);return a;}
function label(g,txt,w,h,x,y,z,bg='#123d46',fg='#fff4cd'){let c=document.createElement('canvas');c.width=640;c.height=160;let q=c.getContext('2d');q.fillStyle=bg;q.fillRect(0,0,640,160);q.fillStyle=fg;q.font='bold 76px Arial';q.textAlign='center';q.textBaseline='middle';q.fillText(txt,320,80,610);let tex=new THREE.CanvasTexture(c);tex.colorSpace=THREE.SRGBColorSpace;let a=new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({map:tex}));a.position.set(x,y,z);g.add(a);}
export function buildPack(kind){
 const g=new THREE.Group();
 if(kind==='coffee'){cyl(g,.46,.32,1.1,0,.65,0,'#e5c795');cyl(g,.49,.49,.14,0,1.23,0,'#25343c');cyl(g,.42,.42,.37,0,.64,0,'#a66b35');}
 if(kind==='breakfast'){box(g,3.2,.2,1.75,0,.2,0,'#794f30'); for(let i=0;i<6;i++){let x=(i%2-.5)*1.4,y=.5+Math.floor(i/2)*.67;box(g,3,.14,1.62,0,y-.12,0,'#a87441');cyl(g,.63,.62,.08,x,y,0,'#f7f7e5');for(let j=0;j<2;j++){let b=box(g,.4,.12,.24,x+(j-.5)*.45,y+.12,.12,'#ae6336');b.rotation.y=j*.5;}cyl(g,.26,.22,.09,x+.1,y+.1,-.2,'#fff7da');cyl(g,.12,.12,.08,x+.1,y+.17,-.2,'#f5ad32');}}
 if(kind==='chair'){box(g,1.7,.2,1.5,0,1.4,0,'#b57b43');box(g,1.7,1.5,.16,0,2.28,-.65,'#bd864f');for(let x of [-.65,.65])for(let z of [-.58,.58])box(g,.18,1.4,.18,x,.7,z,'#7d542e');}
 if(kind==='fridge'){box(g,2.1,4.2,1.65,0,2.1,0,'#e5e8e7',.09,.3);box(g,2.03,1.32,.16,0,3.47,.9,'#f7faf7',.04,.2);box(g,2.03,2.63,.16,0,1.35,.9,'#f2f5f4',.04,.2);box(g,.12,.7,.18,.72,3.4,1.04,'#465459',.05,.6);box(g,.12,1.1,.18,.72,1.65,1.04,'#465459',.05,.6);for(let x of [-.8,.8])box(g,.2,.13,.2,x,.08,.6,'#252c2e');}
 if(kind==='cafe'){box(g,9,5.4,5.8,0,2.8,0,'#e3b78a',.12);box(g,9.3,.48,6.1,0,5.7,0,'#345c60',.13);box(g,9.4,.35,6.2,0,.28,0,'#535a59');for(let x of [-2.85,2.85]){box(g,2.7,2.5,.12,x,2.45,2.97,'#28535d');box(g,2.48,2.26,.13,x,2.45,3.05,'#9ad4d6');box(g,.06,2.25,.16,x,2.45,3.13,'#fff3d5');box(g,2.48,.07,.16,x,2.45,3.14,'#fff3d5');}box(g,1.85,3.55,.12,0,1.85,2.98,'#254e51');box(g,1.55,2.52,.14,0,2.1,3.05,'#9bd2d2');box(g,.09,.34,.14,.62,1.4,3.16,'#b59139');box(g,9,.91,.25,0,4.75,3.05,'#133e43');label(g,'THE TAB CAFÉ',8.5,.78,0,4.74,3.2);for(let i=0;i<12;i++){let a=box(g,.76,.15,1.6,-4.18+i*.76,4.1,3.5,i%2?'#fff0c8':'#bd5844',.025);a.rotation.x=.13;box(g,.76,.4,.12,-4.18+i*.76,3.92,4.27,i%2?'#fff0c8':'#bd5844');}box(g,1.1,.9,1.0,-2.7,6.2,-1.8,'#b77a58');}
 // Two thick strap loops identify the joke as a literal tab, not a nearby prop.
 return g;
}
export function placePack(p,s,c,te){
 const root=c.C.root, yaw=root.rotation.y, kind=s.pack; const cfg={coffee:[.85,1.6,.6],breakfast:[1.48,1.25,1.3],chair:[1.55,1.2,1.4],fridge:[1.95,.7,1.8],cafe:[3.7,.75,2.0]}[kind];const [behind,y,zPad]=cfg;
 const u=s.fly?Math.max(0,Math.min(1,te/.38)):1;const e=u*u*(3-2*u), d=behind+zPad*(1-e), angle=yaw;
 p.position.set(root.position.x-Math.sin(angle)*d+(1-e)*3.6,root.position.y+y+(1-e)*(.7+1.5*Math.sin(Math.PI*u)),root.position.z-Math.cos(angle)*d);
 p.rotation.set(0,yaw+(1-e)*.55,Math.sin(u*Math.PI)*.14);p.scale.setScalar(kind==='cafe'?.94:kind==='coffee'?1.12:1);if(kind==='breakfast')p.position.y-=.2;
 // Grandad hauls the whole cafe on an oversized harness; keep its bottom off the pavement.
 if(kind==='cafe'){p.position.y=root.position.y+2.5+(1-e)*3;p.position.x=root.position.x-Math.sin(yaw)*3.9;p.position.z=root.position.z-Math.cos(yaw)*3.9;p.rotation.y=yaw;}
 p.visible=true;
}

export function makeHarness(){const g=new THREE.Group(); for(const x of [-.52,.52]){box(g,.15,1.45,.07,x,2.15,.59,'#2d3b49',.025);box(g,.15,1.45,.07,x,2.15,-.59,'#2d3b49',.025);box(g,.15,.07,1.22,x,2.88,0,'#2d3b49',.025);box(g,.27,.29,.18,x,2.05,.66,'#d6a24a',.025,.5);}box(g,1.36,.16,.12,0,1.64,.65,'#2d3b49',.025);label(g,'TAB',.68,.26,0,2.40,.71,'#f1ce6c','#33291a');g.visible=false;return g;}
export function placeHarness(g,s,c,te){const root=c.C.root,gain=s.fly?Math.max(.01,Math.min(1,te/.33)):1;g.position.copy(root.position);g.rotation.y=root.rotation.y;g.scale.set(c.C.height()/5.3,c.C.height()/5.3,c.C.height()/5.3);g.visible=gain>.37;}
