const C=$('ctl'),scr=$('scr'),shot=$('shot'),area=$('area'),kb=$('kb');
let natW=0,natH=0;

// ---------- medidas: todo se calcula acá (Safari no acomoda bien alturas
// automáticas). La pantalla usa todo el ancho con la proporción del monitor
// y lo de abajo se queda con el resto.
function layout(){
  const H=Math.round(window.visualViewport?visualViewport.height:innerHeight),W=C.clientWidth;
  document.documentElement.style.setProperty('--app-h',H+'px');
  if(scrollY)scrollTo(0,0);
  const top=C.querySelector('.top'),topH=top.offsetTop+top.offsetHeight;
  const ar=natW?natW/natH:16/9,avail=H-topH;
  let sw,sh,aw,ah;
  const land=W>H*1.15;C.classList.toggle('land',land);
  if(land){
    sh=avail-10;sw=sh*ar;if(sw>W*.66){sw=W*.66;sh=sw/ar}
    aw=W-sw-10;ah=avail;
  }else{
    // lo mínimo que necesitan las teclas y el campo de abajo (el touchpad
    // usa lo que sobre)
    const minArea=$('kbA').offsetHeight+28;
    sw=W;sh=sw/ar;if(sh>avail-minArea){sh=Math.max(90,avail-minArea);sw=Math.min(W,sh*ar)}
    aw=W;ah=avail-sh;
  }
  Object.assign(scr.style,{width:Math.round(sw)+'px',height:Math.round(sh)+'px'});
  Object.assign(area.style,{width:Math.round(aw)+'px',height:Math.max(0,Math.round(ah))+'px'});
  clampPan();apply();
}
(window.visualViewport||window).addEventListener('resize',layout);
if(window.visualViewport)visualViewport.addEventListener('scroll',()=>{if(scrollY)scrollTo(0,0)});
window.addEventListener('orientationchange',()=>setTimeout(layout,300));


// ---------- vibración (Android; iPhone no lo permite)
const buzz=p=>{if(navigator.vibrate)try{navigator.vibrate(p)}catch(e){}};

// ---------- pantalla del celular siempre encendida mientras estás acá.
// Sin HTTPS el navegador no deja pedirlo; un video mudo de 1 s en bucle,
// generado en el momento, logra lo mismo.
let wl=null,nsv=null,nsBusy=false;
async function awake(){
  if(document.hidden)return;
  if('wakeLock' in navigator){try{if(!wl){wl=await navigator.wakeLock.request('screen');wl.onrelease=()=>{wl=null}}}catch(e){}return}
  try{
    if(!nsv&&!nsBusy){nsBusy=true;nsv=await loopVideo()}
    if(nsv&&nsv.paused)await nsv.play();
  }catch(e){}finally{nsBusy=false}
}
function loopVideo(){return new Promise((ok,ko)=>{
  const c=document.createElement('canvas');c.width=c.height=16;const g=c.getContext('2d');
  let rec;try{rec=new MediaRecorder(c.captureStream(15))}catch(e){return ko(e)}
  const parts=[];let n=0;const iv=setInterval(()=>{g.fillStyle=n++%2?'#000':'#020202';g.fillRect(0,0,16,16)},66);
  rec.ondataavailable=e=>{if(e.data.size)parts.push(e.data)};
  rec.onstop=()=>{clearInterval(iv);const v=document.createElement('video');
    v.muted=true;v.loop=true;v.playsInline=true;v.setAttribute('playsinline','');v.setAttribute('muted','');
    v.style.cssText='position:fixed;left:0;bottom:0;width:2px;height:2px;opacity:.01;pointer-events:none';
    v.src=URL.createObjectURL(new Blob(parts,{type:rec.mimeType||'video/webm'}));document.body.append(v);ok(v)};
  rec.start();setTimeout(()=>rec.stop(),1000);
})}
document.addEventListener('pointerdown',awake,{passive:true});
document.addEventListener('visibilitychange',()=>{if(!document.hidden)awake()});

