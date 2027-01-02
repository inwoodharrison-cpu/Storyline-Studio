// Everything on screen in the Arena: loadout, crosshair and scope, hit markers, minimap, health, feed, scoreboard.
import {SKINS} from './soldier.js';
import {GUNS,CLASSES,CAMOS,unlocked,progress,levelOf,canPlay} from './weapons.js';
import {paintSkins} from './skin.js';
import {MAPS} from './maps.js';
import {KNIVES} from './knives.js';
import './arena.css';
import {EMBLEMS,CARDS,emblem,banner as cardArt,playerCard} from './cards.js';

export const TEAM=[{name:"Director's Cut",color:'#1e7bff'},{name:'Final Take',color:'#ff7a1a'}];

export function createHud(host,act){
  host.innerHTML='';paintSkins(host);
  const el=(tag,cls,to=host,html)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(html!=null)e.innerHTML=html;to.appendChild(e);return e};
  const btn=(to,cls,text,fn)=>{const b=el('button',cls,to);b.textContent=text;b.addEventListener('click',e=>{e.stopPropagation();act.click?.();fn()});return b};
  const look=el('div','ar-look');
  const play=el('div','ar-play');
  const vignette=el('div','ar-hurt',play),scope=el('div','ar-scope',play,'<div class="lens"><i class="h"></i><i class="v"></i><i class="dot"></i><b></b></div>'),cross=el('div','ar-cross',play,'<i></i><i></i><i></i><i></i><u></u>'),marker=el('div','ar-marker',play,'<i></i><i></i><i></i><i></i>'),dmg=el('div','ar-dmg',play),pops=el('div','ar-pops',play),banner=el('div','ar-banner',play);
  const top=el('div','ar-score',play,'<div class="t0"><span></span><b>0</b><i><u></u></i></div><time>6:00</time><div class="t1"><span></span><b>0</b><i><u></u></i></div>');
  top.querySelector('.t0 span').textContent=TEAM[0].name;top.querySelector('.t1 span').textContent=TEAM[1].name;
  const mini=el('canvas','ar-mini',play);mini.width=mini.height=360;
  const feed=el('div','ar-feed',play);
  const vitals=el('div','ar-vitals',play,'<b>You</b><div class="bar"><u></u></div><span>100</span><div class="streak"></div>');
  const ammo=el('div','ar-ammo',play,'<div class="num"><b>0</b><span>/ 0</span></div><div class="gun"></div><div class="nades"></div><div class="rl"><u></u></div>');
  const tip=el('div','ar-tip',play);
  const white=el('div','ar-flash',play),near=el('div','ar-nades',play),cam=el('div','ar-killcam',play,'<div class="top"><i>Replay</i><h3></h3></div><div class="bot"><div class="who"></div><div class="told"><span></span><div class="kit"></div></div><em></em></div>'),breath=el('div','ar-breath',play,'<span>Hold Shift or L3 to steady</span><u></u>');
  const dead=el('div','ar-dead',play,'<span>Killed by</span><b></b><i></i><em></em>');
  const swapClass=el('button','ar-alt',dead);swapClass.textContent='Change class (L or Y)';swapClass.addEventListener('click',e=>{e.stopPropagation();act.loadout()});
  const board=el('div','ar-board');
  const menu=el('div','ar-menu');
  const touch=el('div','ar-touch',play);
  const stick=el('div','ar-stick',touch,'<i></i>');
  const tb={};for(const[k,label]of[['fire','Fire'],['ads','Aim'],['jump','Jump'],['crouch','Slide'],['reload','Reload'],['swap','Swap'],['nade','Nade'],['melee','Knife'],['inspect','Flip'],['drop','Drop'],['score','Score'],['flash','Tac'],['class','Class'],['pause','II']]){const b=el('button','ar-tbtn ar-'+(k==='score'?'tab':k==='flash'?'flashbtn':k),touch);b.textContent=label;tb[k]=b;
    b.addEventListener('pointerdown',e=>{e.preventDefault();e.stopPropagation();try{b.setPointerCapture(e.pointerId)}catch{}b.classList.add('down');act.touch(k,true,e)});
    b.addEventListener('pointermove',e=>{if(k==='fire'&&b.classList.contains('down'))act.drag(e)});
    for(const t of['pointerup','pointercancel'])b.addEventListener(t,e=>{b.classList.remove('down');act.touch(k,false,e);if(!['fire','ads','jump','crouch','pause'].includes(k))touch.classList.remove('more')})}
  // Smack Ops keeps the screen clear: four buttons, and one more that opens everything else.
  const more=el('button','ar-tbtn ar-more',touch);more.setAttribute('aria-label','More actions');
  more.addEventListener('pointerdown',e=>{e.preventDefault();e.stopPropagation();touch.classList.toggle('more')});
  const icon={fire:'<circle cx="12" cy="12" r="3.2" fill="currentColor"/><circle cx="12" cy="12" r="8"/><path d="M12 1v5M12 18v5M1 12h5M18 12h5"/>',ads:'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="1.6" fill="currentColor"/><path d="M12 3v6M12 15v6M3 12h6M15 12h6"/>',jump:'<path d="M5 13l7-7 7 7M5 19l7-7 7 7"/>',crouch:'<path d="M5 5l7 7 7-7M5 12l7 7 7-7"/>',pause:'<path d="M9 5v14M15 5v14"/>',more:'<circle cx="5" cy="12" r="1.8" fill="currentColor"/><circle cx="12" cy="12" r="1.8" fill="currentColor"/><circle cx="19" cy="12" r="1.8" fill="currentColor"/>'};
  if(document.body.classList.contains('smackops'))for(const[k,b]of Object.entries({...tb,more}))if(icon[k]){b.setAttribute('aria-label',b.textContent||'More actions');b.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">'+icon[k]+'</svg>'}
  // The ammo card is a button too: the number reloads, the gun's name swaps.
  ammo.addEventListener('pointerdown',e=>{if(!document.body.classList.contains('smackops')||!matchMedia('(pointer:coarse)').matches)return;e.preventDefault();e.stopPropagation();const k=e.target.closest('.gun')?'swap':'reload';act.touch(k,true,e);act.touch(k,false,e)});
  const dirs=[];let popN=0;
  // A second fire button for the left thumb, for those who want one.
  const fire2=el('button','ar-tbtn ar-fire2',touch,'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="3.2" fill="currentColor"/><circle cx="12" cy="12" r="8"/><path d="M12 1v5M12 18v5M1 12h5M18 12h5"/></svg>');fire2.setAttribute('aria-label','Fire, left side');fire2.hidden=true;
  fire2.addEventListener('pointerdown',e=>{e.preventDefault();e.stopPropagation();try{fire2.setPointerCapture(e.pointerId)}catch{}fire2.classList.add('down');act.touch('fire',true,e)});
  for(const t of['pointerup','pointercancel'])fire2.addEventListener(t,e=>{fire2.classList.remove('down');act.touch('fire',false,e)});
  const netTag=el('div','ar-net',play);netTag.hidden=true;

  // ----- scoreboard: a panel in the middle, like the real thing, not the whole screen -----
  const table=(team,rows)=>{const w=el('section','t'+team);el('h4',null,w).textContent=TEAM[team].name;const t=el('table',null,w);
    el('thead',null,t,'<tr><th></th><th>Player</th><th>Score</th><th>Kills</th><th>Deaths</th><th>Assists</th></tr>');const body=el('tbody',null,t);
    rows.filter(a=>a.team===team).sort((a,b)=>b.stats.score-a.stats.score).forEach((a,i)=>{const r=el('tr',a.you?'you':'',body);for(const v of[i+1,a.name,a.stats.score,a.stats.kills,a.stats.deaths,a.stats.assists])el('td',null,r).textContent=v});return w};
  const scores=(into,actors,score)=>{const order=score[1]>score[0]?[1,0]:[0,1];for(const t of order){const s=table(t,actors);s.querySelector('h4').insertAdjacentHTML('beforeend','<em>'+score[t]+'</em>');into.appendChild(s)}
    const mvp=[...actors].sort((a,b)=>b.stats.score-a.stats.score)[0];el('p','mvp',into).textContent='Top of the match: '+mvp.name+', '+mvp.stats.score+' points'};

  // Your level and how far it is to the next one.
  const rank=(to,xp)=>{const r=levelOf(xp),w=el('div','rank',to);el('b',null,w).textContent='Level '+r.level;el('i',null,w).appendChild(document.createElement('u')).style.width=(r.into/r.need*100)+'%';el('span',null,w).textContent=r.into+' / '+r.need+' XP';return w};
  // The opening countdown: a brass dial that sweeps once for each number.
  const dial=el('div','ar-count',play);
  const count=n=>{dial.innerHTML='';dial.className='ar-count';if(n==null)return;void dial.offsetWidth;dial.className='ar-count on'+(n==='GO'?' go':'');el('i',null,dial);el('b',null,dial).textContent=n;el('span',null,dial).textContent=n==='GO'?'Fight':'Get ready'};
  // A trick shot kill: rays, two film reels, a shockwave and solid 3D letters.
  const stage=el('div','ar-trick',play);
  const trick=spin=>{stage.innerHTML='';stage.className='ar-trick';if(!spin)return;void stage.offsetWidth;stage.className='ar-trick on'+(spin>=720?' mega':'');
    el('i','rays',stage);el('i','ring',stage);el('i','reel left',stage);el('i','reel right',stage);
    const word=el('div','word',stage);[...'SHIT ON'].forEach((ch,i)=>{const b=el('b',ch===' '?'gap':'',word);b.textContent=ch;b.style.setProperty('--i',i);b.dataset.ch=ch});
    el('span','sub',stage).textContent=spin+' trick shot';
    for(let i=0;i<34;i++){const s=el('u',null,stage),a=i/34*Math.PI*2,d=240+(i*53%200);s.style.setProperty('--dx',Math.cos(a)*d+'px');s.style.setProperty('--dy',Math.sin(a)*d*.6+'px');s.style.setProperty('--c',['#ffd23f','#ff7a1a','#46b4ff','#f3f1ec'][i%4])}};
  // ----- loadout -----
  const lobby=(S,on,page='main')=>{if(on.smack)return smackMenu(S,on,page);menu.innerHTML='';menu.className='ar-menu on lobby';
    const head=el('header',null,menu);el('h2',null,head).textContent='Storyline Arena';el('p',null,head).textContent='Team deathmatch, 5 against 5. First to 50.';btn(head,'ar-x','Leave',on.leave);
    const col=el('div','cols',menu),left=el('div','col',col),right=el('div','col right',col);
    const group=(to,title,items,now,pick)=>{const g=el('div','grp',to);el('h5',null,g).textContent=title;const r=el('div','opts',g);for(const[key,label,sub,locked,color]of items){const b=btn(r,'opt'+(key===now?' sel':'')+(locked?' locked':''),label,()=>{if(!locked)pick(key)});if(color)b.style.setProperty('--c',color);if(sub)el('small',null,b).textContent=sub;b.setAttribute('aria-pressed',key===now)}};
    group(left,'Map',Object.entries(MAPS).filter(([,m])=>!m.real).map(([k,m])=>[k,m.name,m.say]),S.map,k=>on.set('map',k));
    group(left,'Bots',[['recruit','Recruit'],['regular','Regular'],['veteran','Veteran']],S.skill,k=>on.set('skill',k));
    group(left,'Look speed',[['0.7','Slow'],['1','Normal'],['1.3','Fast'],['1.6','Very fast']],String(S.sens||1),k=>on.set('sens',+k));
    rank(head,S.xp);el('p','who',head).textContent='Playing as '+on.who();
    const g=el('div','grp',right);el('h5',null,g).textContent='Your class';const cur=S.classes[S.slot];
    el('p','cur',g).textContent=cur.name+': '+GUNS[cur.gun].name+' and '+GUNS.pistol.name;
    btn(g,'ar-alt','Create a Class',on.loadout);
    const pg=el('div','grp',right);el('h5',null,pg).textContent='Your player card';pg.appendChild(playerCard(on.card()));btn(pg,'ar-alt','Edit player card',()=>editCard(S,on));
    const kg=el('div','grp',right);el('h5',null,kg).textContent='Your special melee';const mine=KNIVES[S.knife];
    if(mine){const art=el('img','knife-art',kg);art.src=mine.art;art.alt=mine.name}el('p','cur',kg).textContent=mine?mine.name+', '+mine.kind.toLowerCase():'Standard tactical knife';
    btn(kg,'ar-alt','Knife Store',()=>store(S,on));
    const go=btn(menu,'ar-go','Start match',on.start);btn(menu,'ar-alt range','Practice Range',on.practice);go.focus({preventScroll:true})};
  // Smack Ops 2's own menu: a column of choices down the left, and one page beside it for whichever is picked.
  const MODES=[['tdm','Team Deathmatch','5 against 5, first to 50'],['last','Trickshot Lobby','One kill left, and only a trick shot counts. Bots hold fire.']];
  const smackMenu=(S,on,page)=>{const was=menu.classList.contains('page-'+page)?[...menu.querySelectorAll('.so-body,.so-body .opts')].map(e=>[e.scrollTop,e.scrollLeft]):null;menu.innerHTML='';menu.className='ar-menu on lobby smack page-'+page;
    const side=el('nav','so-side',menu),body=el('section','so-body',menu),top=el('div','so-top',menu);
    el('h1','',side,'<img alt="Smack Ops 2" src="/game-assets/real/ui/smackops.svg">');rank(top,S.xp);
    const go=k=>smackMenu(S,on,k),here=['main','maps'].includes(page)?'main':page,item=(k,label,fn)=>{const b=btn(side,'so-item'+(k===here?' sel':''),label,fn||(()=>go(k)));return b};
    item('main','Play',()=>go(page==='main'?'maps':'main'));item('online','Multiplayer');item('class','Create a Class',on.loadout);item('operator','Operator');item('barracks','Barracks');item('settings','Settings');
    const group=(title,items,now,pick,cls='')=>{const g=el('div','grp '+cls,body);el('h5',null,g).textContent=title;const r=el('div','opts',g);for(const[key,label,sub]of items){const b=btn(r,'opt'+(key===now?' sel':''),label,()=>pick(key));if(sub)el('small',null,b).textContent=sub;b.setAttribute('aria-pressed',key===now)}return r};
    const set=(k,v)=>{on.set(k,v);smackMenu(S,on,page)};
    const maps=Object.entries(MAPS).filter(([,m])=>m.real),art=k=>'url("/game-assets/real/thumbs/'+k+'.jpg")',mode=MODES.find(m=>m[0]===(S.mode||'tdm'));
    const start=to=>{const row=el('div','so-go',to);const b=btn(row,'ar-go','Start match',on.start);btn(row,'so-link','Practice range',on.practice);return b};
    let first;const net=on.online();
    const field=(to,value,max,label,hint)=>{const i=el('input','so-input',to);i.value=value;i.maxLength=max;i.placeholder=hint;i.setAttribute('aria-label',label);i.autocomplete='off';i.spellcheck=false;i.addEventListener('keydown',e=>e.stopPropagation());i.addEventListener('keyup',e=>e.stopPropagation());return i};
    const panel=title=>{const g=el('div','grp',body);if(title)el('h5',null,g).textContent=title;return g};
    if(page==='name'){
      const g=panel('Choose your name');el('p','cur',g).textContent='This is what everyone sees on the scoreboard.';
      const i=field(g,S.tag||'',16,'Your name','Your name'),row=el('div','so-go',g),ok=btn(row,'ar-go','Continue',()=>{if(!i.value.trim())return i.focus();on.rename(i.value);go('online');net.named()});
      i.addEventListener('keydown',e=>{if(e.key==='Enter')ok.click()});setTimeout(()=>i.focus(),0);return;
    }else if(page==='online'){
      if(!(S.tag||'').trim())return smackMenu(S,on,'name');
      if(net.waiting)el('p','so-status',body).textContent=net.waiting;
      const me_=panel('Playing as');const who=el('div','so-line',me_);el('strong',null,who).textContent=S.tag;btn(who,'ar-alt','Change name',()=>go('name'));
      const row=el('div','so-go',body);first=btn(row,'ar-go','Quick play',net.quick);btn(row,'so-link','Open my own game',net.host);
      const list=el('div','so-rooms',panel('Open games'));
      const show=rooms=>{if(!list.isConnected)return;list.innerHTML='';if(!rooms.length)el('p','cur',list).textContent='Nobody is playing yet. Press Quick play and others will join you.';
        for(const r of rooms){const line=el('div','so-line',list);el('strong',null,line).textContent=r.host+"'s game";el('span',null,line).textContent=(MAPS[r.map]?.name||r.map)+'  '+r.players+' of 10';btn(line,'ar-alt','Join',()=>net.join(r.code))}};
      show(net.rooms);
      const poll=()=>{if(!list.isConnected)return;net.list(show);setTimeout(poll,2500)};setTimeout(poll,0);
      const cg=el('div','so-line',panel('Join with a code')),i=field(cg,'',4,'Game code','Code');i.classList.add('code');btn(cg,'ar-alt','Join',()=>{if(i.value.trim().length===4)net.join(i.value.trim());else i.focus()});
      // Only the owner can fetch the invite link; for friends this stays out of sight.
      fetch('/api/smack/invite',{credentials:'same-origin'}).then(r=>r.ok?r.json():null).then(j=>{if(!j||!body.isConnected||menu.querySelector('.invite'))return;const url=location.origin+j.path,g=panel('Invite a friend');g.classList.add('invite');
        el('p','cur',g).textContent='Send them this link. It opens Smack Ops and nothing else.';const line=el('div','so-line',g),i=field(line,url,200,'Invite link','');i.readOnly=true;
        const b=btn(line,'ar-alt','Copy link',()=>{i.select();Promise.resolve(navigator.clipboard?.writeText(url)).then(()=>{b.textContent='Copied'},()=>document.execCommand('copy'))})}).catch(()=>{});
    }else     if(page==='main'){const m=MAPS[S.map],cur=S.classes[S.slot];
      const card=btn(body,'so-map','',()=>go('maps'));card.style.setProperty('--art',art(S.map));card.innerHTML='<strong></strong><span></span><i>Change map</i>';card.querySelector('strong').textContent=m.name;card.querySelector('span').textContent=mode[1];
      el('p','cur',body).textContent=cur.name+' class with the '+GUNS[cur.gun].name;first=start(body);
    }else if(page==='maps'){
      group('Game mode',MODES,S.mode||'tdm',k=>set('mode',k),'modes');
      const r=group('Map',maps.map(([k,m])=>[k,m.name,m.say]),S.map,k=>set('map',k),'maps');[...r.children].forEach((b,i)=>b.style.setProperty('--art',art(maps[i][0])));
      group('Bots',[['recruit','Recruit'],['regular','Regular'],['veteran','Veteran']],S.skill,k=>set('skill',k),'bots');first=start(body);
    }else if(page==='operator'){
      const r=group('Operator skin',Object.entries(SKINS).map(([k,v])=>[k,v.name,v.power>1?'Animated':v.power?'Lit':'Field']),S.skin||'wraith',k=>set('skin',k),'skins');[...r.children].forEach((b,i)=>{const v=Object.values(SKINS)[i];b.style.setProperty('--a',v.a);b.style.setProperty('--b',v.b);b.style.setProperty('--g',v.glow)});
    }else if(page==='barracks'){
      el('p','who',body).textContent='Playing as '+on.who();const pg=el('div','grp',body);el('h5',null,pg).textContent='Your player card';pg.appendChild(playerCard(on.card()));btn(pg,'ar-alt','Edit player card',()=>editCard(S,on));
      const kg=el('div','grp',body);el('h5',null,kg).textContent='Your special melee';el('p','cur',kg).textContent=KNIVES[S.knife]?KNIVES[S.knife].name:'Standard tactical knife';btn(kg,'ar-alt','Knife Store',()=>store(S,on));
    }else group('Sound volume',[['0','Off'],['0.35','Low'],['0.7','Medium'],['1','Full']],String(S.vol??1),k=>set('vol',+k)),group('Music',[['off','Off'],['on','On']],S.music===false?'off':'on',k=>set('music',k==='on')),group('Announcer',[['off','Off'],['on','On']],S.voice===false?'off':'on',k=>set('voice',k==='on')),group('Left fire button',[['off','Off'],['on','On']],S.leftFire?'on':'off',k=>{on.left(k==='on');go('settings')}),group('Look speed',[['0.7','Slow'],['1','Normal'],['1.3','Fast'],['1.6','Very fast']],String(S.sens||1),k=>set('sens',+k));
    (was&&body.querySelector('.opt.sel')||first||side.querySelector('.so-item.sel'))?.focus({preventScroll:true});
    if(was)[...menu.querySelectorAll('.so-body,.so-body .opts')].forEach((e,i)=>{if(was[i])[e.scrollTop,e.scrollLeft]=was[i]})};
  // Player card editor: name, emblem and the art behind them. Locked ones show the level that opens them.
  const editCard=(S,on)=>{menu.innerHTML='';menu.className='ar-menu on cards';const level=levelOf(S.xp).level;
    const head=el('header',null,menu);el('h2',null,head).textContent='Player card';btn(head,'ar-x','Done',()=>lobby(S,on,'barracks'));
    const show=el('div','preview',menu),draw=()=>show.replaceChildren(playerCard(on.card()));draw();
    const name=el('input','ar-name',menu);name.maxLength=14;name.placeholder='Your name';name.value=S.tag||'';name.setAttribute('aria-label','Your name on the card');name.addEventListener('input',()=>{on.tag(name.value);draw()});
    const row=(title,items,now,art,key)=>{const g=el('div','grp',menu);el('h5',null,g).textContent=title;const r=el('div','opts k-'+key,g);for(const[k,it]of Object.entries(items)){const locked=level<it.lvl,b=btn(r,'opt'+(k===now?' sel':''),'',()=>{if(locked)return;on.wear(key,k);editCard(S,on)});b.innerHTML=art(k)+'<strong></strong><small></small>';b.querySelector('strong').textContent=it.name;b.querySelector('small').textContent=locked?'Level '+it.lvl:'';b.disabled=locked}};
    row('Emblem',EMBLEMS,S.emblem||'reel',emblem,'emblem');row('Calling card',CARDS,S.card||'strip',cardArt,'card')};
  // The Knife Store: every special melee is free. Pick one, then the camo it wears (earned with its own kills).
  const store=(S,on,focus)=>{const top=menu.scrollTop;menu.innerHTML='';menu.className='ar-menu on cards knives';
    const head=el('header',null,menu);el('h2',null,head).textContent='Knife Store';btn(head,'ar-x','Done',()=>lobby(S,on,'barracks'));
    el('p','xp',menu).textContent='All free. Tap V or R3 to strike. Hold E or R3 to show it off, even on the move.';
    const shelf=el('div','shelf',menu),pick=(cls,to,id,fn)=>{const b=btn(to,cls,'',fn);b.dataset.id=id;return b};
    for(const[k,it]of Object.entries(KNIVES)){const on_=S.knife===k,b=pick('opt'+(on_?' sel':''),shelf,k,()=>{on.wear('knife',k);store(S,on,k)});b.innerHTML='<img alt=""><strong></strong><small></small><em></em>';b.querySelector('img').src=it.art;b.querySelector('strong').textContent=it.name;b.querySelector('small').textContent=it.say;b.querySelector('em').textContent=on_?'Equipped':'Equip, free';b.setAttribute('aria-pressed',on_)}
    const plain=pick('ar-alt'+(KNIVES[S.knife]?'':' sel'),menu,'none',()=>{on.wear('knife','none');store(S,on,'none')});plain.textContent=KNIVES[S.knife]?'Use the standard tactical knife':'Using the standard tactical knife';
    const mine=KNIVES[S.knife];
    if(mine){const g=el('div','grp',menu);el('h5',null,g).textContent='Camo for the '+mine.name;const r=el('div','opts k-camo',g),kills=S.kills[S.knife]||0,now=S.kcamo[S.knife]||'stock';
      for(const m of CAMOS){const p=progress(S,S.knife,m.key),ok=p.ok,b=pick('opt'+(m.key===now?' sel':''),r,'camo:'+m.key,()=>{if(!ok)return;on.knifeCamo(m.key);store(S,on,'camo:'+m.key)});b.innerHTML='<strong></strong><small></small>';b.querySelector('strong').textContent=m.name;b.querySelector('small').textContent=ok?'':p.text;b.style.setProperty('--c',m.b||'#f3f1ec');b.disabled=!ok}}
    menu.scrollTop=top;if(focus)menu.querySelector(`[data-id="${CSS.escape(focus)}"]`)?.focus({preventScroll:true})};
  const pause=on=>{menu.innerHTML='';menu.className='ar-menu on small';el('h2',null,menu).textContent='Paused';btn(menu,'ar-go','Resume',on.resume).focus();btn(menu,'ar-alt','Change class',on.classes);btn(menu,'ar-alt',document.body.classList.contains('smackops')?'Leave game':'Change loadout',on.lobby);if(on.code)el('p','cur',menu).textContent='Game code '+on.code;if(!document.body.classList.contains('smackops'))btn(menu,'ar-alt','Leave the Arena',on.leave);
    el('p','keys',menu).textContent='Mouse: fire and aim. WASD, Shift (twice for tactical), Space, C slide and dive, Z prone, R reload, 1 and 2 weapons, G lethal, Q tactical, L classes, V knife (hold E to show it off), T third person, Tab scores.'};
  const over=(r,on)=>{menu.innerHTML='';menu.className='ar-menu on end';el('h2',r.won?'win':'lose',menu).textContent=r.draw?'Draw':r.won?'Victory':'Defeat';
    el('p','xp',menu).textContent=`+${r.xp} XP  from ${r.kills} kills, ${r.heads} headshots`;const s=el('div','ar-board on in',menu);scores(s,r.actors,r.score);
    menu.insertBefore(playerCard(r.mvp),s);rank(menu,r.total);
    for(const u of r.unlocks)el('p','unlock',menu).textContent='New camo unlocked: '+u;
    const row=el('div','row',menu);btn(row,'ar-go','Play again',on.start).focus({preventScroll:true});menu.scrollTop=0;btn(row,'ar-alt',on.online?'Leave game':'Change loadout',on.lobby);if(!document.body.classList.contains('smackops'))btn(row,'ar-alt','Leave',on.leave)};

  // ----- minimap: turns with you, walls drawn once -----
  let walls=null,scaleM=1;
  const drawMap=map=>{scaleM=9;walls=document.createElement('canvas');walls.width=map.X*2*scaleM;walls.height=map.Z*2*scaleM;const g=walls.getContext('2d'),X=x=>(x+map.X)*scaleM,Z=z=>(z+map.Z)*scaleM;
    g.fillStyle='#16203f';for(let i=0;i<walls.width;i+=scaleM)for(let j=0;j<walls.height;j+=scaleM)if(map.ground(i/scaleM-map.X+.5,j/scaleM-map.Z+.5))g.fillRect(i,j,scaleM,scaleM);
    g.fillStyle='#8f9cc8';for(const b of map.boxes)if(b.y0<1.4&&b.y1>.45&&!b.roof)g.fillRect(X(b.x0),Z(b.z0),(b.x1-b.x0)*scaleM,(b.z1-b.z0)*scaleM);g.strokeStyle='#46b4ff';g.lineWidth=3;g.strokeRect(1,1,walls.width-2,walls.height-2)};
  const minimap=(map,me,actors,uav,now)=>{const g=mini.getContext('2d'),R=180,zoom=1.15;g.clearRect(0,0,360,360);g.save();g.beginPath();g.arc(R,R,R-4,0,7);g.clip();g.fillStyle='rgba(6,10,26,.82)';g.fillRect(0,0,360,360);
    g.translate(R,R);g.rotate(me.yaw);g.scale(zoom,zoom);g.translate(-(me.x+map.X)*scaleM,-(me.z+map.Z)*scaleM);g.globalAlpha=.9;g.drawImage(walls,0,0);g.globalAlpha=1;
    for(const a of actors){if(a===me||!a.alive)continue;const mate=a.team===me.team;if(!mate&&!(uav&&!(a.perks?.includes('offcam')&&a.speed>1))&&!(now-a.firedAt<1.2&&!a.gun.spec.quiet))continue;g.save();g.translate((a.x+map.X)*scaleM,(a.z+map.Z)*scaleM);g.rotate(-a.yaw);g.fillStyle=mate?'#46b4ff':'#ff3b30';g.beginPath();if(mate){g.moveTo(0,-9);g.lineTo(7,7);g.lineTo(0,3);g.lineTo(-7,7)}else g.arc(0,0,6.5,0,7);g.fill();g.restore()}
    g.restore();g.fillStyle='#fff';g.beginPath();g.moveTo(R,R-13);g.lineTo(R+10,R+10);g.lineTo(R,R+4);g.lineTo(R-10,R+10);g.fill();
    if(uav){const s=(now*1.6%1);g.strokeStyle=`rgba(70,180,255,${1-s})`;g.lineWidth=3;g.beginPath();g.arc(R,R,s*R,0,7);g.stroke()}
    g.strokeStyle='#d7a854';g.lineWidth=5;g.beginPath();g.arc(R,R,R-4,0,7);g.stroke();g.strokeStyle='#46b4ff';g.lineWidth=2;g.beginPath();g.arc(R,R,R-9,0,7);g.stroke();
    g.save();g.translate(R,R);g.rotate(me.yaw);g.fillStyle='#fff';g.font='400 22px "Anton SO",system-ui';g.textAlign='center';g.textBaseline='middle';g.translate(0,-(R-24));g.rotate(-me.yaw);g.fillText('N',0,0);g.restore()};

  const pop=(text,xp,kind='')=>{const e=el('div','pop '+kind,pops,`<b></b><span></span>`);e.querySelector('b').textContent=xp?'+'+xp:'';e.querySelector('span').textContent=text;e.style.animationDelay=(popN++%4)*.09+'s';setTimeout(()=>e.remove(),1900);while(pops.children.length>5)pops.firstChild.remove()};
  let markT=0;
  const moves=el('div','ar-moves',play),range=el('div','ar-range',host);
  return{
    look,play,board,menu,tb,stick,count,trick,lobby,pause,over,leftFire(v){fire2.hidden=!v},net(t){netTag.textContent=t;netTag.hidden=!t},online:()=>menu.classList.contains('page-online'),get picking(){return menu.classList.contains('cac')},get editing(){return menu.classList.contains('cards')},minimap,drawMap,pop,
    flash(k){white.style.opacity=k>0?Math.min(1,k):0},
    nades(list){while(near.children.length>list.length)near.lastChild.remove();while(near.children.length<list.length)el('i',null,near);list.forEach((a,i)=>near.children[i].style.setProperty('--a',a+'rad'))},
    killcam(c){cam.classList.toggle('on',!!c);play.classList.toggle('cam',!!c);if(!c)return;const set=(q,v)=>{const e=cam.querySelector(q);if(e.textContent!==v)e.textContent=v};set('h3',c.title);const who=cam.querySelector('.who');if(who.dataset.k!==c.name){who.dataset.k=c.name;who.replaceChildren(playerCard(c.card))}set('span',c.gun+' on '+c.victim);set('.kit',c.perks);set('em',c.skip?'Press jump to skip':'')},
    scope(on,style){scope.className='ar-scope'+(on?' on '+style:'')},
    move(name){const e=el('div','pop move',moves,'');e.textContent=name;setTimeout(()=>e.remove(),2200);while(moves.children.length>4)moves.firstChild.remove()},
    range(list,done){range.classList.toggle('on',!!list);if(!list)return;range.innerHTML='';el('h4',null,range).textContent='Practice Range: '+done.size+' of '+list.length;for(const[k,name,how]of list){const r=el('div',done.has(k)?'got':'',range);el('b',null,r).textContent=name;el('span',null,r).textContent=how}},
    breath(k){breath.classList.toggle('on',k!=null);if(k!=null)breath.style.setProperty('--k',k)},
    hideMenu(){menu.className='ar-menu';menu.innerHTML=''},
    hit(head,kill){marker.className='ar-marker';void marker.offsetWidth;marker.className='ar-marker on'+(kill?' kill':head?' head':'');clearTimeout(markT);markT=setTimeout(()=>marker.className='ar-marker',kill?380:180)},
    from(angle){const d=el('i',null,dmg);d.style.transform=`rotate(${angle}rad)`;setTimeout(()=>d.remove(),900)},
    feed(by,victim,gun,head){const e=el('div','row',feed);const a=el('b','t'+by.team,e);a.textContent=by.name;el('span',null,e).textContent=gun+(head?' ✦':'');el('b','t'+victim.team,e).textContent=victim.name;if(by.you||victim.you)e.classList.add('you');setTimeout(()=>e.remove(),5200);while(feed.children.length>5)feed.firstChild.remove()},
    say(text,sub,color){banner.innerHTML='';el('b',null,banner).textContent=text;if(sub)el('span',null,banner).textContent=sub;banner.style.setProperty('--c',color||'#46b4ff');banner.className='ar-banner';void banner.offsetWidth;banner.className='ar-banner on'},
    tip(t){if(tip.textContent!==t)tip.textContent=t},
    update(s){
      top.querySelector('.t0 b').textContent=s.score[0];top.querySelector('.t1 b').textContent=s.score[1];for(const t of[0,1])top.querySelector('.t'+t+' u').style.width=Math.min(100,s.score[t]*2)+'%';const t=Math.max(0,Math.ceil(s.time));top.querySelector('time').textContent=Math.floor(t/60)+':'+String(t%60).padStart(2,'0');
      vitals.querySelector('u').style.width=Math.max(0,s.hp)+'%';vitals.querySelector('span').textContent=Math.max(0,Math.round(s.hp));vitals.classList.toggle('low',s.hp<40);vignette.style.opacity=Math.max(0,(70-s.hp)/70);
      const st=vitals.querySelector('.streak'),sk=`${s.streak}`;if(st.dataset.n!==sk){st.dataset.n=sk;st.innerHTML=[[3,'UAV'],[5,document.body.classList.contains('smackops')?'Rocket':'The Premiere'],[7,document.body.classList.contains('smackops')?'Air strike':'Reshoot']].map(([n,name])=>`<span class="${s.streak>=n?'got':''}">${n} ${name}</span>`).join('')}
      ammo.querySelector('b').textContent=s.ammo;ammo.querySelector('.num span').textContent='/ '+s.spare;ammo.querySelector('.gun').textContent=s.gun;ammo.querySelector('.nades').textContent=('● '.repeat(s.nades)+'  '+'◆ '.repeat(s.tacs||0)).trim();ammo.querySelector('.rl u').style.width=(s.reload*100)+'%';ammo.classList.toggle('low',s.ammo<=s.mag*.25);
      cross.style.setProperty('--g',(5+s.spread*620)+'px');cross.style.opacity=s.scoped||s.ads>.6&&!s.keepCross?0:1;
      const a=s.sniper&&s.ads>.72;scope.className='ar-scope'+(a?' on '+s.style:'');if(a)scope.querySelector('b').textContent=s.range?Math.round(s.range)+' m':'';
    },
    dead(info){dead.classList.toggle('on',!!info);if(info){if(dead.dataset.k!==info.by){dead.dataset.k=info.by;dead.querySelector('.ar-pcard')?.remove();if(info.card)dead.insertBefore(playerCard(info.card),dead.querySelector('b'))}dead.querySelector('b').hidden=!!info.card;dead.querySelector('b').textContent=info.by;dead.querySelector('i').textContent=info.gun;dead.querySelector('em').textContent=(info.in>0?'Back in '+Math.ceil(info.in):'Back now')+(info.next?'. Next life: '+info.next:'. Keys 1 to 5 change class.')}},
    scoreboard(actors,score){board.className='ar-board'+(actors?' on':'');board.innerHTML='';if(actors)scores(board,actors,score)},
    playing(v){play.classList.toggle('on',v);look.classList.toggle('on',v)}
  };
}
