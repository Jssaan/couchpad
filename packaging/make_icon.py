"""Genera packaging/build/couchpad.ico (varios tamaños) a partir de couchpad/icon.py."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from couchpad.icon import image  # noqa: E402

out = ROOT / "packaging" / "build" / "couchpad.ico"
out.parent.mkdir(parents=True, exist_ok=True)
image(256).save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print(out)
