/* Storyline's opt-in notifications only. No fetch interception, cache, tracking or posting. */
self.addEventListener('push',event=>{
  let p={};try{p=event.data?.json()||{}}catch{}
  const body=typeof p.body==='string'?p.body.slice(0,160):'Your studio has an update.';
  const tag=typeof p.tag==='string'&&/^storyline-[a-z0-9]+$/.test(p.tag)?p.tag:'storyline-update';
  event.waitUntil(self.registration.showNotification('Storyline',{body,tag,icon:'/icon-192.png',badge:'/icon-48.png',data:{url:'/game#world-story'}}));
});
self.addEventListener('notificationclick',event=>{
  event.notification.close();
  event.waitUntil((async()=>{
    const clients=await self.clients.matchAll({type:'window',includeUncontrolled:true});
    const app=clients.find(c=>{try{return new URL(c.url).pathname==='/game'}catch{return false}});
    if(app){await app.navigate('/game#world-story');return app.focus()}
    return self.clients.openWindow('/game#world-story');
  })());
});