// ---------- envío: junta todo lo de un cuadro en un solo pedido; nunca
// hay más de un pedido en camino.
const Q=[];let mx=0,my=0,sy=0,abs=null,busy=false,sched=false;
function commit(){
  if(abs){Q.push(['a',abs[0],abs[1]]);abs=null}
  const ix=Math.trunc(mx),iy=Math.trunc(my);if(ix||iy){Q.push(['m',ix,iy]);mx-=ix;my-=iy}
  const is=Math.trunc(sy);if(is){Q.push(['s',is]);sy-=is}
}
function send(ev){commit();if(ev)Q.push(ev);kick()}
function kick(){if(!sched){sched=true;requestAnimationFrame(flush)}}
async function flush(){
  sched=false;if(busy)return;commit();if(!Q.length)return;
  const batch=Q.splice(0,300);busy=true;
  try{
    const r=await fetch('/api/input',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify({ev:batch})});
    if(r.status===401){location='/login';return}
    if(!r.ok){const e=await r.json().catch(()=>({}));msg(e.error||'Error')}
  }catch(e){msg('Sin conexión con la PC')}
  finally{busy=false;if(Q.length||abs||Math.trunc(mx)||Math.trunc(my)||Math.trunc(sy))kick()}
}

// ---------- touchpad
const sens=+(localStorage.sens||16),pad=$('pad'),pts=new Map();
let t0=0,moved=false,maxPts=0,dragging=false,lastTapT=0,lastTapX=0,lastTapY=0,twoDone=false,sx0=0,sy0=0;
pad.addEventListener('contextmenu',e=>e.preventDefault());
pad.addEventListener('pointerdown',e=>{
  pad.setPointerCapture(e.pointerId);
  pts.set(e.pointerId,{x:e.clientX,y:e.clientY,t:e.timeStamp});
  if(pts.size===1){
    t0=e.timeStamp;moved=false;maxPts=1;twoDone=false;sx0=e.clientX;sy0=e.clientY;
    if(e.timeStamp-lastTapT<300&&Math.hypot(e.clientX-lastTapX,e.clientY-lastTapY)<40){dragging=true;pad.classList.add('drag');send(['d','left']);buzz([12,40,12])}
  }else{maxPts=Math.max(maxPts,pts.size)}
});
pad.addEventListener('pointermove',e=>{
  const p=pts.get(e.pointerId);if(!p)return;
  const dx=e.clientX-p.x,dy=e.clientY-p.y,dt=Math.max(1,e.timeStamp-p.t);
  p.x=e.clientX;p.y=e.clientY;p.t=e.timeStamp;
  if(Math.hypot(e.clientX-sx0,e.clientY-sy0)>8)moved=true;
  if(pts.size===1&&maxPts===1){
    const f=sens/10*(1+Math.min(3,Math.hypot(dx,dy)/dt*1.2));  // aceleración
    mx+=dx*f;my+=dy*f;kick();
  }else if(pts.size>=2){sy+=-dy*4/pts.size;kick()}
});
function end(e){
  if(!pts.has(e.pointerId))return;
  pts.delete(e.pointerId);
  const dur=e.timeStamp-t0;
  if(maxPts>=2){if(!twoDone&&!moved&&dur<300){send(['c','right']);buzz(25)}twoDone=true}
  else if(pts.size===0){
    if(dragging){dragging=false;pad.classList.remove('drag');send(['u','left'])}
    else if(!moved&&dur<250){send(['c','left']);buzz(8);lastTapT=e.timeStamp;lastTapX=e.clientX;lastTapY=e.clientY}
  }
}
pad.addEventListener('pointerup',end);pad.addEventListener('pointercancel',end);

// ---------- franja de scroll
const strip=$('strip');let sid=null,sLast=0,sPos=0,sAcc=0;
strip.addEventListener('contextmenu',e=>e.preventDefault());
strip.addEventListener('pointerdown',e=>{strip.setPointerCapture(e.pointerId);sid=e.pointerId;sLast=e.clientY;sAcc=0;strip.classList.add('on');buzz(5)});
strip.addEventListener('pointermove',e=>{
  if(e.pointerId!==sid)return;
  const dy=e.clientY-sLast;sLast=e.clientY;
  sy+=-dy*3;sPos+=dy;strip.style.backgroundPositionY=sPos+'px';kick();
  sAcc+=Math.abs(dy);if(sAcc>40){sAcc=0;buzz(3)}
});
const sEnd=e=>{if(e.pointerId===sid){sid=null;strip.classList.remove('on')}};
strip.addEventListener('pointerup',sEnd);strip.addEventListener('pointercancel',sEnd);

