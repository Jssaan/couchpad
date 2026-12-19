"""Funciones específicas de Windows: ventanas abiertas, cierre y energía.

Todo lo que toca la API de Windows vive acá, con imports perezosos,
para que el resto del panel se pueda probar en otros sistemas.
"""
import platform
import subprocess
import threading

IS_WINDOWS = platform.system() == "Windows"

if IS_WINDOWS:
    # Coordenadas en píxeles reales en todo el programa (monitores, puntero
    # y capturas coinciden aunque Windows tenga escalado, p. ej. 125 %).
    try:
        import ctypes as _ct
        _ct.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass

# Procesos del sistema que nunca se deberían poder matar desde el panel.
BLOCKED_PROCESS_NAMES = {
    "system", "system idle process", "registry", "smss.exe", "csrss.exe",
    "wininit.exe", "services.exe", "lsass.exe", "winlogon.exe",
    "svchost.exe", "dwm.exe", "explorer.exe", "fontdrvhost.exe",
    "sihost.exe", "python.exe", "pythonw.exe", "panel.exe", "couchpad.exe",
}


def can_kill(name):
    return (name or "").strip().lower() not in BLOCKED_PROCESS_NAMES


def lower_priority():
    """Baja la prioridad del panel y activa el modo eficiencia (EcoQoS) de
    Windows 11: el sistema lo corre en núcleos eficientes y a menor
    frecuencia, así nunca le compite a lo que estés usando."""
    if not IS_WINDOWS:
        return
    try:
        import psutil
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except Exception:
        pass
    try:
        import ctypes
        from ctypes import wintypes

        class PROCESS_POWER_THROTTLING_STATE(ctypes.Structure):
            _fields_ = [("Version", wintypes.ULONG),
                        ("ControlMask", wintypes.ULONG),
                        ("StateMask", wintypes.ULONG)]

        EXECUTION_SPEED = 0x1
        state = PROCESS_POWER_THROTTLING_STATE(1, EXECUTION_SPEED, EXECUTION_SPEED)
        k32 = ctypes.windll.kernel32
        k32.SetProcessInformation(k32.GetCurrentProcess(), 4,  # ProcessPowerThrottling
                                  ctypes.byref(state), ctypes.sizeof(state))
    except Exception:
        pass


# ------------------------------------------------- snapshot de procesos
# Una sola llamada al kernel (NtQuerySystemInformation) devuelve nombre,
# memoria y tiempo de CPU de TODOS los procesos. Es ~100 veces más barato
# que abrir cada proceso por separado como hace psutil.
_snap_cls = None


def _snapshot_struct():
    global _snap_cls
    if _snap_cls:
        return _snap_cls
    import ctypes
    from ctypes import wintypes

    class UNICODE_STRING(ctypes.Structure):
        _fields_ = [("Length", wintypes.USHORT), ("MaximumLength", wintypes.USHORT),
                    ("Buffer", ctypes.c_void_p)]

    class SYSTEM_PROCESS_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("NextEntryOffset", wintypes.ULONG),
            ("NumberOfThreads", wintypes.ULONG),
            ("WorkingSetPrivateSize", ctypes.c_longlong),
            ("HardFaultCount", wintypes.ULONG),
            ("NumberOfThreadsHighWatermark", wintypes.ULONG),
            ("CycleTime", ctypes.c_ulonglong),
            ("CreateTime", ctypes.c_longlong),
            ("UserTime", ctypes.c_longlong),
            ("KernelTime", ctypes.c_longlong),
            ("ImageName", UNICODE_STRING),
            ("BasePriority", wintypes.LONG),
            ("UniqueProcessId", ctypes.c_void_p),
            ("InheritedFromUniqueProcessId", ctypes.c_void_p),
            ("HandleCount", wintypes.ULONG),
            ("SessionId", wintypes.ULONG),
            ("UniqueProcessKey", ctypes.c_size_t),
            ("PeakVirtualSize", ctypes.c_size_t),
            ("VirtualSize", ctypes.c_size_t),
            ("PageFaultCount", wintypes.ULONG),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
        ]

    _snap_cls = SYSTEM_PROCESS_INFORMATION
    return _snap_cls


_snap_buf_size = 512 * 1024


