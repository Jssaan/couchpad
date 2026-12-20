"""Punto de entrada de Couchpad.exe (PyInstaller)."""
import multiprocessing

from couchpad.__main__ import main

if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
