// Vincular este celular: pide permiso a la PC y espera la respuesta.
const $=id=>document.getElementById(id);
let req=null,timer=null;

function err(t){const e=$('err');e.textContent=t||'';e.hidden=!t}
function reset(t){req=null;clearTimeout(timer);$('start').hidden=false;$('wait').hidden=true;err(t)}

$('pair').addEventListener('click',async()=>{
  err('');$('pair').disabled=true;
  try{
    const r=await fetch('/pair/request',{method:'POST',headers:{'X-Couchpad':'1'}});
    const j=await r.json();
    if(!r.ok){err(j.error||'No se pudo pedir la vinculación.');return}
    req=j.id;$('code').textContent=j.code;
    $('start').hidden=true;$('wait').hidden=false;
    timer=setTimeout(check,1500);
  }catch(e){err('No se pudo conectar con la PC.')}
  finally{$('pair').disabled=false}
});
$('cancel').addEventListener('click',()=>reset(''));

async function check(){
  if(!req)return;
  try{
    const j=await (await fetch('/pair/status?id='+encodeURIComponent(req),{cache:'no-store'})).json();
    if(j.status==='approved'){location.replace('/');return}
    if(j.status==='denied'){reset('La PC rechazó la conexión.');return}
    if(j.status!=='pending'){reset('La solicitud venció. Probá de nuevo.');return}
  }catch(e){}
  timer=setTimeout(check,1500);
}
