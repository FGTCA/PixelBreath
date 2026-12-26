// Rasterize a quadratic through the handle. Choose the sampling axis locally
// at steep bends, then remove redundant orthogonal corners before thickening.
function penCells(a,b,mid,startWidth,endWidth){
  const dx=b[0]-a[0], dy=b[1]-a[1], n=Math.max(Math.abs(dx),Math.abs(dy));
  if(!n) return [];
  const bx=4*mid[0]-2*(a[0]+b[0]), by=4*mid[1]-2*(a[1]+b[1]);
  const path=[];
  function add(x,y){
    while(path.length){
      const last=path.at(-1), prev=path.at(-2);
      if(last[0]===x && last[1]===y) return;
      if(!prev || Math.max(Math.abs(prev[0]-x),Math.abs(prev[1]-y))>1) break;
      path.pop();
    }
    path.push([x,y]);
  }
  if(!bx && !by){
    // Balance run lengths over all cells, including both endpoints.
    const minor=Math.min(Math.abs(dx),Math.abs(dy));
    for(let i=0;i<=n;i++){
      const j=Math.floor((i+.5)*(minor+1)/(n+1));
      add(a[0]+Math.sign(dx)*(Math.abs(dx)===n?i:j),a[1]+Math.sign(dy)*(Math.abs(dy)===n?i:j));
    }
  } else {
    // Solve each grid crossing on its dominant axis. A quadratic has at
    // most two roots per grid line, including curves that double back.
    const hits=[0,1];
    for(const [d,bend,other,curve] of [[dx,bx,dy,by],[dy,by,dx,bx]]){
      const v=d+bend;
      const peak=bend?Math.max(0,Math.min(1,v/(2*bend))):0;
      const turn=peak*(v-bend*peak);
      for(let k=Math.ceil(Math.min(0,d,turn));k<=Math.max(0,d,turn);k++){
        const disc=v*v-4*bend*k;
        if(disc<0) continue;
        const roots=bend?[(v-Math.sqrt(disc))/(2*bend),(v+Math.sqrt(disc))/(2*bend)]:d?[k/d]:[];
        for(const t of roots) if(t>0 && t<1 && Math.abs(v-2*bend*t)>=Math.abs(other+curve*(1-2*t))) hits.push(t);
      }
    }
    for(const t of hits.sort((u,v)=>u-v)){
      const x=Math.round(a[0]+t*(dx+bx*(1-t))), y=Math.round(a[1]+t*(dy+by*(1-t)));
      const last=path.at(-1);
      if(last){
        const gap=Math.max(Math.abs(x-last[0]),Math.abs(y-last[1]));
        for(let k=1;k<gap;k++) add(Math.round(last[0]+(x-last[0])*k/gap),Math.round(last[1]+(y-last[1])*k/gap));
      }
      add(x,y);
    }
  }
  const distance=[0], result=new Map();
  for(let i=1;i<path.length;i++) distance.push(distance[i-1]+Math.hypot(path[i][0]-path[i-1][0],path[i][1]-path[i-1][1]));
  path.forEach(([x,y],i)=>{
    const t=distance[i]/(distance.at(-1)||1);
    const width=Math.round(startWidth+(endWidth-startWidth)*t);
    const before=path[Math.max(0,i-2)], after=path[Math.min(path.length-1,i+2)];
    const vertical=Math.abs(after[1]-before[1])>Math.abs(after[0]-before[0]);
    for(let k=0;k<width;k++){
      const offset=k-Math.floor((width-1)/2);
      const cell=vertical?[x+offset,y]:[x,y+offset];
      result.set(cell.join(','),cell);
    }
  });
  return [...result.values()];
}

// Select a connected run of actual edge cells. Do not bridge transparent gaps.
function borderRun(from,to,edge){
  const id=q=>q.join(',');
  const queue=[from], previous=new Map([[id(from),null]]);
  for(let n=0;n<queue.length;n++){
    const a=queue[n];
    if(id(a)===id(to)){
      const path=[];
      for(let q=a;q;q=previous.get(id(q))) path.push(q);
      return path.reverse();
    }
    for(const [dx,dy] of [[0,1],[0,-1],[1,0],[-1,0],[1,1],[1,-1],[-1,1],[-1,-1]]){
      const q=[a[0]+dx,a[1]+dy], k=id(q);
      if(edge.has(k) && !previous.has(k)){previous.set(k,a);queue.push(q);}
    }
  }
  return [];
}

