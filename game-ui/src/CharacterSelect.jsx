// Who are you today? The site's own glass and neon, one accent at a time: the colour of whoever is picked.
// The menu stands at an angle in front of the stage and leans with the pointer.
import React,{useEffect,useRef,useState} from 'react';
import {ArrowRight,ChevronLeft} from 'lucide-react';
import {NAMES} from './cast.js';
import './select.css';
import director from './cast-art/director.webp';
import bigEars from './cast-art/big-ears.webp';
import gingerMan from './cast-art/ginger-man.webp';
import wideHead from './cast-art/wide-head.webp';
import pineappleMan from './cast-art/pineapple-man.webp';
import tinyGrandad from './cast-art/tiny-grandad.webp';
import directorFace from './cast-art/director-face.webp';
import bigEarsFace from './cast-art/big-ears-face.webp';
import gingerManFace from './cast-art/ginger-man-face.webp';
import wideHeadFace from './cast-art/wide-head-face.webp';
import pineappleManFace from './cast-art/pineapple-man-face.webp';
import tinyGrandadFace from './cast-art/tiny-grandad-face.webp';

export const PICKS=[
  {color:'#1e7bff',art:director,face:directorFace,line:'The boss. A film-reel robot with a projector staff.'},
  {color:'#ff9a2e',art:bigEars,face:bigEarsFace,line:'Crochet cardigan, frog hat, yellow clogs.'},
  {color:'#ff4d9d',art:gingerMan,face:gingerManFace,line:'Pink suit, fluffy slippers, very tall.'},
  {color:'#ff6a5c',art:wideHead,face:wideHeadFace,line:'Striped rugby shirt and a red bag.'},
  {color:'#4f8cff',art:pineappleMan,face:pineappleManFace,line:'Blue puffer. Never puts the pineapple down.'},
  {color:'#7ee04a',art:tinyGrandad,face:tinyGrandadFace,line:'Frog onesie and a very twisty stick.'}
];

// Lean toward the pointer: x and y run from -1 to 1 across whatever is being pointed at.
const lean=e=>{if(e.pointerType==='touch')return;const el=e.currentTarget,r=el.getBoundingClientRect();el.style.setProperty('--mx',((e.clientX-r.left)/r.width*2-1).toFixed(3));el.style.setProperty('--my',((e.clientY-r.top)/r.height*2-1).toFixed(3))};
const rest=e=>{e.currentTarget.style.setProperty('--mx',0);e.currentTarget.style.setProperty('--my',0)};

export default function CharacterSelect({who,onPick,onHover,onSpawn,onLeave,outfits,worn,onOutfit}){
  const [going,setGoing]=useState(false),timer=useRef();
  useEffect(()=>()=>clearTimeout(timer.current),[]);
  const go=()=>{if(going)return;setGoing(true);onHover(-1);timer.current=setTimeout(onSpawn,260)};
  useEffect(()=>{const key=e=>{if(e.target?.tagName==='BUTTON'&&(e.code==='Enter'||e.code==='Space'))return;
      const d=e.code==='ArrowRight'||e.code==='KeyD'?1:e.code==='ArrowLeft'||e.code==='KeyA'?-1:e.code==='ArrowDown'||e.code==='KeyS'?3:e.code==='ArrowUp'||e.code==='KeyW'?-3:0;
      if(d){e.preventDefault();onPick((who+d+6)%6)}else if(e.code==='Enter'){e.preventDefault();go()}else if(e.code==='Escape')onLeave()};
    addEventListener('keydown',key);return()=>removeEventListener('keydown',key)});
  const pick=PICKS[who];
  return <div className={'select'+(going?' going':'')} style={{'--c':pick.color}}>
    <button className="select-back" onClick={onLeave}><ChevronLeft size={20}/>Back to the studio</button>
    <div className="select-wrap" onPointerMove={lean} onPointerLeave={rest}>
      <section className="select-panel" aria-label="Choose your character">
        <div className="select-top">
          <div className="select-who" key={who} aria-live="polite">
            <h1 aria-label={NAMES[who]}>{NAMES[who].split(' ').map((word,w)=><span key={w} aria-hidden="true">{[...word].map((l,i)=><i key={i} style={{'--i':i+w*5}}>{l}</i>)} </span>)}</h1>
            <p>{pick.line}</p>
          </div>
          <div className="select-hero" key={'art'+who}><img src={pick.art} alt={NAMES[who]} draggable="false"/></div>
        </div>
        <div className="select-roster" role="radiogroup" aria-label="Characters">
          {PICKS.map((p,i)=><button key={i} role="radio" aria-checked={i===who} aria-label={NAMES[i]} style={{'--own':p.color,'--i':i}}
            onClick={()=>onPick(i)} onPointerMove={e=>{lean(e);if(e.pointerType!=='touch')onHover(i)}} onPointerEnter={e=>{if(e.pointerType!=='touch')onHover(i)}} onPointerLeave={e=>{
              // The tile leans under the pointer, which can fire this while the pointer is still on it.
              if(e.currentTarget.contains(document.elementFromPoint(e.clientX,e.clientY)))return;rest(e);onHover(-1)}} onFocus={()=>onHover(i)} onBlur={()=>onHover(-1)}>
            <span><img src={p.face} alt="" draggable="false"/></span></button>)}
        </div>
        <div className="select-outfits" role="radiogroup" aria-label="Outfit">
          {outfits[who].map((o,n)=><button key={n} role="radio" aria-checked={(worn[who]||0)===n} onClick={()=>onOutfit(who,n)}>{o.name}</button>)}
        </div>
        <button className="select-go" onClick={go}>Spawn {NAMES[who].replace(/^The /,'the ')}<ArrowRight size={22}/></button>
      </section>
    </div>
    <p className="select-tip">Click anyone on the stage, or drag to turn</p>
  </div>;
}