// ---------- teclado en vivo: manda la diferencia entre lo escrito y lo
// anterior. Un carácter invisible al principio detecta el borrado aunque
// el campo parezca vacío.
const Z='\u200b';let prev=Z,composing=false,idle;
kb.value=Z;
function syncKb(){
  let v=kb.value;
  if(!v.startsWith(Z)){send(['k','backspace']);v=Z+v.replace(/\u200b/g,'');kb.value=v;prev=v;return}
  const a=Array.from(prev),b=Array.from(v);let i=0;
  while(i<a.length&&i<b.length&&a[i]===b[i])i++;
  for(let k=0;k<a.length-i;k++)send(['k','backspace']);
  const add=b.slice(i).join('');if(add)send(['t',add]);
  prev=v;
  clearTimeout(idle);idle=setTimeout(()=>{if(!composing){kb.value=Z;prev=Z}},2500);
}
kb.addEventListener('compositionstart',()=>composing=true);
kb.addEventListener('compositionend',()=>{composing=false;syncKb()});
kb.addEventListener('input',()=>{if(!composing)syncKb()});
kb.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();syncKb();send(['k','enter']);kb.value=Z;prev=Z}});
kb.addEventListener('focus',()=>{kb.value=Z;prev=Z});
// las teclas especiales no le sacan el foco al campo (el teclado no se cierra)
function keepKb(b,fn){
  let had=false;
  b.addEventListener('mousedown',e=>e.preventDefault());
  b.addEventListener('pointerdown',()=>{had=document.activeElement===kb});
  b.addEventListener('click',()=>{fn();if(had)kb.focus()});
}
document.querySelectorAll('#kbA [data-k]').forEach(b=>keepKb(b,()=>{send(['k',b.dataset.k]);buzz(6)}));
keepKb($('moreBtn'),()=>{$('more').hidden=!$('more').hidden;$('moreBtn').classList.toggle('on',!$('more').hidden);layout()});

// ---------- pantalla: tocás la imagen y la PC hace clic ahí mismo.
// tocar: clic · mantener: clic derecho · doble toque y arrastrar: arrastrar
// 2 dedos: zoom y mover · tocar con 2 dedos: clic derecho
let box=null,cur=null,url=null,z=1,tx=0,ty=0;
function clampPan(){
  const W=scr.clientWidth,H=scr.clientHeight;
  tx=Math.min(0,Math.max(W-W*z,tx));ty=Math.min(0,Math.max(H-H*z,ty));
}
function apply(){shot.style.transform=`translate(${tx}px,${ty}px) scale(${z})`;$('zb').textContent=(z<1.05?1:Math.round(z*10)/10)+'×'}
// con zoom, la vista se mueve sola para que el puntero no se salga
function followCursor(force){
  if(!cur||!box||z<=1.05||sp.size)return false;
  const W=scr.clientWidth,H=scr.clientHeight;
  const fx=(cur[0]-box[0])/(box[2]-box[0]),fy=(cur[1]-box[1])/(box[3]-box[1]);
  if(fx<0||fx>1||fy<0||fy>1)return false;
  const x=tx+fx*W*z,y=ty+fy*H*z;
  if(!force&&x>W*.22&&x<W*.78&&y>H*.22&&y<H*.78)return true;
  tx=W/2-fx*W*z;ty=H/2-fy*H*z;
  shot.classList.add('smooth');clampPan();apply();return true;
}
// botón de zoom: 1× → 2× → 3× → 1×
$('zb').addEventListener('click',()=>{
  const W=scr.clientWidth,H=scr.clientHeight,cx=(W/2-tx)/z,cy=(H/2-ty)/z;
  z=z<1.5?2:z<2.5?3:1;tx=W/2-cx*z;ty=H/2-cy*z;
  shot.classList.add('smooth');if(!followCursor(true)){clampPan();apply()}
});
function toPC(x,y){
  if(!box)return null;
  const r=shot.getBoundingClientRect(),fx=(x-r.left)/r.width,fy=(y-r.top)/r.height;
  if(fx<0||fx>1||fy<0||fy>1)return null;
  return[Math.round(box[0]+fx*(box[2]-box[0]-1)),Math.round(box[1]+fy*(box[3]-box[1]-1))];
}
const sp=new Map();
let sT0=0,sMoved=false,sMax=0,sDrag=false,sLong=null,sLongDone=false,sLastTap=0,sLX=0,sLY=0,sX0=0,sY0=0,pinch=null;
function pinchState(){
  const [a,b]=[...sp.values()],r=scr.getBoundingClientRect();
  return{d:Math.max(1,Math.hypot(a.x-b.x,a.y-b.y)),x:(a.x+b.x)/2-r.left,y:(a.y+b.y)/2-r.top};
}
scr.addEventListener('contextmenu',e=>e.preventDefault());
scr.addEventListener('pointerdown',e=>{
  shot.classList.remove('smooth');
  scr.setPointerCapture(e.pointerId);
  sp.set(e.pointerId,{x:e.clientX,y:e.clientY});
  if(sp.size===1){
    sT0=e.timeStamp;sMoved=false;sMax=1;sLongDone=false;sX0=e.clientX;sY0=e.clientY;
    const p=toPC(e.clientX,e.clientY);if(!p)return;
    if(e.timeStamp-sLastTap<300&&Math.hypot(e.clientX-sLX,e.clientY-sLY)<40){sDrag=true;abs=p;send(['d','left']);buzz([12,40,12])}
    else{clearTimeout(sLong);sLong=setTimeout(()=>{if(!sMoved&&sp.size===1&&!sDrag){sLongDone=true;abs=p;send(['c','right']);buzz(25)}},500)}
  }else{sMax=Math.max(sMax,sp.size);clearTimeout(sLong);if(sp.size===2)pinch=pinchState()}
});
scr.addEventListener('pointermove',e=>{
  const p=sp.get(e.pointerId);if(!p)return;
  const dx=e.clientX-p.x,dy=e.clientY-p.y;p.x=e.clientX;p.y=e.clientY;
  if(!sMoved&&Math.hypot(e.clientX-sX0,e.clientY-sY0)>10){sMoved=true;clearTimeout(sLong)}
  if(sp.size>=2&&pinch){
    const n=pinchState(),nz=Math.min(6,Math.max(1,z*n.d/pinch.d));
    tx=n.x-(pinch.x-tx)/z*nz;ty=n.y-(pinch.y-ty)/z*nz;z=nz;   // lo que está bajo los dedos queda bajo los dedos
    pinch=n;sMoved=true;clampPan();apply();
  }else if(sp.size===1){
    if(sDrag){const q=toPC(e.clientX,e.clientY);if(q){abs=q;kick()}}
    else if(sMoved&&z>1){tx+=dx;ty+=dy;clampPan();apply()}
  }
});
function sEndScr(e){
  if(!sp.has(e.pointerId))return;
  sp.delete(e.pointerId);clearTimeout(sLong);
  if(sp.size<2)pinch=null;
  if(sp.size)return;
  const dur=e.timeStamp-sT0;
  if(sDrag){sDrag=false;const q=toPC(e.clientX,e.clientY);if(q)abs=q;send(['u','left'])}
  else if(sMax>=2){if(!sMoved&&dur<300){const q=toPC(sX0,sY0);if(q){abs=q;send(['c','right']);buzz(25)}}}
  else if(!sMoved&&!sLongDone&&dur<300){
    const q=toPC(e.clientX,e.clientY);
    if(q){abs=q;send(['c','left']);buzz(8);sLastTap=e.timeStamp;sLX=e.clientX;sLY=e.clientY}
  }
}
scr.addEventListener('pointerup',sEndScr);scr.addEventListener('pointercancel',sEndScr);

