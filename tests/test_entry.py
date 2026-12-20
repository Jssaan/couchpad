"""Arranque: portero, "abrir otra vez" y comandos de las ventanas."""
import sys

from conftest import LOCAL


def test_show_welcome_only_from_this_pc(client, monkeypatch):
    from couchpad import core
    calls = []
    monkeypatch.setattr(core, "on_show_welcome", lambda: calls.append(1))
    loop = {"REMOTE_ADDR": "127.0.0.1"}
    h = {"X-Couchpad": "1"}
    assert client.post("/__couchpad/welcome", headers=h, environ_base=LOCAL).status_code == 403
    assert client.post("/__couchpad/welcome", environ_base=loop).status_code == 403
    r = client.post("/__couchpad/welcome", headers=h, environ_base=loop)
    assert r.get_data() == b"couchpad" and calls == [1]


def test_launcher_paths():
    from couchpad import launcher
    assert launcher.safe_dest("GET /control HTTP/1.1") == "/control"
    assert launcher.safe_dest("GET //evil.com HTTP/1.1") == "/"
    assert launcher.safe_dest("GET /api/power HTTP/1.1") == "/"


def test_commands_source_and_exe(monkeypatch):
    from couchpad import launcher, windows
    cmd = launcher.panel_command("--welcome")
    assert cmd[1:] == ["-m", "couchpad", "--on-demand", "--welcome"]
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert launcher.panel_command()[1:] == ["--on-demand"]
    seen = {}
    monkeypatch.setattr(windows.subprocess, "Popen", lambda cmd, **kw: seen.setdefault("cmd", cmd))
    windows.spawn("countdown", "texto", "123")
    assert seen["cmd"][1:] == ["--ui", "countdown", "texto", "123"]


def test_show_in_running_without_server():
    from couchpad.__main__ import show_in_running
    assert show_in_running(1) is False
