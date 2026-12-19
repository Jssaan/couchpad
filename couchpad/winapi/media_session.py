"""Multimedia: qué está sonando y controles (play/pausa, siguiente, anterior).

Usa los controles multimedia de Windows (los mismos que aparecen al tocar
las teclas de volumen), así que funciona con Spotify, YouTube en el
navegador, VLC, etc., sin configurar nada. Solo consulta cuando se lo
piden: no hay nada corriendo de fondo.
"""
import asyncio
import threading

_lock = threading.Lock()
_mgr = None

# GlobalSystemMediaTransportControlsSessionPlaybackStatus
_STATUS = {0: "cerrado", 1: "abierto", 2: "cambiando", 3: "detenido",
           4: "reproduciendo", 5: "pausado"}

# Nombres más lindos para los ids de app que da Windows
_NICE = {"spotify.exe": "Spotify", "chrome": "Chrome", "msedge": "Edge",
         "firefox.exe": "Firefox", "vlc.exe": "VLC", "brave": "Brave",
         "opera": "Opera"}


def available():
    try:
        import importlib
        importlib.import_module("winrt.windows.media.control")
        return True
    except Exception:
        return False


def _app_name(aumid):
    a = (aumid or "").strip()
    low = a.lower()
    if low in _NICE:
        return _NICE[low]
    # p. ej. "Microsoft.ZuneMusic_8wekyb3d8bbwe!Microsoft.ZuneMusic"
    a = a.split("!")[-1].split("_")[0].split(".")[-1]
    if a.lower().endswith(".exe"):
        a = a[:-4]
    return a or "?"


async def _manager():
    global _mgr
    if _mgr is None:
        from winrt.windows.media.control import (
            GlobalSystemMediaTransportControlsSessionManager as M)
        _mgr = await M.request_async()
    return _mgr


async def _sessions():
    mgr = await _manager()
    current = mgr.get_current_session()
    cur_id = current.source_app_user_model_id if current else None
    out = []
    for s in mgr.get_sessions():
        try:
            p = await s.try_get_media_properties_async()
            info = s.get_playback_info()
            c = info.controls
            out.append({
                "id": s.source_app_user_model_id,
                "app": _app_name(s.source_app_user_model_id),
                "title": p.title or "",
                "artist": p.artist or p.album_artist or "",
                "status": _STATUS.get(int(info.playback_status), "?"),
                "can_prev": bool(c.is_previous_enabled),
                "can_next": bool(c.is_next_enabled),
                "can_toggle": bool(c.is_play_pause_toggle_enabled
                                   or c.is_play_enabled or c.is_pause_enabled),
                "current": s.source_app_user_model_id == cur_id,
            })
        except Exception:
            continue
    # primero la que Windows considera "actual", después las que suenan
    out.sort(key=lambda x: (not x["current"], x["status"] != "reproduciendo"))
    return out


async def _command(app_id, action):
    mgr = await _manager()
    s = next((x for x in mgr.get_sessions()
              if x.source_app_user_model_id == app_id), None)
    if s is None:
        raise ValueError("Esa app ya no está reproduciendo nada")
    if action == "toggle":
        return await s.try_toggle_play_pause_async()
    if action == "next":
        return await s.try_skip_next_async()
    if action == "prev":
        return await s.try_skip_previous_async()
    raise ValueError("Acción inválida")


def _run(coro_fn, *args):
    global _mgr
    with _lock:
        try:
            return asyncio.run(coro_fn(*args))
        except ValueError:
            raise
        except Exception:
            # el manager pudo quedar inválido: se pide uno nuevo y se reintenta
            _mgr = None
            return asyncio.run(coro_fn(*args))


def sessions():
    return _run(_sessions)


def command(app_id, action):
    return bool(_run(_command, app_id, action))