def process_snapshot():
    """{pid: (nombre, bytes_ram, cpu_100ns, pid_padre, creado_unix)}.
    Devuelve None si no está disponible (otro sistema o error)."""
    global _snap_buf_size
    if not IS_WINDOWS:
        return None
    try:
        import ctypes
        SPI = _snapshot_struct()
        ntdll = ctypes.windll.ntdll
        while True:
            buf = ctypes.create_string_buffer(_snap_buf_size)
            needed = ctypes.c_ulong(0)
            status = ntdll.NtQuerySystemInformation(
                5, buf, _snap_buf_size, ctypes.byref(needed))  # SystemProcessInformation
            if status == 0:
                break
            if (status & 0xFFFFFFFF) == 0xC0000004:  # STATUS_INFO_LENGTH_MISMATCH
                _snap_buf_size = max(needed.value, _snap_buf_size) + 64 * 1024
                continue
            return None
        out = {}
        base = ctypes.addressof(buf)
        off = 0
        while True:
            e = SPI.from_address(base + off)
            pid = e.UniqueProcessId or 0
            if pid == 0:
                name = "System Idle Process"
            elif e.ImageName.Buffer:
                name = ctypes.wstring_at(e.ImageName.Buffer, e.ImageName.Length // 2)
            else:
                name = "System"
            created = (e.CreateTime - 116444736000000000) / 1e7 if e.CreateTime else 0
            out[pid] = (name, e.WorkingSetSize, e.UserTime + e.KernelTime,
                        e.InheritedFromUniqueProcessId or 0, created)
            if not e.NextEntryOffset:
                break
            off += e.NextEntryOffset
        return out
    except Exception:
        return None


def list_windows():
    """Ventanas visibles con título (lo que ves como 'apps abiertas').
    Descarta las ocultas por Windows (apps de la tienda suspendidas, etc.)."""
    if not IS_WINDOWS:
        return []
    import ctypes
    import win32con
    import win32gui
    import win32process

    dwm = ctypes.windll.dwmapi
    cloaked = ctypes.c_int(0)
    fg = win32gui.GetForegroundWindow()
    result = []

    def cb(hwnd, _):
        if not win32gui.IsWindowVisible(hwnd):
            return
        title = win32gui.GetWindowText(hwnd)
        if not title.strip():
            return
        if win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE) & win32con.WS_EX_TOOLWINDOW:
            return
        if dwm.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(cloaked),  # DWMWA_CLOAKED
                                     ctypes.sizeof(cloaked)) == 0 and cloaked.value:
            return
        try:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
        except Exception:
            pid = None
        result.append({"hwnd": hwnd, "title": title, "pid": pid,
                       "minimized": bool(win32gui.IsIconic(hwnd)),
                       "active": hwnd == fg})

    win32gui.EnumWindows(cb, None)
    return result


_desc_cache = {}


def app_info(pid, created):
    """(nombre del .exe, nombre legible) p. ej. ('chrome.exe', 'Google Chrome').
    Se guarda en memoria: leer la descripción del .exe se hace una sola vez."""
    key = (pid, created)
    if key in _desc_cache:
        return _desc_cache[key]
    exe_name, desc = "?", None
    try:
        import os
        import psutil
        import win32api
        path = psutil.Process(pid).exe()
        exe_name = os.path.basename(path)
        lang, cp = win32api.GetFileVersionInfo(path, "\\VarFileInfo\\Translation")[0]
        desc = win32api.GetFileVersionInfo(
            path, "\\StringFileInfo\\%04X%04X\\FileDescription" % (lang, cp))
    except Exception:
        pass
    if len(_desc_cache) > 500:
        _desc_cache.clear()
    _desc_cache[key] = (exe_name, (desc or "").strip() or None)
    return _desc_cache[key]


_wake = {"t": 0.0, "value": None}


def last_wake():
    """Hora (unix) en que la PC se despertó por última vez de suspensión o
    hibernación (incluye el 'inicio rápido', que en realidad es hibernar).
    Se consulta como mucho una vez por minuto."""
    import time
    if not IS_WINDOWS:
        return None
    if time.monotonic() - _wake["t"] < 60:
        return _wake["value"]
    value = None
    try:
        import calendar
        import re
        import win32evtlog
        q = ("*[System[Provider[@Name='Microsoft-Windows-Power-Troubleshooter']"
             " and EventID=1]]")
        h = win32evtlog.EvtQuery("System", win32evtlog.EvtQueryReverseDirection, q)
        ev = win32evtlog.EvtNext(h, 1)
        if ev:
            xml = win32evtlog.EvtRender(ev[0], win32evtlog.EvtRenderEventXml)
            m = re.search(r"""SystemTime=["'](\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)""", xml)
            if m:
                value = calendar.timegm(tuple(int(x) for x in m.groups()))
    except Exception:
        pass
    _wake.update(t=time.monotonic(), value=value)
    return value


def close_window(hwnd):
    """Pide a la ventana que se cierre (como tocar la X), no la mata."""
    if not IS_WINDOWS:
        raise RuntimeError("Solo disponible en Windows")
    import win32gui
    import win32con
    win32gui.PostMessage(int(hwnd), win32con.WM_CLOSE, 0, 0)


def shutdown(delay=15):
    if not IS_WINDOWS:
        raise RuntimeError("Solo disponible en Windows")
    subprocess.run(["shutdown", "/s", "/t", str(delay)], check=False)


def restart(delay=15):
    if not IS_WINDOWS:
        raise RuntimeError("Solo disponible en Windows")
    subprocess.run(["shutdown", "/r", "/t", str(delay)], check=False)


def cancel_shutdown():
    if not IS_WINDOWS:
        raise RuntimeError("Solo disponible en Windows")
    subprocess.run(["shutdown", "/a"], check=False)