let lastFxReport={},fxRevision=0,fxPending=false;
function fxReport(data){
  lastFxReport=data||{};
  const p=parts[cur], tip=$('ctl').querySelector('[data-fx-report]');
  if(!p || !tip) return;
  if(fxPending){tip.textContent='正在更新预览…';return;}
  const s=lastFxReport[p.name];
  let labels=[];
  if(p.fx?.driver==='swing'){
    if(!(p.fx.swing?.points?.length>=2)) labels.push('请先点选路径，至少两点');
    else if(s) labels.push('摆动 '+s.moved+' 帧');
    if(p.fx.shadow?.enabled && s) labels.push('阴影 '+s.shadow+' 帧');
  }
  if(!p.curve_ink) labels.push('线条保护已关');
  else if(s) labels.push(s.ink?'修线 '+s.ink+' 帧':'未改线，请检查运动或手选线条');
  else labels.push('等待预览');
  tip.textContent=labels.join(' · ');
}
function fxPreview(){
  fxRevision++;fxPending=true;
  const tip=$('ctl').querySelector('[data-fx-report]');
  if(tip) tip.textContent='正在更新预览…';
  autoPreview();
  if(!$('autoPrev').checked){clearTimeout(apTimer);apTimer=setTimeout(doPreview,180);}
}
async function editCurve(p){
  const W = img.width, cells = pixelsOf(p);
  if(!cells.length){
    await ask('这个部件还没有像素。请先用魔棒或「加像素」圈出要动的部分，再来选线。','知道了','关闭');
    return;
  }
  const occupied=new Set(cells.map(q=>q.join(',')));
  const border=cells.filter(([x,y])=>[[1,0],[-1,0],[0,1],[0,-1]].some(
    ([dx,dy])=>!occupied.has([x+dx,y+dy].join(','))));
  const edge=new Set(border.map(q=>q.join(',')));
  const part = spec().parts.find(q=>q.name===p.name);
  const spacing = $('ctl').querySelector('[data-c=curveSpacing]').value;
  const still = {...part, curve_width:p.curve_width, fx:undefined, curve_spacing:spacing, motion:{type:'none'}, layer:'front', parent:null, keys:null, curve_ink:true};
  let guides={...p.curve_guides}, density={...p.curve_density};
  const renderStill=(raw=false)=>api('/api/render',{spec:{sprite:spritePath, frames:1, inspect_curves:true,
    parts:[{...still,curve_ink:!raw,curve_guides:guides,curve_density:density}]}});
  const decode=async reply=>{const im=new Image(); im.src=reply.sheet; await im.decode(); return im;};
  let reply, sheet, initial;
  try{
    reply=await renderStill();
    [sheet,initial]=await Promise.all([decode(reply),renderStill(true).then(decode)]);
  }
  catch(e){status(e.message);return;}
  if(parts[cur]!==p) return;
  let paths=reply.report.curve_paths || {};
  const dlg = document.createElement('dialog');
  dlg.className='inkEditor';
  dlg.innerHTML = `<style>
    .inkEditor{background:#1b202b;color:#edf2fa;border:1px solid #485568;border-radius:14px;padding:16px;width:min(780px,94vw);max-height:94vh;overflow:auto}
    .inkEditor::backdrop{background:#080d18b8}
    .inkEditor .row{margin:0;gap:7px}
    .inkEditor [hidden]{display:none!important}
    .inkEditor > div:last-child{position:sticky;bottom:0;background:#1b202b;padding-block:4px}
    .inkEditor button{min-height:30px;padding:5px 10px}
    .inkEditor button[aria-pressed=true],.inkEditor [data-apply]{background:#8ce5ce;color:#102c2b;border-color:#8ce5ce}
    .inkEditor [data-guide]{color:#b8e8dd;margin:10px 0;line-height:1.5}
    .inkEditor [data-stage]{display:grid;grid-template-columns:minmax(0,1fr) 190px;gap:12px;margin:12px 0}
    .inkEditor [data-view]{background:#111620;overflow:auto;max-height:54vh;min-height:180px;border-radius:8px}
    .inkEditor canvas{display:block;margin:auto;image-rendering:pixelated}
    .inkEditor aside{background:#242c3a;padding:12px;border-radius:8px;display:block;min-width:0}
    .inkEditor aside label{display:flex;justify-content:space-between;align-items:center;margin:8px 0}
    .inkEditor aside canvas{width:100%;max-height:22vh;object-fit:contain;margin:10px auto;background:#121722}
    .inkEditor [data-tools] button{flex:1}
    .inkEditor [data-density] select,.inkEditor [data-density] input{width:100%}
    @media(max-width:640px){.inkEditor [data-stage]{grid-template-columns:1fr}.inkEditor aside{display:grid;grid-template-columns:1fr 1fr;gap:8px}.inkEditor [data-view]{max-height:39vh}.inkEditor aside canvas{max-height:14vh}}
    </style>
    <div class="row"><strong style="margin-right:auto">整理已有线条</strong>
      <button data-undo disabled>撤销上一步</button><button data-revert disabled>还原这条线</button></div>
    <p data-guide aria-live="polite"></p>
    <div class="row" data-tools>
      <button data-detect>选绿点</button><button data-span>手选内线</button><button data-edge>选外轮廓</button>
    </div>
    <label>直接选线 <select data-list style="max-width:70%"></select></label>
    <div data-stage>
      <div data-view><canvas style="cursor:crosshair;touch-action:none"></canvas></div>
      <aside>
        <div><strong>调整后</strong><canvas data-clean></canvas>
          <button data-compare>按住看调整前</button></div>
        <p data-rim hidden>沿选中的轮廓保留 1 格描边，使用附近原色补齐浅色断点。不会扩大部件。</p>
        <fieldset style="border:0;padding:0;margin:10px 0;min-width:0" disabled>
          <button data-straight>拉直这条线</button>
          <label>缺口补多少 <output></output></label>
          <input aria-label="缺口补多少" type="range" min="0" max="100" style="width:100%">
          <div class="row" style="justify-content:space-between"><small>保留空隙</small><small>全部接上</small></div>
          <button data-auto>用部件默认值</button>
          <details style="margin-top:12px"><summary>调整粗细</summary>
            <label>起点<select aria-label="起点粗细"></select></label>
            <label>终点<select aria-label="终点粗细"></select></label>
            <button data-natural>保留原粗细</button>
          </details>
        </fieldset>
      </aside>
    </div>
    <div class="row"><label><input type="checkbox" data-grid> 显示网格</label>
      <button data-cancel style="margin-left:auto">取消</button><button data-apply disabled>应用并看动画</button></div>`;
  const get=name=>dlg.querySelector('[data-'+name+']');
  const canvas=dlg.querySelector('canvas'), ctx=canvas.getContext('2d');
  const clean=get('clean'), actual=clean.getContext('2d'), guide=get('guide');
  const slider=dlg.querySelector('[type=range]'), output=dlg.querySelector('output');
  const [head,tail]=dlg.querySelectorAll('fieldset select');
  for(const field of [head,tail]) for(let w=1;w<=4;w++) field.add(new Option(PB.t('{0} 格',w),w));
  const [left,top,right,bottom]=cells.reduce(([l,t,r,b],[x,y])=>[Math.min(l,x),Math.min(t,y),Math.max(r,x),Math.max(b,y)],[W,img.height,0,0]);
  clean.width=right-left+1; clean.height=bottom-top+1;
  const z=Math.max(3,Math.min(16,Math.floor(530/Math.max(clean.width,clean.height))));
  canvas.width=clean.width*z; canvas.height=clean.height*z;
  let manual=false, first=null, valid=true;
  let key='', handles=[], drag=null, revision=0, timer, comparing=false, sliding=false;
  const history=[];
  const isEdge=()=>guides[key]?.kind==='edge';
  const pos=([x,y])=>[(x-left+.5)*z,(y-top+.5)*z];
  const cell=e=>[left+e.offsetX/z-.5,top+e.offsetY/z-.5].map(Math.round);
  const clamp=(v,l,h)=>Math.max(l,Math.min(h,v));
  function paint(){
    actual.clearRect(0,0,clean.width,clean.height);
    for(const [x,y] of cells) actual.drawImage(comparing?initial:sheet,x+reply.margin,y+reply.margin,1,1,x-left,y-top,1,1);
    ctx.clearRect(0,0,canvas.width,canvas.height);
    ctx.imageSmoothingEnabled=false; ctx.drawImage(clean,0,0,canvas.width,canvas.height);
    if(get('grid').checked){
      ctx.strokeStyle='#ffffff20';
      for(const [x,y] of cells) ctx.strokeRect((x-left)*z+.5,(y-top)*z+.5,z-1,z-1);
    }
    if(comparing) return;
    if(manual){
      if(manual==='edge'){
        ctx.fillStyle='#4bf9cf99';
        for(const q of border){const [x,y]=pos(q);ctx.fillRect(x-z/2,y-z/2,z,z);}
      }
      if(first){ctx.fillStyle='#ffad31';ctx.beginPath();ctx.arc(...pos(first),5,0,2*Math.PI);ctx.fill();}
      return;
    }
    if(!key){
      // A small marker on each candidate makes even low-contrast lines discoverable.
      ctx.fillStyle='#80e5d0';
      for(const path of Object.values(paths)){
        ctx.beginPath();ctx.arc(...pos(path[Math.floor(path.length/2)]),3,0,Math.PI*2);ctx.fill();
      }
      return;
    }
    if(isEdge()){
      const run=guides[key].cells;
      ctx.fillStyle='#ffb521aa';
      for(const q of run){const [x,y]=pos(q);ctx.fillRect(x-z/2,y-z/2,z,z);}
      for(const q of [run[0],run.at(-1)]){
        ctx.fillStyle='#5dfded';ctx.beginPath();ctx.arc(...pos(q),5,0,Math.PI*2);ctx.fill();
      }
      return;
    }
    const [a,m,b]=handles.map(pos);
    ctx.beginPath();ctx.moveTo(...a);
    ctx.quadraticCurveTo(2*m[0]-(a[0]+b[0])/2,2*m[1]-(a[1]+b[1])/2,...b);
    ctx.strokeStyle='#ffd383';ctx.setLineDash([3,4]);ctx.stroke();ctx.setLineDash([]);
    handles.forEach((h,i)=>{
      ctx.beginPath();ctx.arc(...pos(h),i===1?6:4,0,Math.PI*2);
      ctx.fillStyle=i===1?'#ffad31':'#65f5e0';ctx.fill();ctx.strokeStyle='#10141c';ctx.stroke();
    });
  }
  function updateList(){
    const list=get('list');
    list.replaceChildren(new Option('请选择线条',''));
    Object.keys(paths).forEach((k,i)=>{
      const desc=guides[k]?.kind==='edge'?'外轮廓':guides[k]?.kind==='inner'?'手选内线':'识别线';
      list.add(new Option(desc+' '+(i+1)+' · '+paths[k].length+' 格',k));
    });
    list.value=key;
  }
  get('list').onchange=e=>select(e.target.value);
  function sync(){
    updateList();
    const field=dlg.querySelector('fieldset');
    field.hidden=isEdge();field.disabled=!key || isEdge();
    get('rim').hidden=!isEdge();
    for(const k of ['detect','span','edge']) get(k).setAttribute('aria-pressed',String((manual || 'detect')===k));
    get('undo').disabled=!history.length;
    get('revert').disabled=!key || (!guides[key] && density[key]==null);
    slider.value=density[key] ?? (spacing==='solid'?100:spacing==='keep'?0:30);
    output.textContent=density[key]==null?PB.t('自动'):density[key]+'%';
    head.value=guides[key]?.width?.[0]||1; tail.value=guides[key]?.width?.[1]||1;
    if(manual==='edge') guide.textContent=first?'再点同一圈边缘的终点，会沿较短的一侧选取。':'点绿色边缘的起点，再点终点。';
    else if(manual) guide.textContent=first?'再点终点，橙点可调弧度。':'点内部线条的起点，沿用这格的颜色，无需自动识别。';
    else if(isEdge()) guide.textContent='橙色是选中的轮廓，共 '+guides[key].cells.length+' 格。可继续选另一段，或应用看动画。';
    else if(key) guide.textContent='拖橙点调弧度，拖绿点调两端。看「调整后」预览，满意后应用。';
    else guide.textContent=Object.keys(paths).length?'点绿点调整已有线条，也可以自己选内线或外轮廓。':'没识别到内线。请点「手选内线」或「选外轮廓」，再点两端。';
    paint();
  }
  function select(k){
    key=k; handles=[];manual=false;first=null;
    if(key && !isEdge()){
      const path=paths[key];
      const axis=k.startsWith('1:')?1:0;
      const center=(path[0][axis]+path.at(-1)[axis])/2;
      const mid=path.reduce((a,b)=>Math.abs(a[axis]-center)<=Math.abs(b[axis]-center)?a:b).slice();
      mid[axis]=center;
      handles=structuredClone(guides[key]?.handles || [path[0],mid,path.at(-1)]);
      if(!guides[key] && density[key]==null){
        remember();
        density[key]=spacing==='keep'?0:spacing==='solid'?100:30;
        reshape();
        return;
      }
    }
    sync();
  }
  function remember(){
    history.push({key,handles:structuredClone(handles),guides:{...guides},density:{...density}});
  }
  function refresh(densityChange=false){
    sync(); get('apply').disabled=true;
    const version=++revision;clearTimeout(timer);
    timer=setTimeout(async()=>{
      try{
        const next=await renderStill(), image=await decode(next);
        if(version!==revision || !dlg.open) return;
        paths=next.report.curve_paths || {};
        valid=Object.keys(guides).every(k=>!(k.startsWith('pick:')||k.startsWith('span:')) || !!paths[k]);
        if(!valid) guide.textContent='选线超出了部件，请撤销后重新选取。';
        if(valid && densityChange && sheet.src===next.sheet)
          guide.textContent='本次调整未改变静态预览。补点只影响缺口，连续线可拖橙点调整弧度。';
        sheet=image; updateList();paint();get('apply').disabled=(!history.length && (p.curve_ink || !Object.keys(guides).length)) || !valid;
      }catch(e){if(version===revision) guide.textContent=e.message;}
    },45);
  }
  function reshape(width=guides[key]?.width){
    const [a,m,b]=handles;
    guides[key]={...guides[key],handles:structuredClone(handles),width,cells:penCells(a,b,m,...(width||[1,1]))};
    refresh();
  }
  function begin(tool){
    if(!valid && history.length) get('undo').click();
    select(''); manual=tool;sync();
  }
  get('span').onclick=()=>begin('span');
  get('edge').onclick=()=>begin('edge');
  get('detect').onclick=()=>begin(false);
  canvas.onpointerdown=e=>{
    if(e.button!==0) return;
    if(!valid && !manual){get('undo').click();return;}
    if(manual){
      const rim=manual==='edge';
      const [x,y]=cell(e);
      let q=null, best=rim?3.1:1.5;
      for(const pt of rim?border:cells){
        const d=Math.hypot(pt[0]-x,pt[1]-y);
        if(d<best){best=d;q=pt;}
      }
      if(!q){guide.textContent=rim?'请点绿色边缘，空白处不能选。':'请点部件里面的像素。';return;}
      if(!first){first=q;sync();return;}
      if(Math.hypot(first[0]-q[0],first[1]-q[1])<1){guide.textContent='请在另一格点终点。';return;}
      const a=first,b=q,run=rim?borderRun(a,b,edge):null;
      if(rim && !run.length){guide.textContent='这两点不在同一圈边缘，请换一个终点。';return;}
      remember();
      const kind=rim?'edge':'inner';
      key='pick:'+kind+':'+a.join(',')+':'+b.join(',');
      manual=false;first=null;
      guides[key]={kind,span:[a,b],cells:run||[]};
      if(rim){handles=[];refresh();}
      else{
        handles=[a,a.map((v,i)=>(v+b[i])/2),b];
        density[key]=100;reshape();
      }
      return;
    }
    const index=handles.findIndex(h=>{const [x,y]=pos(h);return Math.hypot(e.offsetX-x,e.offsetY-y)<10;});
    if(index>=0){
      drag={id:e.pointerId,index,changed:false};canvas.setPointerCapture(e.pointerId);return;
    }
    let best=Infinity, found='';
    for(const [k,path] of Object.entries(paths)) for(const point of path){
      const [x,y]=pos(point), d=Math.hypot(e.offsetX-x,e.offsetY-y);
      if(d<=Math.max(10,1.6*z) && d<best){best=d;found=k;}
    }
    select(found);
    if(!key) guide.textContent=PB.t('这里没有绿点。点「手选内线」或「选外轮廓」后自己点两端。');
  };
  canvas.onpointermove=e=>{
    if(drag?.id!==e.pointerId) return;
    const original=guides[key]?.span || paths[key];
    const i=drag.index, next=cell(e);
    const axis=guides[key]?.span ? (Math.abs(original[0][1]-original[1][1])>=Math.abs(original[0][0]-original[1][0])?1:0) : key.startsWith('1:')?1:0;
    const cross=1-axis;
    next[cross]=clamp(next[cross],cross?top:left,cross?bottom:right);
    next[axis]=i===1?(handles[0][axis]+handles[2][axis])/2:original[i===0?0:original.length-1][axis];
    if(next.every((v,k)=>v===handles[i][k])) return;
    if(!drag.changed){remember();drag.changed=true;}
    handles[i]=next;reshape();
  };
  canvas.onpointerup=canvas.onlostpointercapture=()=>{drag=null;};
  canvas.onpointercancel=()=>{if(drag?.changed)get('undo').click();drag=null;};
  get('straight').onclick=()=>{remember();handles[1]=handles[0].map((v,i)=>(v+handles[2][i])/2);reshape();};
  slider.oninput=()=>{if(!sliding)remember();sliding=true;density[key]=+slider.value;refresh(true);};
  slider.onchange=()=>{sliding=false;};
  get('auto').onclick=()=>{remember();delete density[key];refresh();};
  head.onchange=tail.onchange=()=>{remember();reshape([+head.value,+tail.value]);};
  get('natural').onclick=()=>{remember();reshape(null);};
  get('undo').onclick=()=>{if(!history.length)return;manual=false;first=null;({key,handles,guides,density}=history.pop());
    for(const k of Object.keys(paths)) if((k.startsWith('span:') || k.startsWith('pick:')) && !guides[k]) delete paths[k];
    refresh();};
  get('revert').onclick=()=>{remember();delete guides[key];delete density[key];
    if(key.startsWith('span:') || key.startsWith('pick:')) delete paths[key];
    select('');
    refresh();};
  get('grid').onchange=paint;
  const compare=get('compare');
  compare.onpointerdown=e=>{compare.setPointerCapture(e.pointerId);comparing=true;paint();};
  compare.onlostpointercapture=()=>{comparing=false;paint();};
  dlg.onkeydown=e=>{
    e.stopPropagation();
    if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'){e.preventDefault();get('undo').click();}
  };
  get('cancel').onclick=()=>dlg.close();
  get('apply').onclick=()=>{
    p.curve_guides=Object.keys(guides).length?guides:undefined;
    p.curve_density=Object.keys(density).length?density:undefined;
    p.curve_spacing=spacing;p.curve_ink=true;ctlSig='';buildCtl(p,algoOf(p));dlg.close();
    fxPreview();
  };
  dlg.onclose=()=>{clearTimeout(timer);dlg.remove();};
  document.body.appendChild(dlg);dlg.showModal();sync();if(!p.curve_ink && Object.keys(guides).length)get('apply').disabled=false;
}


