// Builds every shader and uploads every texture a scene will need, while a curtain or loading screen still covers it.
// Without this the first hoverboard, explosion or new room stops the game while the graphics card catches up.
export function warm(scene,draw,skip=()=>false){
  const shown=[],dark=[],culled=[];
  const walk=(o,hidden)=>{
    if(!o.visible){if(skip(o)||o.isLight)return;o.visible=true;shown.push(o);hidden=true}
    else if(hidden&&o.isLight){o.visible=false;dark.push(o)} // never light something that is dark in play
    if(o.frustumCulled&&(o.isMesh||o.isPoints||o.isLine||o.isSprite)){o.frustumCulled=false;culled.push(o)}
    for(const c of o.children)walk(c,hidden)};
  walk(scene,false);
  try{draw()}finally{for(const o of shown)o.visible=false;for(const o of dark)o.visible=true;for(const o of culled)o.frustumCulled=true}
}
