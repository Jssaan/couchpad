function tag(t,on){const s=document.createElement('span');s.className='tag'+(on?' on':'');s.textContent=t;return s}
async function load(){
  const r=await api('/api/windows');
  const box=$('list');
  if(!r)return;
  box.textContent='';
  if(r.error){box.innerHTML='<div class="card mut"></div>';box.firstChild.textContent=r.error;return}
  if(!r.apps.length){box.innerHTML='<div class="card mut">No hay ventanas abiertas</div>';return}
  r.apps.forEach(a=>{
    const c=document.createElement('div');c.className='card app';
    const top=document.createElement('div');top.className='top';
    const n=document.createElement('div');const nm=document.createElement('span');nm.className='n';nm.textContent=a.name;n.append(nm);
    if(a.active)n.append(tag('en uso',true));
    if(a.audio)n.append(tag('🔊 sonando',true));
    if(a.windows.every(w=>w.minimized))n.append(tag('minimizada'));
    top.append(n);c.append(top);
    const meta=document.createElement('div');meta.className='meta';
    meta.textContent='CPU '+a.cpu+'% · RAM '+(a.mb>=1000?(a.mb/1000).toFixed(1)+' GB':a.mb+' MB')+(a.since?' · abierta hace '+a.since:'')+(a.procs>1?' · '+a.procs+' procesos':'');
    c.append(meta);
    const ul=document.createElement('ul');
    a.windows.forEach(w=>{
      const li=document.createElement('li');
      const t=document.createElement('span');t.textContent=(w.minimized?'▁ ':'')+w.title;
      const b=document.createElement('button');b.className='x';b.textContent='✕';b.title='Cerrar esta ventana';
      b.onclick=async()=>{await api('/api/windows/close',{hwnd:w.hwnd});setTimeout(load,600)};
      li.append(t,b);ul.append(li);
    });
    c.append(ul);box.append(c);
  });
}
poll(load,4000);