function mountInk(ctl,p){
  if(!p.fx?.driver && !['swing','none','track','wave','phys','squeeze','twinkle'].includes(p.motion.type)) return;
  let h='';
    h += `<div class="crow"><label><input type="checkbox" data-c="curveInk" ${p.curve_ink?'checked':''}> 线条保护</label><button class="sm" data-act="curve">整理已有线条</button></div>
      <div class="hint">选绿点、按编号或手选两端。只处理运动帧。</div><details><summary>整块部件的默认设置</summary>
      <div class="crow"><select data-c="curveWidth" aria-label="线宽模式"><option value="natural">自然收放</option><option value="single">1 格 · 强纠正</option><option value="double">2 格 · 粗线</option><option value="taper">单向收放</option></select></div>
      <div class="crow"><select data-c="curveSpacing" aria-label="断口处理"><option value="auto">疏密补点</option><option value="keep">保留原间隔</option><option value="solid">实线补全</option></select></div></details>`;
  const box=document.createElement('div');
  box.innerHTML=h;
  ctl.appendChild(box);
  const spacing = ctl.querySelector('[data-c=curveSpacing]');
  if(spacing) spacing.value = p.curve_spacing || (p.curve_ink?'solid':'auto');
  const widthMode = ctl.querySelector('[data-c=curveWidth]');
  if(widthMode) widthMode.value = p.curve_width || 'natural';
  const curve = ctl.querySelector('[data-act=curve]');
  const tip=document.createElement('div');
  tip.className='hint';tip.dataset.fxReport='';tip.setAttribute('role','status');
  box.append(tip);fxReport(lastFxReport);
  if(curve) curve.onclick = async ()=>{
    curve.disabled=true;
    try{await editCurve(p);}catch(err){tip.textContent=err.message;}
    finally{curve.disabled=false;}
  };
  box.onchange=e=>{
    e.stopPropagation();
    const c=e.target.dataset.c;
    p.curve_spacing=spacing.value;
    p.curve_width=widthMode.value;
    p.curve_ink=c==='curveInk'?e.target.checked:true;
    box.querySelector('[data-c=curveInk]').checked=p.curve_ink;
    draw();fxPreview();
  };
}

