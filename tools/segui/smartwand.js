/* Smart wand: one click takes a whole part of a pixel-art sprite instead of one flat colour.
   Pixel art paints a part in a ramp: a few shades of one hue (highlight, base, shadow) that sit next to each other,
   and draws a darker outline round it. So:
     1. colours are linked into ramps: two colours are one ramp when they touch each other in the picture a fair
        number of times and are close in OKLab (lightness counts for little, so light -> mid -> dark of one hue link
        up); dark colours have their colourfulness stretched, so navy, black and dark red stay apart;
     2. a click floods the connected pixels of the clicked colour's ramp, but never across an outline pixel
        (a pixel clearly darker than the lighter pixels on both sides of it), so two parts of the same colour that
        are drawn with a line between them stay apart;
     3. the outline pixels hugging the patch are taken with it (an outline between two parts goes to the side that has
        more of it round the pixel; a tie goes to the click);
     4. small specks of other colours that sit mostly inside the patch (a glint, a stray shading pixel) come along.
   The level (1-5) is how far apart touching colours may be and still count as one ramp: 1 = one exact colour.
   Works in the browser (window.SmartWand) and in node (module.exports) so it can be tested on saved projects. */
(function(root){
'use strict';
let LEVELS = [0, 0.05, 0.1, 0.16, 0.24];          // ramp step cut per level 1..5
let WL = 0.25;                                        // how much lightness counts between two colourful colours
let LINE = 0.18;                                      // an outline pixel is this much darker than both sides

function oklab(c){
  const f = v=>{ v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
  const r = f((c >> 16) & 255), g = f((c >> 8) & 255), b = f(c & 255);
  const l = Math.cbrt(0.4122214708*r + 0.5363325363*g + 0.0514459929*b);
  const m = Math.cbrt(0.2119034982*r + 0.6806995451*g + 0.1073969566*b);
  const s = Math.cbrt(0.0883024619*r + 0.2817188376*g + 0.6299787005*b);
  const L = 0.2104542553*l + 0.7936177850*m - 0.0040720468*s;
  const a = 1.9779984951*l - 2.4285922050*m + 0.4505937099*s, b2 = 0.0259040371*l + 0.7827717662*m - 0.8086757660*s;
  const k = 0.8 / (L + 0.2);                          // dark colours: same hue difference looks bigger
  return [L, a * k, b2 * k];
}
function dist(p, q){
  // lightness counts little between two colourful colours (a ramp runs light -> dark), a lot between greys
  const cm = Math.min(Math.hypot(p[1], p[2]), Math.hypot(q[1], q[2])), g = Math.max(0, Math.min(1, 1 - cm / 0.09));
  const dl = (p[0] - q[0]) * (WL + (0.9 - WL) * g), da = p[1] - q[1], db = p[2] - q[2];
  return Math.sqrt(dl*dl + da*da + db*db);
}

/* prepare(W, H, rgb): rgb[i] = 0xRRGGBB, or -1 for a transparent pixel. Do it once per image. */
function prepare(W, H, rgb){
  const N = W*H, cols = [], idx = new Int32Array(N).fill(-1), seen = new Map();
  for(let i = 0; i < N; i++){ const c = rgb[i]; if(c < 0) continue;
    let k = seen.get(c); if(k === undefined){ k = cols.length; seen.set(c, k); cols.push(c); } idx[i] = k; }
  const n = cols.length, lab = cols.map(oklab), count = new Int32Array(n);
  for(let i = 0; i < N; i++) if(idx[i] >= 0) count[idx[i]]++;
  // outline pixels: clearly darker than lighter pixels on two opposite sides (or than the inside, on the silhouette)
  const line = new Uint8Array(N), Lp = i=>idx[i] < 0 ? -1 : lab[idx[i]][0];
  for(let y = 0; y < H; y++) for(let x = 0; x < W; x++){ const i = y*W + x; if(idx[i] < 0) continue;
    const L = Lp(i); if(L > 0.6) continue;
    const at = (dx, dy)=>{ const qx = x + dx, qy = y + dy; return qx < 0 || qy < 0 || qx >= W || qy >= H ? -1 : Lp(qy*W + qx); };
    const lighter = v=>v > L + LINE, open = v=>v < 0;
    for(const [dx, dy] of [[1,0],[0,1],[1,1],[1,-1]]){ const a = at(dx, dy), b = at(-dx, -dy);
      if((lighter(a) && (lighter(b) || open(b))) || (open(a) && lighter(b))){ line[i] = 1; break; } } }
  // complete linkage over the palette: every two colours of a ramp are within the cut (no chain skin -> blonde -> orange)
  // complete linkage over the palette; the cluster distance matrix is kept up to date (merged = the larger of the
  // two). A picture with very many colours (not reduced to a palette) clusters its 128 commonest colours and the rest
  // join the nearest of those.
  const order = [...Array(n).keys()].sort((p, q)=>count[q] - count[p]), m = Math.min(n, 128), rep = order.slice(0, m);
  const M = []; for(let i = 0; i < m; i++){ M.push(new Float64Array(m)); for(let j = 0; j < m; j++) M[i][j] = dist(lab[rep[i]], lab[rep[j]]); }
  const alive = new Uint8Array(m).fill(1), merges = [], top = LEVELS[LEVELS.length - 1];
  for(;;){
    let best = Infinity, bi = -1, bj = -1;
    for(let i = 0; i < m; i++) if(alive[i]) for(let j = i + 1; j < m; j++) if(alive[j] && M[i][j] < best){ best = M[i][j]; bi = i; bj = j; }
    if(bi < 0 || best > top) break;
    merges.push([bi, bj, best]); alive[bj] = 0;
    for(let k = 0; k < m; k++) M[bi][k] = M[k][bi] = Math.max(M[bi][k], M[bj][k]);
  }
  const near = new Int32Array(n);                       // colour -> its representative (itself for the 128)
  for(let c = 0; c < n; c++){ let bd = Infinity; for(let r = 0; r < m; r++){ const d = dist(lab[c], lab[rep[r]]); if(d < bd){ bd = d; near[c] = r; } } }
  const ramps = LEVELS.map(cut=>{                       // ramp id of every colour, per level (level 1: the colour itself)
    if(cut <= 0) return Int32Array.from({length: n}, (_, c)=>c);
    const r = new Int32Array(m); for(let i = 0; i < m; i++) r[i] = i;
    const find = a=>{ while(r[a] !== a) a = r[a] = r[r[a]]; return a; };
    merges.forEach(([a, b, h])=>{ if(h <= cut + 1e-9) r[find(b)] = find(a); });
    const out = new Int32Array(n); for(let c = 0; c < n; c++) out[c] = find(near[c]); return out; });
  return {W, H, idx, cols, lab, line, ramps};
}

/* region(P, x, y, level, claimed): the pixels [[x,y],...] one click at (x, y) takes. claimed[i] = 1 for pixels that
   belong to another part already (never taken). */
function region(P, x, y, level, claimed){
  const {W, H, idx, lab, line} = P, N = W*H, ramp = P.ramps[Math.max(1, Math.min(LEVELS.length, level|0)) - 1];
  const free = i=>idx[i] >= 0 && !(claimed && claimed[i]);
  if(x < 0 || y < 0 || x >= W || y >= H) return [];
  const s = y*W + x; if(!free(s)) return [];
  const want = ramp[idx[s]], onLine = !!line[s], inR = new Uint8Array(N), st = [s]; inR[s] = 1;
  const nb = i=>{ const x = i % W, o = []; if(x > 0) o.push(i-1); if(x < W-1) o.push(i+1); if(i >= W) o.push(i-W); if(i < N-W) o.push(i+W); return o; };
  // clicked on an outline: take that outline (its connected pixels of the ramp that are outline too)
  const ok = j=>free(j) && ramp[idx[j]] === want && (onLine ? line[j] : !line[j]);
  let Ls = 0, cnt = 0;
  while(st.length){ const i = st.pop(); Ls += lab[idx[i]][0]; cnt++;
    for(const j of nb(i)) if(!inR[j] && ok(j)){ inR[j] = 1; st.push(j); } }
  if(!onLine){
    const Lmean = Ls / cnt;
    // outline: darker free pixels on the edge, kept when at least as much of their surrounding is this patch as is
    // some other, lighter colour (the outline between hair and face goes with whichever is clicked first)
    const ring = new Set(); for(let i = 0; i < N; i++) if(inR[i] === 1) for(const j of nb(i)) if(!inR[j] && free(j)) ring.add(j);
    const add = [];
    ring.forEach(j=>{ const L = lab[idx[j]][0]; if(L > Lmean - 0.06 && !line[j]) return;
      const jx = j % W, jy = (j / W) | 0; let mine = 0, other = 0;
      for(let dy = -1; dy <= 1; dy++) for(let dx = -1; dx <= 1; dx++){ if(!dx && !dy) continue;
        const qx = jx + dx, qy = jy + dy; if(qx < 0 || qy < 0 || qx >= W || qy >= H) continue; const q = qy*W + qx;
        if(inR[q]) mine++; else if(idx[q] >= 0 && !line[q] && lab[idx[q]][0] > L + 0.04) other++; }
      if(mine >= other) add.push(j); });
    add.forEach(j=>{ inR[j] = 2; });
  }
  // specks: small pockets of other pixels that the patch mostly surrounds
  let total = 0; for(let i = 0; i < N; i++) if(inR[i]) total++;
  const speck = Math.min(8, Math.max(2, Math.round(total * 0.04))), seen = new Uint8Array(N);
  for(let i = 0; i < N; i++){ if(inR[i] || seen[i] || !free(i)) continue;
    const comp = [i], q = [i]; seen[i] = 1; let mine = 0, other = 0, big = false;
    while(q.length){ const a = q.pop();
      const ax = a % W, ay = (a / W) | 0; if(ax === 0 || ay === 0 || ax === W-1 || ay === H-1) other++;
      for(const b of nb(a)){ if(inR[b]) mine++; else if(!free(b)) other++;
        else if(!seen[b]){ seen[b] = 1; q.push(b); comp.push(b); if(comp.length > speck) big = true; } }
      if(big) break; }
    if(!big && mine >= 3 * other && mine > 0) comp.forEach(a=>{ inR[a] = 3; }); }
  const out = []; for(let i = 0; i < N; i++) if(inR[i]) out.push([i % W, (i / W) | 0]);
  return out;
}

const API = {prepare, region, LEVELS: LEVELS.length, _tune(lv, wl, line){ if(lv) LEVELS = lv; if(wl != null) WL = wl; if(line != null) LINE = line; }};
if(typeof module !== 'undefined' && module.exports) module.exports = API; else root.SmartWand = API;
})(typeof window !== 'undefined' ? window : this);
