"""Las pruebas usan una carpeta de datos temporal con una contraseña de
prueba: nunca tocan la configuración real del usuario."""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

_tmp = tempfile.mkdtemp(prefix="couchpad-test-")
os.environ["COUCHPAD_DATA_DIR"] = _tmp

from werkzeug.security import generate_password_hash  # noqa: E402

from couchpad import config  # noqa: E402

TEST_PASSWORD = "test-password-123"
cfg = config.new_config(generate_password_hash(TEST_PASSWORD))
cfg["log_activity"] = False
config.save(cfg)

import pytest  # noqa: E402


@pytest.fixture()
def client():
    from couchpad.app import app
    app.config["TESTING"] = True
    return app.test_client()


@pytest.fixture()
def logged(client):
    """Cliente con sesión iniciada. Devuelve (cliente, headers con CSRF)."""
    with client.session_transaction() as s:
        s["auth"] = True
        s["csrf"] = "tok"
    return client, {"X-CSRF-Token": "tok"}


LOCAL = {"REMOTE_ADDR": "192.168.0.10"}