function renderMode(p){
  const host=$('fxMode'), mode=p?.fx?.driver || '';
  for(const id of ['tileHint','advBox']) $(id).style.display=mode?'none':'';
  host.replaceChildren();
  if(!p || (!mode && (isEye(p) || isHead(p)))) return;
  host.innerHTML='<div class="hint" style="border-top:1px solid var(--line);padding-top:7px;margin-top:10px">扩展动作</div>'+
    '<div class="tiles" style="grid-template-columns:1fr 1fr"></div>';
  for(const [id,label,shape] of [
    ['swing','曲线摆动','M24 5 C48 17 4 22 29 37']]){
    const btn=document.createElement('button');
    btn.className='tile'+(mode===id?' on':'');
    btn.style.cssText='height:auto;padding:0;border:none;background:transparent';
    btn.setAttribute('aria-pressed',mode===id);
    btn.innerHTML='<span class="timg" style="height:44px;flex:none"><svg aria-hidden="true" width="52" height="42" viewBox="0 0 52 42">'+
      '<path d="'+shape+'" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="4"/>'+
      '</svg></span>'+label;
    btn.onclick=()=>{
      if(mode===id) return;
      const fx=p.fx ||= {};
      fx.driver=id;
      fx[id] ||= {};
      renderParts(); draw(); fxPreview();
    };
    host.lastChild.append(btn);
  }
}

