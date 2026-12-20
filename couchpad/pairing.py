"""Vincular un celular nuevo.

Dos caminos:
  1. QR: la ventana de Couchpad en la PC muestra un código QR con un link de
     un solo uso (vence a los 10 minutos). Escanearlo vincula al toque: si lo
     podés ver es porque estás frente a la PC.
  2. Solicitud: el celular entra a la dirección y toca "Vincular". En la PC
     aparece un aviso con un código de 4 números para aceptar o rechazar.
"""
import secrets
import threading
import time

from . import devices

QR_TTL = 600          # vida del link del QR
REQUEST_TTL = 75      # cuánto espera el celular a que acepten en la PC
DENY_COOLDOWN = 60    # tras un rechazo, esa IP espera para volver a pedir

_lock = threading.Lock()
_qr = {"token": None, "expires": 0.0}
_pending = {}         # id -> solicitud
_cooldown = {}        # ip -> hasta cuándo no puede pedir


# --------------------------------------------------------------------- QR
def qr_token():
    """El token vigente del QR (crea uno nuevo si venció o ya se usó)."""
    with _lock:
        if not _qr["token"] or _qr["expires"] - time.time() < 60:
            _qr["token"] = secrets.token_urlsafe(18)
            _qr["expires"] = time.time() + QR_TTL
        return _qr["token"]


def use_qr(token):
    """Gasta el token del QR. True si era válido."""
    with _lock:
        ok = (bool(token) and bool(_qr["token"]) and time.time() < _qr["expires"]
              and secrets.compare_digest(token, _qr["token"]))
        if ok:
            _qr["token"] = None  # un solo uso: la ventana muestra otro
        return ok


# --------------------------------------------------------------- solicitud
class Busy(Exception):
    pass


def _expire():
    now = time.time()
    for rid in [r for r, q in _pending.items() if now - q["created"] > REQUEST_TTL + 30]:
        del _pending[rid]
    for q in _pending.values():
        if q["status"] == "pending" and now - q["created"] > REQUEST_TTL:
            q["status"] = "expired"


def request(ip, name, prompt):
    """Pide vincular un dispositivo. `prompt(solicitud)` abre el aviso en la
    PC (y más tarde llama a resolve). Devuelve la solicitud."""
    with _lock:
        _expire()
        if _cooldown.get(ip, 0) > time.time():
            raise Busy("La PC rechazó la conexión. Esperá un minuto para volver a pedir.")
        for q in _pending.values():
            if q["status"] == "pending":
                if q["ip"] == ip:
                    return q  # ya estaba esperando: el mismo código
                raise Busy("Hay otra solicitud esperando en la PC. Probá en un momento.")
        q = {"id": secrets.token_urlsafe(16), "code": f"{secrets.randbelow(10000):04d}",
             "ip": ip, "name": name, "created": time.time(), "status": "pending",
             "token": None}
        _pending[q["id"]] = q
    try:
        prompt(q)
    except Exception:
        with _lock:
            _pending.pop(q["id"], None)
        raise
    return q


def resolve(req_id, allow):
    """Respuesta desde la PC (aceptar / rechazar / se cerró el aviso)."""
    with _lock:
        q = _pending.get(req_id)
        if not q or q["status"] != "pending":
            return
        if allow and time.time() - q["created"] <= REQUEST_TTL:
            q["device_id"], q["token"] = devices.add(q["name"])
            q["status"] = "approved"
        else:
            q["status"] = "denied"
            _cooldown[q["ip"]] = time.time() + DENY_COOLDOWN


def status(req_id, ip):
    """(estado, token). El token se entrega una sola vez, solo a la misma IP."""
    with _lock:
        _expire()
        q = _pending.get(req_id or "")
        if not q or q["ip"] != ip:
            return "expired", None
        if q["status"] == "approved":
            del _pending[req_id]
            return "approved", (q["device_id"], q["token"])
        return q["status"], None

