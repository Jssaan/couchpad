"""Genera packaging/build/version.txt (datos de versión de Couchpad.exe)."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
v = re.search(r'__version__ = "([^"]+)"', (ROOT / "couchpad" / "__init__.py").read_text()).group(1)
nums = tuple(int(x) for x in (re.findall(r"\d+", v) + ["0"] * 4)[:4])
out = ROOT / "packaging" / "build" / "version.txt"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={nums}, prodvers={nums}),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('CompanyName', 'Couchpad contributors'),
    StringStruct('FileDescription', 'Couchpad'),
    StringStruct('FileVersion', '{v}'),
    StringStruct('ProductName', 'Couchpad'),
    StringStruct('ProductVersion', '{v}'),
    StringStruct('LegalCopyright', 'MIT License')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])])
""", encoding="utf-8")
print(v)
if len(sys.argv) > 1:  # para el workflow: escribe la versión en un archivo
    Path(sys.argv[1]).write_text(v)