function markPath(p, settings, limit, hint){
  const points=[], pixels=pixelsOf(p), W=img.width, H=img.height;
  if(!pixels.length) return status('请先选出要动的像素');
  const dialog=document.createElement('dialog');
  dialog.style.cssText='background:#212533;color:white;border:1px solid #596481;border-radius:10px';
  dialog.innerHTML='<p></p><canvas></canvas><div><button>撤回一点</button> <button>取消</button> <button>应用</button></div>';
  const cv=dialog.querySelector('canvas'), ctx=cv.getContext('2d');
  const [undo,cancel,ok]=dialog.querySelectorAll('button');
  const scale=Math.min(innerWidth*.8/W,innerHeight*.68/H);
  cv.width=W; cv.height=H;
  cv.style.cssText='image-rendering:pixelated;cursor:crosshair;width:'+W*scale+'px;height:'+H*scale+'px';
  function paint(){
    ctx.clearRect(0,0,W,H); ctx.drawImage(img,0,0);
    ctx.fillStyle='#34ffd866';
    for(const [x,y] of pixels) ctx.fillRect(x,y,1,1);
    ctx.beginPath(); ctx.strokeStyle='#feae34';
    for(const [x,y] of points) ctx.lineTo(x+.5,y+.5);
    ctx.stroke();
    ctx.fillStyle='#ff5722';
    for(const [x,y] of points) ctx.fillRect(x-1,y-1,3,3);
    dialog.querySelector('p').textContent=hint+' · 已选 '+points.length+' 点';
    ok.disabled=points.length<(limit || 2);
  }
  cv.onclick=e=>{
    if(limit && points.length>=limit) return;
    const r=cv.getBoundingClientRect();
    const x=Math.floor((e.clientX-r.left)*W/r.width), y=Math.floor((e.clientY-r.top)*H/r.height);
    if(limit && !pixels.some(a=>a[0]===x && a[1]===y)){
      dialog.querySelector('p').textContent='请点绿色选区里的像素，包括边缘';return;
    }
    if(!points.some(a=>a[0]===x && a[1]===y)) points.push([x,y]);
    paint();
  };
  undo.onclick=()=>{points.pop();paint();};
  cancel.onclick=()=>dialog.close();
  ok.onclick=()=>{settings.points=points;dialog.close();ctlSig='';renderMotion();draw();fxPreview();};
  dialog.onkeydown=e=>e.stopPropagation();dialog.onclose=()=>dialog.remove();
  document.body.append(dialog);dialog.showModal();paint();
}

