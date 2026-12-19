let data=[],sortKey='mb',desc=true;
function draw(){
  const rows=[...data].sort((a,b)=>desc?b[sortKey]-a[sortKey]||(''+b.name).localeCompare(a.name):a[sortKey]-b[sortKey]);
  if(typeof data[0]?.[sortKey]==='string')rows.sort((a,b)=>desc?b[sortKey].localeCompare(a[sortKey]):a[sortKey].localeCompare(b[sortKey]));
  $('count').textContent=data.length+' procesos';
  const tb=$('rows');tb.textContent='';
  rows.slice(0,150).forEach(p=>{
    const tr=document.createElement('tr');
    [p.name,p.cpu+'%',p.mb+' MB'].forEach(v=>{const td=document.createElement('td');td.textContent=v;tr.append(td)});
    const td=document.createElement('td');const b=document.createElement('button');b.className='x';b.textContent='✕';
    b.onclick=async()=>{if(!confirm('¿Cerrar '+p.name+'?'))return;const r=await api('/api/processes/kill',{pid:p.pid});if(r&&r.error)msg(r.error);else setTimeout(load,500)};
    td.append(b);tr.append(td);tb.append(tr);
  });
}
document.querySelectorAll('th[data-k]').forEach(th=>th.onclick=()=>{const k=th.dataset.k;if(sortKey===k)desc=!desc;else{sortKey=k;desc=true}draw()});
async function load(){const r=await api('/api/processes');if(r&&r.processes){data=r.processes;draw()}}
poll(load,3000);
