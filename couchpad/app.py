"""Servidor web de Couchpad: seguridad, páginas y registro de las APIs."""
import ipaddress
from datetime import timedelta

from flask import Flask, render_template, request, session

from . import activity_log, auth, core, local
from .api import media, power, remote, system
from .auth import login_required

app = Flask(__name__)
app.secret_key = core.CFG["secret_key"]
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
)

for bp in (auth.bp, local.bp, system.bp, power.bp, media.bp, remote.bp):
    app.register_blueprint(bp)

if core.CFG.get("log_activity", True):
    activity_log.start(core.CFG.get("activity_poll_seconds", 6))


# ------------------------------------------------------------- seguridad
@app.before_request
def only_local_network():
    """Solo se aceptan conexiones de la red local (nunca de internet)."""
    try:
        ip = ipaddress.ip_address(request.remote_addr)
    except ValueError:
        return "Forbidden", 403
    if not (ip.is_private or ip.is_loopback):
        return "Forbidden", 403
    core.touch()


@app.after_request
def headers(resp):
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    # Solo se ejecutan los scripts propios (static/js): nada escrito dentro
    # del HTML ni traído de otro lado.
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' blob:; style-src 'self' 'unsafe-inline'; "
        "script-src 'self'; frame-ancestors 'none'"
    )
    return resp


# ------------------------------------------------- pedido desde esta PC
@app.route("/__couchpad/welcome", methods=["POST"])
def show_welcome():
    """Abrir Couchpad otra vez (menú Inicio) con el panel ya encendido:
    muestra la ventana del QR en vez de arrancar un segundo panel."""
    if request.remote_addr not in ("127.0.0.1", "::1") or request.headers.get("X-Couchpad") != "1":
        return "Forbidden", 403
    if core.on_show_welcome:
        core.on_show_welcome()
    return "couchpad"


# ----------------------------------------------------------------- páginas
@app.route("/")
@login_required
def index():
    return render_template("portal.html", csrf=session["csrf"],
                           log_on=core.CFG.get("log_activity", True))


PAGES = ("energia", "control", "apps", "recursos", "procesos", "pantalla",
         "multimedia", "actividad")


def _page_view(name):
    def view():
        return render_template(f"{name}.html", csrf=session["csrf"])
    view.__name__ = f"page_{name}"
    return login_required(view)


for _name in PAGES:
    app.add_url_rule(f"/{_name}", f"page_{_name}", _page_view(_name))


def serve(port=None, quiet=True):
    """Sirve el panel en toda la red local (bloquea)."""
    port = port or core.CFG.get("port", 8765)
    try:
        from waitress import serve as waitress_serve
        waitress_serve(app, host="0.0.0.0", port=port, threads=3, _quiet=quiet)
    except ImportError:
        app.run(host="0.0.0.0", port=port, threaded=True)
