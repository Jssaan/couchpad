"""Quién puede entrar: celulares vinculados (cookie), contraseña opcional,
CSRF y bloqueo por intentos fallidos."""
import secrets
import sys
import threading
import time
from functools import wraps

from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from . import core, devices, pairing, windows

bp = Blueprint("auth", __name__)

DEVICE_COOKIE = "couchpad_device"
DEVICE_COOKIE_AGE = 400 * 86400  # el máximo que aceptan los navegadores
PROMPT_SECONDS = 60              # el aviso en la PC se cierra solo (= rechazar)

MAX_FAILS = 5
LOCK_SECONDS = 300
_fails = {}  # ip -> (cantidad, bloqueado_hasta)
_fails_lock = threading.Lock()


def _start_session(device_id=None):
    session.clear()
    session.permanent = True
    session["auth"] = True
    session["csrf"] = secrets.token_hex(16)
    if device_id:
        session["device"] = device_id


def _authenticated():
    if session.get("auth"):
        dev = session.get("device")
        if dev and not devices.seen(dev):  # lo quitaron desde la PC
            session.clear()
            return False
        return True
    dev = devices.by_token(request.cookies.get(DEVICE_COOKIE))
    if dev:
        _start_session(dev)
        return True
    return False


def login_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if not _authenticated():
            if request.path.startswith("/api/"):
                return jsonify(error="no autorizado"), 401
            return redirect(url_for("auth.login"))
        if request.method == "POST":
            tok = request.headers.get("X-CSRF-Token", "")
            if not secrets.compare_digest(tok, session.get("csrf", "")):
                return jsonify(error="csrf"), 403
        return fn(*a, **kw)
    return wrapper


def _paired(resp, device_id, token):
    _start_session(device_id)
    resp.set_cookie(DEVICE_COOKIE, token, max_age=DEVICE_COOKIE_AGE,
                    httponly=True, samesite="Lax")
    return resp


def _login_page(error=None, status=200):
    has_pw = bool(core.CFG.get("password_hash"))
    return render_template("login.html", error=error, has_password=has_pw), status


# ------------------------------------------------------------------ login
@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if _authenticated():
            return redirect(url_for("index"))
        return _login_page()
    if not core.CFG.get("password_hash"):
        return _login_page("Este Couchpad no usa contraseña: vinculá el celular.", 400)
    ip = request.remote_addr
    with _fails_lock:
        count, until = _fails.get(ip, (0, 0))
        locked = until > time.time()
    if locked:
        return _login_page(f"Demasiados intentos. Esperá {int(until - time.time())}s.")
    if check_password_hash(core.CFG["password_hash"], request.form.get("password", "")):
        with _fails_lock:
            _fails.pop(ip, None)
        _start_session()
        return redirect(url_for("index"))
    with _fails_lock:
        count += 1
        until = time.time() + LOCK_SECONDS if count >= MAX_FAILS else 0
        _fails[ip] = (0 if until else count, until)
    time.sleep(1)
    return _login_page("Contraseña incorrecta.")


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


# ---------------------------------------------------------- vinculación
@bp.route("/pair")
def pair_qr():
    """Link del QR que muestra la PC: vincula al instante."""
    if not pairing.use_qr(request.args.get("t", "")):
        return _login_page("Ese código QR ya se usó o venció. Mirá el nuevo en la PC.", 400)
    dev_id, token = devices.add(devices.name_from_user_agent(request.user_agent.string))
    return _paired(redirect(url_for("index")), dev_id, token)


def _prompt_on_pc(q):
    """Abre el aviso "¿Permitir?" en la PC y espera la respuesta en un hilo."""
    proc = windows.spawn("pair", q["name"], q["ip"], q["code"], str(PROMPT_SECONDS))

    def wait():
        try:
            code = proc.wait(timeout=PROMPT_SECONDS + 15)
        except Exception:
            proc.kill()
            code = 2
        pairing.resolve(q["id"], code == 0)
    threading.Thread(target=wait, daemon=True).start()


@bp.route("/pair/request", methods=["POST"])
def pair_request():
    # Cabecera propia: una página de otro sitio no puede mandarla sin permiso
    # (CORS), así no puede llenar la PC de avisos.
    if request.headers.get("X-Couchpad") != "1":
        return jsonify(error="solicitud inválida"), 400
    name = devices.name_from_user_agent(request.user_agent.string)
    try:
        q = pairing.request(request.remote_addr, name, _prompt_on_pc)
    except pairing.Busy as e:
        return jsonify(error=str(e)), 429
    except Exception as e:
        print(f"aviso de vinculación: {e}", file=sys.stderr)
        return jsonify(error="No se pudo mostrar el aviso en la PC."), 500
    return jsonify(id=q["id"], code=q["code"])


@bp.route("/pair/status")
def pair_status():
    st, got = pairing.status(request.args.get("id"), request.remote_addr)
    if st == "approved":
        return _paired(jsonify(status=st), *got)
    return jsonify(status=st)
