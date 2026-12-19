// Portal: botón "Salir" (cierra la sesión y, en modo a pedido, apaga el panel)
$('out').onclick=async()=>{
  await fetch('/logout',{method:'POST',headers:{'X-CSRF-Token':csrf}});
  location='/login';
};
