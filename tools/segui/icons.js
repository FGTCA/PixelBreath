/* Copyright 2026 PixelBreath contributors. Licensed under the Apache License, Version 2.0.
   PixelBreath pixel icons: 12x12 bitmaps drawn with rects ('#' = ink, 'o' = half ink), the pixel-cat logo, and the small
   helpers every page shares (icons in [data-i] elements, the amber fill of range sliders). */
(function(){
const I = {
wand:  ["..........o.", ".........o#o", "...o......o.", "..o#o...#...", "...o...###..", "......###...", ".....###....", "....###.....", "...###......", "..###.......", ".###........", ".##........."],
smartwand: ["......#.....", ".....###..o.", "......#..o#o", "..o.......o.", ".o#o....#...", "..o....###..", "......###...", ".....###....", "....###.....", "...###......", "..###.......", ".##........."],
addpx: [".........#..", ".........#..", ".......#####", ".........#..", "##..##...#..", "##..##......", "..##..##....", "..##..##....", "##..##......", "##..##......", "..##..##....", "..##..##...."],
subpx: ["............", "............", ".......#####", "............", "##..##......", "##..##......", "..##..##....", "..##..##....", "##..##......", "##..##......", "..##..##....", "..##..##...."],
pose:  ["....##......", "....##......", "............", "...####...#.", "..#.##.#.#..", ".#..##..#...", "....##......", "....##......", "...#..#.....", "..#....#....", ".#......#...", "............"],
key:   ["............", ".....##.....", "....####....", "...######...", "..########..", ".##########.", ".##########.", "..########..", "...######...", "....####....", ".....##.....", "............"],
turn:  ["....####....", "..##....##..", ".#........#.", ".#.........#", "#..........#", "#..........#", "#.....##...#", "#....####...", ".#..######..", ".#..........", "..##........", "....####...."],
bone:  ["............", ".##.........", "####........", ".###........", "...##.......", "....##......", ".....##.....", "......##....", ".......##.#.", "........###.", ".......####.", "............"],
breath:["............", ".....##.....", "....####....", "...######...", "............", "##.##.##.##.", "............", "............", "...######...", "....####....", ".....##.....", "............"],
wind:  ["............", ".......##...", "......#..#..", ".........#..", "#########...", "............", "##########..", "..........#.", "......#..#..", ".......##...", "............", "#####......."],
undo:  ["............", "...#........", "..##........", ".#######....", "..##....#...", "...#.....#..", ".........#..", ".........#..", "........#...", "....####....", "............", "............"],
redo:  ["............", "........#...", "........##..", "....#######.", "...#....##..", "..#.....#...", "..#.........", "..#.........", "...#........", "....####....", "............", "............"],
pencil:[".........##.", "........#oo#", ".......#oo#.", "......#oo#..", ".....#oo#...", "....#oo#....", "...#oo#.....", "..#oo#......", ".#.##.......", ".##.........", "###.........", "............"],
erase: ["............", "......####..", ".....#oo###.", "....#oo####.", "...#oo####..", "..#oo####...", ".#oo####....", ".#oo###.....", "..#oo#......", "...##.......", ".#########..", "............"],
line:  ["..........##", ".........###", "........###.", ".......###..", "......###...", ".....###....", "....###.....", "...###......", "..###.......", ".###........", "###.........", "##.........."],
rect:  ["............", "############", "#..........#", "#..........#", "#..........#", "#..........#", "#..........#", "#..........#", "#..........#", "#..........#", "############", "............"],
mirror:[".....##.....", "#....##....#", "##...##...##", "#o#..##..#o#", "#oo#.##.#oo#", "#ooo###.ooo#", "#oo#.##.#oo#", "#o#..##..#o#", "##...##...##", "#....##....#", ".....##.....", ".....##....."],
pick:  [".........##.", "........####", ".......#####", "......####..", ".....#.##...", "....#.#.....", "...#.#......", "..#.#.......", ".#.#........", ".##.........", "#...........", "............"],
move:  [".....##.....", "....####....", ".....##.....", ".....##.....", ".#...##...#.", "############", "############", ".#...##...#.", ".....##.....", ".....##.....", "....####....", ".....##....."],
warp:  ["###......###", "#.###...##.#", "###..###.###", ".#........#.", ".#........#.", "..#......#..", "..#......#..", ".#........#.", "###......###", "#.########.#", "###......###", "............"],
select:["##.##.##.##.", "#..........#", "............", "#..........#", "#..........#", "............", "#..........#", "#..........#", "............", "#..........#", ".##.##.##.##", "............"],
sound: ["............", "....#.......", "...##...#...", "..###.#..#..", "#####..#.#..", "#####..#..#.", "#####..#..#.", "#####..#.#..", "..###.#..#..", "...##...#...", "....#.......", "............"],
mute:  ["............", "....#.......", "...##.......", "..###.#...#.", "#####..#.#..", "#####...#...", "#####..#.#..", "#####.#...#.", "..###.......", "...##.......", "....#.......", "............"],
keys:  ["............", "............", "############", "#..........#", "#.#.#.#.#..#", "#..........#", "#.#.#.#.#..#", "#..........#", "#..######..#", "#..........#", "############", "............"],
fill:  ["...##.......", "..#..#......", "..#.#####...", ".#.#....##..", "#.#......##.", "#.#.......#o", ".#.......#oo", "..#.....#.oo", "...#...#..o.", "....#.#.....", ".....#......", "............"],
body:  ["....####....", "....####....", "....####....", ".....##.....", "..########..", ".#.######.#.", ".#.######.#.", "...######...", "...##..##...", "...##..##...", "...##..##...", "............"],
help:  ["....####....", "...##..##...", "..##....##..", "........##..", ".......##...", "......##....", ".....##.....", ".....##.....", "............", ".....##.....", ".....##.....", "............"],
save:  ["#########...", "#.o.o.o.##..", "#.o.o.o.#.#.", "#.ooooo.#..#", "#..........#", "#..........#", "#.########.#", "#.#......#.#", "#.#......#.#", "#.#......#.#", "############", "............"],
export:[".....##.....", ".....##.....", ".....##.....", ".....##.....", "..########..", "...######...", "....####....", ".....##.....", "............", "#..........#", "#..........#", "############"],
import:[".....##.....", "....####....", "...######...", "..########..", ".....##.....", ".....##.....", ".....##.....", ".....##.....", "............", "#..........#", "#..........#", "############"],
grid:  ["#..#..#..#..", "############", "#..#..#..#..", "#..#..#..#..", "############", "#..#..#..#..", "#..#..#..#..", "############", "#..#..#..#..", "#..#..#..#..", "############", "#..#..#..#.."],
spark: [".....#......", ".....#......", "....###.....", "#.#######.#.", "....###.....", ".....#......", ".....#....#.", "..........#.", ".........###", "..........#.", "..........#.", "............"],
chev:  ["............", "............", "............", "............", "..#......#..", "...#....#...", "....#..#....", ".....##.....", "............", "............", "............", "............"],
chevr: ["............", "............", "....#.......", ".....#......", "......#.....", ".......#....", "......#.....", ".....#......", "....#.......", "............", "............", "............"],
chevu: ["............", "............", "............", "............", ".....##.....", "....#..#....", "...#....#...", "..#......#..", "............", "............", "............", "............"],
plus:  ["............", ".....##.....", ".....##.....", ".....##.....", ".....##.....", ".##########.", ".##########.", ".....##.....", ".....##.....", ".....##.....", ".....##.....", "............"],
minus: ["............", "............", "............", "............", "............", ".##########.", ".##########.", "............", "............", "............", "............", "............"],
prev:  ["............", ".##......#..", ".##.....##..", ".##....###..", ".##...####..", ".##..#####..", ".##..#####..", ".##...####..", ".##....###..", ".##.....##..", ".##......#..", "............"],
next:  ["............", "..#......##.", "..##.....##.", "..###....##.", "..####...##.", "..#####..##.", "..#####..##.", "..####...##.", "..###....##.", "..##.....##.", "..#......##.", "............"],
play:  ["..#.........", "..##........", "..###.......", "..####......", "..#####.....", "..######....", "..######....", "..#####.....", "..####......", "..###.......", "..##........", "..#........."],
pause: ["............", "..###..###..", "..###..###..", "..###..###..", "..###..###..", "..###..###..", "..###..###..", "..###..###..", "..###..###..", "..###..###..", "..###..###..", "............"],
onion: ["oooooo......", "o....o......", "o..######...", "o..#.o..#...", "o..#.o..#...", "ooo#oo..#...", "...#....#...", "...######...", "............", "............", "............", "............"],
eye:   ["............", "............", "...######...", "..#......#..", ".#...##...#.", "#...####...#", "#...####...#", ".#...##...#.", "..#......#..", "...######...", "............", "............"],
checker:["######......", "######......", "######......", "######......", "######......", "######......", "......######", "......######", "......######", "......######", "......######", "......######"],
trash: ["....####....", "############", ".#........#.", ".#.#.##.#.#.", ".#.#.##.#.#.", ".#.#.##.#.#.", ".#.#.##.#.#.", ".#.#.##.#.#.", ".#........#.", "..########..", "............", "............"],
folder:["............", "####........", "#...#.......", "#....######.", "#..........#", "#..........#", "#..........#", "#..........#", "#..........#", "############", "............", "............"],
home:  [".....##.....", "....####....", "...######...", "..########..", ".##########.", "..#......#..", "..#..##..#..", "..#..##..#..", "..#..##..#..", "..########..", "............", "............"],
refresh:["...######...", "..#......##.", ".#.......###", "#.......####", "#...........", "#...........", "...........#", "...........#", "####.......#", "###.......#.", ".##......#..", "...######..."],
menu:  ["............", "............", "############", "............", "............", "############", "............", "............", "############", "............", "............", "............"],
close: ["............", ".##......##.", "..##....##..", "...##..##...", "....####....", ".....##.....", "....####....", "...##..##...", "..##....##..", ".##......##.", "............", "............"],
image: ["############", "#..........#", "#.......##.#", "#.......##.#", "#..........#", "#...#......#", "#..###...#.#", "#.#####.####", "############", "............", "............", "............"],
dots:  ["............", "............", "............", "............", "............", ".##..##..##.", ".##..##..##.", "............", "............", "............", "............", "............"],
up:    [".....##.....", "....####....", "...######...", "..##.##.##..", ".....##.....", ".....##.....", ".....##.....", ".....##.....", ".....##.....", ".....##.....", "............", "............"],
down:  ["............", "............", ".....##.....", ".....##.....", ".....##.....", ".....##.....", ".....##.....", ".....##.....", "..##.##.##..", "...######...", "....####....", ".....##....."],
style: ["............", "....#.......", "...###......", "....#....#..", "........###.", ".........#..", "..#.........", ".###........", "..#.....#...", ".......###..", "........#...", "............"],
gear:  [".....##.....", "..#.####.#..", ".##########.", "..###..###..", ".###....###.", "####....####", "####....####", ".###....###.", "..###..###..", ".##########.", "..#.####.#..", ".....##....."],
};
function svgOf(rows){
  let s = '';
  rows.forEach((r, y)=>{ let x = 0; while(x < r.length){ const c = r[x]; if(c === '.'){ x++; continue; } let e = x; while(e < r.length && r[e] === c) e++;
    s += `<rect x="${x}" y="${y}" width="${e - x}" height="1"${c === 'o' ? ' opacity=".45"' : ''}/>`; x = e; } });
  return s;
}
/* icon('wand') -> '<svg ...>'; cls 'x2' = 24px */
function icon(name, cls){ return `<svg class="i${cls ? ' ' + cls : ''}" viewBox="0 0 12 12" aria-hidden="true">${svgOf(I[name] || I.help)}</svg>`; }
/* the logo: a 12x12 amber pixel cat */
const LOGO = [".a........a.", ".aa......aa.", ".awa....awa.", ".aaaaaaaaaa.", "aaaaaaaaaaaa", "aaddaaaaddaa", "aaddaaaaddaa", "aaaaannaaaaa", "awaaaaaaaawa", ".aaaaaaaaaa.", "..aaaaaaaa..", "............"];
const LC = {a:'#ffb547', w:'#ffe1a8', d:'#1b1206', n:'#c4652a'};
function logo(){ return '<svg viewBox="0 0 12 12" aria-hidden="true">' + LOGO.map((r, y)=>[...r].map((c, x)=>LC[c] ? `<rect x="${x}" y="${y}" width="1" height="1" fill="${LC[c]}"/>` : '').join('')).join('') + '</svg>'; }
/* <i data-i="wand"></i> / <i data-i="wand" data-x2></i> / <span data-logo></span> become icons */
function hydrate(root){
  (root || document).querySelectorAll('[data-i]').forEach(el=>{ if(el.dataset.done === el.dataset.i) return; el.dataset.done = el.dataset.i;
    el.outerHTML = icon(el.dataset.i, el.hasAttribute('data-x2') ? 'x2' : ''); });
  (root || document).querySelectorAll('[data-logo]').forEach(el=>{ el.outerHTML = logo(); });
}
/* range sliders: the amber part of the track follows the value */
function rangeFill(el){ const mn = +el.min || 0, mx = el.max === '' ? 100 : +el.max, v = +el.value; el.style.setProperty('--v', (mx > mn ? (v - mn) / (mx - mn) * 100 : 0) + '%'); }
function ranges(root){ (root || document).querySelectorAll('input[type=range]').forEach(rangeFill); }
addEventListener('input', e=>{ if(e.target.type === 'range') rangeFill(e.target); }, true);
const mo = new MutationObserver(ms=>{ for(const m of ms) for(const n of m.addedNodes) if(n.nodeType === 1){
  if(n.matches && n.matches('input[type=range]')) rangeFill(n); else if(n.querySelector && (n.querySelector('input[type=range]') || n.querySelector('[data-i]'))){ ranges(n); hydrate(n); } } });
function boot(){ hydrate(); ranges(); mo.observe(document.body, {childList:true, subtree:true});
  setInterval(()=>ranges(), 400); }                    // values set from code (el.value = x) fire no event: catch up
if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
/* value set from code (el.value = x) does not fire 'input': pages call PXI.ranges() after such changes */

/* ---------- hover tips ----------
   Every title="…" becomes a quick pixel tooltip instead of the slow native one. "魔棒（W）：点一下…" is shown as
   a bold name + key chip + the explanation. Moving from one control to the next shows the next tip at once. */
let tipEl = null, tipFor = null, tipTimer = 0, tipLastHide = 0;
const KEYLIKE = /^(按住\s*)?(Ctrl|Shift|Alt|Space|空格|Esc|Delete|[A-Za-z0-9,.\/\[\]+\-←→↑↓?])([\s+\/、或]*(Ctrl|Shift|Alt|Space|空格|Esc|Delete|[A-Za-z0-9,.\/\[\]+\-←→↑↓?]))*$/;
function esc(s){ return String(s).replace(/[&<>"]/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }
function tipHTML(t, label){
  let head = '', body = t; const m = t.match(/^([^：:]{1,26})[：:]\s*([\s\S]+)$/);
  if(m){ head = m[1]; body = m[2]; } else if(t.length <= 22){ head = t; body = ''; }
  else if(label){ head = label; }                       // a long plain tip: the control's own label is the heading
  let key = ''; const k = head.match(/^(.*?)\s*[（(]([^（）()]+)[）)]$/);           // 名称（W） / Name (W)
  if(k && KEYLIKE.test(k[2].trim())){ head = k[1]; key = k[2].trim(); }
  else if(!head){ const kb = body.match(/^(.*?)\s*[（(]([^（）()]+)[）)]$/); if(kb && KEYLIKE.test(kb[2].trim())){ body = kb[1]; key = kb[2].trim(); } }
  const keys = key ? key.split(/\s*\/\s*/).map(x=>`<kbd>${esc(x)}</kbd>`).join('') : '';
  return (head || keys ? `<div class="tth"><b>${esc(head)}</b>${keys}</div>` : '') + (body ? `<div class="ttb">${esc(body)}</div>` : '');
}
function tipTarget(el){
  while(el && el !== document.body && el.nodeType === 1){
    if(el.hasAttribute('title')){ const t = el.getAttribute('title'); el.removeAttribute('title'); if(t) el.dataset.tip = t; else delete el.dataset.tip; }
    if(el.dataset && el.dataset.tip) return el;
    el = el.parentElement; }
  return null;
}
function placeTip(el){
  const r = el.getBoundingClientRect(), tw = tipEl.offsetWidth, th = tipEl.offsetHeight, W = innerWidth, H = innerHeight, g = 8;
  let x, y;
  if(r.left < 64 && r.width < 60){ x = r.right + g; y = r.top + r.height / 2 - th / 2; }            // left tool strip: to the right
  else { x = r.left + r.width / 2 - tw / 2; y = r.bottom + g; if(y + th > H - 4) y = r.top - th - g; }
  tipEl.style.left = Math.round(Math.max(4, Math.min(W - tw - 4, x))) + 'px';
  tipEl.style.top = Math.round(Math.max(4, Math.min(H - th - 4, y))) + 'px';
}
function labelOf(el){                                   // the short visible text of a control (button text, slider row name)
  const c = el.querySelector && el.querySelector('.cl'); let t = (c ? c.textContent : (el.matches('button,a,label,b,.seg') ? el.textContent : '')).trim().split(/\s{2,}|\n/)[0].trim();
  return t.length && t.length <= 10 ? t : '';
}
function showTip(el){
  if(!document.body.contains(el) || !el.dataset.tip) return;
  if(!tipEl){ tipEl = document.createElement('div'); tipEl.className = 'pxtip'; document.body.appendChild(tipEl); }
  tipEl.innerHTML = tipHTML(el.dataset.tip, labelOf(el)); tipEl.classList.add('on'); tipFor = el; placeTip(el);
}
function hideTip(){ clearTimeout(tipTimer); if(tipEl && tipEl.classList.contains('on')){ tipEl.classList.remove('on'); tipLastHide = performance.now(); } tipFor = null; }
addEventListener('pointerover', e=>{
  if(e.pointerType === 'touch') return;
  const el = tipTarget(e.target); if(el === tipFor) return;
  const warm = (tipEl && tipEl.classList.contains('on')) || performance.now() - tipLastHide < 450;   // already reading tips: switch at once
  hideTip(); if(!el) return;
  if(warm) showTip(el); else { tipTimer = setTimeout(()=>showTip(el), 380); tipFor = el; }
}, true);
addEventListener('pointerout', e=>{ if(tipFor && !(e.relatedTarget && tipFor.contains(e.relatedTarget))) hideTip(); }, true);
['pointerdown', 'wheel', 'keydown', 'blur'].forEach(ev=>addEventListener(ev, ()=>{ if(tipFor){ hideTip(); tipLastHide = 0; } }, true));
addEventListener('scroll', hideTip, true);

/* ---------- interface sounds: a tiny square-wave synth (no audio files). Starts after the first click; can be muted. ---------- */
const SFX = {on: true, ctx: null, master: null, last: {}};
try{ SFX.on = localStorage.getItem('pm_sfx') !== '0'; }catch(_){}
function unlockAudio(){ if(SFX.ctx) return; const C = window.AudioContext || window.webkitAudioContext; if(!C) return;
  try{ SFX.ctx = new C(); SFX.master = SFX.ctx.createGain(); SFX.master.gain.value = 0.14; SFX.master.connect(SFX.ctx.destination); }catch(_){ SFX.ctx = null; } }
['pointerdown', 'keydown'].forEach(ev=>addEventListener(ev, unlockAudio, true));
function tone(f, dur, type, vol, slide, delay){
  const c = SFX.ctx; if(!c) return; if(c.state === 'suspended') c.resume();
  const t = c.currentTime + (delay || 0), o = c.createOscillator(), g = c.createGain();
  o.type = type || 'square'; o.frequency.setValueAtTime(f, t); if(slide) o.frequency.exponentialRampToValueAtTime(Math.max(30, f * slide), t + dur);
  g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol || 0.15, t + 0.005); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g); g.connect(SFX.master); o.start(t); o.stop(t + dur + 0.03);
}
const SOUNDS = {
  add:    ()=>tone(820 + Math.random() * 420, 0.026, 'square', 0.04),        // one per new pixel batch while painting
  sub:    ()=>tone(420 + Math.random() * 160, 0.03, 'square', 0.04),
  down:   ()=>tone(480, 0.05, 'triangle', 0.14, 1.6),
  wand:   ()=>{ [660, 880, 1175].forEach((f, i)=>tone(f, 0.07, 'triangle', 0.11, 1, i * 0.04)); },
  unwand: ()=>{ [880, 660].forEach((f, i)=>tone(f, 0.06, 'triangle', 0.1, 1, i * 0.04)); },
  pick:   ()=>{ tone(1500, 0.05, 'sine', 0.16, 0.7); tone(2300, 0.05, 'sine', 0.07, 1, 0.035); },
  tool:   ()=>tone(1250, 0.025, 'square', 0.05),
  undo:   ()=>{ tone(660, 0.06, 'square', 0.06, 0.7); tone(440, 0.07, 'square', 0.05, 0.8, 0.05); },
  redo:   ()=>{ tone(440, 0.06, 'square', 0.06, 1.3); tone(660, 0.07, 'square', 0.05, 1.2, 0.05); },
  zin:    ()=>tone(600, 0.05, 'sine', 0.09, 1.5),
  zout:   ()=>tone(800, 0.05, 'sine', 0.09, 0.66),
  pop:    ()=>tone(380, 0.08, 'sine', 0.18, 2.4),
  del:    ()=>{ tone(300, 0.08, 'square', 0.07, 0.6); },
  save:   ()=>{ [523, 784].forEach((f, i)=>tone(f, 0.09, 'triangle', 0.12, 1, i * 0.06)); },
  done:   ()=>{ [523, 659, 784, 1047].forEach((f, i)=>tone(f, 0.16, 'triangle', 0.12, 1, i * 0.06)); },
  err:    ()=>{ tone(150, 0.13, 'sawtooth', 0.09, 0.8); tone(112, 0.15, 'square', 0.06, 1, 0.07); },
};
function sfx(name){
  if(!SFX.on || !SFX.ctx || !SOUNDS[name]) return;
  const now = performance.now(), gap = (name === 'add' || name === 'sub') ? 45 : 30;
  if(now - (SFX.last[name] || 0) < gap) return; SFX.last[name] = now; SOUNDS[name]();
}
function sfxOn(v){ if(v === undefined) return SFX.on; SFX.on = !!v; try{ localStorage.setItem('pm_sfx', v ? '1' : '0'); }catch(_){} return SFX.on; }
/* A button that turns the sounds on / off: <button data-sfx-toggle></button> */
function sfxButtons(){ document.querySelectorAll('[data-sfx-toggle]').forEach(b=>{
  const paint = ()=>{ b.innerHTML = icon(SFX.on ? 'sound' : 'mute'); b.classList.toggle('dimmed', !SFX.on);
    b.dataset.tip = SFX.on ? '音效开着：点一下关掉。涂抹、魔棒、撤销时会有很轻的小声音' : '音效关着：点一下打开'; };
  if(!b.dataset.sfxReady){ b.dataset.sfxReady = 1; b.addEventListener('click', ()=>{ sfxOn(!SFX.on); paint(); if(SFX.on){ unlockAudio(); sfx('done'); } if(tipFor === b) showTip(b); }); }
  paint(); }); }
if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', sfxButtons); else sfxButtons();

window.PXI = {icon, logo, hydrate, ranges, rangeFill, ICONS: I, sfx, sfxOn, tip: {show: showTip, hide: hideTip}};
})();
