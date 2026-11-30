// Copyright 2026 PixelBreath contributors. Licensed under the Apache License, Version 2.0.
// The app's Python backend, running in a web worker with Pyodide. Requests come from the shell page (index.html),
// each with a MessagePort to answer on; the work is kept in IndexedDB (mounted at /work).
/* global loadPyodide */
const P = new URL(self.location.href).searchParams;
const PYODIDE = new URL(P.get('pyodide'), self.location.href).href;    // "pyodide/" -> the site's own copy
const BUNDLE = P.get('bundle');
const DATA = '/work';

const say = (type, extra) => self.postMessage(Object.assign({type}, extra));
let py, host, syncing = Promise.resolve(), dirty = false;

function syncOut(){                                     // write changed files to IndexedDB, one sync at a time
  dirty = true;
  syncing = syncing.then(() => new Promise(ok => {
    if(!dirty) return ok();
    dirty = false;
    py.FS.syncfs(false, err => { if(err) say('warn', {msg: 'save to browser storage failed: ' + err}); ok(); });
  }));
  return syncing;
}

const ready = (async () => {
  say('progress', {step: 'runtime'});
  importScripts(PYODIDE + 'pyodide.js');
  py = await loadPyodide({indexURL: PYODIDE, env: {PIXELBREATH_DATA: DATA, PIXELBREATH_THREADS: '1', HOME: '/home/pyodide'}});
  say('progress', {step: 'packages'});
  await py.loadPackage(['numpy', 'pillow']);
  say('progress', {step: 'app'});
  const zip = await (await fetch(BUNDLE)).arrayBuffer();
  py.FS.mkdirTree('/app');
  py.unpackArchive(zip, 'zip', {extractDir: '/app'});
  py.FS.mkdirTree(DATA);
  py.FS.mount(py.FS.filesystems.IDBFS, {}, DATA);
  await new Promise((ok, bad) => py.FS.syncfs(true, err => err ? bad(err) : ok()));
  say('progress', {step: 'start'});
  py.runPython("import sys; sys.path.insert(0, '/app/web')");
  host = py.pyimport('webhost');
  const version = host.start();
  await syncOut();                                      // the sample characters, on the first visit
  say('ready', {version});
})().catch(e => { say('fatal', {msg: String(e && e.stack || e)}); throw e; });

self.onmessage = async ev => {
  const {req} = ev.data, port = ev.ports[0];
  try {
    await ready;
    const r = host.handle(req.method, req.path, req.ctype || '', req.body ? new Uint8Array(req.body) : null);
    const [status, headers, body, downloads, wrote] = r.toJs({dict_converter: Object.fromEntries});
    r.destroy();
    const buf = body.slice().buffer;
    const dls = downloads.map(([name, bytes]) => ({name, bytes: bytes.slice().buffer}));
    if(wrote) await syncOut();
    port.postMessage({status, headers, body: buf}, [buf]);
    if(dls.length) say('download', {files: dls});
  } catch(e) {
    const msg = new TextEncoder().encode(JSON.stringify({error: String(e && e.message || e)})).buffer;
    port.postMessage({status: 500, headers: {'Content-Type': 'application/json'}, body: msg}, [msg]);
  }
};
