"""Ventana de Couchpad en la PC: código QR para vincular el celular, la
dirección para escribir a mano y la lista de celulares vinculados.

    python -m couchpad --ui welcome http://127.0.0.1:<puerto>

Habla con el panel por /local/* usando la clave de COUCHPAD_ADMIN_TOKEN.
"""
import json
import os
import time
import urllib.request

BG, CARD, CARD2, LINE = "#0d0d0e", "#171718", "#212123", "#2a2a2d"
FG, MUT, BTN, BTN_FG, OK = "#ececee", "#8e8e93", "#e4e4e7", "#111113", "#d4d4d8"
REFRESH_MS = 2000
SAME_WIFI = ("El celular tiene que estar en la misma red WiFi que esta PC.\n"
             "¿No conecta? En Windows, esa red tiene que estar como \"Privada\".")


def _ago(ts):
    s = max(0, time.time() - ts)
    if s < 90:
        return "ahora"
    if s < 3600:
        return f"hace {int(s // 60)} min"
    if s < 86400:
        return f"hace {int(s // 3600)} h"
    return f"hace {int(s // 86400)} d"


class Client:
    def __init__(self, base, token):
        self.base, self.token = base.rstrip("/"), token

    def call(self, path, method="GET"):
        req = urllib.request.Request(self.base + path, method=method,
                                     headers={"X-Admin-Token": self.token})
        with urllib.request.urlopen(req, timeout=4) as r:
            return json.loads(r.read().decode())


def qr_image(text, size):
    import qrcode
    from PIL import Image
    qr = qrcode.QRCode(border=2, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    return img.resize((size, size), Image.NEAREST)


def main(args):
    import tkinter as tk
    from PIL import ImageTk
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Couchpad.Welcome")
    except Exception:
        pass

    api = Client(args[0], os.environ.get("COUCHPAD_ADMIN_TOKEN", ""))
    root = tk.Tk()
    root.title("Couchpad")
    k = root.winfo_fpixels("1i") / 96
    px = lambda v: int(round(v * k))
    W, H = px(430), px(700)
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{W}x{H}+{(sw - W) // 2}+{max(0, (sh - H) // 2 - px(20))}")
    root.minsize(px(380), px(560))
    root.configure(bg=BG)
    from .icon import image as app_icon
    root._icon = ImageTk.PhotoImage(app_icon(64))
    root.iconphoto(True, root._icon)
    font = "Segoe UI"

    pad = px(24)
    tk.Label(root, text="Couchpad", bg=BG, fg=FG, font=(font, 20, "bold")).pack(anchor="w", padx=pad, pady=(pad, 0))
    tk.Label(root, text="Controlá esta PC desde el celular", bg=BG, fg=MUT,
             font=(font, 10)).pack(anchor="w", padx=pad)

    card = tk.Frame(root, bg=CARD, highlightbackground=LINE, highlightthickness=1)
    card.pack(fill="x", padx=pad, pady=(px(18), 0))
    tk.Label(card, text="Escaneá el código con la cámara del celular", bg=CARD, fg=FG,
             font=(font, 11, "bold")).pack(pady=(px(16), px(10)))
    qr_size = px(230)
    qr_label = tk.Label(card, bg=CARD, width=qr_size, height=qr_size)
    qr_label.pack()
    tk.Label(card, text="o escribí en el navegador del celular:", bg=CARD, fg=MUT,
             font=(font, 9)).pack(pady=(px(12), 0))
    url_label = tk.Label(card, text="…", bg=CARD, fg=FG, font=(font, 13, "bold"), cursor="hand2")
    url_label.pack()
    copied = tk.Label(card, text="", bg=CARD, fg=MUT, font=(font, 8))
    copied.pack()
    hint = tk.Label(card, text=SAME_WIFI,
                    bg=CARD, fg=MUT, font=(font, 9), wraplength=W - pad * 3)
    hint.pack(pady=(0, px(14)))

    banner = tk.Label(root, text="", bg=BG, fg=OK, font=(font, 10, "bold"))
    banner.pack(anchor="w", padx=pad, pady=(px(10), 0))
    tk.Label(root, text="Celulares vinculados", bg=BG, fg=FG,
             font=(font, 11, "bold")).pack(anchor="w", padx=pad, pady=(px(4), px(6)))
    devlist = tk.Frame(root, bg=BG)
    devlist.pack(fill="both", expand=True, padx=pad, pady=(0, pad))

    st = {"pair_url": None, "url": "", "devices": None, "photo": None}

    def copy_url(_e=None):
        root.clipboard_clear()
        root.clipboard_append(st["url"])
        copied.config(text="Copiado")
        root.after(1500, lambda: copied.config(text=""))
    url_label.bind("<Button-1>", copy_url)

    def remove(dev):
        try:
            api.call(f"/local/devices/{dev['id']}", "DELETE")
        except Exception:
            pass
        refresh(reschedule=False)

    def draw_devices(items):
        for w in devlist.winfo_children():
            w.destroy()
        if not items:
            tk.Label(devlist, text="Todavía ninguno.", bg=BG, fg=MUT,
                     font=(font, 10)).pack(anchor="w")
            return
        for d in items:
            row = tk.Frame(devlist, bg=CARD2, highlightbackground=LINE, highlightthickness=1)
            row.pack(fill="x", pady=(0, px(6)))
            info = tk.Frame(row, bg=CARD2)
            info.pack(side="left", padx=px(12), pady=px(8))
            tk.Label(info, text=d["name"], bg=CARD2, fg=FG, font=(font, 10, "bold")).pack(anchor="w")
            tk.Label(info, text=f"Último uso: {_ago(d['last_seen'])}", bg=CARD2, fg=MUT,
                     font=(font, 8)).pack(anchor="w")
            tk.Button(row, text="Quitar", command=lambda d=d: remove(d), bg="#2c2c2f", fg=FG,
                      activebackground="#38383c", activeforeground=FG, relief="flat", bd=0,
                      font=(font, 9, "bold"), cursor="hand2", padx=px(12), pady=px(4)
                      ).pack(side="right", padx=px(10))

    def refresh(reschedule=True):
        try:
            s = api.call("/local/state")
        except Exception:
            url_label.config(text="Couchpad no responde")
            hint.config(text="Cerrá esta ventana y volvé a abrir Couchpad.")
        else:
            st["url"] = s["url"]
            url_label.config(text=s["url"].replace("http://", ""))
            hint.config(text=("Esta PC no está conectada a una red: conectala al WiFi."
                              if s.get("offline") else
                              SAME_WIFI))
            if s["pair_url"] != st["pair_url"]:
                st["pair_url"] = s["pair_url"]
                st["photo"] = ImageTk.PhotoImage(qr_image(s["pair_url"], qr_size))
                qr_label.config(image=st["photo"])
            prev = st["devices"]
            if prev is None or [(d["id"], _ago(d["last_seen"])) for d in prev] != \
                    [(d["id"], _ago(d["last_seen"])) for d in s["devices"]]:
                draw_devices(s["devices"])
            if prev is not None:
                new = [d for d in s["devices"] if d["id"] not in {p["id"] for p in prev}]
                if new:
                    banner.config(text=f"✓ Listo: {new[0]['name']} quedó vinculado")
                    root.after(8000, lambda: banner.config(text=""))
            st["devices"] = s["devices"]
        if reschedule:
            root.after(REFRESH_MS, refresh)

    refresh()
    root.lift()
    root.attributes("-topmost", True)
    root.after(400, lambda: root.attributes("-topmost", False))
    root.focus_force()
    root.mainloop()
    return 0
