"""Multimedia: qué está sonando y sus controles."""
from flask import Blueprint, jsonify, request

from ..auth import login_required
from ..winapi import media_session as media
from ..winapi import volume

bp = Blueprint("media", __name__)

@bp.route("/api/media")
@login_required
def api_media():
    if not media.available():
        return jsonify(error="Falta instalar: pip install -r requirements.txt", sessions=[]), 501
    try:
        return jsonify(sessions=media.sessions(), volume=volume.get_volume())
    except Exception as e:
        return jsonify(error=f"no se pudo leer: {e}", sessions=[]), 500


@bp.route("/api/media/<action>", methods=["POST"])
@login_required
def api_media_cmd(action):
    if action not in ("toggle", "next", "prev"):
        return jsonify(error="acción inválida"), 404
    data = request.get_json(silent=True) or {}
    try:
        ok = media.command(str(data.get("id", "")), action)
    except ValueError as e:
        return jsonify(error=str(e)), 404
    except Exception as e:
        return jsonify(error=f"no se pudo: {e}"), 500
    return jsonify(ok=ok)
