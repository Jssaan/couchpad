"""Recursos, apps abiertas, procesos, volumen, registro de actividad y
ajustes del panel."""
import socket
import threading
import time
from pathlib import Path

import psutil
from flask import Blueprint, jsonify, request

from .. import activity_log, config
from ..auth import login_required
from ..core import CFG, IS_WINDOWS
from ..winapi import volume
from ..winapi import win_native as win

bp = Blueprint("system", __name__)

def fmt_uptime(seconds):
    d, r = divmod(int(seconds), 86400)
    h, r = divmod(r, 3600)
    m = r // 60
    return (f"{d}d " if d else "") + f"{h}h {m}m"


_net_prev = {"t": 0, "sent": 0, "recv": 0}


def net_speed():
    now = time.time()
    io = psutil.net_io_counters()
    prev = _net_prev
    dt = now - prev["t"] if prev["t"] else 1
    up = max(0, (io.bytes_sent - prev["sent"]) / dt) if prev["t"] else 0
    down = max(0, (io.bytes_recv - prev["recv"]) / dt) if prev["t"] else 0
    _net_prev.update({"t": now, "sent": io.bytes_sent, "recv": io.bytes_recv})
    return {"up_kbs": round(up / 1024, 1), "down_kbs": round(down / 1024, 1)}


# ------------------------------------------------------------- endpoints de datos
_HOST = socket.gethostname()
_BOOT = psutil.boot_time()
_DISK = Path.home().anchor or "/"
_NCPU = psutil.cpu_count() or 1
psutil.cpu_percent(None)  # deja lista la primera medición, sin esperar


def resources():
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage(_DISK)
    bat = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
    return {
        "host": _HOST,
        # Sin intervalo: mide el uso desde la consulta anterior, no bloquea.
        "cpu": psutil.cpu_percent(None),
        "ram": {"percent": mem.percent, "used_gb": round(mem.used / 1e9, 1),
                "total_gb": round(mem.total / 1e9, 1)},
        "disk": {"percent": disk.percent, "free_gb": round(disk.free / 1e9)},
        "battery": ({"percent": round(bat.percent), "plugged": bat.power_plugged}
                    if bat else None),
        "uptime": fmt_uptime(time.time() - online_since()),
        "net": net_speed(),
        "volume": volume.get_volume(),
    }


def online_since():
    """Desde cuándo está prendida la PC: el último arranque o el último
    despertar de suspensión/hibernación, lo que haya pasado después.
    (Con el 'inicio rápido' de Windows, apagar en realidad hiberna, así que
    la hora de arranque sola puede ser de hace días.)"""
    wake = win.last_wake()
    return max(_BOOT, wake or 0)


_proc_prev = {"t": 0.0, "cpu": {}}
_proc_lock = threading.Lock()


def snapshot_cpu():
    """(snapshot, {pid: % CPU}) con el % medido desde la consulta anterior.
    El % es sobre el total de la PC, igual que el Administrador de tareas.
    Devuelve (None, None) si no hay snapshot nativo."""
    snap = win.process_snapshot()
    if snap is None:
        return None, None
    with _proc_lock:
        now = time.monotonic()
        prev_t, prev_cpu = _proc_prev["t"], _proc_prev["cpu"]
        span = (now - prev_t) * 1e7 * _NCPU if prev_t else 0  # unidades de 100 ns
        pct = {}
        for pid, v in snap.items():
            p = 0.0
            if span and pid in prev_cpu:
                p = max(0.0, min(100.0, (v[2] - prev_cpu[pid]) / span * 100))
            pct[pid] = p
        _proc_prev["t"] = now
        _proc_prev["cpu"] = {pid: v[2] for pid, v in snap.items()}
    return snap, pct


def process_list():
    snap, pct = snapshot_cpu()
    if snap is None:
        return _process_list_psutil()
    return [{"pid": pid, "name": v[0], "cpu": round(pct[pid], 1), "mb": round(v[1] / 1e6)}
            for pid, v in snap.items() if pid != 0]


_audio = {"t": 0.0, "pids": set()}


def playing_audio_pids():
    """PIDs que están reproduciendo sonido ahora (se reutiliza 8 s)."""
    if time.monotonic() - _audio["t"] < 8:
        return _audio["pids"]
    pids = set()
    try:
        volume.endpoint()  # asegura COM inicializado en este hilo
        from pycaw.pycaw import AudioUtilities
        for ses in AudioUtilities.GetAllSessions():
            if ses.State == 1 and ses.ProcessId:  # 1 = activa (sonando)
                pids.add(ses.ProcessId)
    except Exception:
        pass
    _audio.update(t=time.monotonic(), pids=pids)
    return pids


