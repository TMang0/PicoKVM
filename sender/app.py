#!/usr/bin/env python3
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from discovery import discover_devices
from keycodes import hid_code
from protocol import PicoKVMConnection, PicoKVMProtocolError, provision
from storage import load, save


class SenderApp:
    def __init__(self, root):
        self.root = root
        self.config = load()
        self.connection = None
        self.events = queue.Queue()
        self.capture_enabled = False
        self.last_mouse = None
        self.mouse_buttons = 0

        root.title("PicoKVM - PC emisor")
        root.geometry("720x620")
        root.minsize(620, 500)
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self._build()
        self.root.after(50, self.process_events)
        self.root.after(5000, self.heartbeat)

    def _build(self):
        main = ttk.Frame(self.root, padding=16)
        main.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main, text="PicoKVM", font=("TkDefaultFont", 20, "bold")).pack(anchor=tk.W)
        self.status = ttk.Label(main, text="Desconectado")
        self.status.pack(anchor=tk.W, pady=(2, 14))

        connect_frame = ttk.LabelFrame(main, text="Conexión", padding=10)
        connect_frame.pack(fill=tk.X)
        ttk.Label(connect_frame, text="IP o hostname de la Pico:").grid(
            row=0, column=0, sticky=tk.W
        )
        self.host = tk.StringVar(value=self.config.get("host", "192.168.4.1"))
        ttk.Entry(connect_frame, textvariable=self.host, width=30).grid(
            row=0, column=1, padx=(8, 8), sticky=tk.EW
        )
        self.connect_button = ttk.Button(
            connect_frame, text="Conectar", command=self.toggle_connection
        )
        self.connect_button.grid(row=0, column=2)
        self.discover_button = ttk.Button(
            connect_frame, text="Buscar en red", command=self.discover
        )
        self.discover_button.grid(row=1, column=2, pady=(8, 0))
        connect_frame.columnconfigure(1, weight=1)

        setup_frame = ttk.LabelFrame(main, text="Primera configuración", padding=10)
        setup_frame.pack(fill=tk.X, pady=(10, 0))
        ttk.Label(setup_frame, text="SSID:").grid(row=0, column=0, sticky=tk.W)
        self.ssid = tk.StringVar()
        ttk.Entry(setup_frame, textvariable=self.ssid).grid(
            row=0, column=1, padx=8, sticky=tk.EW
        )
        ttk.Label(setup_frame, text="Contraseña:").grid(row=1, column=0, sticky=tk.W)
        self.password = tk.StringVar()
        ttk.Entry(setup_frame, textvariable=self.password, show="•").grid(
            row=1, column=1, padx=8, pady=(6, 0), sticky=tk.EW
        )
        ttk.Button(
            setup_frame, text="Configurar Pico", command=self.provision
        ).grid(row=0, column=2, rowspan=2)
        setup_frame.columnconfigure(1, weight=1)

        control_frame = ttk.LabelFrame(main, text="Control remoto", padding=8)
        control_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        self.control = tk.Canvas(
            control_frame,
            background="#171b22",
            highlightthickness=2,
            highlightbackground="#596579",
        )
        self.control.pack(fill=tk.BOTH, expand=True)
        self.control.create_text(
            340,
            120,
            fill="#edf2f7",
            font=("TkDefaultFont", 18, "bold"),
            text="Conéctate para comenzar",
            tags="hint",
        )
        self.control.create_text(
            340,
            156,
            fill="#aeb8c7",
            font=("TkDefaultFont", 11),
            text="Haz clic aquí. Escape detiene la captura y libera todas las teclas.",
            tags="hint",
        )
        self.control.bind("<Button-1>", self.activate_capture)
        self.control.bind("<Motion>", self.on_mouse_motion)
        self.control.bind("<ButtonPress-1>", self.on_mouse_press)
        self.control.bind("<ButtonPress-2>", self.on_mouse_press)
        self.control.bind("<ButtonPress-3>", self.on_mouse_press)
        self.control.bind("<ButtonRelease-1>", self.on_mouse_release)
        self.control.bind("<ButtonRelease-2>", self.on_mouse_release)
        self.control.bind("<ButtonRelease-3>", self.on_mouse_release)
        self.control.bind("<MouseWheel>", self.on_mouse_wheel)
        self.control.bind("<Button-4>", self.on_mouse_wheel)
        self.control.bind("<Button-5>", self.on_mouse_wheel)
        self.control.bind("<KeyPress>", self.on_key_press)
        self.control.bind("<KeyRelease>", self.on_key_release)
        self.control.bind("<FocusOut>", self.deactivate_capture)

    def process_events(self):
        while True:
            try:
                callback = self.events.get_nowait()
            except queue.Empty:
                break
            callback()
        self.root.after(50, self.process_events)

    def heartbeat(self):
        if self.connection is not None:
            try:
                self.connection.ping()
            except (OSError, EOFError, ValueError):
                self.disconnect()
        self.root.after(5000, self.heartbeat)

    def background(self, task):
        threading.Thread(target=task, daemon=True).start()

    def set_status(self, text):
        self.status.configure(text=text)

    def set_busy(self, busy):
        state = tk.DISABLED if busy else tk.NORMAL
        self.connect_button.configure(state=state)
        self.discover_button.configure(state=state)

    def toggle_connection(self):
        if self.connection is not None:
            self.disconnect()
            return
        host = self.host.get().strip()
        if not host:
            messagebox.showerror("PicoKVM", "Introduce la IP o hostname de la Pico.")
            return
        self.set_busy(True)
        self.set_status("Conectando…")

        def connect():
            try:
                connection = PicoKVMConnection(host, self.config["token"])
            except (OSError, PicoKVMProtocolError) as error:
                self.events.put(
                    lambda: self.connect_failed(str(error))
                )
                return

            self.events.put(lambda: self.connected(host, connection))

        self.background(connect)

    def connect_failed(self, error):
        self.set_busy(False)
        self.set_status("Desconectado")
        messagebox.showerror("No se pudo conectar", error)

    def connected(self, host, connection):
        self.connection = connection
        self.config["host"] = host
        save(self.config)
        self.set_busy(False)
        self.set_status("Conectado a {} — captura inactiva".format(host))
        self.connect_button.configure(text="Desconectar")
        self.control.itemconfigure("hint", text="")

    def disconnect(self):
        self.deactivate_capture()
        if self.connection is not None:
            self.connection.close()
            self.connection = None
        self.connect_button.configure(text="Conectar")
        self.set_status("Desconectado")

    def provision(self):
        host = self.host.get().strip()
        ssid = self.ssid.get()
        password = self.password.get()
        if not host or not ssid:
            messagebox.showerror("PicoKVM", "La IP y el SSID son obligatorios.")
            return
        self.set_busy(True)
        self.set_status("Configurando Pico…")

        def configure():
            try:
                provision(ssid, password, self.config["token"])
            except (OSError, PicoKVMProtocolError) as error:
                self.events.put(lambda: self.provision_failed(str(error)))
                return
            self.events.put(self.provisioned)

        self.background(configure)

    def provision_failed(self, error):
        self.set_busy(False)
        self.set_status("Configuración fallida")
        messagebox.showerror("PicoKVM", error)

    def provisioned(self):
        self.set_busy(False)
        self.set_status("Pico configurada; se está conectando al Wi-Fi")
        messagebox.showinfo(
            "PicoKVM",
            "La configuración se escribió por USB. La Pico se reiniciará "
            "y se conectará al Wi-Fi.\n"
            "Vuelve a conectar este PC a tu red y pulsa «Buscar en red».",
        )

    def discover(self):
        self.set_busy(True)
        self.set_status("Buscando Picos en la red…")

        def search():
            devices = discover_devices()
            self.events.put(lambda: self.discovery_finished(devices))

        self.background(search)

    def discovery_finished(self, devices):
        self.set_busy(False)
        if not devices:
            self.set_status("No se encontró ninguna Pico")
            messagebox.showwarning(
                "PicoKVM",
                "No se encontró una Pico en la subred local. "
                "Comprueba que ambos equipos estén en el mismo Wi-Fi.",
            )
            return
        host, info = devices[0]
        self.host.set(host)
        self.set_status("Encontrada en {} ({})".format(host, info.get("mode", "station")))

    def activate_capture(self, event=None):
        if self.connection is None:
            messagebox.showinfo("PicoKVM", "Primero conecta con la Pico.")
            return
        self.capture_enabled = True
        self.last_mouse = (event.x, event.y) if event else None
        self.control.focus_set()
        self.control.configure(highlightbackground="#48bb78")
        self.set_status("Capturando — pulsa Escape para detener")

    def deactivate_capture(self, event=None):
        self.capture_enabled = False
        self.last_mouse = None
        self.mouse_buttons = 0
        self.control.configure(highlightbackground="#596579")
        if self.connection is not None:
            try:
                self.connection.release_all()
            except (OSError, EOFError, ValueError):
                self.connection.close()
                self.connection = None
                self.connect_button.configure(text="Conectar")
                self.set_status("Conexión perdida")
                return
            self.set_status("Conectado — captura inactiva")

    def on_mouse_motion(self, event):
        if not self.capture_enabled or self.connection is None:
            return
        if self.last_mouse is not None:
            dx = event.x - self.last_mouse[0]
            dy = event.y - self.last_mouse[1]
            if dx or dy:
                try:
                    self.connection.move(dx, dy)
                except (OSError, EOFError, ValueError):
                    self.disconnect()
        self.last_mouse = (event.x, event.y)

    def on_mouse_press(self, event):
        if not self.capture_enabled:
            self.activate_capture(event)
            return
        bit = {1: 0x01, 2: 0x04, 3: 0x02}.get(event.num, 0)
        self.mouse_buttons |= bit
        self.send_buttons()

    def on_mouse_release(self, event):
        bit = {1: 0x01, 2: 0x04, 3: 0x02}.get(event.num, 0)
        self.mouse_buttons &= ~bit
        self.send_buttons()

    def send_buttons(self):
        if self.connection is not None:
            try:
                self.connection.buttons(self.mouse_buttons)
            except (OSError, EOFError, ValueError):
                self.disconnect()

    def on_mouse_wheel(self, event):
        if not self.capture_enabled or self.connection is None:
            return
        if event.num == 4:
            delta = 1
        elif event.num == 5:
            delta = -1
        else:
            delta = max(-127, min(127, event.delta))
            if abs(delta) > 3:
                delta = 1 if delta > 0 else -1
        try:
            self.connection.wheel(delta)
        except (OSError, EOFError, ValueError):
            self.disconnect()

    def on_key_press(self, event):
        if not self.capture_enabled:
            return
        if event.keysym == "Escape":
            self.deactivate_capture()
            return
        self.send_key(True, event.keysym)
        return "break"

    def on_key_release(self, event):
        if self.capture_enabled:
            self.send_key(False, event.keysym)
            return "break"

    def send_key(self, pressed, keysym):
        code = hid_code(keysym)
        if code is None or self.connection is None:
            return
        try:
            self.connection.key(pressed, code)
        except (OSError, EOFError, ValueError):
            self.disconnect()

    def on_close(self):
        self.disconnect()
        self.root.destroy()


def main():
    root = tk.Tk()
    SenderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