// ---------- vista en vivo: siempre encendida mientras la página está
// abierta y visible; pide un cuadro apenas llega el anterior (hasta ~8/s).
const MIN_MS=120;let streaming=true,running=false;
async function frame(){
  const r=await fetch('/api/screenshot?small=1&m=-1&t='+Date.now());
  if(r.status===401){location='/login';return false}
  if(!r.ok)return true;
  const b=r.headers.get('X-Box'),c=r.headers.get('X-Cursor');
  const u=URL.createObjectURL(await r.blob());
  await new Promise(ok=>{shot.onload=shot.onerror=ok;shot.src=u});
  if(url)URL.revokeObjectURL(url);url=u;
  box=b?b.split(',').map(Number):null;cur=c?c.split(',').map(Number):null;
  if(shot.naturalWidth!==natW||shot.naturalHeight!==natH){natW=shot.naturalWidth;natH=shot.naturalHeight;z=1;tx=ty=0;layout()}
  $('ph').hidden=true;
  followCursor(false);
  return true;
}
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function run(){
  if(running)return;running=true;
  try{
    while(streaming&&!document.hidden){
      const t=performance.now();
      let ok=true;try{ok=await frame()}catch(e){await wait(1000)}
      if(!ok)break;
      await wait(Math.max(0,MIN_MS-(performance.now()-t)));
    }
  }finally{running=false}
}
document.addEventListener('visibilitychange',()=>{if(streaming&&!document.hidden)run()});
window.addEventListener('pagehide',()=>{streaming=false});
window.addEventListener('pageshow',e=>{if(e.persisted){streaming=true;run()}});

layout();
run();
