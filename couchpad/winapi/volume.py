"""Volumen general de Windows (pycaw / Core Audio)."""
import platform
import threading
import time

IS_WINDOWS = platform.system() == "Windows"

_com = threading.local()


def endpoint():
    if not IS_WINDOWS:
        raise RuntimeError("Volumen solo disponible en Windows")
    import comtypes
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    from comtypes import CLSCTX_ALL
    from ctypes import POINTER, cast

    if not getattr(_com, "init", False):
        comtypes.CoInitialize()
        _com.init = True
    # Buscar el dispositivo de audio cuesta ~20 ms: se guarda por hilo y
    # solo se vuelve a buscar si falla (p. ej. cambiaste de auriculares).
    ep = getattr(_com, "ep", None)
    if ep is not None and time.monotonic() - _com.ep_t < 60:
        return ep
    dev = AudioUtilities.GetSpeakers()
    if hasattr(dev, "EndpointVolume"):
        ep = dev.EndpointVolume
    else:
        iface = dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        ep = cast(iface, POINTER(IAudioEndpointVolume))
    _com.ep, _com.ep_t = ep, time.monotonic()
    return ep


def forget_endpoint():
    _com.ep = None


def get_volume():
    for _ in range(2):
        try:
            ep = endpoint()
            return {"level": round(ep.GetMasterVolumeLevelScalar() * 100),
                    "muted": bool(ep.GetMute())}
        except Exception:
            forget_endpoint()
    return None
