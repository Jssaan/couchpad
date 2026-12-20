"""Endpoints que usa solo la ventana de Couchpad en la propia PC (QR y
celulares vinculados). Exigen venir de esta misma PC y traer una clave
aleatoria que se crea en cada arranque y se le pasa solo a esa ventana."""
import secrets

from flask import Blueprint, jsonify, request

from . import core, devices, pairing

bp = Blueprint("local", __name__, url_prefix="/local")


@bp.before_request
def only_this_pc():
    if request.remote_addr not in ("127.0.0.1", "::1") or not secrets.compare_digest(
            request.headers.get("X-Admin-Token", ""), core.ADMIN_TOKEN):
        return jsonify(error="forbidden"), 403


@bp.route("/state")
def state():
    url = core.url()
    return jsonify(url=url, pair_url=f"{url}/pair?t={pairing.qr_token()}",
                   offline=url.startswith("http://127."),
                   devices=devices.public_list())


@bp.route("/devices/<dev_id>", methods=["DELETE"])
def remove_device(dev_id):
    return jsonify(ok=devices.remove(dev_id))
