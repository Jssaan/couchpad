let dragging=false;
function btn(txt,cls,enabled,fn){const b=document.createElement('button');b.textContent=txt;if(cls)b.className=cls;b.disabled=!enabled;b.onclick=fn;return b}
async function cmd(id,a){const r=await api('/api/media/'+a,{id});if(r&&r.error)msg(r.error);setTimeout(load,350)}
function render(r){
  const box=$('list');box.textContent='';
  if(r.error&&!r.sessions.length){box.innerHTML='<div class="card mut"></div>';box.firstChild.textContent=r.error;return}
  if(!r.sessions.length){box.innerHTML='<div class="card mut">No hay nada reproduciéndose. Abrí Spotify, YouTube o cualquier reproductor.</div>';return}
  r.sessions.forEach(x=>{
    const c=document.createElement('div');c.className='card ses';
    const ap=document.createElement('div');ap.className='app';
    const a1=document.createElement('span');a1.textContent=x.app;const a2=document.createElement('span');a2.textContent=x.status;
    ap.append(a1,a2);
    const ti=document.createElement('div');ti.className='ti';ti.textContent=x.title||'(sin título)';
    const ar=document.createElement('div');ar.className='ar';ar.textContent=x.artist;
    const ctl=document.createElement('div');ctl.className='ctl';
    const playing=x.status==='reproduciendo';
    ctl.append(btn('⏮','',x.can_prev,()=>cmd(x.id,'prev')),btn(playing?'⏸':'▶','pp',x.can_toggle,()=>cmd(x.id,'toggle')),btn('⏭','',x.can_next,()=>cmd(x.id,'next')));
    c.append(ap,ti);if(x.artist)c.append(ar);c.append(ctl);box.append(c);
  });
}
function renderVol(v){if(!v)return;$('volC').hidden=false;if(!dragging)$('vol').value=v.level;$('volT').textContent=v.muted?'silenciado':v.level+'%';$('mute').textContent=v.muted?'Quitar silencio':'Silenciar'}
async function load(){const r=await api('/api/media');if(!r)return;render(r);renderVol(r.volume)}
let t;$('vol').addEventListener('input',e=>{dragging=true;$('volT').textContent=e.target.value+'%';clearTimeout(t);t=setTimeout(async()=>{await api('/api/volume',{level:+e.target.value});dragging=false},150)});
$('mute').onclick=async()=>{const v=await api('/api/mute',{});if(v&&v.error)msg(v.error);else renderVol(v)};
poll(load,3000);