def apps_list():
    """Ventanas agrupadas por app, con lo que consume la app completa
    (incluye sus subprocesos: p. ej. todas las pestañas de Chrome)."""
    windows = win.list_windows()
    snap, pct = snapshot_cpu()
    snap = snap or {}
    pct = pct or {}
    children = {}
    for pid, v in snap.items():
        ppid = v[3]
        # el padre tiene que ser más viejo que el hijo (Windows recicla PIDs)
        if ppid in snap and ppid != pid and snap[ppid][4] <= v[4]:
            children.setdefault(ppid, []).append(pid)

    def tree(pid):
        seen, stack = set(), [pid]
        while stack:
            p = stack.pop()
            if p in seen:
                continue
            seen.add(p)
            stack.extend(children.get(p, ()))
        return seen

    audio = playing_audio_pids()
    now = time.time()
    apps = {}
    for w in windows:
        pid = w["pid"]
        a = apps.get(pid)
        if a is None:
            info = snap.get(pid)
            exe, desc = win.app_info(pid, info[4] if info else 0)
            uwp = exe.lower() == "applicationframehost.exe"
            pids = tree(pid) if info else {pid}
            a = apps[pid] = {
                "pid": pid,
                "name": w["title"] if uwp else (desc or exe),
                "exe": exe,
                "cpu": round(sum(pct.get(p, 0) for p in pids), 1),
                "mb": round(sum(snap[p][1] for p in pids if p in snap) / 1e6),
                "procs": len(pids),
                "since": fmt_uptime(now - info[4]) if info and info[4] else None,
                "audio": bool(pids & audio),
                "active": False,
                "windows": [],
            }
        a["active"] = a["active"] or w["active"]
        a["windows"].append({"hwnd": w["hwnd"], "title": w["title"],
                             "minimized": w["minimized"], "active": w["active"]})
    return sorted(apps.values(), key=lambda a: (not a["active"], -a["cpu"], -a["mb"]))


def _process_list_psutil():
    out = []
    for p in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            info = p.info
            out.append({
                "pid": info["pid"],
                "name": info["name"] or "?",
                "cpu": round(p.cpu_percent(None) / _NCPU, 1),
                "mb": round((info["memory_info"].rss if info["memory_info"] else 0) / 1e6),
            })
        except (psutil.Error, AttributeError):
            pass
    return out


@bp.route("/api/resources")
@login_required
def api_resources():
    return jsonify(resources())


@bp.route("/api/volume", methods=["POST"])
@login_required
def api_volume():
    data = request.get_json(silent=True) or {}
    try:
        level = max(0, min(100, int(data.get("level"))))
    except (TypeError, ValueError):
        return jsonify(error="nivel inválido"), 400
    try:
        try:
            volume.endpoint().SetMasterVolumeLevelScalar(level / 100, None)
        except Exception:
            volume.forget_endpoint()
            volume.endpoint().SetMasterVolumeLevelScalar(level / 100, None)
    except Exception as e:
        return jsonify(error=f"no se pudo: {e}"), 501
    return jsonify(volume.get_volume())


@bp.route("/api/mute", methods=["POST"])
@login_required
def api_mute():
    try:
        try:
            ep = volume.endpoint()
            ep.SetMute(0 if ep.GetMute() else 1, None)
        except Exception:
            volume.forget_endpoint()
            ep = volume.endpoint()
            ep.SetMute(0 if ep.GetMute() else 1, None)
    except Exception as e:
        return jsonify(error=f"no se pudo: {e}"), 501
    return jsonify(volume.get_volume())


@bp.route("/api/windows")
@login_required
def api_windows():
    if not IS_WINDOWS:
        return jsonify(error="solo Windows", windows=[]), 501
    return jsonify(apps=apps_list())


@bp.route("/api/windows/close", methods=["POST"])
@login_required
def api_windows_close():
    data = request.get_json(silent=True) or {}
    try:
        win.close_window(data.get("hwnd"))
    except Exception as e:
        return jsonify(error=str(e)), 501
    return jsonify(ok=True)


@bp.route("/api/processes")
@login_required
def api_processes():
    return jsonify(processes=process_list())


@bp.route("/api/processes/kill", methods=["POST"])
@login_required
def api_processes_kill():
    data = request.get_json(silent=True) or {}
    try:
        pid = int(data.get("pid"))
    except (TypeError, ValueError):
        return jsonify(error="pid inválido"), 400
    try:
        proc = psutil.Process(pid)
        name = proc.name()
    except psutil.Error as e:
        return jsonify(error=str(e)), 404
    if not win.can_kill(name):
        return jsonify(error=f"'{name}' es un proceso del sistema, no se puede cerrar desde acá"), 403
    try:
        proc.terminate()
    except psutil.Error as e:
        return jsonify(error=str(e)), 500
    return jsonify(ok=True)


@bp.route("/api/activity")
@login_required
def api_activity():
    limit = request.args.get("limit", 200, type=int)
    type_filter = request.args.get("type") or None
    return jsonify(events=activity_log.get_events(limit, type_filter))


@bp.route("/api/activity/clear", methods=["POST"])
@login_required
def api_activity_clear():
    activity_log.clear()
    return jsonify(ok=True)


@bp.route("/api/config", methods=["GET", "POST"])
@login_required
def api_config():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        if "log_activity" in data:
            CFG["log_activity"] = bool(data["log_activity"])
            config.save(CFG)
            if CFG["log_activity"]:
                activity_log.start(CFG.get("activity_poll_seconds", 6))
            else:
                activity_log.stop()
    return jsonify(log_activity=CFG.get("log_activity", True),
                   log_running=activity_log.running())
