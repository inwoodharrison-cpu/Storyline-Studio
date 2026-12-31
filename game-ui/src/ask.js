// Jarvis answers most things at once. When he has to think, the PC works it out and this waits for it.
const pause=ms=>new Promise(r=>setTimeout(r,ms));
export async function answered(j,interim){
  if(!j?.asked)return j;
  interim?.(j.say);
  for(let i=0;i<130;i++){
    await pause(2000);
    try{const r=await fetch('/api/jarvis/answer/'+j.asked,{credentials:'same-origin',cache:'no-store'});if(!r.ok)break;const a=await r.json();if(a.say)return{...j,say:a.say}}catch{/* a dropped connection gets another go */}
  }
  return {...j,say:'I could not work that one out. Your PC may be busy.'};
}
export async function question(text,interim){
  const r=await fetch('/api/jarvis/command',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({text,only_answer:true})}),j=await r.json().catch(()=>({}));
  return (await answered(j,interim)).say||j.error||'I could not reach the studio.';
}
