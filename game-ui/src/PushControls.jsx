import React,{useEffect,useRef,useState} from 'react';
import {Bell,Check} from 'lucide-react';

const supported=()=>window.isSecureContext&&'Notification'in window&&'serviceWorker'in navigator&&'PushManager'in window;
async function request(path,body){
  const r=await fetch('/api/push/'+path,{credentials:'same-origin',cache:'no-store',...(body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})});
  const j=await r.json().catch(()=>null);
  if(!r.ok||!j)throw Error(j?.error||j?.detail||'Notification request failed.');
  return j;
}
function decode(s){const raw=atob(s.replace(/-/g,'+').replace(/_/g,'/')+'='.repeat((4-s.length%4)%4));return Uint8Array.from(raw,c=>c.charCodeAt(0))}
const scope='/game',script='/storyline-push.js';
export default function PushControls({live}){
  const [status,setStatus]=useState(null),[busy,setBusy]=useState(false),[notice,setNotice]=useState(''),sub=useRef(null),mounted=useRef(false),running=useRef(false);
  const check=async()=>{
    if(!supported()||!live)return;
    try{
      const reg=await navigator.serviceWorker.getRegistration(scope);
      // Do not register or request permission until the owner presses enable.
      const current=await reg?.pushManager.getSubscription();
      sub.current=current||null;
      const state=current?await request('status',{endpoint:current.endpoint}):{subscribed:false,state:'disabled'};
      if(mounted.current)setStatus(state);
    }catch(e){if(mounted.current)setNotice(e.message)}
  };
  useEffect(()=>{mounted.current=true;check();return()=>{mounted.current=false}},[live]);
  const run=async fn=>{if(running.current||!live)return;running.current=true;setBusy(true);setNotice('');try{await fn()}catch(e){if(mounted.current)setNotice(e.message||'Notification setup failed.')}finally{running.current=false;if(mounted.current)setBusy(false)}};
  const enable=()=>run(async()=>{
    // Safari needs this direct user gesture. Never prompt on load.
    const permission=await Notification.requestPermission();
    if(permission!=='granted')throw Error('Notification permission was not granted. You can change it in device settings.');
    const {public_key:key}=await request('key');
    const registration=await navigator.serviceWorker.register(script,{scope});
    if(registration.installing){await new Promise((resolve,reject)=>{const w=registration.installing;let t=setTimeout(()=>reject(Error('Notification worker did not activate. Try again.')),10000);const done=()=>{if(w.state==='activated'||w.state==='redundant'){clearTimeout(t);w.state==='activated'?resolve():reject(Error('Notification worker stopped.'))}};w.addEventListener('statechange',done);done()})}
    let current=await registration.pushManager.getSubscription();
    if(current){const old=current.options?.applicationServerKey;if(old&&btoa(String.fromCharCode(...new Uint8Array(old))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'')!==key){await request('unsubscribe',{endpoint:current.endpoint});await current.unsubscribe();current=null}}
    if(!current)current=await registration.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:decode(key)});
    sub.current=current;
    const s=await request('subscribe',current.toJSON());
    if(mounted.current){setStatus(s);setNotice('Notifications enabled for this device. Send a test to confirm delivery.')}
  });
  const disable=()=>run(async()=>{
    const current=sub.current;
    if(current){await request('unsubscribe',{endpoint:current.endpoint});await current.unsubscribe()}
    sub.current=null;if(mounted.current){setStatus({subscribed:false,state:'disabled'});setNotice('Notifications disabled on this device.')}
  });
  const test=()=>run(async()=>{
    const current=sub.current;if(!current)throw Error('Enable notifications first.');
    const r=await request('test',{endpoint:current.endpoint});
    if(mounted.current)setNotice(r.state==='accepted'?'Push service accepted the test. Check your phone’s notifications.':r.state==='expired'?'This device subscription expired. Enable again.':'Push service did not accept the test. Check settings and try again.');
    await check();
  });
  return <div className="production-alerts"><h3>Phone notifications</h3>
    {!supported()?<p className="hint">Add Storyline to your phone's Home Screen and open the installed app to enable push, on supported browsers.</p>:<>
      <p className="hint">Optional private alerts for finished videos and daily goals. No public posts. This device only.</p>
      <div className="row"><button className="btn outline" onClick={status?.subscribed?disable:enable} disabled={!live||busy}>{status?.subscribed?<Check size={15}/>:<Bell size={15}/>} {busy?'Working…':status?.subscribed?'Disable notifications':'Enable notifications'}</button>{status?.subscribed&&<button className="btn outline" onClick={test} disabled={!live||busy}>Send test</button>}</div>
      {status?.subscribed&&<small>Device registered · {status.state==='accepted'?'last push accepted':status.state==='retry_pending'?'retry pending':status.state==='blocked'?'provider blocked, disable and enable again':'awaiting first alert'}</small>}
    </>}
    {notice&&<p role="status" className="hint">{notice}</p>}
  </div>;
}
