"""Mouse y teclado remotos: simula movimientos, clics, scroll y teclas
con SendInput de Windows (lo mismo que un mouse/teclado de verdad).

Recibe tandas de eventos desde el celular:
    ["m", dx, dy]        mover el puntero (relativo, en píxeles)
    ["a", x, y]          llevar el puntero a ese punto exacto del escritorio
                         (píxeles reales; para tocar sobre la vista en vivo)
    ["s", dy, dx]        scroll vertical/horizontal (120 = una muesca)
    ["c", "left"]        clic (left, right, middle)
    ["d", "left"]        apretar botón (para arrastrar)
    ["u", "left"]        soltar botón
    ["t", "hola"]        escribir texto (cualquier carácter, con acentos/emoji)
    ["k", "ctrl+c"]      tecla o combinación

Limitaciones de Windows: no puede escribir en la pantalla de bloqueo ni en
ventanas abiertas como administrador (a menos que el panel también corra
como administrador).
"""
import ctypes
from ctypes import wintypes

INPUT_MOUSE, INPUT_KEYBOARD = 0, 1
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_HWHEEL = 0x1000
MOUSEEVENTF_VIRTUALDESK = 0x4000
MOUSEEVENTF_ABSOLUTE = 0x8000
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004

_BUTTONS = {  # (apretar, soltar)
    "left": (0x0002, 0x0004),
    "right": (0x0008, 0x0010),
    "middle": (0x0020, 0x0040),
}

# Teclas con nombre -> código virtual
_VK = {
    "enter": 0x0D, "backspace": 0x08, "tab": 0x09, "esc": 0x1B, "space": 0x20,
    "pgup": 0x21, "pgdn": 0x22, "end": 0x23, "home": 0x24,
    "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "insert": 0x2D, "delete": 0x2E, "win": 0x5B, "apps": 0x5D,
    "ctrl": 0x11, "shift": 0x10, "alt": 0x12,
    "printscreen": 0x2C,
    **{f"f{i}": 0x6F + i for i in range(1, 13)},
}
# Estas teclas necesitan la marca "extendida" para que Windows no las
# confunda con las del teclado numérico.
_EXTENDED = {0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E,
             0x5B, 0x5D, 0x2C}
_MODIFIERS = {"ctrl", "shift", "alt", "win"}

MAX_EVENTS = 300
MAX_TEXT = 2000
MAX_MOVE = 3000
MAX_SCROLL = 120 * 30


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG),
                ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_size_t)]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD),
                ("wParamH", wintypes.WORD)]


class _U(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


def _mouse(flags, dx=0, dy=0, data=0):
    i = INPUT(type=INPUT_MOUSE)
    i.mi = MOUSEINPUT(dx, dy, data & 0xFFFFFFFF, flags, 0, 0)
    return i


def _key(vk=0, scan=0, flags=0):
    i = INPUT(type=INPUT_KEYBOARD)
    i.ki = KEYBDINPUT(vk, scan, flags, 0, 0)
    return i


def _vk_down_up(vk, up):
    flags = (KEYEVENTF_KEYUP if up else 0) | (KEYEVENTF_EXTENDEDKEY if vk in _EXTENDED else 0)
    return _key(vk=vk, flags=flags)


def _text_inputs(text):
    out = []
    for ch in text.replace("\r\n", "\n"):
        if ch == "\n":
            out += [_vk_down_up(0x0D, False), _vk_down_up(0x0D, True)]
            continue
        data = ch.encode("utf-16-le")
        for k in range(0, len(data), 2):  # emoji = 2 unidades UTF-16
            unit = int.from_bytes(data[k:k + 2], "little")
            out += [_key(scan=unit, flags=KEYEVENTF_UNICODE),
                    _key(scan=unit, flags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP)]
    return out


def _combo_inputs(combo):
    parts = [p.strip().lower() for p in str(combo).split("+") if p.strip()]
    if not parts or len(parts) > 4:
        raise ValueError(f"Tecla inválida: {combo}")
    vks = []
    for p in parts:
        if p in _VK:
            vks.append(_VK[p])
        elif len(p) == 1 and (p.isascii() and p.isalnum()):
            vks.append(ord(p.upper()))
        else:
            raise ValueError(f"Tecla inválida: {p}")
    mods = [v for p, v in zip(parts, vks) if p in _MODIFIERS]
    keys = [v for p, v in zip(parts, vks) if p not in _MODIFIERS] or mods[-1:]
    if keys == mods[-1:]:
        mods = mods[:-1]
    seq = [_vk_down_up(v, False) for v in mods]
    for v in keys:
        seq += [_vk_down_up(v, False), _vk_down_up(v, True)]
    seq += [_vk_down_up(v, True) for v in reversed(mods)]
    return seq


def _clamp(v, lim):
    return max(-lim, min(lim, int(v)))


def _abs_move(x, y):
    """Movimiento absoluto: Windows lo pide normalizado a 0..65535 sobre todo
    el escritorio virtual (todos los monitores)."""
    u = ctypes.windll.user32
    vl, vt, vw, vh = (u.GetSystemMetrics(i) for i in (76, 77, 78, 79))
    x = min(max(int(x), vl), vl + vw - 1)
    y = min(max(int(y), vt), vt + vh - 1)
    nx = round((x - vl) * 65535 / max(1, vw - 1))
    ny = round((y - vt) * 65535 / max(1, vh - 1))
    return _mouse(MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK, nx, ny)


def build(events):
    """Convierte la tanda de eventos en INPUTs de Windows (valida todo)."""
    if not isinstance(events, list) or len(events) > MAX_EVENTS:
        raise ValueError("Tanda de eventos inválida")
    out = []
    for ev in events:
        if not isinstance(ev, list) or not ev:
            raise ValueError("Evento inválido")
        kind = ev[0]
        if kind == "m":
            dx, dy = _clamp(ev[1], MAX_MOVE), _clamp(ev[2], MAX_MOVE)
            if dx or dy:
                out.append(_mouse(MOUSEEVENTF_MOVE, dx, dy))
        elif kind == "a":
            out.append(_abs_move(ev[1], ev[2]))
        elif kind == "s":
            dy = _clamp(ev[1], MAX_SCROLL)
            dx = _clamp(ev[2], MAX_SCROLL) if len(ev) > 2 else 0
            if dy:
                out.append(_mouse(MOUSEEVENTF_WHEEL, data=dy))
            if dx:
                out.append(_mouse(MOUSEEVENTF_HWHEEL, data=dx))
        elif kind in ("c", "d", "u"):
            btn = _BUTTONS.get(ev[1])
            if not btn:
                raise ValueError("Botón inválido")
            if kind in ("c", "d"):
                out.append(_mouse(btn[0]))
            if kind in ("c", "u"):
                out.append(_mouse(btn[1]))
        elif kind == "t":
            text = str(ev[1])
            if len(text) > MAX_TEXT:
                raise ValueError("Texto demasiado largo")
            out += _text_inputs(text)
        elif kind == "k":
            out += _combo_inputs(ev[1])
        else:
            raise ValueError(f"Evento desconocido: {kind}")
    return out


def send(events):
    inputs = build(events)
    if not inputs:
        return 0
    arr = (INPUT * len(inputs))(*inputs)
    sent = ctypes.windll.user32.SendInput(len(inputs), arr, ctypes.sizeof(INPUT))
    if sent != len(inputs):
        raise RuntimeError("Windows bloqueó la entrada (¿pantalla bloqueada o "
                           "ventana abierta como administrador?)")
    return sent
