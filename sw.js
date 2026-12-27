// Offline support. The page itself is fetched fresh when there is a connection, so updates
// arrive on the next launch; the saved copy is used offline or when the network is slow.
const CACHE='harmonium-v1';
const SHELL=['./','manifest.webmanifest','icons/icon-180.png','icons/icon-192.png','icons/icon-512.png'];
const FONTS=['https://fonts.googleapis.com','https://fonts.gstatic.com'];

self.addEventListener('install',e=>e.waitUntil(
  caches.open(CACHE).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting())));

// Other projects can share this origin, so clear only this app's old caches.
self.addEventListener('activate',e=>e.waitUntil(
  caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('harmonium-')&&k!==CACHE).map(k=>caches.delete(k))))
    .then(()=>self.clients.claim())));

self.addEventListener('fetch',e=>{
  const {request:q}=e,url=new URL(q.url);
  if(q.method!=='GET')return;
  if(FONTS.includes(url.origin)){                    // lettering: saved copy first
    e.respondWith(caches.open(CACHE).then(async c=>{
      const hit=await c.match(q);if(hit)return hit;
      const r=await fetch(q);if(r.ok||r.type==='opaque')c.put(q,r.clone());
      return r}));
    return;
  }
  if(!q.url.startsWith(self.registration.scope))return;
  if(q.headers.has('range'))return;                  // video comes in parts, which cannot be stored
  const key=q.mode==='navigate'?'./':q;
  const fresh=fetch(q).then(async r=>{if(r.ok)await(await caches.open(CACHE)).put(key,r.clone());return r});
  e.waitUntil(fresh.catch(()=>{}));
  e.respondWith((async()=>{
    const slow=new Promise(r=>setTimeout(r,3000));
    const first=await Promise.race([fresh.catch(()=>null),slow]);
    return first||await caches.match(key)||fresh})());
});
