# Receta de PyInstaller:  pyinstaller packaging/couchpad.spec
# Resultado: dist/Couchpad/Couchpad.exe (una carpeta, arranca rápido).
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).parent
PKG = ROOT / "couchpad"

hidden = (
    collect_submodules("couchpad")
    + collect_submodules("winrt")
    + collect_submodules("waitress")
    + ["pystray._win32", "comtypes.stream", "pycaw.pycaw", "PIL.ImageTk"]
)

a = Analysis(
    [str(ROOT / "packaging" / "entry.py")],
    pathex=[str(ROOT)],
    datas=[(str(PKG / "templates"), "couchpad/templates"),
           (str(PKG / "static"), "couchpad/static")],
    hiddenimports=hidden,
    excludes=["pytest", "pyflakes", "unittest", "pydoc_data"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="Couchpad",
    console=False,
    icon=str(ROOT / "packaging" / "build" / "couchpad.ico"),
    version=str(ROOT / "packaging" / "build" / "version.txt"),
)
coll = COLLECT(exe, a.binaries, a.datas, name="Couchpad")
