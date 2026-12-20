"""Vincular celulares: QR, solicitud aceptada/rechazada en la PC, quitar
dispositivos y endpoints locales. Los avisos en la PC se reemplazan."""
import pytest

from conftest import LOCAL

IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
          "(KHTML, like Gecko) CriOS/131.0 Mobile/15E148 Safari/604.1")
ENV = dict(LOCAL, HTTP_USER_AGENT=IPHONE)


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    from couchpad import auth, devices, pairing
    for d in devices.public_list():
        devices.remove(d["id"])
    pairing._pending.clear()
    pairing._cooldown.clear()
    prompts = []
    monkeypatch.setattr(auth, "_prompt_on_pc", prompts.append)
    return prompts


def admin_headers():
    from couchpad import core
    return {"X-Admin-Token": core.ADMIN_TOKEN}


def test_name_from_user_agent():
    from couchpad.devices import name_from_user_agent as n
    assert n(IPHONE) == "iPhone · Chrome"
    assert n("Mozilla/5.0 (Linux; Android 14) Chrome/131 Mobile Safari/537.36") == "Android · Chrome"
    assert n("<script>") == "Dispositivo"


def test_login_page_offers_pairing(client):
    html = client.get("/login", environ_base=ENV).get_data(as_text=True)
    assert "Vincular este celular" in html and "/static/js/login.js" in html


def test_qr_pairs_once(client):
    from couchpad import pairing
    t = pairing.qr_token()
    r = client.get(f"/pair?t={t}", environ_base=ENV)
    assert r.status_code == 302 and "couchpad_device=" in r.headers["Set-Cookie"]
    assert client.get("/", environ_base=ENV).status_code == 200
    # el mismo QR no sirve dos veces
    other = client.application.test_client()
    assert other.get(f"/pair?t={t}", environ_base=ENV).status_code == 400
    assert other.get("/pair?t=inventado", environ_base=ENV).status_code == 400


def test_device_cookie_survives_new_session(client):
    from couchpad import pairing
    client.get(f"/pair?t={pairing.qr_token()}", environ_base=ENV)
    with client.session_transaction() as s:
        s.clear()  # p. ej. venció la sesión: la cookie del celular alcanza
    assert client.get("/", environ_base=ENV).status_code == 200


def test_request_approved(client, clean):
    from couchpad import pairing
    r = client.post("/pair/request", headers={"X-Couchpad": "1"}, environ_base=ENV)
    j = r.json
    assert r.status_code == 200 and len(j["code"]) == 4 and len(clean) == 1
    assert clean[0]["name"] == "iPhone · Chrome"
    # pedir de nuevo desde el mismo celular devuelve la misma solicitud
    assert client.post("/pair/request", headers={"X-Couchpad": "1"}, environ_base=ENV).json["id"] == j["id"]
    assert client.get(f"/pair/status?id={j['id']}", environ_base=ENV).json["status"] == "pending"
    assert client.get("/", environ_base=ENV).status_code == 302
    pairing.resolve(j["id"], True)
    r = client.get(f"/pair/status?id={j['id']}", environ_base=ENV)
    assert r.json["status"] == "approved" and "couchpad_device=" in r.headers["Set-Cookie"]
    assert client.get("/", environ_base=ENV).status_code == 200


def test_request_denied_and_cooldown(client):
    from couchpad import pairing
    j = client.post("/pair/request", headers={"X-Couchpad": "1"}, environ_base=ENV).json
    pairing.resolve(j["id"], False)
    assert client.get(f"/pair/status?id={j['id']}", environ_base=ENV).json["status"] == "denied"
    assert client.post("/pair/request", headers={"X-Couchpad": "1"}, environ_base=ENV).status_code == 429
    assert client.get("/", environ_base=ENV).status_code == 302


def test_request_rules(client):
    # sin la cabecera propia (p. ej. un formulario de otra página) no abre avisos
    assert client.post("/pair/request", environ_base=ENV).status_code == 400
    j = client.post("/pair/request", headers={"X-Couchpad": "1"}, environ_base=ENV).json
    # otra IP no puede pedir mientras hay un aviso abierto ni cobrar el resultado
    other = {**ENV, "REMOTE_ADDR": "192.168.0.99"}
    assert client.post("/pair/request", headers={"X-Couchpad": "1"}, environ_base=other).status_code == 429
    assert client.get(f"/pair/status?id={j['id']}", environ_base=other).json["status"] == "expired"


def test_removed_device_loses_access(client):
    from couchpad import devices, pairing
    client.get(f"/pair?t={pairing.qr_token()}", environ_base=ENV)
    assert client.get("/", environ_base=ENV).status_code == 200
    devices.remove(devices.public_list()[0]["id"])
    assert client.get("/", environ_base=ENV).status_code == 302
    assert client.get("/api/resources", environ_base=ENV).status_code == 401


def test_local_endpoints(client):
    loop = {"REMOTE_ADDR": "127.0.0.1"}
    assert client.get("/local/state", environ_base=loop).status_code == 403
    assert client.get("/local/state", headers=admin_headers(), environ_base=LOCAL).status_code == 403
    s = client.get("/local/state", headers=admin_headers(), environ_base=loop).json
    assert "/pair?t=" in s["pair_url"] and s["devices"] == []
    t = s["pair_url"].split("t=")[1]
    client.get(f"/pair?t={t}", environ_base=ENV)
    s = client.get("/local/state", headers=admin_headers(), environ_base=loop).json
    assert [d["name"] for d in s["devices"]] == ["iPhone · Chrome"]
    assert "token" not in s["devices"][0]
    assert s["pair_url"].split("t=")[1] != t  # el QR usado se renueva
    r = client.delete(f"/local/devices/{s['devices'][0]['id']}", headers=admin_headers(), environ_base=loop)
    assert r.json["ok"] is True


def test_devices_file_has_no_plain_tokens():
    from couchpad import devices
    _, token = devices.add("Prueba")
    assert token not in devices.PATH.read_text(encoding="utf-8")
