// Solo captura cuando tocás el botón: no hay actualización automática.
let mon=0,url=null;
async function loadMons(){
  const r=await api('/api/monitors');if(!r)return;
  const box=$('mons');box.textContent='';
  const list=r.monitors.length>1?[{n:0,label:'Todas'}].concat(r.monitors.map(m=>({n:m.n,label:'Pantalla '+m.n+(m.primary?' (principal)':'')}))):[];
  if(r.monitors.length>1&&!mon)mon=(r.monitors.find(m=>m.primary)||r.monitors[0]).n;
  list.forEach(m=>{const b=document.createElement('button');b.textContent=m.label;b.classList.toggle('sel',m.n===mon);
    b.onclick=()=>{mon=m.n;loadMons();snap()};box.append(b)});
  box.hidden=!list.length;
}
async function snap(){
  $('snap').disabled=true;$('snap').textContent='Capturando...';
  try{
    const r=await fetch('/api/screenshot?m='+mon+'&t='+Date.now());
    if(r.status===401){location='/login';return}
    if(!r.ok){const e=await r.json().catch(()=>({}));msg(e.error||'No se pudo capturar');return}
    const b=await r.blob();if(url)URL.revokeObjectURL(url);url=URL.createObjectURL(b);
    $('shot').src=url;$('full').href=url;$('imgC').hidden=false;
    $('when').textContent='Capturada '+new Date().toLocaleTimeString()+' · tocála para verla completa';
  }finally{$('snap').disabled=false;$('snap').textContent='📸 Capturar'}
}
$('snap').onclick=snap;
loadMons();
