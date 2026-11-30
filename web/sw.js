// Copyright 2026 PixelBreath contributors. Licensed under the Apache License, Version 2.0.
// Everything under ./app/ is answered by the Python backend in the shell page's web worker, the way the desktop app's
// local server answers it: the pages, /api/..., the user's images. The rest (the shell itself) comes from the network.
// BUILD: __BUILD__
const BASE = new URL('./', self.location.href).pathname;   // e.g. /PixelBreath/
const APP = BASE + 'app/';

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));

async function shell(){
  const all = await self.clients.matchAll({type: 'window', includeUncontrolled: true});
  return all.find(c => c.frameType === 'top-level' && new URL(c.url).pathname.replace(/index\.html$/, '') === BASE);
}

async function forward(request){
  const url = new URL(request.url);
  const req = {method: request.method, path: '/' + url.pathname.slice(APP.length) + url.search, ctype: request.headers.get('Content-Type') || ''};
  if(request.method !== 'GET' && request.method !== 'HEAD') req.body = await request.arrayBuffer();
  const c = await shell();
  if(!c) return new Response('PixelBreath: open ' + BASE + ' first', {status: 503, headers: {'Content-Type': 'text/plain; charset=utf-8'}});
  const ch = new MessageChannel();
  const answer = new Promise(ok => { ch.port1.onmessage = ev => ok(ev.data); });
  c.postMessage({pbRequest: req}, [ch.port2].concat(req.body ? [req.body] : []));
  const r = await answer;
  if(r.status >= 300 && r.status < 400){                  // the server's redirects point at its own root
    const loc = (r.headers || {}).Location || '/';
    return Response.redirect(new URL(loc.startsWith('/') ? APP + loc.slice(1) : loc, url).href, r.status);
  }
  const h = new Headers(r.headers || {});
  h.delete('Content-Length');
  return new Response(r.status === 204 || r.status === 304 ? null : r.body, {status: r.status, headers: h});
}

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if(url.origin !== self.location.origin || !url.pathname.startsWith(APP)) return;
  e.respondWith(forward(e.request));
});
