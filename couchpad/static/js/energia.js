let act='shutdown',left=0,label='';
async function go(path,body,confirmMsg,okMsg){
  if(confirmMsg && !confirm(confirmMsg))return;
  const r=await api(path,body||{});
  if(r&&r.ok){msg(okMsg||'Listo');loadTimer()}else msg((r&&r.error)||'Error');
}
// todo espera 15 s: se puede cancelar acá o desde el aviso que aparece en la PC
$('off').onclick=()=>go('/api/power/shutdown',{},'¿Apagar la PC?','Se apaga en 15 s');
$('restart').onclick=()=>go('/api/power/restart',{},'¿Reiniciar la PC?','Se reinicia en 15 s');
$('sleep').onclick=()=>go('/api/power/sleep',{},'¿Suspender la PC?','Se suspende en 15 s');
$('lock').onclick=()=>go('/api/power/lock',{},null,'Se bloquea en 15 s');
$('cancel').onclick=()=>go('/api/power/cancel',{},null,'Cancelado');
document.querySelectorAll('#acts button').forEach(b=>b.onclick=()=>{act=b.dataset.a;document.querySelectorAll('#acts button').forEach(x=>x.classList.toggle('sel',x===b))});
const word=()=>act==='sleep'?'Suspender':'Apagar';
const fmtMin=m=>m>=60?Math.floor(m/60)+' h'+(m%60?' '+m%60+' min':''):m+' min';
function sched(m){if(!(m>0&&m<=1440)){msg('Poné entre 1 y 1440 minutos');return}
  go('/api/power/'+act,{minutes:m},word()+' la PC en '+fmtMin(m)+'?',word()==='Apagar'?'Apagado programado':'Suspensión programada')}
document.querySelectorAll('#mins button').forEach(b=>b.onclick=()=>sched(+b.dataset.m));
$('go').onclick=()=>sched(+$('custom').value);
function fmtLeft(s){const h=Math.floor(s/3600),m=Math.floor(s%3600/60),x=s%60;return (h?h+':'+String(m).padStart(2,'0'):m)+':'+String(x).padStart(2,'0')}
function draw(){
  $('pend').hidden=!left;
  if(left){$('pendL').textContent=fmtLeft(left);}
}
let wasPending=false;
async function loadTimer(){
  const t=await api('/api/power/timer');if(!t)return;
  left=t.action?t.left:0;
  if(t.action){
    const at=new Date(t.at*1000);
    $('pendT').textContent=t.countdown?'La PC se va a '+t.label+' en':
      'La PC se va a '+t.label+' a las '+at.toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'})+' — faltan';
    $('pendH').textContent=t.countdown?'También podés cancelarlo desde el aviso en la PC':'15 s antes aparece un aviso en la PC para cancelarlo';
  }else if(wasPending&&t.cancelled_pc)msg('Cancelado desde la PC');
  wasPending=!!t.action;
  draw();
}
// la cuenta regresiva corre en el celular; al servidor se le pregunta cada
// 3 s (así se entera enseguida si lo cancelaron desde la PC)
setInterval(()=>{if(left>0){left--;draw()}},1000);
poll(loadTimer,3000);
