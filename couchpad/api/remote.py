"""Control remoto: mouse y teclado, monitores y capturas de pantalla."""
from flask import Blueprint, Response, jsonify, request

from ..auth import login_required
from ..core import IS_WINDOWS
from ..winapi import remote_input
from ..winapi import win_native as win

bp = Blueprint("remote", __name__)

@bp.route("/api/input", methods=["POST"])
@login_required
def api_input():
    if not IS_WINDOWS:
        return jsonify(error="solo Windows"), 501
    data = request.get_json(silent=True) or {}
    try:
        remote_input.send(data.get("ev"))
    except ValueError as e:
        return jsonify(error=str(e)), 400
    except Exception as e:
        return jsonify(error=str(e)), 409
    return "", 204


# ---------------------------------------------------------- pantalla
@bp.route("/api/monitors")
@login_required
def api_monitors():
    return jsonify(monitors=[{k: m[k] for k in ("n", "w", "h", "primary")}
                             for m in win.monitors()])


@bp.route("/api/screenshot")
@login_required
def api_screenshot():
    try:
        small = request.args.get("small") == "1"  # vista en vivo: más liviana
        jpg, box, cur = win.screenshot_jpeg(request.args.get("m", 0, type=int),
                                  max_side=1280 if small else 1920,
                                  quality=60 if small else 70, fast=small)
    except ValueError as e:
        return jsonify(error=str(e)), 404
    except Exception as e:
        return jsonify(error=f"no se pudo capturar: {e}"), 500
    # el celular usa el rectángulo para convertir un toque en la imagen en
    # un punto exacto de la pantalla
    return Response(jpg, mimetype="image/jpeg",
                    headers={"X-Box": ",".join(map(str, box)), "X-Cursor": "%d,%d" % cur,
                             "Cache-Control": "no-store"})
