// Player cards: a calling card behind your emblem, name and level. All the art is drawn here.
export const EMBLEMS={
  reel:{name:'Reel',lvl:1},clapper:{name:'Clapper',lvl:1},star:{name:'Marquee Star',lvl:3},lens:{name:'Iris',lvl:6},
  bolt:{name:'Arc Light',lvl:10},mask:{name:'Double Take',lvl:15},crown:{name:'Top Billing',lvl:25},eye:{name:'Final Cut',lvl:40},
};
export const CARDS={
  strip:{name:'Rough Cut',lvl:1},curtain:{name:'Opening Night',lvl:1},skyline:{name:'Neon District',lvl:4},brass:{name:'Brass Booth',lvl:8},
  sunset:{name:'Golden Hour',lvl:12},storm:{name:'Static Storm',lvl:18},nova:{name:'Premiere Nova',lvl:30},gold:{name:'Lifetime Award',lvl:45},
};
const rng=seed=>()=>(seed=seed*16807%2147483647)/2147483647;
const holes=(y)=>Array.from({length:22},(_,i)=>`<rect x="${i*19+4}" y="${y}" width="10" height="7" rx="2" fill="#f3f1ec" opacity=".75"/>`).join('');
const stars=(seed,n,c)=>{const r=rng(seed);return Array.from({length:n},()=>`<circle cx="${(r()*400).toFixed(0)}" cy="${(r()*96).toFixed(0)}" r="${(r()*1.6+.3).toFixed(1)}" fill="${c}" opacity="${(r()*.7+.3).toFixed(2)}"/>`).join('')};
const grad=(id,stops,x2=1,y2=1)=>`<linearGradient id="${id}" x1="0" y1="0" x2="${x2}" y2="${y2}">${stops.map((c,i)=>`<stop offset="${i/(stops.length-1)}" stop-color="${c}"/>`).join('')}</linearGradient>`;
const ART={
  strip:id=>`${grad(id,['#101a3c','#1e3a7a','#0a0f24'])}<rect width="400" height="96" fill="url(#${id})"/>${[0,1,2,3].map(i=>`<rect x="${i*104+6}" y="17" width="94" height="62" rx="6" fill="#46b4ff" opacity="${.08+i*.05}" stroke="#9fd4ff" stroke-opacity=".35"/>`).join('')}${holes(4)}${holes(85)}`,
  curtain:id=>`${grad(id,['#3a0710','#a3162b','#4a0914','#c22436','#3a0710'],1,0)}<rect width="400" height="96" fill="url(#${id})"/>${Array.from({length:16},(_,i)=>`<path d="M${i*26} 0 q14 48 0 96" stroke="#000" stroke-opacity=".4" stroke-width="7" fill="none"/><path d="M${i*26+9} 0 q14 48 0 96" stroke="#ff8a8a" stroke-opacity=".22" stroke-width="3" fill="none"/>`).join('')}<path d="M0 0H400V10${Array.from({length:10},()=>'q-20 20 -40 0').join('')}Z" fill="#d7a854"/>`,
  skyline:id=>{const r=rng(7);let s=`${grad(id,['#150b34','#3a1d6e','#ff5fa2'],0,1)}<rect width="400" height="96" fill="url(#${id})"/>${stars(3,40,'#fff')}`;for(let x=0;x<400;){const w=18+r()*26,h=22+r()*56;s+=`<rect x="${x}" y="${96-h}" width="${w}" height="${h}" fill="#0a0d22"/>`;for(let y=100-h;y<90;y+=8)for(let k=x+4;k<x+w-4;k+=7)if(r()<.38)s+=`<rect x="${k}" y="${y}" width="3" height="4" fill="${r()<.5?'#46f0ff':'#ffd23f'}"/>`;x+=w+2}return s},
  brass:id=>`${grad(id,['#6b4a1d','#f6e2a6','#a87a2e','#e9c877','#5c3d16'])}<rect width="400" height="96" fill="url(#${id})"/>${Array.from({length:64},(_,i)=>`<path d="M0 ${i*1.5}H400" stroke="${i%2?'#fff':'#000'}" stroke-opacity=".12"/>`).join('')}${[[12,12],[388,12],[12,84],[388,84]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="5" fill="#8a6526" stroke="#fff3c4" stroke-width="1.5"/>`).join('')}<circle cx="340" cy="48" r="60" fill="none" stroke="#3b2608" stroke-opacity=".35" stroke-width="10" stroke-dasharray="12 7"/>`,
  sunset:id=>`${grad(id,['#2a1050','#ff5a36','#ffd23f'],0,1)}<rect width="400" height="96" fill="url(#${id})"/><g class="spin">${Array.from({length:18},(_,i)=>`<path d="M300 78L${300+Math.cos(i*.349)*300} ${78+Math.sin(i*.349)*300}L${300+Math.cos(i*.349+.14)*300} ${78+Math.sin(i*.349+.14)*300}Z" fill="#fff" opacity=".1"/>`).join('')}</g><circle cx="300" cy="78" r="32" fill="#ffe9a8"/><path d="M0 96V74q60-22 120-4t130 0t150-6V96Z" fill="#240c38"/>`,
  storm:id=>{const r=rng(11);return`${grad(id,['#04121f','#0b3f57','#04121f'])}<rect width="400" height="96" fill="url(#${id})"/>${stars(5,90,'#8ff4ff')}${[60,190,320].map((x,i)=>{let d=`M${x} 0`,px=x;for(let y=14;y<=98;y+=14){px+=(r()-.5)*40;d+=`L${px.toFixed(0)} ${y}`}return`<g class="flick" style="animation-delay:${i*.37}s"><path d="${d}" stroke="#46f0ff" stroke-width="7" opacity=".35" fill="none"/><path d="${d}" stroke="#fff" stroke-width="1.8" fill="none"/></g>`}).join('')}`},
  nova:id=>`<radialGradient id="${id}" cx=".72" cy=".5" r=".7"><stop offset="0" stop-color="#fff"/><stop offset=".12" stop-color="#ffb35e"/><stop offset=".38" stop-color="#c026d3"/><stop offset="1" stop-color="#090820"/></radialGradient><rect width="400" height="96" fill="url(#${id})"/>${stars(9,110,'#fff')}<g class="pulse"><ellipse cx="288" cy="48" rx="96" ry="20" fill="none" stroke="#46f0ff" stroke-width="2.5" transform="rotate(-14 288 48)"/><ellipse cx="288" cy="48" rx="70" ry="34" fill="none" stroke="#ffd23f" stroke-opacity=".7" stroke-width="1.5" transform="rotate(22 288 48)"/></g>`,
  gold:id=>`${grad(id,['#1a1204','#6b4a10','#ffe27a','#8a5f12','#1a1204'])}<rect width="400" height="96" fill="url(#${id})"/>${[-1,1].map(s=>Array.from({length:9},(_,i)=>`<ellipse cx="${300+s*(34+Math.sin(i/8*3)*14)}" cy="${84-i*9}" rx="11" ry="4" fill="#ffe9a8" transform="rotate(${s*(50-i*11)} ${300+s*(34+Math.sin(i/8*3)*14)} ${84-i*9})"/>`).join('')).join('')}${stars(4,50,'#fff8d0')}<rect class="sheen" x="-90" y="-20" width="50" height="140" fill="#fff" opacity=".4" transform="skewX(-22)"/>`,
};
const MARK={
  reel:`<circle cx="32" cy="32" r="21" fill="none" stroke="#f3f1ec" stroke-width="5"/>${[0,1,2,3,4].map(i=>`<circle cx="${32+Math.cos(i*1.2566-1.57)*11}" cy="${32+Math.sin(i*1.2566-1.57)*11}" r="5" fill="#f3f1ec"/>`).join('')}<circle cx="32" cy="32" r="3" fill="#ff7a1a"/>`,
  clapper:`<rect x="11" y="27" width="42" height="26" rx="3" fill="#f3f1ec"/><g transform="rotate(-14 11 25)"><rect x="11" y="15" width="42" height="10" rx="2" fill="#f3f1ec"/><path d="M18 15l6 10h6l-6-10zM34 15l6 10h6l-6-10z" fill="#1e7bff"/></g><path d="M17 36h30M17 44h20" stroke="#0b1030" stroke-width="3"/>`,
  star:`<path d="M32 8l7 16 17 2-13 12 4 17-15-9-15 9 4-17L8 26l17-2z" fill="#ffd23f" stroke="#fff3c4" stroke-width="2"/>`,
  lens:`<circle cx="32" cy="32" r="23" fill="#0b1030" stroke="#f3f1ec" stroke-width="4"/>${[0,1,2,3,4,5].map(i=>`<path d="M32 13L46 25L34 27Z" fill="#46b4ff" transform="rotate(${i*60} 32 32)"/>`).join('')}<circle cx="32" cy="32" r="6" fill="#ff7a1a"/>`,
  bolt:`<path d="M37 6L14 36h15l-4 22 25-33H34z" fill="#46f0ff" stroke="#fff" stroke-width="2.5" stroke-linejoin="round"/>`,
  mask:`<path d="M9 14q16 7 30 0q2 30-15 34Q7 44 9 14z" fill="#f3f1ec"/><path d="M27 24q14 7 28 0q2 30-14 34q-16-4-14-34z" fill="#ff7a1a" stroke="#0b1030" stroke-width="2"/><path d="M15 24h6M29 24h5M34 35h5M45 35h5" stroke="#0b1030" stroke-width="3"/><path d="M16 35q8 7 15 0M34 49q7-6 15 0" stroke="#0b1030" stroke-width="3" fill="none"/>`,
  crown:`<path d="M10 47L8 19l14 12L32 10l10 21 14-12-2 28z" fill="#ffd23f" stroke="#fff3c4" stroke-width="2"/><rect x="11" y="49" width="42" height="7" rx="2" fill="#d7a854"/><circle cx="32" cy="38" r="4" fill="#ff2b55"/>`,
  eye:`<path d="M6 32Q32 4 58 32Q32 60 6 32Z" fill="#f3f1ec"/><circle cx="32" cy="32" r="13" fill="#ff7a1a"/><circle cx="32" cy="32" r="6" fill="#0b1030"/><path d="M8 56L56 8" stroke="#ff2b55" stroke-width="4"/>`,
};
let seq=0;
export const emblem=key=>`<svg viewBox="0 0 64 64" aria-hidden="true">${MARK[key]||MARK.reel}</svg>`;
export const banner=key=>`<svg viewBox="0 0 400 96" preserveAspectRatio="xMidYMid slice" aria-hidden="true">${(ART[key]||ART.strip)('pc'+ ++seq)}</svg>`;
// data: {name, level, emblem, card, color, title}
export function playerCard(data){
  const e=document.createElement('div');e.className='ar-pcard';e.style.setProperty('--team',data.color||'#46b4ff');
  e.innerHTML=`${banner(data.card)}<div class="em">${emblem(data.emblem)}</div><div class="txt"><b></b><span></span></div><div class="lv"><i>Level</i><strong></strong></div>`;
  e.querySelector('b').textContent=data.name;e.querySelector('span').textContent=data.title||CARDS[data.card]?.name||'';e.querySelector('strong').textContent=data.level;
  return e;
}
