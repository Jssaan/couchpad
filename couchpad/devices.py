"""Celulares vinculados.

Cada celular vinculado guarda en una cookie un token largo y aleatorio; acá
solo se guarda su hash (SHA-256), así que aunque alguien lea devices.json no
puede hacerse pasar por ese celular. Quitar un dispositivo le corta el
acceso en el momento.
"""
import hashlib
import json
import secrets
import threading
import time

from . import config

PATH = config.DATA_DIR / "devices.json"
_SAVE_EVERY = 600  # "último uso" se guarda en disco como mucho cada 10 min

_lock = threading.Lock()
_devices = None  # id -> {"id", "name", "token", "created", "last_seen"}
_by_hash = {}
_last_save = 0.0


def _hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def _load():
    global _devices
    if _devices is not None:
        return
    try:
        items = json.loads(PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        items = []
    _devices = {d["id"]: d for d in items if isinstance(d, dict) and "id" in d and "token" in d}
    _by_hash.clear()
    _by_hash.update({d["token"]: d["id"] for d in _devices.values()})


def _save():
    global _last_save
    tmp = PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(list(_devices.values()), indent=2), encoding="utf-8")
    tmp.replace(PATH)
    _last_save = time.time()


def add(name):
    """Vincula un dispositivo nuevo. Devuelve (id, token para la cookie)."""
    token = secrets.token_urlsafe(32)
    now = time.time()
    with _lock:
        _load()
        dev_id = secrets.token_hex(6)
        _devices[dev_id] = {"id": dev_id, "name": name, "token": _hash(token),
                            "created": now, "last_seen": now}
        _by_hash[_hash(token)] = dev_id
        _save()
    return dev_id, token


def by_token(token):
    """El id del dispositivo dueño de este token, o None."""
    if not token:
        return None
    with _lock:
        _load()
        dev_id = _by_hash.get(_hash(token))
    if dev_id:
        seen(dev_id)
    return dev_id


def seen(dev_id):
    """¿Sigue vinculado? (y anota el último uso)."""
    with _lock:
        _load()
        d = _devices.get(dev_id)
        if not d:
            return False
        d["last_seen"] = time.time()
        if time.time() - _last_save > _SAVE_EVERY:
            _save()
        return True


def remove(dev_id):
    with _lock:
        _load()
        d = _devices.pop(dev_id, None)
        if not d:
            return False
        _by_hash.pop(d["token"], None)
        _save()
        return True


def public_list():
    """Lista para mostrar (sin tokens), los usados más recientemente primero."""
    with _lock:
        _load()
        items = [{k: d[k] for k in ("id", "name", "created", "last_seen")}
                 for d in _devices.values()]
    return sorted(items, key=lambda d: -d["last_seen"])


def count():
    with _lock:
        _load()
        return len(_devices)


def name_from_user_agent(ua):
    """Nombre legible a partir del navegador ("iPhone · Chrome"). Solo usa
    palabras de esta lista: nada de lo que manda el celular se muestra tal cual."""
    ua = ua or ""
    system = next((n for k, n in (("iPhone", "iPhone"), ("iPad", "iPad"),
                                  ("Android", "Android"), ("Windows", "Windows"),
                                  ("Mac OS", "Mac"), ("Linux", "Linux")) if k in ua),
                  "Dispositivo")
    browser = next((n for k, n in (("Edg", "Edge"), ("CriOS", "Chrome"), ("FxiOS", "Firefox"),
                                   ("SamsungBrowser", "Samsung Internet"), ("OPR", "Opera"),
                                   ("Chrome", "Chrome"), ("Firefox", "Firefox"),
                                   ("Safari", "Safari")) if k in ua), "")
    return f"{system} · {browser}" if browser else system
