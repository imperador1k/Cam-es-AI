"""Guia X11 da sala. Só apresenta exemplos públicos, sem captar voz ou teclas."""

import os
import signal
import socket

from .guide import PAGES


class Guide:
    def __init__(self, root, duration=10000):
        import tkinter as tk

        self.root = root
        self.duration = duration
        self.timer = None
        root.withdraw()
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.configure(bg="#52e1ad")
        width = root.winfo_screenwidth()
        size = max(11, min(30, width // 70))
        body = tk.Frame(root, bg="#11252b", padx=size, pady=size)
        body.pack(padx=2, pady=2)
        for i, line in enumerate(
            (
                "CAMÕES    /    GUIA DA SALA",
                PAGES["Início"][0],
                PAGES["Som"][2],
                PAGES["Jogos"][0],
                "Simulação   ·   Microfone desligado no guia",
            )
        ):
            small = i in (0, 4)
            tk.Label(
                body,
                text=line,
                bg=body["bg"],
                fg="#78ebbf" if small else "#ffffff",
                font=("Sans", size * 3 // 4 if small else size, "bold"),
                wraplength=int(width * 0.85),
            ).pack(anchor="w", pady=4)
        root.update_idletasks()
        x = (width - root.winfo_reqwidth()) // 2
        y = max(0, int(root.winfo_screenheight() * 0.93) - root.winfo_reqheight())
        root.geometry(f"+{max(x, 0)}+{y}")

    def show(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
        self.root.deiconify()
        self.root.lift()
        self.timer = self.root.after(self.duration, self.hide)

    def hide(self):
        self.timer = None
        self.root.withdraw()


def run(persistent=False):
    import tkinter as tk

    root = tk.Tk()
    guide = Guide(root)
    if not persistent:
        guide.show()
        root.after(guide.duration + 50, root.destroy)
        root.mainloop()
        return
    # Acorda o ciclo Tk por sinal, sem sondagem periódica ou porta de rede.
    reader, writer = socket.socketpair()
    with reader, writer:
        reader.setblocking(False)
        writer.setblocking(False)
        previous = signal.signal(signal.SIGUSR1, lambda *_: None)
        old_fd = signal.set_wakeup_fd(writer.fileno())

        def wake(*_):
            if signal.SIGUSR1 in reader.recv(4096):
                guide.show()

        root.createfilehandler(reader, tk.READABLE, wake)
        try:
            if "NOTIFY_SOCKET" in os.environ:
                address = os.environ["NOTIFY_SOCKET"]
                if address.startswith("@"):
                    address = "\0" + address[1:]
                with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as notify:
                    notify.sendto(b"READY=1", address)
            root.mainloop()
        finally:
            signal.set_wakeup_fd(old_fd)
            signal.signal(signal.SIGUSR1, previous)
