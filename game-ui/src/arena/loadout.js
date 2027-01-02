// Create a Class: five classes of your own, each with its guns, attachments, camo, equipment and perks.
import {EXTRAS,GUNS,CLASSES,CAMOS,PERKS,ATTACH,MAX_ATTACH,LETHAL,TACTICAL,SECOND,KIT,SPECIALIST_LEVEL,levelOf,canPlay,unlocked,progress,gunLevel,MAX_GUN_LEVEL,specFor,usable,applyClass,SNIPERS,base} from './weapons.js';
import {KNIVES} from './knives.js';

const named=(list,k)=>(list.find(o=>o.key===k)||list[0]).name;
const SCOPES=[{key:'full',name:'Full scope',say:'Classic black surround'},{key:'half',name:'Half scope',say:'See around the glass'},{key:'clear',name:'Clear scope',say:'Reticle only'}];

export function createLoadout(menu,sfx){
  let S=null,on=null,view=0,open=null,title='';
  const el=(tag,cls,to,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;to.appendChild(e);return e};
  // Every button has an id, so the same one is focused again after a redraw (controller and keyboard).
  const btn=(to,cls,id,fn)=>{const b=el('button',cls,to);b.dataset.id=id;b.addEventListener('click',e=>{e.stopPropagation();sfx.ui();fn()});return b};
  const cls=()=>S.classes[view];
  const change=()=>{applyClass(S,view);on.changed(cls())};
  function choose(c){view=c;open=null;change();draw('class'+c)}

  function row(to,id,label,value,locked){const b=btn(to,'slot'+(open===id?' sel':''),id,()=>{open=open===id?null:id;draw(id)});el('i','',b,label);el('b','',b,value);return b}
  function option(to,id,name,say,now,locked,color,fn){const b=btn(to,'opt'+(now?' sel':'')+(locked?' locked':''),id,()=>{if(!locked)fn()});el('b','',b,name);if(say)el('small','',b,say);if(color)b.style.setProperty('--c',color);b.setAttribute('aria-pressed',!!now);return b}

  function chooser(to){
    const c=cls(),set=(k,v)=>{c[k]=v;change();draw(open+':'+v)};
    const head={gun:'Primary weapon',att:'Attachments, up to '+MAX_ATTACH,camo:'Camo for the '+GUNS[c.gun].name,second:'Secondary weapon',kit:'Pistol extra',scope:'Scope',pcamo:'Camo for the '+GUNS[c.second||'pistol'].name,lethal:'Lethal',tac:'Tactical',melee:'Special melee, all free',mcamo:'Camo for the '+(KNIVES[S.knife]?.name||'knife'),p0:'Perk 1',p1:'Perk 2',p2:'Perk 3'}[open];
    el('h5','',to,head);const list=el('div','list',to);
    if(open==='gun'){for(const k of CLASSES){const g=GUNS[k.key],shut=!canPlay(S,k.key);
      const b=option(list,'gun:'+k.key,g.name,shut?'Unlocks at level '+SPECIALIST_LEVEL:k.name+'. '+k.say,c.gun===k.key,shut,null,()=>{c.att=[];c.gun=k.key;c.camo=S.camo[k.key]||'stock';change();draw('gun:'+k.key)});
      const bars=el('span','bars',b);for(const[label,v]of[['Damage',Math.min(1,g.dmg[0]/115)],['Fire rate',Math.min(1,g.rpm/930)],['Range',Math.min(1,g.dmg[1]/g.dmg[0]*(g.ads<.004?1:.75))]]){const m=el('span','stat',bars);el('i','',m,label);el('u','',m).style.setProperty('--k',v)}}
    // Smack Ops carries a full armoury: rifles, SMGs, machine guns and a rack of snipers.
    if(document.body.classList.contains('smackops'))for(const key of EXTRAS.primary){const g=GUNS[key];
      const b=option(list,'gun:'+key,g.name,g.kind+'. '+g.say,c.gun===key,false,null,()=>{c.att=[];c.gun=key;c.camo=S.camo[key]||'stock';change();draw('gun:'+key)});
      const bars=el('span','bars',b);for(const[label,v]of[['Damage',Math.min(1,g.dmg[0]/60)],['Fire rate',Math.min(1,g.rpm/950)],['Magazine',Math.min(1,g.mag/100)]]){const m=el('span','stat',bars);el('i','',m,label);el('u','',m).style.setProperty('--k',v)}}
    if(document.body.classList.contains('smackops'))for(const key of SNIPERS){const g=GUNS[key];
      const b=option(list,'gun:'+key,g.name,'Sniper. '+g.say,c.gun===key,false,null,()=>{c.att=[];c.gun=key;c.camo=S.camo[key]||'stock';change();draw('gun:'+key)});
      const bars=el('span','bars',b);for(const[label,v]of[['Damage',Math.min(1,g.dmg[0]/140)],['Handling',Math.min(1,.18/g.aim)],['Magazine',g.mag/8]]){const m=el('span','stat',bars);el('i','',m,label);el('u','',m).style.setProperty('--k',v)}}
    }
    else if(open==='att'){const lv=gunLevel(S,c.gun),s=specFor(c.gun,c.att),g=GUNS[c.gun];
      const bars=el('span','bars',list);for(const[label,v,was]of[['Aim speed',.14/s.aim,.14/g.aim],['Kick control',1-s.kick*10,1-g.kick*10],['Hip accuracy',1-s.hip*8,1-g.hip*8],['Range',s.dmg[1]/s.dmg[0],g.dmg[1]/g.dmg[0]],['Magazine',s.mag/56,g.mag/56]]){const m=el('span','stat'+(v>was+.001?' up':v<was-.001?' down':''),bars);el('i','',m,label);el('u','',m).style.setProperty('--k',Math.max(.04,Math.min(1,v)))}
      el('p','glvl',list,c.gun==='premiere'?'The Premiere takes no attachments.':g.name+' level '+lv+' / '+MAX_GUN_LEVEL+'  |  '+c.att.length+' of '+MAX_ATTACH+' fitted');
      if(c.gun!=='premiere')for(const a of ATTACH){if(a.key==='reflex'&&base(c.gun)==='sniper')continue;const has=c.att.includes(a.key),shut=lv<a.level,taken=c.att.some(k=>ATTACH.find(x=>x.key===k)?.slot===a.slot),full=!has&&!taken&&c.att.length>=MAX_ATTACH;
        option(list,'att:'+a.key,a.slot+': '+a.name,shut?'Unlocks at '+g.name+' level '+a.level:'+ '+a.pro+'\n- '+a.con,has,shut||full,null,()=>{c.att=has?c.att.filter(k=>k!==a.key):[...c.att.filter(k=>ATTACH.find(x=>x.key===k)?.slot!==a.slot),a.key];change();draw('att:'+a.key)})}}
    else if(open==='camo'||open==='pcamo'){const gun=open==='camo'?c.gun:c.second||'pistol';
      // A locked camo can still be tried on the gun, it just cannot be kept.
      for(const m of CAMOS){const p=progress(S,gun,m.key);const b=option(list,open+':'+m.key,m.name,p.text,c[open]===m.key,false,m.b||'#f3f1ec',()=>{if(p.ok)set(open,m.key);else on.changed({...c,preview:m.key,previewGun:gun})});if(!p.ok)b.classList.add('locked')}list.classList.add('two')}
    else if(open==='second'||open==='kit')for(const o of open==='second'?(document.body.classList.contains('smackops')?EXTRAS.second.map(k=>({key:k,name:GUNS[k].name,say:GUNS[k].say||GUNS[k].kind})):SECOND):KIT)option(list,open+':'+o.key,o.name,o.say,(c[open]||(open==='kit'?'none':'pistol'))===o.key,false,null,()=>set(open,o.key));
    else if(open==='scope')for(const o of SCOPES)option(list,'scope:'+o.key,o.name,o.say,c.scope===o.key,false,null,()=>set('scope',o.key));
    else if(open==='lethal'||open==='tac')for(const o of open==='lethal'?LETHAL:TACTICAL)option(list,open+':'+o.key,o.name,o.say,c[open]===o.key,false,null,()=>set(open,o.key));
    else if(open==='melee')for(const[k,o]of[...Object.entries(KNIVES),['none',{name:'Standard tactical knife',say:'The plain one'}]])option(list,'melee:'+k,o.name,o.say,k==='none'?!KNIVES[S.knife]:S.knife===k,false,null,()=>{S.knife=k;change();draw('melee:'+k)});
    else if(open==='mcamo'){for(const m of CAMOS){const p=progress(S,S.knife,m.key),ok=p.ok;option(list,'mcamo:'+m.key,m.name,ok?'':p.text,(S.kcamo[S.knife]||'stock')===m.key,!ok,m.b||'#f3f1ec',()=>{S.kcamo={...S.kcamo,[S.knife]:m.key};change();draw('mcamo:'+m.key)})}list.classList.add('two')}
    else{const n=+open[1];for(const o of PERKS[n])option(list,open+':'+o.key,o.name,o.say,c.perks[n]===o.key,false,null,()=>{c.perks[n]=o.key;change();draw(open+':'+o.key)})}
  }

  function draw(focus){
    const c=cls(),shut=!usable(S,c);menu.innerHTML='';menu.className='ar-menu on cac';
    const head=el('header','',menu);el('h2','',head,title);el('p','',head,on.who+'  |  Level '+levelOf(S.xp).level);
    const lv=levelOf(S.xp);el('i','xpbar',head).appendChild(document.createElement('u')).style.width=(lv.into/lv.need*100)+'%';
    const list=el('nav','classes',menu);
    S.classes.forEach((k,i)=>{const b=btn(list,'cl'+(i===view?' sel':'')+(usable(S,k)?'':' locked'),'class'+i,()=>choose(i));el('em','',b,i+1);el('b','',b,k.name);el('small','',b,usable(S,k)?GUNS[k.gun].name:'Level '+SPECIALIST_LEVEL)});
    const side=el('section','build',menu);
    const name=el('input','name',side);name.value=c.name;name.maxLength=18;name.setAttribute('aria-label','Class name');name.dataset.id='name';
    name.addEventListener('keydown',e=>e.stopPropagation());name.addEventListener('change',()=>{c.name=name.value.trim()||'Class '+(view+1);change();draw('name')});
    const slots=el('div','slots',side);
    row(slots,'gun','Primary',GUNS[c.gun].name);
    row(slots,'att','Attachments',c.att.length?c.att.map(k=>named(ATTACH,k)).join(', '):'None');
    row(slots,'camo','Camo',named(CAMOS,c.camo));
    if(base(c.gun)==='sniper')row(slots,'scope','Scope',named(SCOPES,c.scope));
    row(slots,'second','Secondary',GUNS[c.second||'pistol'].name);if(base(c.second||'pistol')==='pistol')row(slots,'kit','Pistol extra',named(KIT,c.kit));row(slots,'pcamo','Secondary camo',named(CAMOS,c.pcamo));
    const pair=el('div','pair',slots);row(pair,'lethal','Lethal',named(LETHAL,c.lethal));row(pair,'tac','Tactical',named(TACTICAL,c.tac));
    row(slots,'melee','Special melee',KNIVES[S.knife]?.name||'Standard knife');if(KNIVES[S.knife])row(slots,'mcamo','Melee camo',named(CAMOS,S.kcamo[S.knife]||'stock'));
    PERKS.forEach((p,i)=>row(slots,'p'+i,'Perk '+(i+1),named(p,c.perks[i])));
    if(open){const pick=el('section','pick-panel',menu);chooser(pick);btn(pick,'ar-alt done','done',()=>{const was=open;open=null;draw(was)}).textContent='Done'}
    const foot=el('footer','',menu);
    const go=btn(foot,'ar-go'+(shut?' locked':''),'go',()=>{if(!shut){applyClass(S,view);on.deploy(view)}});go.textContent=shut?'Locked until level '+SPECIALIST_LEVEL:on.action;
    if(on.back)btn(foot,'ar-alt','back',on.back).textContent='Back';
    const f=menu.querySelector(`[data-id="${CSS.escape(focus||'go')}"]`)||go;f.focus({preventScroll:true});
  }

  return{
    // o: {title, action, who, changed(cls), deploy(i), back}
    show(state,o){S=state;on=o;title=o.title;view=S.slot;open=null;change();draw('go')},
    // Back out of an open panel first. Returns false when there was nothing to close.
    back(){if(!open||!menu.classList.contains('cac'))return false;const was=open;open=null;draw(was);return true},
    get viewing(){return S?S.classes[view]:null}
  };
}
