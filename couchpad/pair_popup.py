"""Aviso en la PC: "un celular quiere conectarse, ¿permitir?".

    python -m couchpad --ui pair "<nombre>" <ip> <código> <segundos>

Sale con 0 si tocaron Permitir y con 2 si rechazaron o se venció el tiempo.
"""
import math
import time

from .countdown_popup import BTN, BTN_FG, CARD, FG, LINE, MUT


def show(name, ip, code, seconds):
    import tkinter as tk
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    root = tk.Tk()
    root.withdraw()
    k = root.winfo_fpixels("1i") / 96
    px = lambda v: int(round(v * k))
    W, H = px(360), px(212)
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.configure(bg=LINE)
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{W}x{H}+{sw - W - px(20)}+{sh - H - px(64)}")

    body = tk.Frame(root, bg=CARD)
    body.place(x=1, y=1, width=W - 2, height=H - 2)
    font = "Segoe UI"
    tk.Label(body, text="Couchpad · solicitud de conexión", bg=CARD, fg=MUT,
             font=(font, 9)).place(x=px(16), y=px(12))
    left = tk.Label(body, text="", bg=CARD, fg=MUT, font=(font, 9))
    left.place(x=W - px(18), y=px(12), anchor="ne")
    tk.Label(body, text=f"{name} quiere conectarse", bg=CARD, fg=FG,
             font=(font, 12, "bold")).place(x=px(16), y=px(34))
    tk.Label(body, text=f"Desde {ip}. Permitilo solo si el código\ncoincide con el que ves en el celular.",
             bg=CARD, fg=MUT, font=(font, 9), justify="left").place(x=px(16), y=px(62))
    tk.Label(body, text=" ".join(code), bg=CARD, fg=FG,
             font=(font, 24, "bold")).place(x=W // 2, y=px(104), anchor="n")

    state = {"allow": False}

    def done(allow):
        state["allow"] = allow
        root.destroy()

    bw = (W - px(16) * 2 - px(10)) // 2
    common = dict(relief="flat", bd=0, font=(font, 11, "bold"), cursor="hand2")
    tk.Button(body, text="Rechazar", command=lambda: done(False), bg="#2c2c2f", fg=FG,
              activebackground="#38383c", activeforeground=FG, **common
              ).place(x=px(16), y=H - px(58), width=bw, height=px(40))
    tk.Button(body, text="Permitir", command=lambda: done(True), bg=BTN, fg=BTN_FG,
              activebackground="#ffffff", activeforeground=BTN_FG, **common
              ).place(x=px(16) + bw + px(10), y=H - px(58), width=bw, height=px(40))

    deadline = time.time() + seconds

    def tick():
        rest = deadline - time.time()
        if rest <= 0:
            done(False)
            return
        left.config(text=f"{math.ceil(rest)} s")
        root.after(250, tick)

    root.deiconify()
    root.lift()
    root.focus_force()
    tick()
    root.mainloop()
    return state["allow"]


def main(args):
    name, ip, code, seconds = args[0], args[1], args[2], float(args[3])
    return 0 if show(name, ip, code, seconds) else 2