def sleep():
    if not IS_WINDOWS:
        raise RuntimeError("Solo disponible en Windows")
    # Llamada directa: rundll32 le pasa mal los parámetros y, si la
    # hibernación está activada, termina hibernando en vez de suspender.
    import ctypes
    ok = ctypes.windll.powrprof.SetSuspendState(False, True, False)
    if not ok:
        raise RuntimeError("Windows no permitió suspender")


def lock():
    """Bloquea la PC (como Win + L)."""
    if not IS_WINDOWS:
        raise RuntimeError("Solo disponible en Windows")
    import ctypes
    if not ctypes.windll.user32.LockWorkStation():
        raise RuntimeError("Windows no permitió bloquear la sesión")


def monitors():
    """[{'n': 1, 'w': 1920, 'h': 1080, 'primary': True, 'box': (l, t, r, b)}, ...]"""
    if not IS_WINDOWS:
        return []
    import win32api
    out = []
    for i, (hmon, _, rect) in enumerate(win32api.EnumDisplayMonitors(), 1):
        info = win32api.GetMonitorInfo(hmon)
        l, t, r, b = info["Monitor"]
        out.append({"n": i, "w": r - l, "h": b - t,
                    "primary": bool(info["Flags"] & 1), "box": (l, t, r, b)})
    return out


def cursor_pos():
    """Posición real del puntero en píxeles físicos (sin escalado de DPI)."""
    import ctypes
    from ctypes import wintypes
    pt = wintypes.POINT()
    u = ctypes.windll.user32
    if not u.GetPhysicalCursorPos(ctypes.byref(pt)):
        u.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def _draw_cursor(img, x, y):
    """Dibuja una flecha donde está el puntero (Windows no lo incluye)."""
    from PIL import ImageDraw
    k = max(1.0, img.width / 1280)  # tamaño proporcional a la imagen final
    pts = [(0, 0), (0, 17), (4, 13), (7, 20), (10, 19), (7, 12), (12, 12)]
    poly = [(x + px * k * 1.2, y + py * k * 1.2) for px, py in pts]
    d = ImageDraw.Draw(img)
    d.polygon(poly, fill=(255, 255, 255), outline=(0, 0, 0), width=max(1, round(1.5 * k)))


_grabber = threading.local()


def _grab(box):
    """Captura el rectángulo (l, t, r, b). Con mss tarda ~18 ms por monitor
    (el doble de rápido que Pillow); si no está instalado, usa Pillow."""
    from PIL import Image
    l, t, r, b = box
    try:
        import mss
        sct = getattr(_grabber, "sct", None)
        if sct is None:
            sct = _grabber.sct = (getattr(mss, "MSS", None) or mss.mss)()
        shot = sct.grab({"left": l, "top": t, "width": r - l, "height": b - t})
        return Image.frombuffer("RGB", shot.size, shot.bgra, "raw", "BGRX")
    except ImportError:
        from PIL import ImageGrab
        return ImageGrab.grab(bbox=box, all_screens=True)


def screenshot_jpeg(monitor=0, max_side=1920, quality=70, fast=False):
    """Captura de pantalla en JPEG, con el puntero dibujado. Devuelve
    (jpeg, (l, t, r, b), (x, y)): el rectángulo capturado y la posición
    del puntero, en píxeles reales.
    monitor=0: todas; 1, 2...: esa sola; -1: la que tiene el puntero.
    fast=True (vista en vivo): achica con un método mucho más rápido.
    Solo trabaja cuando se la pide, nunca de fondo."""
    if not IS_WINDOWS:
        raise RuntimeError("Solo disponible en Windows")
    import ctypes
    import io
    import math
    cx, cy = cursor_pos()
    mons = monitors()
    if monitor == -1:
        monitor = next((m["n"] for m in mons
                        if m["box"][0] <= cx < m["box"][2] and m["box"][1] <= cy < m["box"][3]),
                       next((m["n"] for m in mons if m["primary"]), 0))
    if monitor:
        byn = {m["n"]: m for m in mons}
        if monitor not in byn:
            raise ValueError("Ese monitor no existe")
        box = byn[monitor]["box"]
    else:
        u = ctypes.windll.user32
        l, t = u.GetSystemMetrics(76), u.GetSystemMetrics(77)  # escritorio virtual
        box = (l, t, l + u.GetSystemMetrics(78), t + u.GetSystemMetrics(79))
        max_side = max(max_side, 1280 if fast else 2560)
    img = _grab(box)
    w0 = img.width
    if fast:
        f = math.ceil(max(img.size) / max_side)
        if f > 1:
            img = img.reduce(f)  # ~2 ms, contra ~15 ms del método suave
    else:
        img.thumbnail((max_side, max_side))
    k = img.width / w0
    x, y = (cx - box[0]) * k, (cy - box[1]) * k
    if 0 <= x < img.width and 0 <= y < img.height:
        _draw_cursor(img, x, y)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=quality)
    return buf.getvalue(), box, (cx, cy)