function mountEffects(ctl,p){
  const mode=p.fx?.driver;
  if(mode){
    const settings=p.fx[mode] ||= {}, box=document.createElement('div');
    ctl.append(box);
    const hint='从固定端点到尾端，弯处可加点';
    box.innerHTML='<p class="hint">'+hint+'</p><button>'+(settings.points?'重选路径':'点选路径')+'</button>';
    box.querySelector('button').onclick=()=>markPath(p,settings,0,hint);
    function slider(label,key,min,max,init){
      const row=document.createElement('label');
      row.className='crow';
      row.innerHTML=label+' <input type="range"><output></output>';
      const input=row.querySelector('input'), out=row.lastChild;
      input.min=min; input.max=max; input.value=settings[key]??init;
      out.value=input.value;
      input.oninput=()=>{settings[key]=+input.value;out.value=input.value;fxPreview();};
      box.append(row);
    }

    const layer=document.createElement('label');
    layer.className='crow';
    layer.innerHTML='<span>摆动图层</span><select aria-label="摆动图层"><option value="front">身体前面</option><option value="back">身体后面</option></select>';
    const pos=layer.querySelector('select');
    pos.value=settings.behind?'back':'front';
    pos.onchange=()=>{settings.behind=pos.value==='back';fxPreview();};
    box.append(layer);
    slider('摆幅','amount',0,100,72);
    slider('尾端延迟','delay',0,100,65);
    const check=document.createElement('input');
    check.type='checkbox';check.checked=!!settings.return_rest;
    check.onchange=()=>{settings.return_rest=check.checked;fxPreview();};
    box.append(check,' 首尾回到原位');
    box.oninput=box.onchange=e=>e.stopPropagation();
  }
  if(mode) mountShadow(ctl,p);
  mountInk(ctl,p);
}

