/* Copyright 2026 PixelBreath contributors. Licensed under the Apache License, Version 2.0.
   Chinese / English. The pages are written in Chinese; in English every piece of text is looked up in the dictionary
   (lang_en.js, loaded before this file):
     * exact entries:   "保存": "Save"
     * pattern entries: "“{0}”：加上了 {1} 个像素": "“{0}”: added {1} pixels"  ({n} = any text, put back in the translation)
   Text nodes and the title / placeholder / aria-label / data-tip attributes are translated as they appear (a
   MutationObserver), so status lines, dialogs and lists built later need no code of their own. The Chinese original
   of every node is remembered, so switching back needs no reload either.
   For text that never reaches the page (canvas, string comparisons, file names): PB.t('中文', a, b).
   In English, text with Chinese characters that has no entry is collected in PB.missing (and logged once). */
(function(){
'use strict';
const KEY = 'pb_lang';
const DICT = window.PB_EN || {};
const HAN = /[㐀-鿿]/;
let lang = 'zh';
try{ lang = localStorage.getItem(KEY) || ''; }catch(e){}
if(lang !== 'zh' && lang !== 'en') lang = /^zh\b/i.test(navigator.language || '') ? 'zh' : 'en';

const exact = new Map(), patterns = [], back = new Map();      // back: English -> Chinese, for attributes moved by other code
for(const [zh, en] of Object.entries(DICT)){
  if(/\{\d+\}/.test(zh)){
    const re = new RegExp('^' + zh.replace(/[.*+?^$()|[\]\\]/g, '\\$&').replace(/\\?\{(\d+)\\?\}/g, '(?<g$1>[\\s\\S]*?)') + '$');
    patterns.push([re, en]);
  } else { exact.set(zh, en); if(en !== zh && !HAN.test(en) && !back.has(en)) back.set(en, zh); }
}
patterns.sort((a, b)=>b[0].source.length - a[0].source.length);    // the most specific pattern first

const missing = new Set();
function find(core, depth){                            // English for one trimmed string, or undefined
  let en = exact.get(core);
  if(en !== undefined || depth > 2) return en;
  for(const [re, out] of patterns){
    const m = re.exec(core);
    if(m) return out.replace(/\{(\d+)\}/g, (_, i)=>{                // a filled-in value (a name, an error message) is translated too
      const v = m.groups['g' + i] || '', t = v.trim();
      const w = t && HAN.test(t) ? find(t, depth + 1) : undefined;
      return w !== undefined ? v.replace(t, w) : v; });
  }
  return undefined;
}
function lookup(s){
  const core = s.trim(); if(!core || !HAN.test(core)) return null;
  const en = find(core, 0);
  if(en === undefined){ if(!missing.has(core)){ missing.add(core); if(missing.size <= 50) console.debug('[i18n] no English for:', core); } return null; }
  const lead = s.match(/^\s*/)[0], tail = s.match(/\s*$/)[0];
  return lead + en + tail;
}
function t(zh, ...args){
  let s = zh;
  if(lang === 'en'){ const en = exact.get(zh); if(en !== undefined) s = en; else { const v = lookup(zh); if(v !== null) s = v; } }
  return args.length ? s.replace(/\{(\d+)\}/g, (_, i)=>args[i] ?? '') : s;
}

/* ---- the page ---- */
const ATTRS = ['title', 'placeholder', 'aria-label', 'data-tip', 'alt'];
const origText = new WeakMap(), origAttr = new WeakMap();
const SKIP = new Set(['SCRIPT', 'STYLE', 'TEXTAREA', 'CODE', 'PRE']);
let busy = false;
function skip(el){ for(let e = el; e; e = e.parentElement){ if(SKIP.has(e.tagName) || (e.hasAttribute && e.hasAttribute('data-noi18n'))) return true; } return false; }
function doText(n){
  if(skip(n.parentElement)) return;
  const cur = n.nodeValue;
  if(lang === 'en'){
    const o = origText.get(n);
    if(o && o.en === cur) return;                                 // already ours
    const en = lookup(cur);
    if(en !== null && en !== cur){ origText.set(n, {zh: cur, en}); n.nodeValue = en; }
  } else {
    const o = origText.get(n);
    if(o && o.en === cur && o.zh !== cur) n.nodeValue = o.zh;
    origText.delete(n);
  }
}
/* Never write a value that is already there: even an unchanged value makes a new mutation record, and the observer
   would answer it forever. */
function doAttrs(el){
  if(skip(el)) return;
  let m = origAttr.get(el);
  for(const a of ATTRS){
    if(!el.hasAttribute(a)) continue;
    const cur = el.getAttribute(a);
    let o = m && m[a];
    if(!o && m && a === 'data-tip' && m.title && m.title.en === cur) o = m[a] = m.title;   // the tooltip code moved our title here
    if(lang === 'en'){
      if(o && o.en === cur) continue;
      const en = lookup(cur);
      if(en !== null && en !== cur){ if(!m){ m = {}; origAttr.set(el, m); } m[a] = {zh: cur, en}; el.setAttribute(a, en); }
    } else if(o){ if(o.en === cur && o.zh !== cur) el.setAttribute(a, o.zh); delete m[a]; }
    else { const z = back.get(cur); if(z !== undefined && z !== cur) el.setAttribute(a, z); }   // e.g. a title the tooltip code moved to data-tip
  }
}
function walk(root){
  if(!root) return;
  if(root.nodeType === 3){ doText(root); return; }
  if(root.nodeType !== 1 && root.nodeType !== 9 && root.nodeType !== 11) return;
  if(root.nodeType === 1){ if(SKIP.has(root.tagName)) return; doAttrs(root); }
  const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
  for(let n = tw.nextNode(); n; n = tw.nextNode()){ if(n.nodeType === 3) doText(n); else doAttrs(n); }
}
let titleZh = null;
function apply(){
  busy = true;
  document.documentElement.lang = lang === 'en' ? 'en' : 'zh-CN';
  if(titleZh === null) titleZh = document.title;
  document.title = lang === 'en' ? (lookup(titleZh) || titleZh) : titleZh;
  walk(document.body);
  document.querySelectorAll('[data-lang-toggle]').forEach(b=>{ b.textContent = lang === 'en' ? '中文' : 'EN'; b.title = lang === 'en' ? '切换到中文' : 'Switch to English'; });
  busy = false;
}
let burst = 0, burstReset = 0;                         // safety net: never answer our own changes without end
const obs = new MutationObserver(list=>{
  if(busy) return;
  if(++burst > 300){ if(burst === 301) console.warn('[i18n] stopped a translation loop'); return; }
  if(!burstReset) burstReset = setTimeout(()=>{ burst = 0; burstReset = 0; }, 0);   // a loop never lets this timer run
  busy = true;
  for(const m of list){
    if(m.type === 'characterData') doText(m.target);
    else if(m.type === 'attributes') doAttrs(m.target);
    else m.addedNodes.forEach(walk);
  }
  busy = false;
});
function start(){
  apply();
  obs.observe(document.body, {subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS});
  document.addEventListener('click', e=>{ if(e.target.closest('[data-lang-toggle]')) setLang(lang === 'en' ? 'zh' : 'en'); });
}
function setLang(l){
  if(l === lang) return; lang = l;
  try{ localStorage.setItem(KEY, l); }catch(e){}
  apply();
  window.dispatchEvent(new CustomEvent('pb-lang', {detail: l}));
}
window.PB = {get lang(){ return lang; }, t, setLang, missing, translate: walk};
if(document.body) start(); else document.addEventListener('DOMContentLoaded', start);
})();
