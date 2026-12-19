function fmt(ts){
  const d=new Date(ts*1000),t=d.toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'});
  return d.toDateString()===new Date().toDateString()?t:d.toLocaleDateString([],{day:'numeric',month:'numeric'})+' '+t;
}
async function load(){
  const r=await api('/api/activity?limit=100');
  const ul=$('list');ul.textContent='';
  if(!r||!r.events.length){ul.innerHTML='<li class="mut">Sin eventos todavía</li>';return}
  r.events.forEach(e=>{
    const li=document.createElement('li');
    const a=document.createElement('span');a.textContent=(e.type==='app_abierta'?'▶ ':e.type==='app_cerrada'?'■ ':'• ')+e.detail;
    const b=document.createElement('span');b.className='mut';b.textContent=fmt(e.ts);
    li.append(a,b);ul.append(li);
  });
}
async function loadCfg(){const c=await api('/api/config');if(c)$('logToggle').checked=c.log_activity}
$('logToggle').onchange=async e=>{await api('/api/config',{log_activity:e.target.checked})};
$('clear').onclick=async()=>{if(!confirm('¿Borrar todo el historial?'))return;await api('/api/activity/clear',{});load()};
loadCfg();poll(load,5000);
