// Everything on screen that belongs to the game itself, in the same glass as the character menu.
import React,{useEffect,useMemo,useRef,useState} from 'react';
import {ArrowDownToLine,Bird,Bomb,Check,CircleDot,Clapperboard,Coins,Ear,Fan,Flame,Heart,Home,Lock,Map as MapIcon,Megaphone,MoveVertical,Rabbit,RotateCcw,ShoppingBag,Star,Timer,Tornado,Trophy,X} from 'lucide-react';
import CREDITS from './credits.json';
import {POWERS} from './walkPowers.js';
import {BOARDS,paintSkin} from './walkBoard.js';
import {BOOSTS,TRAILS,TROPHIES,open as isOpen,starCount,stars,wallet} from './walkGame.js';
import {LEVELS,VIEWS} from './walkPlaces.js';
import {PICKS} from './CharacterSelect.jsx';
import {NAMES} from './cast.js';
const ICONS={ArrowDownToLine,Bird,Bomb,CircleDot,Clapperboard,Ear,Fan,Flame,Megaphone,MoveVertical,Rabbit,Tornado};
const clock=t=>Math.floor(t/60)+':'+String((t%60).toFixed(1)).padStart(4,'0');
const Stars=({n,size=20})=><span className="g-stars" aria-label={starCount(n)+' of 3 stars'}>{[1,2,4].map(b=><Star key={b} size={size} className={n&b?'on':''}/>)}</span>;

// The two powers. The dark cover drains away as each one comes back.
export const Powers=React.forwardRef(function Powers({who,touch,onPower,tip},ref){
  return <div className="g-powers" style={{'--c':PICKS[who].color}}>
    {tip&&<p className="g-tip"><b>{NAMES[who]}{NAMES[who].endsWith('s')?'’':'’s'} powers</b>{touch?'Tap them':'Left and right click'}</p>}
    <div ref={ref}>{POWERS[who].map((p,i)=>{const I=ICONS[p.icon];return <button key={who+'-'+i} data-ready="1" onPointerDown={e=>{e.preventDefault();onPower(i)}} aria-label={p.name+'. '+p.say}><i/><I size={26}/><span>{p.name}</span>{!touch&&<kbd>{i?'T':'R'}</kbd>}</button>})}</div></div>});

// Shown in every world except the factory.
export function WorldBar({hud,won,clockRef}){
  const level=LEVELS.find(l=>l.key===hud.place);
  return <div className="g-bar" style={{'--c':level?.color||(hud.racing?'#ffd21f':'#37d6ff')}}>
    <div className="g-place"><b>{hud.racing?'Ring race':hud.title}</b><small>{hud.racing?'Fly through the yellow rings':hud.say}</small></div>
    <div className="g-chips">
      {level&&<span className="g-hearts" aria-label={hud.hearts+' of '+hud.full+' hearts'}>{Array.from({length:hud.full},(_,i)=><Heart key={i+(i<hud.hearts?'on':'off')} size={20} className={i<hud.hearts?'on':''}/>)}</span>}
      <span><Coins size={18}/>{level?hud.got+'/'+hud.of:wallet(won)}</span>
      {(level||hud.racing)&&<span className="g-clock"><Timer size={18}/><b ref={clockRef}>0:00.0</b></span>}
    </div>
    {hud.boss!=null&&<div className="g-boss" role="meter" aria-label="Boss health" aria-valuenow={Math.round(hud.boss*100)}><i style={{width:hud.boss*100+'%'}}/></div>}
  </div>;
}

export function Results({r,won,onRetry,onNext,onHome}){
  const i=LEVELS.indexOf(r.level),next=LEVELS[i+1],main=useRef();useEffect(()=>{main.current?.focus()},[]);
  return <div className="g-veil"><section className="g-card g-result" role="dialog" aria-modal="true" aria-label={r.level.title+' finished'} style={{'--c':r.level.color}}>
    <h2>{r.level.boss?'Deadline met!':r.level.title+' done!'}</h2>
    <div className="g-big">{[1,2,4].map((b,k)=><Star key={b} size={74} className={r.stars&b?'on':''} style={{'--i':k}}/>)}</div>
    <ul><li className="ok"><Check size={18}/>Reached the end</li><li className={r.stars&2?'ok':''}>{r.stars&2?<Check size={18}/>:<X size={18}/>}{r.got} coins (star at {r.need})</li><li className={r.stars&4?'ok':''}>{r.stars&4?<Check size={18}/>:<X size={18}/>}{clock(r.t)} (star at {clock(r.level.par)}){r.record&&<em>New best</em>}</li></ul>
    <div className="g-row">{next&&isOpen(won,i+1)?<button ref={main} className="g-go" onClick={()=>onNext(next.key)}>Play {next.title}</button>:<button ref={main} className="g-go" onClick={onHome}>Back to the Backlot</button>}</div>
    <div className="g-row"><button onClick={onRetry}><RotateCcw size={18}/>Again</button>{next&&<button onClick={onHome}><Home size={18}/>Backlot</button>}</div>
  </section></div>;
}

