// Covers the game while it loads, with the real count of files that have arrived.
import {useEffect,useRef,useState} from 'react';
import {DefaultLoadingManager} from 'three';
import {cover} from './loadCover.js';
const TIPS=['Press M for the map and click anywhere to travel','H gets your hoverboard out','Shift sprints, C slides, Space twice flips','V switches to first person'];
export default function LoadScreen({done,title='Storyline'}){
  const ref=useRef(null),[gone,setGone]=useState(false);
  useEffect(()=>{if(done){const t=setTimeout(()=>setGone(true),500);return()=>clearTimeout(t)}},[done]);
  useEffect(()=>{const el=ref.current;if(!el)return;const line=el.querySelector('.lc-line'),bar=el.querySelector('.lc-bar');let tip=0,most=.04,count='';
    const tips=title==='Smack Ops 2'?['Hold your breath with Shift to steady a scope','A trick shot is always a no scope','Right click or Aim looks down the sights','Jump off something high before you spin']:TIPS,say=()=>line.textContent=tips[tip%tips.length]+count,was=DefaultLoadingManager.onProgress;say();
    DefaultLoadingManager.onProgress=(url,n,total)=>{most=Math.max(most,n/Math.max(total,120)*.92);bar.style.setProperty('--p',most);count=' ('+n+' files in)';say()};
    const t=setInterval(()=>{tip++;say()},3200);return()=>{clearInterval(t);DefaultLoadingManager.onProgress=was}},[]);
  const html=useRef({__html:cover(title,'')});
  return gone?null:<div ref={ref} className={'lc'+(done?' out':'')} role="status" aria-label="Loading the game" dangerouslySetInnerHTML={html.current}/>;
}
