// Utilidades comunes de todas las páginas: $, api(), msg(), poll() y el
// latido que mantiene encendido el panel mientras hay una página abierta.

const $=id=>document.getElementById(id);
const csrf=(document.querySelector('meta[name=csrf]')||{}).content||'';
async function api(path,body){
  const r=await fetch(path,{method:body===undefined?'GET':'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:body===undefined?undefined:JSON.stringify(body)});
  if(r.status===401){location='/login';return null}
  return r.json();
}
setInterval(()=>{if(!document.hidden)fetch('/api/ping',{cache:'no-store'}).catch(()=>{})},60000);
const msg=(t,el)=>{const m=el||$('msg');if(!m)return;m.textContent=t;setTimeout(()=>{if(m.textContent===t)m.textContent=''},5000)};
// Consulta cada `ms` solo mientras la página está visible: si apagás la
// pantalla, cambiás de pestaña o salís, deja de pedirle datos a la PC.
function poll(fn,ms){
  let iv=null;
  const on=()=>{if(iv===null&&!document.hidden){fn();iv=setInterval(fn,ms)}};
  const off=()=>{clearInterval(iv);iv=null};
  document.addEventListener('visibilitychange',()=>document.hidden?off():on());
  window.addEventListener('pagehide',off);
  window.addEventListener('pageshow',on);
  on();
}
