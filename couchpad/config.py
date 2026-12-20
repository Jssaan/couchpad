"""Configuración y carpeta de datos de Couchpad.

Todo lo que es del usuario (celulares vinculados, contraseña opcional,
registro de actividad, log) vive en
una carpeta propia, fuera del código:

    Windows: %APPDATA%\\Couchpad
    otros:   ~/.config/couchpad

Se puede cambiar con la variable de entorno COUCHPAD_DATA_DIR (la usan las
pruebas). Solo usa la librería estándar porque también la importa el
portero (launcher), que tiene que pesar lo mínimo.
"""
import json
import os
import secrets
import shutil
from pathlib import Path

APP_NAME = "Couchpad"
PACKAGE_DIR = Path(__file__).resolve().parent
ROOT_DIR = PACKAGE_DIR.parent

DEFAULTS = {
    "port": 8765,
    "log_activity": True,
    "activity_poll_seconds": 6,
    "idle_minutes": 5,          # modo a pedido: se apaga tras este tiempo sin uso
}


def data_dir():
    env = os.environ.get("COUCHPAD_DATA_DIR")
    if env:
        d = Path(env)
    elif os.name == "nt":
        d = Path(os.environ.get("APPDATA") or Path.home()) / APP_NAME
    else:
        d = Path.home() / ".config" / "couchpad"
    d.mkdir(parents=True, exist_ok=True)
    return d


DATA_DIR = data_dir()
CONFIG_PATH = DATA_DIR / "config.json"
DB_PATH = DATA_DIR / "activity.db"
LOG_PATH = DATA_DIR / "couchpad.log"


def _migrate_legacy():
    """Versiones anteriores guardaban config.json y activity.db junto al
    código. Si existen y todavía no hay configuración nueva, se copian (los
    originales quedan donde estaban)."""
    old = ROOT_DIR / "config.json"
    if CONFIG_PATH.exists() or not old.exists() or os.environ.get("COUCHPAD_DATA_DIR"):
        return
    shutil.copy2(old, CONFIG_PATH)
    for name in ("activity.db", "activity.db-wal", "activity.db-shm"):
        if (ROOT_DIR / name).exists() and not (DATA_DIR / name).exists():
            shutil.copy2(ROOT_DIR / name, DATA_DIR / name)


def load():
    """La configuración guardada, o None si todavía no se creó."""
    _migrate_legacy()
    if not CONFIG_PATH.exists():
        return None
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    missing = {k: v for k, v in DEFAULTS.items() if k not in cfg}
    if missing:
        cfg.update(missing)
        save(cfg)
    return cfg


def save(cfg):
    tmp = CONFIG_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    tmp.replace(CONFIG_PATH)  # nunca queda un archivo a medio escribir


def new_config(password_hash=None):
    """Sin contraseña: se entra vinculando el celular (QR o aviso en la PC)."""
    return {"password_hash": password_hash, "secret_key": secrets.token_hex(32), **DEFAULTS}


def port():
    """Puerto configurado, sin fallar si el archivo no existe o está roto."""
    try:
        return int(json.loads(CONFIG_PATH.read_text(encoding="utf-8")).get("port", DEFAULTS["port"]))
    except Exception:
        return DEFAULTS["port"]
