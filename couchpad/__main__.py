"""Punto de entrada:  python -m couchpad [--on-demand]

La primera vez crea la configuración (sin contraseña: se entra vinculando
el celular con el QR que aparece en la PC) y abre la ventana de bienvenida.

Otras opciones:
    --set-password   pone (o cambia) una contraseña opcional, desde la consola
    --ui <ventana>   uso interno: abre una ventana de Couchpad en la PC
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


def main():
    args = sys.argv[1:]
    if args[:1] == ["--ui"] and len(args) >= 2:
        from . import windows
        return windows.run(args[1], args[2:])
    if "--set-password" in args:
        return set_password()
    first_run = config.load() is None
    if first_run:
        config.save(config.new_config())
    from . import tray
    tray.main(first_run=first_run)


if __name__ == "__main__":
    main()
