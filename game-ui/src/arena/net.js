// Smack Ops multiplayer: one socket to the relay. The host's browser runs the match, everyone else follows it.
export function createNet(got){
  let ws=null;
  const net={role:null,code:'',
    open(){return new Promise((ok,no)=>{if(ws?.readyState===1)return ok();
      const s=new WebSocket((location.protocol==='https:'?'wss':'ws')+'://'+location.host+'/ws/smack');ws=s;
      s.onopen=()=>ok();s.onerror=()=>no(Error('Could not reach the game server'));
      s.onmessage=e=>{if(ws!==s)return;let m;try{m=JSON.parse(e.data)}catch{return}if(m.t==='hosted'){net.role='host';net.code=m.code}if(m.t==='joined'){net.role='guest';net.code=m.code}got(m)};
      s.onclose=()=>{if(ws!==s)return;const was=net.role;ws=null;net.role=null;net.code='';no(Error('Could not reach the game server'));if(was)got({t:'closed'})}})},
    send(m){if(ws?.readyState===1&&ws.bufferedAmount<200000)ws.send(JSON.stringify(m))},
    d(d,to){net.send(to==null?{t:'d',d}:{t:'d',d,to})},
    leave(){const s=ws;ws=null;net.role=null;net.code='';s?.close()}};
  return net;
}
