"""Ventanas en la PC (aviso de vinculación, ventana de bienvenida con QR).

Cada una corre como programa aparte, para que tkinter no se mezcle con el
servidor ni con el ícono de la bandeja:

    python -m couchpad --ui <nombre> [argumentos]

Con el .exe de PyInstaller es el mismo ejecutable con --ui.
"""
import os
import subprocess
import sys

from . import config


def spawn(name, *args, env=None):
    if getattr(sys, "frozen", False):
        cmd = [sys.executable, "--ui", name, *args]
    else:
        exe = sys.executable
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        cmd = [w if os.path.exists(w) else exe, "-m", "couchpad", "--ui", name, *args]
    return subprocess.Popen(cmd, cwd=str(config.ROOT_DIR),
                            env={**os.environ, **(env or {})},
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def run(name, args):
    """Punto de entrada de `--ui` (en el proceso de la ventana)."""
    if name == "pair":
        from . import pair_popup
        sys.exit(pair_popup.main(args))
    if name == "countdown":
        from . import countdown_popup
        sys.exit(2 if countdown_popup.show(args[0], float(args[1])) else 0)
    if name == "welcome":
        from . import welcome
        sys.exit(welcome.main(args))
    sys.exit(f"ventana desconocida: {name}")
