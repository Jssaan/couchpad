let dragging=false;
function bar(id,p){$(id).style.width=p+'%'}
function render(s){
  $('cpuT').textContent=s.cpu+'%';bar('cpuB',s.cpu);
  $('ramT').textContent=s.ram.used_gb+' / '+s.ram.total_gb+' GB';bar('ramB',s.ram.percent);
  $('dskT').textContent=s.disk.free_gb+' GB libres';bar('dskB',s.disk.percent);
  if(s.battery){$('batC').hidden=false;$('batT').textContent=s.battery.percent+'%'+(s.battery.plugged?' (cargando)':'');bar('batB',s.battery.percent)}
  $('netT').textContent='↑ '+s.net.up_kbs+' KB/s  ↓ '+s.net.down_kbs+' KB/s';
  $('up').textContent=s.uptime;
  if(s.volume){$('volC').hidden=false;if(!dragging)$('vol').value=s.volume.level;$('volT').textContent=s.volume.muted?'silenciado':s.volume.level+'%';$('mute').textContent=s.volume.muted?'Quitar silencio':'Silenciar'}
}
async function tick(){try{const s=await api('/api/resources');if(s)render(s)}catch(e){msg('Sin conexión con la PC')}}
let t;$('vol').addEventListener('input',e=>{dragging=true;$('volT').textContent=e.target.value+'%';clearTimeout(t);t=setTimeout(async()=>{await api('/api/volume',{level:+e.target.value});dragging=false},150)});
$('mute').onclick=async()=>{const v=await api('/api/mute',{});if(v&&v.error)msg(v.error);tick()};
poll(tick,2500);
