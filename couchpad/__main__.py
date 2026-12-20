"""Punto de entrada de Couchpad (también de Couchpad.exe).

    python -m couchpad                abre Couchpad (si ya está encendido,
                                      muestra la ventana del QR)
    python -m couchpad --background   portero: espera al celular y arranca
                                      el panel a pedido (inicio con Windows)
    python -m couchpad --set-password contraseña opcional, desde la consola
    --on-demand, --welcome, --ui      uso interno

La primera vez crea la configuración (sin contraseña: se entra vinculando
el celular con el QR que aparece en la PC).
"""
import getpass
import sys

from . import config


def set_password():
    from werkzeug.security import generate_password_hash
    if sys.stdin is None or not sys.stdin.isatty():
        sys.exit("--set-password se usa desde una consola.")
    print("Contraseña opcional para entrar desde cualquier navegador (vacía = quitarla).")
    while True:
        pw = getpass.getpass("Contraseña (mín. 8 caracteres): ")
        if pw and len(pw) < 8:
            print("Muy corta.")
            continue
        if pw and pw != getpass.getpass("Repetila: "):
            print("No coinciden.")
            continue
        break
    cfg = config.load() or config.new_config()
    cfg["password_hash"] = generate_password_hash(pw) if pw else None
    config.save(cfg)
    print("Contraseña guardada." if pw else "Contraseña quitada.",
          "Reiniciá Couchpad para que tome el cambio.")


def show_in_running(port):
    """Si Couchpad (o su portero) ya está escuchando, le pide mostrar el QR."""
    import urllib.request
    req = urllib.request.Request(f"http://127.0.0.1:{port}/__couchpad/welcome",
                                 data=b"", method="POST", headers={"X-Couchpad": "1"})
    try:
        with urllib.request.urlopen(req, timeout=3) as r:
            return r.read().strip() == b"couchpad"
    except Exception:
        return False


def _log_when_windowed():
    """El .exe sin consola no tiene dónde escribir: va a un archivo."""
    if sys.stdout is None or sys.stderr is None:
        log = open(config.DATA_DIR / "couchpad-app.log", "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stdout or log
        sys.stderr = sys.stderr or log


def main():
    _log_when_windowed()
    args = sys.argv[1:]
    if args[:1] == ["--ui"] and len(args) >= 2:
        from . import windows
        return windows.run(args[1], args[2:])
    if "--set-password" in args:
        return set_password()
    first_run = config.load() is None
    if first_run:
        config.save(config.new_config())
    if "--background" in args:
        from . import launcher
        return launcher.main(welcome="--welcome" in args)
    if "--on-demand" not in args and show_in_running(config.port()):
        return
    from . import tray
    tray.main(first_run=first_run)


if __name__ == "__main__":
    main()
