"""Energía: apagar, reiniciar, suspender y bloquear, siempre con cuenta
regresiva y aviso en la PC para poder cancelar."""
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from flask import Blueprint, jsonify, request

from ..auth import login_required
from ..core import IS_WINDOWS
from ..winapi import win_native as win

bp = Blueprint("power", __name__)

# Toda acción de energía pedida desde el celular (apagar, reiniciar,
# suspender, bloquear) espera POWER_COUNTDOWN segundos: en la PC aparece un
# aviso con cuenta regresiva y botón Cancelar, y el celular muestra la misma
# cuenta con su propio Cancelar. Si se programa para dentro de X minutos, el
# aviso aparece POWER_COUNTDOWN segundos antes de la hora. Mientras haya una
# acción pendiente el panel no se apaga solo (ver power_pending()).
POWER_COUNTDOWN = 15  # segundos para arrepentirse
MAX_TIMER_MIN = 24 * 60
_ACTIONS = {"shutdown": "apagar", "restart": "reiniciar", "sleep": "suspender", "lock": "bloquear"}
_POPUP_TEXT = {"shutdown": "La PC se va a apagar", "restart": "La PC se va a reiniciar",
               "sleep": "La PC se va a suspender", "lock": "La PC se va a bloquear"}
_POPUP_SCRIPT = str(Path(__file__).resolve().parent.parent / "countdown_popup.py")
_pw = {"action": None, "at": None, "timers": [], "close_popup": None, "gen": 0, "cancelled_pc": None}
_pw_lock = threading.Lock()


def _pw_clear():
    """Cancela lo pendiente (hay que tener _pw_lock)."""
    for t in _pw["timers"]:
        t.cancel()
    close = _pw["close_popup"]
    _pw.update(action=None, at=None, timers=[], close_popup=None)
    if close:
        try:
            close()
        except Exception:
            pass


def _popup_cancelled(gen):
    """Tocaron Cancelar en el aviso de la PC."""
    with _pw_lock:
        if _pw["gen"] != gen or not _pw["action"]:
            return
        _pw_clear()
        _pw["cancelled_pc"] = time.time()


def _start_popup(action, deadline, gen):
    """Abre el aviso en la PC. Devuelve una función para cerrarlo."""
    text = _POPUP_TEXT[action]
    if getattr(sys, "frozen", False):
        # .exe de PyInstaller: no hay intérprete aparte, va en un hilo
        from .. import countdown_popup
        stop = threading.Event()

        def run():
            try:
                if countdown_popup.show(text, deadline, stop):
                    _popup_cancelled(gen)
            except Exception as e:
                print(f"aviso de energía: {e}", file=sys.stderr)
        threading.Thread(target=run, daemon=True).start()
        return stop.set
    exe = sys.executable
    w = os.path.join(os.path.dirname(exe), "pythonw.exe")
    if os.path.exists(w):
        exe = w  # sin ventana de consola
    proc = subprocess.Popen([exe, _POPUP_SCRIPT, text, str(deadline)],
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def watch():
        if proc.wait() == 2:
            _popup_cancelled(gen)
    threading.Thread(target=watch, daemon=True).start()
    return proc.terminate


def _pw_warn(gen):
    with _pw_lock:
        if _pw["gen"] != gen or not _pw["action"]:
            return
        try:
            _pw["close_popup"] = _start_popup(_pw["action"], _pw["at"], gen)
        except Exception as e:  # sin aviso igual se puede cancelar desde el celular
            print(f"aviso de energía: {e}", file=sys.stderr)


def _pw_run(gen):
    with _pw_lock:
        if _pw["gen"] != gen or not _pw["action"]:
            return
        action = _pw["action"]
        _pw_clear()
    try:
        if action == "shutdown":
            win.shutdown(0)
        elif action == "restart":
            win.restart(0)
        elif action == "sleep":
            win.sleep()  # vuelve recién cuando la PC despierta
        elif action == "lock":
            win.lock()
    except Exception as e:
        print(f"energía ({action}): {e}", file=sys.stderr)


def request_power(action, seconds):
    """Programa `action` para dentro de `seconds` (mínimo POWER_COUNTDOWN)."""
    if not IS_WINDOWS:
        raise RuntimeError("Solo disponible en Windows")
    seconds = max(seconds, POWER_COUNTDOWN)
    with _pw_lock:
        _pw_clear()
        _pw["gen"] += 1
        gen = _pw["gen"]
        _pw.update(action=action, at=time.time() + seconds, cancelled_pc=None)
        timers = [threading.Timer(seconds, _pw_run, args=(gen,))]
        warn_in = seconds - POWER_COUNTDOWN
        if warn_in > 0:
            timers.append(threading.Timer(warn_in, _pw_warn, args=(gen,)))
        for t in timers:
            t.daemon = True
            t.start()
        _pw["timers"] = timers
    if warn_in <= 0:
        _pw_warn(gen)


def power_pending():
    return _pw["action"] is not None


def timer_state():
    with _pw_lock:
        now = time.time()
        if not _pw["action"]:
            c = _pw["cancelled_pc"]
            return {"action": None, "cancelled_pc": bool(c and now - c < 20)}
        left = max(0, round(_pw["at"] - now))
        return {"action": _pw["action"], "label": _ACTIONS[_pw["action"]], "at": _pw["at"],
                "left": left, "countdown": left <= POWER_COUNTDOWN}


@bp.route("/api/power/<action>", methods=["POST"])
@login_required
def api_power(action):
    if action not in _ACTIONS:
        return jsonify(error="acción inválida"), 404
    data = request.get_json(silent=True) or {}
    try:
        minutes = float(data.get("minutes") or 0)
    except (TypeError, ValueError):
        return jsonify(error="minutos inválidos"), 400
    if not 0 <= minutes <= MAX_TIMER_MIN:
        return jsonify(error=f"entre 0 y {MAX_TIMER_MIN} minutos"), 400
    try:
        request_power(action, round(minutes * 60))
    except RuntimeError as e:
        return jsonify(error=str(e)), 501
    return jsonify(ok=True, timer=timer_state())


@bp.route("/api/power/timer")
@login_required
def api_power_timer():
    return jsonify(timer_state())


@bp.route("/api/power/cancel", methods=["POST"])
@login_required
def api_power_cancel():
    with _pw_lock:
        _pw_clear()
    return jsonify(ok=True)


@bp.route("/api/lock", methods=["POST"])
@login_required
def api_lock():
    try:
        request_power("lock", 0)
    except RuntimeError as e:
        return jsonify(error=str(e)), 501
    return jsonify(ok=True, timer=timer_state())
