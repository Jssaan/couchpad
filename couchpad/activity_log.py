"""Registro de actividad: apps que se abren/cierran y eventos del sistema.

No registra teclas ni contenido de ventanas, solo nombres de procesos
y eventos (inicio del panel, etc.), guardados en una base SQLite local.
"""
import sqlite3
import threading
import time

from .config import DB_PATH
MAX_EVENTS = 5000

_lock = threading.Lock()
_stop = threading.Event()
_thread = None

# Procesos ruidosos que no aportan nada al log (se abren/cierran todo el tiempo)
_IGNORED_PREFIXES = ("svchost", "conhost", "dllhost", "rundll32", "backgroundtaskhost")


_db = None
_inserts = 0
PRUNE_EVERY = 200  # limpiar eventos viejos cada tantos inserts, no en cada uno


def _conn():
    """Una sola conexión para todo el programa (siempre usada con _lock)."""
    global _db
    if _db is None:
        _db = sqlite3.connect(DB_PATH, check_same_thread=False)
        _db.execute("PRAGMA journal_mode=WAL")
        _db.execute("PRAGMA synchronous=NORMAL")
        _db.execute("""CREATE TABLE IF NOT EXISTS events(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts REAL NOT NULL,
            type TEXT NOT NULL,
            detail TEXT NOT NULL)""")
        _prune(_db)
        _db.commit()
    return _db


def _prune(c):
    # Usa la clave primaria: no recorre la tabla entera.
    c.execute("DELETE FROM events WHERE id <= (SELECT MAX(id) FROM events) - ?",
              (MAX_EVENTS,))


def log_events(items):
    """Guarda varios eventos [(tipo, detalle), ...] en una sola escritura."""
    global _inserts
    if not items:
        return
    now = time.time()
    with _lock:
        c = _conn()
        c.executemany("INSERT INTO events(ts, type, detail) VALUES (?,?,?)",
                      [(now, t, d) for t, d in items])
        _inserts += len(items)
        if _inserts >= PRUNE_EVERY:
            _inserts = 0
            _prune(c)
        c.commit()


def log_event(type_, detail):
    log_events([(type_, detail)])


def get_events(limit=200, type_filter=None):
    limit = max(1, min(limit, MAX_EVENTS))
    with _lock:
        c = _conn()
        if type_filter:
            rows = c.execute(
                "SELECT ts,type,detail FROM events WHERE type=? ORDER BY id DESC LIMIT ?",
                (type_filter, limit)).fetchall()
        else:
            rows = c.execute(
                "SELECT ts,type,detail FROM events ORDER BY id DESC LIMIT ?",
                (limit,)).fetchall()
    return [{"ts": r[0], "type": r[1], "detail": r[2]} for r in rows]


def clear():
    with _lock:
        c = _conn()
        c.execute("DELETE FROM events")
        c.commit()


def _ignored(name):
    return not name or name.lower().startswith(_IGNORED_PREFIXES)


def _snapshot():
    """{pid: nombre}. En Windows es una sola llamada al kernel (~1 ms)."""
    from .winapi import win_native
    snap = win_native.process_snapshot()
    if snap is not None:
        return {pid: v[0] for pid, v in snap.items()}
    import psutil
    seen = {}
    for p in psutil.process_iter(["name"]):
        try:
            seen[p.pid] = p.info["name"]
        except (psutil.Error, AttributeError):
            pass
    return seen


def _watch(poll_seconds):
    import psutil
    seen = _snapshot()
    log_event("sistema", "Monitoreo de apps iniciado")
    while not _stop.wait(poll_seconds):
        try:
            # Lista de PIDs: lo más barato que hay. Solo si cambió algo se
            # piden los nombres.
            pids = set(psutil.pids())
            if pids == seen.keys():
                continue
            current = _snapshot()
        except Exception:
            continue
        events = [("app_abierta", current[pid]) for pid in current.keys() - seen.keys()
                  if not _ignored(current[pid])]
        events += [("app_cerrada", seen[pid]) for pid in seen.keys() - current.keys()
                   if not _ignored(seen[pid])]
        try:
            log_events(events)
        except Exception:
            pass
        seen = current


def start(poll_seconds=6):
    global _thread
    if _thread and _thread.is_alive():
        return
    _stop.clear()
    _thread = threading.Thread(target=_watch, args=(poll_seconds,), daemon=True)
    _thread.start()


def stop():
    _stop.set()


def running():
    return bool(_thread and _thread.is_alive())
