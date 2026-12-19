"""Aviso en la PC con cuenta regresiva y botón Cancelar.

Lo abre el panel cuando desde el celular se pide apagar, reiniciar,
suspender o bloquear: queda siempre visible abajo a la derecha y, si
tocás "Cancelar", la acción no se hace.

Se usa como programa aparte (así su ventana no se mezcla con el servidor):
    pythonw countdown_popup.py "La PC se va a apagar" <deadline>
donde <deadline> es la hora (time.time()) en la que se ejecuta la acción.
Sale con código 2 si lo cancelaron y 0 si la cuenta llegó a cero.
"""
import math
import sys
import time

BG, CARD, LINE = "#171718", "#212123", "#333336"
FG, MUT, BTN, BTN_FG = "#ececee", "#8e8e93", "#e4e4e7", "#111113"


def show(text, deadline, stop=None):
    """Muestra el aviso hasta `deadline`. Devuelve True si tocaron Cancelar.
    `stop` (threading.Event, opcional) lo cierra desde afuera."""
    import tkinter as tk
    try:  # texto nítido con el escalado de Windows (125 %, 150 %...)
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    root = tk.Tk()
    root.withdraw()
    k = root.winfo_fpixels("1i") / 96  # factor de escala de la pantalla
    px = lambda v: int(round(v * k))
    W, H = px(340), px(150)

    root.overrideredirect(True)          # sin barra de título
    root.attributes("-topmost", True)    # siempre encima, incluso de juegos en ventana
    root.configure(bg=LINE)
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{W}x{H}+{sw - W - px(20)}+{sh - H - px(64)}")

    body = tk.Frame(root, bg=CARD)
    body.place(x=1, y=1, width=W - 2, height=H - 2)

    font = "Segoe UI"
    tk.Label(body, text="Couchpad · desde el celular", bg=CARD, fg=MUT,
             font=(font, 9)).place(x=px(16), y=px(12))
    tk.Label(body, text=text, bg=CARD, fg=FG,
             font=(font, 12, "bold")).place(x=px(16), y=px(32))
    num = tk.Label(body, text="", bg=CARD, fg=FG, font=(font, 26, "bold"))
    num.place(x=W - px(18), y=px(14), anchor="ne")

    bw, bh = W - px(34), px(6)
    bar = tk.Canvas(body, width=bw, height=bh, bg=LINE, highlightthickness=0, bd=0)
    bar.place(x=px(16), y=px(72))
    fill = bar.create_rectangle(0, 0, bw, bh, fill=FG, width=0)

    state = {"cancel": False}

    def cancel():
        state["cancel"] = True
        root.destroy()

    tk.Button(body, text="Cancelar", command=cancel, bg=BTN, fg=BTN_FG,
              activebackground="#ffffff", activeforeground=BTN_FG, relief="flat",
              bd=0, font=(font, 11, "bold"), cursor="hand2"
              ).place(x=px(16), y=px(92), width=W - px(34), height=px(40))

    total = max(1.0, deadline - time.time())

    def tick():
        left = deadline - time.time()
        if left <= 0 or (stop is not None and stop.is_set()):
            root.destroy()
            return
        num.config(text=str(math.ceil(left)))
        bar.coords(fill, 0, 0, bw * left / total, bh)
        root.after(100, tick)

    root.deiconify()
    root.lift()
    tick()
    root.mainloop()
    return state["cancel"]


if __name__ == "__main__":
    sys.exit(2 if show(sys.argv[1], float(sys.argv[2])) else 0)
