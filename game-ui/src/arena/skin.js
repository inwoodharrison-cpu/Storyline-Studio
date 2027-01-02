// Surfaces for the picker cards, painted in code so they have real grain: brushed metal and stitched leather.
const hash=(x,y)=>{const h=Math.sin(x*127.1+y*311.7)*43758.5453;return h-Math.floor(h)};
const noise=(x,y)=>{const xi=Math.floor(x),yi=Math.floor(y),xf=x-xi,yf=y-yi,u=xf*xf*(3-2*xf),v=yf*yf*(3-2*yf);return(hash(xi,yi)*(1-u)+hash(xi+1,yi)*u)*(1-v)+(hash(xi,yi+1)*(1-u)+hash(xi+1,yi+1)*u)*v};
// A height field lit from the top left, tinted.
function relief(size,tint,height,k){
  const c=document.createElement('canvas');c.width=c.height=size;const g=c.getContext('2d'),img=g.createImageData(size,size);
  for(let y=0;y<size;y++)for(let x=0;x<size;x++){const dx=height((x+1)%size,y)-height(x,y),dy=height(x,(y+1)%size)-height(x,y),l=1+(-dx-dy)*k+(height(x,y)-.5)*.16,i=(y*size+x)*4;for(let n=0;n<3;n++)img.data[i+n]=Math.max(0,Math.min(255,tint[n]*l));img.data[i+3]=255}
  g.putImageData(img,0,0);return'url('+c.toDataURL()+')'
}
let done=false;
export function paintSkins(to){
  if(!done){done=true;const s=256;
    const brushed=relief(s,[34,46,88],(x,y)=>noise(x*.04,y*1.3)*.7+noise(x*.3,y*.3)*.3,1.5);
    const leather=relief(s,[17,23,48],(x,y)=>noise(x*.16,y*.16)*.65+noise(x*.5,y*.5)*.35,1.8);
    const root=document.documentElement.style;root.setProperty('--ar-brushed',brushed);root.setProperty('--ar-leather',leather)}
  return to
}
