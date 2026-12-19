import time

import pytest

from conftest import LOCAL, TEST_PASSWORD

PAGES = ["/", "/energia", "/control", "/apps", "/recursos", "/procesos",
         "/pantalla", "/multimedia", "/actividad"]


def test_pages_need_login(client):
    for p in PAGES:
        r = client.get(p, environ_base=LOCAL)
        assert r.status_code == 302 and "/login" in r.headers["Location"], p
    assert client.get("/api/resources", environ_base=LOCAL).status_code == 401


def test_only_local_network(client):
    assert client.get("/login", environ_base={"REMOTE_ADDR": "8.8.8.8"}).status_code == 403
    assert client.get("/login", environ_base=LOCAL).status_code == 200


def test_login(client):
    r = client.post("/login", data={"password": "incorrecta"}, environ_base=LOCAL)
    assert "Contraseña incorrecta" in r.get_data(as_text=True)
    r = client.post("/login", data={"password": TEST_PASSWORD}, environ_base=LOCAL)
    assert r.status_code == 302
    assert client.get("/", environ_base=LOCAL).status_code == 200


@pytest.mark.parametrize("path", PAGES)
def test_pages_render(logged, path):
    c, _ = logged
    r = c.get(path, environ_base=LOCAL)
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert '<meta name="csrf" content="tok">' in html
    assert "<script>" not in html  # todo el JS va en static/js
    csp = r.headers["Content-Security-Policy"]
    assert "script-src 'self'" in csp and "unsafe-inline' ; script" not in csp


def test_static_files_exist(logged):
    import re
    c, _ = logged
    for path in PAGES + ["/login"]:
        html = c.get(path, environ_base=LOCAL).get_data(as_text=True)
        for ref in re.findall(r'(?:src|href)="(/static/[^"]+)"', html):
            assert c.get(ref, environ_base=LOCAL).status_code == 200, ref


def test_csrf_required(logged):
    c, h = logged
    assert c.post("/api/power/cancel", environ_base=LOCAL).status_code == 403
    assert c.post("/api/power/cancel", headers=h, environ_base=LOCAL).status_code == 200


def test_power_countdown(logged, monkeypatch):
    """Apagar/bloquear esperan la cuenta regresiva y se pueden cancelar
    (las acciones de Windows se reemplazan: no se apaga nada)."""
    from couchpad.api import power
    done = []
    monkeypatch.setattr(power, "POWER_COUNTDOWN", 0.3)
    monkeypatch.setattr(power, "IS_WINDOWS", True)
    monkeypatch.setattr(power.win, "lock", lambda: done.append("lock"))
    monkeypatch.setattr(power.win, "shutdown", lambda d=0: done.append("shutdown"))
    popups = []
    monkeypatch.setattr(power, "_start_popup", lambda a, dl, gen: popups.append(gen) or (lambda: None))
    c, h = logged

    # se cumple sola
    r = c.post("/api/power/lock", json={}, headers=h, environ_base=LOCAL)
    assert r.json["timer"]["action"] == "lock" and popups
    time.sleep(0.6)
    assert done == ["lock"] and not power.power_pending()

    # cancelada desde el celular
    c.post("/api/power/shutdown", json={}, headers=h, environ_base=LOCAL)
    c.post("/api/power/cancel", headers=h, environ_base=LOCAL)
    time.sleep(0.6)
    assert done == ["lock"]

    # cancelada desde el aviso de la PC
    c.post("/api/power/shutdown", json={}, headers=h, environ_base=LOCAL)
    power._popup_cancelled(popups[-1])
    assert c.get("/api/power/timer", environ_base=LOCAL).json == {"action": None, "cancelled_pc": True}
    time.sleep(0.6)
    assert done == ["lock"]


def test_power_rejects_bad_input(logged):
    c, h = logged
    assert c.post("/api/power/explotar", json={}, headers=h, environ_base=LOCAL).status_code == 404
    assert c.post("/api/power/shutdown", json={"minutes": -3}, headers=h, environ_base=LOCAL).status_code == 400
