"""Couchpad con ícono en la bandeja del sistema (al lado del reloj).

No es invisible a propósito: mientras el panel está encendido se ve su
ícono, con un menú para vincular un celular (QR), abrirlo en el navegador,
copiar la dirección o apagarlo.

--on-demand (lo usa el portero): se apaga solo tras unos minutos sin uso.
"""
import os
import sys
import threading
import time
import webbrowser

from . import core, devices, icon as app_icon, windows
from .api import power
from .app import serve
from .winapi import win_native as win

try:
    import pystray
except ImportError:
    pystray = None


_welcome = {"proc": None}


def show_welcome():
    """Ventana con el QR y los celulares vinculados (una sola a la vez)."""
    p = _welcome["proc"]
    if p is not None and p.poll() is None:
        return
    port = core.CFG.get("port", 8765)
    _welcome["proc"] = windows.spawn("welcome", f"http://127.0.0.1:{port}",
                                     env={"COUCHPAD_ADMIN_TOKEN": core.ADMIN_TOKEN})


def watchdog(icon, idle_limit):
    """Modo a pedido: apaga el panel tras idle_limit segundos sin uso, o
    enseguida si tocaste "Salir" en el celular. Revisa cada 15 s.
    Si hay un apagado/suspensión/bloqueo pendiente, espera a que se cumpla
    (o lo cancelen): si no, se perdería."""
    while True:
        if core.stop_requested.wait(15):
            time.sleep(2)  # deja terminar la respuesta al celular
            if not power.power_pending():
                break
            core.stop_requested.clear()
            core.mark_idle()  # sale apenas se cumpla lo pendiente
            continue
        if core.idle_seconds() > idle_limit and not power.power_pending():
            break
    icon.stop() if icon else os._exit(0)


def port_free(port):
    import socket
    try:
        socket.create_server(("0.0.0.0", port)).close()
        return True
    except OSError:
        return False


def message(text):
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text, "Couchpad", 0x40)
    except Exception:
        print(text, file=sys.stderr)


def main(first_run=False):
    on_demand = "--on-demand" in sys.argv
    idle_min = core.CFG.get("idle_minutes", 5)
    port = core.CFG.get("port", 8765)
    if not port_free(port):
        message(f"El puerto {port} está ocupado por otro programa, así que Couchpad "
                f"no puede arrancar. Cerralo o cambiá \"port\" en {core.config.CONFIG_PATH}.")
        return
    core.on_show_welcome = show_welcome
    win.lower_priority()
    threading.Thread(target=serve, daemon=True).start()
    print(f"Couchpad listo. Desde el celular (misma WiFi): {core.url()}", flush=True)
    # Primera vez (o nadie vinculado todavía): muestra el QR para empezar.
    if first_run or "--welcome" in sys.argv or (not on_demand and devices.count() == 0
                                                and not core.CFG.get("password_hash")):
        threading.Timer(1.0, show_welcome).start()

    if pystray is None:
        # Sin pystray no hay bandeja: igual sigue corriendo el servidor.
        if on_demand:
            watchdog(None, idle_min * 60)
        threading.Event().wait()
        return

    def on_pair(icon, item):
        show_welcome()

    def on_open(icon, item):
        webbrowser.open(core.url())

    def on_copy(icon, item):
        try:
            import tkinter as tk
            r = tk.Tk(); r.withdraw(); r.clipboard_append(core.url()); r.update(); r.destroy()
        except Exception:
            pass

    def on_quit(icon, item):
        icon.stop()

    title = (f"Couchpad: activo (se apaga tras {idle_min} min sin uso)"
             if on_demand else "Couchpad")
    menu = pystray.Menu(
        pystray.MenuItem("Vincular un celular…", on_pair, default=True),
        pystray.MenuItem("Abrir en este navegador", on_open),
        pystray.MenuItem("Copiar dirección", on_copy),
        pystray.MenuItem("Apagar Couchpad ahora" if on_demand else "Salir", on_quit),
    )
    icon = pystray.Icon("couchpad", app_icon.image(), title, menu)
    if on_demand:
        threading.Thread(target=watchdog, args=(icon, idle_min * 60), daemon=True).start()
    icon.run()
    os._exit(0)  # corta el servidor y todo lo demás al instante
