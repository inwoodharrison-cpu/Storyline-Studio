// What the agents say to each other. Every line is read from the studio's own records; if there is nothing to say, nobody talks.
import * as THREE from 'three';

const short=t=>String(t||'').replace(/^what to do if\s+/i,'').replace(/[.?!]\s.*$/s,'').replace(/[.?!]$/,'').replace(/^./,c=>c.toUpperCase());
const day=v=>new Date(v+'T12:00').toLocaleDateString('en-GB',{weekday:'long',day:'numeric',month:'short'});
const many=(n,one,more=one+'s')=>n+' '+(n===1?one:more);

// Pairs of neighbours on the line, with the handover each of them would really make.
export function topics(d){
  if(!d)return[];
  const live=d.episodes.filter(e=>e.approval!=='rejected'),desk=k=>d.desk?.[k]?.doing,out=[],say=(a,b,first,reply)=>{if(first&&reply)out.push({a,b,key:a+first,lines:[[a,first],[b,reply]]})};
  const idea=(d.bank||[]).slice().sort((x,y)=>(y.mark||0)-(x.mark||0))[0],written=live.filter(e=>!e.writing&&e.scenes?.length),script=written[0];
  const filming=live.find(e=>e.render_job?.status==='running'),job=filming?.render_job,waiting=live.filter(e=>e.station==='approval'),next=live.filter(e=>e.post_day&&!e.posted?.length).sort((x,y)=>x.post_day.localeCompare(y.post_day))[0];
  const ready=live.filter(e=>e.station==='publish'),posted=live.filter(e=>e.posted?.length),seen=posted.map(e=>[e.posted.reduce((n,p)=>n+(p.views||0),0),e]).filter(([n])=>n>0).sort((x,y)=>y[0]-x[0])[0];
  const checked=live.find(e=>!e.writing&&e.checks?.length),queued=written.filter(e=>!e.video&&e.id!==filming?.id);
  say(0,1,idea&&'New idea'+(idea.mark?', marked '+idea.mark:'')+'. '+short(idea.idea)+'.',desk('writer')?'Give me a minute. I’m '+desk('writer').replace(/^./,c=>c.toLowerCase())+'.':many(written.length,'script')+' written so far.');
  say(1,2,script&&'“'+short(script.title)+'” is written.',script&&many(script.scenes.length,'line')+', first one in the '+String(script.scenes[0].place||script.scenes[0].location||'studio').replaceAll('_',' ')+'.');
  say(2,3,checked&&'Can you check “'+short(checked.title)+'”?',checked&&checked.checks.filter(c=>c.passed).length+' of '+checked.checks.length+' checks passed.');
  say(3,4,queued.length?many(queued.length,'script')+' ready to film.':null,filming?'I’m on video '+filming.id+(job.frames_total?', '+Math.round((job.frames_rendered||0)/job.frames_total*100)+'% done':'')+'.':'The camera is free.');
  say(4,5,waiting.length?many(waiting.length,'video')+' waiting to be watched.':null,next?'Next post is '+day(next.post_day)+'.':'No posting days picked yet.');
  say(5,6,next&&'“'+short(next.title)+'” goes out '+day(next.post_day)+'.',ready.length?many(ready.length,'video')+' approved and ready.':'I’ll need it approved first.');
  say(6,7,posted.length?many(posted.length,'video')+' posted.':null,seen?'Best so far: '+seen[0].toLocaleString('en-GB')+' views.':'No views added yet.');
  return out;
}

// A speech bubble that always faces you.
export function createBubble(scene,color){
  const W=640,H=250,c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d'),t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;
  const s=new THREE.Sprite(new THREE.SpriteMaterial({map:t,transparent:true,depthTest:false,toneMapped:false}));s.center.set(.5,0);s.renderOrder=20;s.visible=false;scene.add(s);let said='',size=0;
  const write=text=>{if(text===said)return;said=text;g.clearRect(0,0,W,H);g.font="600 42px 'Mona Sans Variable', sans-serif";g.textAlign='center';
    const rows=[];let row='';for(const w of text.split(' ')){const n=row?row+' '+w:w;if(g.measureText(n).width>W-90&&row){rows.push(row);row=w}else row=n}rows.push(row);if(rows.length>3){rows.length=3;rows[2]=rows[2].replace(/\W*$/,'…')}
    const w=Math.min(W-8,Math.max(...rows.map(r=>g.measureText(r).width))+76),h=rows.length*50+40,x=(W-w)/2,y=H-28-h;
    g.fillStyle='#f7f9ff';g.beginPath();g.roundRect(x,y,w,h,34);g.fill();g.beginPath();g.moveTo(W/2-20,H-32);g.lineTo(W/2+20,H-32);g.lineTo(W/2,H-2);g.fill();g.fillStyle=color;g.beginPath();g.roundRect(x+26,y+h-13,w-52,6,3);g.fill();
    g.fillStyle='#141b3c';rows.forEach((r,i)=>g.fillText(r,W/2,y+58+i*50));t.needsUpdate=true};
  return{show(text,x,y,z,dt,far){const on=!!text;if(on)write(text);size+=((on?1:0)-size)*Math.min(1,dt*10||1);s.visible=size>.03;if(s.visible){const k=size*(far?2.2:1);s.scale.set(1.75*k,1.75*k*H/W,1);if(on)s.position.set(x,y,z)}},dispose(){t.dispose();s.material.dispose()}};
}