function shadowHex(rgb){
  return Number.isInteger(rgb) && rgb>=0 && rgb<=0xffffff ? '#'+rgb.toString(16).padStart(6,'0') : '';
}

function editShadow(part, sample){
  const m=part.fx.shadow, dlg=document.createElement('dialog');
  dlg.style.cssText='background:#202536;color:#eee;border:1px solid #68738a;border-radius:10px;max-width:90vw';
  dlg.innerHTML=`<div style="display:flex;flex-direction:column;gap:12px">
    <strong>${sample?'点击原图中的阴影色':'选择阴影色'}</strong>
    ${sample?'<canvas style="cursor:crosshair;image-rendering:pixelated;align-self:center"></canvas>':
      '<input type="color" aria-label="选择阴影色" style="width:200px;height:48px;cursor:pointer">'}
    <div class="hint" role="status">${sample?'点一下就能预览。透明区域不能取色。':'点击色块挑颜色，再点「使用此色」。'}</div>
    <div class="row"><button data-cancel>取消</button>${sample?'':'<button data-apply>使用此色</button>'}</div></div>`;
  document.body.appendChild(dlg);
  dlg.onkeydown=e=>e.stopPropagation();
  dlg.onclose=()=>dlg.remove();
  dlg.querySelector('[data-cancel]').onclick=()=>dlg.close();
  function apply(rgb){
    dlg.close();
    if(parts[cur]!==part || part.fx.shadow!==m) return;
    m.shadow_color=rgb;
    m.enabled=true; ctlSig='';renderMotion(); draw(); fxPreview();
  }
  if(sample){
    const c=dlg.querySelector('canvas');
    c.width=img.width; c.height=img.height;
    const scale=Math.min(8,innerWidth*.78/c.width,innerHeight*.62/c.height);
    c.style.width=(c.width*scale)+'px'; c.style.height=(c.height*scale)+'px';
    c.getContext('2d').drawImage(img,0,0);
    c.onclick=e=>{
      const r=c.getBoundingClientRect();
      const x=Math.floor((e.clientX-r.left)*c.width/r.width), y=Math.floor((e.clientY-r.top)*c.height/r.height);
      const rgb=spriteRGB(y*c.width+x);
      if(rgb<0){ dlg.querySelector('.hint').textContent='这里是透明的，请点有颜色的像素。'; return; }
      apply(rgb);
    };
  }else{
    const input=dlg.querySelector('input');
    if(shadowHex(m.shadow_color)) input.value=shadowHex(m.shadow_color);
    dlg.querySelector('[data-apply]').onclick=()=>apply(parseInt(input.value.slice(1),16));
  }
  dlg.showModal();
}

