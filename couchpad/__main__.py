"""Punto de entrada:  python -m couchpad [--on-demand]

La primera vez pide (en la consola) la contraseña para entrar desde el
celular y crea la configuración en la carpeta de datos.
"""
import getpass
import sys

from . import config


def first_run():
    from werkzeug.security import generate_password_hash
    print("Couchpad · primera vez: creá la contraseña para entrar desde el celular.")
    while True:
        pw = getpass.getpass("Contraseña (mín. 8 caracteres): ")
        if len(pw) < 8:
            print("Muy corta.")
            continue
        if pw != getpass.getpass("Repetila: "):
            print("No coinciden.")
            continue
        break
    config.save(config.new_config(generate_password_hash(pw)))
    print(f"Listo, guardado en {config.CONFIG_PATH}")


def main():
    if config.load() is None:
        if sys.stdin is None or not sys.stdin.isatty():
            sys.exit("Couchpad todavía no está configurado: abrí una consola y corré "
                     "`python -m couchpad` una vez para crear la contraseña.")
        first_run()
    from . import tray
    tray.main()


if __name__ == "__main__":
    main()