export function GameMenu({tab,onTab,won,place,onGo,onBuy,onWear,onClose}){
  const [no,setNo]=useState(''),money=wallet(won),box=useRef();
  useEffect(()=>{box.current?.focus();const k=e=>{if(e.key==='Escape'||e.code==='KeyM'){e.preventDefault();e.stopPropagation();onClose()}};addEventListener('keydown',k,true);return()=>removeEventListener('keydown',k,true)},[]);
  const World=({k,title,say,color,locked,level})=><li><button disabled={locked||k===place} style={{'--c':color}} onClick={()=>onGo(k)}><i className="g-thumb" style={{backgroundImage:'url('+VIEWS[k]+')'}}/><span><b>{title}</b><small>{locked?'Finish '+locked+' first':say}</small></span>{locked?<Lock size={20}/>:k===place?<em>You are here</em>:level?<Stars n={won.levels[k]?.stars||0}/>:null}</button></li>;
  const art=useMemo(()=>Object.fromEntries(BOARDS.map(b=>[b.key,paintSkin(b,96,384).toDataURL()])),[]);
  const Item=({it,say,wear})=>{const own=won.own.includes(it.key),on=won.trail===it.key;return <li><button className={on?'on':''} onClick={()=>{if(own){if(wear)onWear(it.key)}else if(!onBuy(it.key)){setNo('You need '+(it.cost-money)+' more coins for that.')}else setNo('')}} disabled={own&&!wear}>
    {it.colors&&<i className="g-dots">{it.colors.slice(0,5).map(c=><u key={c} style={{background:c}}/>)}</i>}<span><b>{it.title}</b>{say&&<small>{say}</small>}</span>{own?<em>{wear?on?'Wearing':'Wear':'Yours'}</em>:<strong><Coins size={16}/>{it.cost}</strong>}</button></li>};
  return <div className="g-veil" onPointerDown={e=>{if(e.target===e.currentTarget)onClose()}}><section className="g-card g-menu" role="dialog" aria-modal="true" aria-label="Game menu" tabIndex={-1} ref={box}>
    <header><div role="tablist">{[['worlds','Worlds',MapIcon],['shop','Shop',ShoppingBag],['trophies','Trophies',Trophy],['credits','Credits',Heart]].map(([k,t,I])=><button key={k} role="tab" aria-selected={tab===k} onClick={()=>onTab(k)}><I size={18}/>{t}</button>)}</div>
      <span className="g-purse"><Star size={18}/>{stars(won)}<Coins size={18}/>{money}</span><button className="g-x" onClick={onClose} aria-label="Close"><X size={20}/></button></header>
    {tab==='worlds'&&<ul className="g-worlds"><World k="factory" title="The factory" say="Your agents, your videos, daily jobs" color="#8f7bff"/><World k="backlot" title="The Backlot" say="Football, ring race, trampolines, sky islands" color="#37d6ff"/>
      {LEVELS.map((l,i)=><World key={l.key} k={l.key} title={l.title} say={won.levels[l.key]?'Best time '+clock(won.levels[l.key].best):l.say} color={l.color} level locked={isOpen(won,i)?null:LEVELS[i-1].title}/>)}</ul>}
    {tab==='shop'&&<div className="g-shop"><h3>Hoverboards</h3><ul className="g-boards">{BOARDS.map(b=>{const own=!b.cost||won.own.includes(b.key),on=(won.board||BOARDS[0].key)===b.key;return <li key={b.key}><button className={on?'on':''} style={{'--g':b.glow}} onClick={()=>{if(own){onWear(b.key);setNo('')}else if(!onBuy(b.key))setNo('You need '+(b.cost-money)+' more coins for that.');else setNo('')}}><i style={{backgroundImage:'url('+art[b.key]+')'}}/><span><b>{b.title}</b></span>{own?<em>{on?'Riding':'Ride'}</em>:<strong><Coins size={16}/>{b.cost}</strong>}</button></li>})}</ul><h3>Upgrades</h3><ul>{BOOSTS.map(b=><Item key={b.key} it={b} say={b.say}/>)}</ul><h3>Trails</h3><ul>{TRAILS.map(t=><Item key={t.key} it={t} wear/>)}</ul>{no&&<p role="alert">{no}</p>}</div>}
    {tab==='credits'&&<div className="g-credits"><p>Scanned models, surfaces and skies from Poly Haven (CC0){CREDITS.polyhaven.length?', by '+CREDITS.polyhaven.join(', '):''}.</p><h3>Models used under CC BY 4.0, compressed and simplified</h3><ul>{CREDITS.models.filter(m=>m.licence!=='CC0').map(m=><li key={m.url}><a href={m.url} target="_blank" rel="noreferrer">{m.name}</a> by {m.by}</li>)}</ul></div>}
    {tab==='trophies'&&<ul className="g-trophies">{TROPHIES.map(t=>{const has=won.trophies.includes(t.key);return <li key={t.key} className={has?'ok':''}><Trophy size={26}/><span><b>{t.title}</b><small>{t.say}</small></span></li>})}</ul>}
  </section></div>;
}