// Keep the light picker modal like markPath and editShadow. No main canvas handlers.
function pickLight(part,shadow,changed){
  const dlg=document.createElement('dialog');
  dlg.style.cssText='background:#202536;color:#eee;border:1px solid #68738a;border-radius:10px;max-width:92vw';
  dlg.innerHTML='<strong>画布点选光源</strong><p class="hint">点一下放置光源，透明处也能点。光源固定在画布上。</p>'+
    '<canvas style="display:block;margin:auto;cursor:crosshair;image-rendering:pixelated;background:#303649"></canvas>'+
    '<p role="status"></p><div class="row"><button>取消</button><button>应用</button></div>';
  const cv=dlg.querySelector('canvas'), ctx=cv.getContext('2d'), [cancel,ok]=dlg.querySelectorAll('button');
  const w=cv.width=img.width,h=cv.height=img.height;
  const scale=Math.min(innerWidth*.76/w,innerHeight*.6/h);
  cv.style.width=w*scale+'px'; cv.style.height=h*scale+'px';
  let point=shadow.light_point;
  function paint(){
    ctx.clearRect(0,0,w,h);ctx.drawImage(img,0,0);
    ok.disabled=!point;
    dlg.querySelector('[role=status]').textContent=point?'光源位置 ('+point.join(', ')+')':'请选择位置';
    if(!point) return;
    ctx.beginPath();ctx.arc(point[0]+.5,point[1]+.5,7/scale,0,2*Math.PI);
    ctx.fillStyle='#ffda58';ctx.fill();ctx.strokeStyle='#25202a';ctx.lineWidth=2/scale;ctx.stroke();
  }
  cv.onclick=e=>{
    const r=cv.getBoundingClientRect();
    point=[Math.min(w-1,Math.floor((e.clientX-r.left)*w/r.width)),Math.min(h-1,Math.floor((e.clientY-r.top)*h/r.height))];
    paint();
  };
  dlg.onkeydown=e=>e.stopPropagation();
  dlg.onclose=()=>dlg.remove();
  cancel.onclick=()=>dlg.close();
  ok.onclick=()=>{
    dlg.close();
    if(parts[cur]!==part || part.fx?.shadow!==shadow || !point) return;
    shadow.light_point=point;changed();
  };
  document.body.append(dlg);dlg.showModal();paint();
}

function mountShadow(ctl,p){
  const m=p.fx.shadow ||= {}, box=document.createElement('div');
  m.method='path';
  const color=shadowHex(m.shadow_color);
  box.innerHTML='<hr><label><input type="checkbox"> 路径阴影</label> <span></span> <button>吸管</button> <button>选色</button><div class="hint">每个部件使用一种阴影色。先选色并开启，再调方向。</div>';
  box.querySelector('span').textContent=color || '未选色';
  const check=box.querySelector('input');
  check.checked=!!(color && m.enabled);
  check.onchange=()=>{if(!color){check.checked=false;editShadow(p,false);return;}m.enabled=check.checked;fxPreview();};
  box.querySelectorAll('button').forEach((btn,i)=>btn.onclick=()=>editShadow(p,!i));
  function options(label,key,values,initial='medium'){
    const select=document.createElement('select');
    for(const [id,name] of Object.entries(values)) select.add(new Option(name,id));
    select.setAttribute('aria-label',label.trim());
    select.value=m[key] || initial;
    select.onchange=()=>{m[key]=select.value;fxPreview();};
    box.append(label,select);
    return select;
  }
  const panel=document.createElement('div');
  panel.style.margin='8px 0';
  panel.innerHTML='<div class="hint">优化路径法 · 光从哪里照来？</div>'+
    '<div class="tiles" style="grid-template-columns:repeat(3,1fr);align-items:center;text-align:center"></div>'+
    '<button style="width:100%">画布点选光源</button><div class="hint" role="status"></div>';
  const grid=panel.querySelector('.tiles'), pick=panel.querySelector('button');
  const directions=[['左上',315],['上',0],['右上',45],['左',270],null,['右',90],['左下',225],['下',180],['右下',135]];
  function syncLight(){
    const angle=m.light_angle??0, point=m.light_point;
    for(const btn of panel.querySelectorAll('button')){
      const selected=btn===pick ? !!point : !point && angle===+btn.dataset.angle;
      btn.setAttribute('aria-pressed',selected);
      btn.style.background=selected?'var(--acc)':'';
      btn.style.color=selected?'var(--bg-0)':'';
    }
    grid.querySelector('span').textContent=point?'☀':angle+'°';
    panel.lastChild.textContent=point?'固定光源 ('+point.join(', ')+') · 点方向键改回平行光':'方向固定在画布上，不随部件转动';
  }
  for(const item of directions){
    if(!item){grid.append(document.createElement('span'));continue;}
    const [label,angle]=item, btn=document.createElement('button');
    btn.textContent=label; btn.dataset.angle=angle;
    btn.onclick=()=>{delete m.light_point;m.light_angle=angle;syncLight();fxPreview();};
    grid.append(btn);
  }
  pick.onclick=()=>pickLight(p,m,()=>{syncLight();fxPreview();});
  syncLight();
  box.append(panel);
  options('范围 ','shadow_size',{light:'小',medium:'中',full:'大'});
  options(' 阶梯 ','shadow_edge',{fine:'细密',medium:'适中',long:'疏朗'});
  box.onchange=box.oninput=e=>e.stopPropagation();
  ctl.append(box);
}
