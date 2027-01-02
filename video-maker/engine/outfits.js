// Storyline's existing cast clothing palettes, matching game-ui walkOutfits.
// Geometry, UVs, roughness, skin, eyes, and original materials remain intact.
import * as THREE from 'three';
export const PALETTES={
 'big-ears':[null,{cardigan:'#cfe8ff',knit_orange:'#2f7fd0',knit_yellow:'#f4fbff',clog:'#1d4f9c',trousers:'#34465f'},
 {cardigan:'#e0244a',knit_orange:'#2f9e44',knit_yellow:'#ff5a72',clog:'#2f9e44',trousers:'#fbe4e0'},
 {cardigan:'#1c1a20',knit_orange:'#ffc21a',knit_yellow:'#ffd21f',clog:'#1c1a20',trousers:'#2a2630'}],
 'ginger-man':[null,{suit:'#f4efe2',suit_dark:'#17161c',fluff:'#17161c'},{suit:'#0d7a4f',suit_dark:'#06422c',fluff:'#d9a441'},
 {suit:'#4a1d8f',suit_dark:'#d9a024',fluff:'#f3f1ec'}],
 'wide-head':[null,{cream:'#eef2f8',red:'#14357a',shorts:'#eef2f8',sneaker:'#14357a'},
 {cream:'#d8f23c',red:'#12833c',shorts:'#102a16',sneaker:'#d8f23c'},{cream:'#d9a024',red:'#15151c',shorts:'#15151c',sneaker:'#d9a024'}],
 'pineapple-man':[null,{puffer:'#d9a024',trainer:'#f4e3a8',denim:'#15151c',denim_seam:'#d9a024',sneaker:'#d9a024'},
 {puffer:'#ff7a1a',trainer:'#2f9e44',denim:'#f2e4c4',denim_seam:'#c9a86a',sneaker:'#2f9e44'},
 {puffer:'#101014',trainer:'#17171d',denim:'#14141a',denim_seam:'#ff7a1a',sneaker:'#1c1c22'}],
 'tiny-grandad':[null,{hue:222},{hue:280},{hue:355}]
};
const made=new Map(),textureCache=new Map();
function recolor(map,mode,value){
 const key=map.uuid+mode+value;if(textureCache.has(key))return textureCache.get(key);
 const im=map.image;if(!im?.width||!im?.height)return map;
 const c=document.createElement('canvas');c.width=im.width;c.height=im.height;
 const g=c.getContext('2d',{willReadFrequently:true});g.drawImage(im,0,0);
 const d=g.getImageData(0,0,c.width,c.height),a=d.data;
 const col=new THREE.Color(),hsl={},rgb=new THREE.Color(value);
 if(mode==='cloth')rgb.convertLinearToSRGB();
 for(let i=0;i<a.length;i+=4){
   if(mode==='frog'){
     col.setRGB(a[i]/255,a[i+1]/255,a[i+2]/255);col.getHSL(hsl);
     const deg=hsl.h*360;
     // Same selective green-on-costume dye as the game's Grandad wardrobe;
     // preserve flesh, white highlights, eyes, facial shadows, texture details.
     if(deg<58||deg>175||hsl.s<.22)continue;
     col.setHSL(((value+(deg-110)*.35+360)%360)/360,Math.min(1,hsl.s*1.05),hsl.l);
     a[i]=col.r*255;a[i+1]=col.g*255;a[i+2]=col.b*255;
   }else{
     // Named garment texture only: retain weave/shading, not original hue.
     const l=(a[i]*.2126+a[i+1]*.7152+a[i+2]*.0722)/255;
     const shade=.32+.9*l;
     a[i]=Math.min(255,rgb.r*255*shade);a[i+1]=Math.min(255,rgb.g*255*shade);a[i+2]=Math.min(255,rgb.b*255*shade);
   }
 }
 g.putImageData(d,0,0);
 const tex=map.clone();tex.source=new (THREE.TextureSource||THREE.Source)(c);tex.needsUpdate=true;textureCache.set(key,tex);return tex;
}
export function applyOutfit(asset,id,outfit=0){
 const palette=PALETTES[id]?.[outfit];if(!palette)return 0;let changed=0;
 asset.traverse(o=>{
   if(!o.isMesh)return;
   const change=original=>{
     if(!original)return original;
     const tint=palette[original.name],frog=palette.hue!=null&&original.map?.image;
     if(!tint&&!frog)return original;
     const key=original.uuid+'|'+id+'|'+outfit;
     if(!made.has(key)){
       const m=original.clone();
       if(frog)m.map=recolor(original.map,'frog',palette.hue);
       else if(original.map?.image){m.map=recolor(original.map,'cloth',tint);m.color.set('#ffffff');}
       else m.color.set(tint);
       made.set(key,m);
     }
     changed++;return made.get(key);
   };
   o.material=Array.isArray(o.material)?o.material.map(change):change(o.material);
 });
 return changed;
}
