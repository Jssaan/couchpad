"""Portero de Couchpad: arranca el panel solo cuando lo abrís desde el celular.

Es lo único que queda corriendo todo el tiempo (se inicia con Windows).
Mientras espera está bloqueado esperando una conexión: 0 % de CPU y unos
14 MB de RAM, sin ícono. Cuando llega una conexión:

  1. Responde con una página "Iniciando el panel..." que se recarga sola.
  2. Suelta el puerto y arranca el panel completo (con su ícono en la
     bandeja, en "iconos ocultos").
  3. Espera a que el panel se apague (lo hace solo tras unos minutos sin
     uso, o desde el ícono) y vuelve a esperar.

Solo usa la librería estándar a propósito, para pesar lo mínimo.
"""
import ctypes
import ipaddress
import json
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

from . import config

STARTING_HTML = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Couchpad</title>
<style>body{margin:0;color:#ececee;font:600 17px -apple-system,"Segoe UI",Roboto,system-ui,sans-serif;
background:radial-gradient(700px 400px at 50% 30%,rgba(255,255,255,.06),transparent 65%),#0d0d0e;
display:grid;place-items:center;height:100vh;text-align:center}
.s{width:40px;height:40px;border:3px solid rgba(255,255,255,.08);border-top-color:#d4d4d8;border-right-color:#8e8e93;border-radius:50%;
margin:0 auto 18px;animation:r .8s linear infinite}@keyframes r{to{transform:rotate(360deg)}}
p{color:#8e8e93;font-size:.85rem;font-weight:400}</style></head><body><div><div class="s"></div>
Iniciando Couchpad...<p>Tarda un segundo</p></div>
<script>
const dest=__DEST__;let n=0;
(async function retry(){
  try{const r=await fetch('/login',{cache:'no-store'});if(r.ok){location.replace(dest);return}}catch(e){}
  if(++n<60)setTimeout(retry,500);else document.querySelector('p').textContent='No arrancó. Probá recargar.';
})();
</script></body></html>"""


def single_instance():
    """Evita que corran dos porteros a la vez."""
    ctypes.windll.kernel32.CreateMutexW(None, False, "Couchpad_Launcher")
    return ctypes.windll.kernel32.GetLastError() != 183  # ERROR_ALREADY_EXISTS


def safe_dest(request_line):
    """A dónde volver cuando el panel ya arrancó (solo páginas propias)."""
    m = re.match(r"GET (/[A-Za-z0-9/_\-]*)[ ?]", request_line)
    path = m.group(1) if m else "/"
    if path.startswith("//") or path.startswith("/api/"):
        path = "/"
    return path


def is_local(addr):
    try:
        ip = ipaddress.ip_address(addr)
        return ip.is_private or ip.is_loopback
    except ValueError:
        return False


def wait_for_visit(p):
    """Bloquea (sin consumir CPU) hasta que alguien de la red local se conecte."""
    while True:
        try:
            srv = socket.create_server(("0.0.0.0", p))
            break
        except OSError:
            time.sleep(5)  # el puerto está ocupado (¿el panel sigue cerrándose?)
    with srv:
        while True:
            conn, (addr, _) = srv.accept()
            with conn:
                if not is_local(addr):
                    continue
                conn.settimeout(3)
                try:
                    first = conn.recv(4096).decode("latin-1").split("\r\n", 1)[0]
                except OSError:
                    first = ""
                body = STARTING_HTML.replace("__DEST__", json.dumps(safe_dest(first))).encode()
                try:
                    conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n"
                                 b"Cache-Control: no-store\r\nConnection: close\r\n"
                                 b"Content-Length: " + str(len(body)).encode() + b"\r\n\r\n" + body)
                except OSError:
                    pass
            return  # al salir del with se suelta el puerto para el panel


def run_panel():
    """Arranca el panel completo y espera (sin consumir CPU) a que se apague."""
    exe = Path(sys.executable)
    pyw = exe.with_name("pythonw.exe")
    with open(config.LOG_PATH, "w", encoding="utf-8") as log:  # se pisa en cada arranque
        proc = subprocess.Popen(
            [str(pyw if pyw.exists() else exe), "-m", "couchpad", "--on-demand"],
            cwd=str(config.ROOT_DIR), stdout=log, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW)
        proc.wait()


def main():
    if not single_instance():
        return
    p = config.port()
    while True:
        wait_for_visit(p)
        run_panel()
        time.sleep(1)


