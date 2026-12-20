"""Estado compartido del panel: configuración cargada, uso (para el modo a
pedido) y utilidades de red."""
import platform
import secrets
import socket
import threading
import time

from . import config

IS_WINDOWS = platform.system() == "Windows"

CFG = config.load()
if CFG is None:
    raise RuntimeError("Couchpad todavía no está configurado: corré "
                       "`python -m couchpad` una vez para crear la contraseña.")

# Clave de esta ejecución para la ventana de la PC (ver local.py).
ADMIN_TOKEN = secrets.token_urlsafe(24)

# Lo define la bandeja: abre la ventana del QR (ver app.show_welcome).
on_show_welcome = None

# ------------------------------------------------------------- uso
# Modo "a pedido": si nadie usa el panel por idle_minutes, se apaga.
_last_use = time.monotonic()
stop_requested = threading.Event()  # p. ej. al tocar "Salir" en el celular


def touch():
    global _last_use
    _last_use = time.monotonic()


def idle_seconds():
    return time.monotonic() - _last_use


def mark_idle():
    """Cuenta como si nadie lo usara hace rato (tocaron "Salir" con algo
    pendiente: el panel se apaga apenas se cumpla)."""
    global _last_use
    _last_use = -1e9


def local_ip():
    """IP de esta PC en la red local (la que hay que abrir en el celular)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def url():
    return f"http://{local_ip()}:{CFG.get('port', config.DEFAULTS['port'])}"
