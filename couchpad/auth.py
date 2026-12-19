"""Inicio de sesión, CSRF y bloqueo por intentos fallidos."""
import secrets
import threading
import time
from functools import wraps

from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from . import core

bp = Blueprint("auth", __name__)

MAX_FAILS = 5
LOCK_SECONDS = 300
_fails = {}  # ip -> (cantidad, bloqueado_hasta)
_fails_lock = threading.Lock()


def login_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if not session.get("auth"):
            if request.path.startswith("/api/"):
                return jsonify(error="no autorizado"), 401
            return redirect(url_for("auth.login"))
        if request.method == "POST":
            tok = request.headers.get("X-CSRF-Token", "")
            if not secrets.compare_digest(tok, session.get("csrf", "")):
                return jsonify(error="csrf"), 403
        return fn(*a, **kw)
    return wrapper


@bp.route("/login", methods=["GET", "POST"])
def login():
    ip = request.remote_addr
    error = None
    if request.method == "POST":
        with _fails_lock:
            count, until = _fails.get(ip, (0, 0))
            locked = until > time.time()
        if locked:
            error = f"Demasiados intentos. Esperá {int(until - time.time())}s."
        elif check_password_hash(core.CFG["password_hash"], request.form.get("password", "")):
            with _fails_lock:
                _fails.pop(ip, None)
            session.clear()
            session.permanent = True
            session["auth"] = True
            session["csrf"] = secrets.token_hex(16)
            return redirect(url_for("index"))
        else:
            with _fails_lock:
                count += 1
                until = time.time() + LOCK_SECONDS if count >= MAX_FAILS else 0
                _fails[ip] = (0 if until else count, until)
            time.sleep(1)
            error = "Contraseña incorrecta."
    return render_template("login.html", error=error)


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    core.stop_requested.set()  # en modo a pedido, el panel se apaga enseguida
    return jsonify(ok=True)


@bp.route("/api/ping")
def api_ping():
    """Latido de las páginas abiertas: mantiene el panel encendido."""
    return "", 204
