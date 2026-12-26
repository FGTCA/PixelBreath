// Run with node tests/pen_cells.cjs from the repository root.
const fs=require('node:fs'), assert=require('node:assert/strict');
const s=fs.readFileSync('tools/segui/pixel_fx.js','utf8');
const pen=new Function(s.slice(s.indexOf('function penCells('),s.indexOf('async function editCurve('))+';return penCells')();
for(const [a,b,m] of [[[0,0],[2,30],[5,15]],[[0,0],[30,2],[15,5]],[[2,30],[0,0],[5,15]]]){
 for(let u=1;u<=4;u++)for(let v=1;v<=4;v++){
 const axis=b[0]===30?0:1, cells=pen(a,b,m,u,v);
 const widths=Array.from({length:31},(_,i)=>cells.filter(q=>Math.abs(q[axis]-a[axis])===i).length);
 assert.equal(widths[0],u);assert.equal(widths.at(-1),v);
 assert.equal(widths.slice(1).reduce((sum,w,i)=>sum+Math.abs(w-widths[i]),0),Math.abs(v-u));
 }
}
let tests=0;
for(let x=-18;x<=18;x++)for(let y=-18;y<=18;y++)for(let bend=-14;bend<=14;bend+=2){
 if(!x&&!y) continue;
 const m=[x/2,y/2];m[Math.abs(x)>=Math.abs(y)?1:0]+=bend;
 let cells=pen([0,0],[x,y],m,1,1);
 assert(cells[0].every(v=>v===0));assert(cells.at(-1)[0]===x && cells.at(-1)[1]===y);
 for(let i=1;i<cells.length;i++){
 const dist=j=>Math.max(...cells[i].map((a,k)=>Math.abs(a-cells[j][k])));
 assert.equal(dist(i-1),1);
 if(i>1)assert(dist(i-2)>1);
 }
 tests++;
}
console.log(tests);
