# PicoKVM

Turns a Raspberry Pi Pico W into a USB keyboard and mouse controlled over a
local network. The receiver PC does not need any software.

## Requirements

- Raspberry Pi Pico W.
- Python 3.
- Data-capable USB cable.

## Installation

1. Connect the Pico while holding `BOOTSEL`.
2. Run:
   - macOS/Linux: `python3 tools/install_firmware.py`
   - Windows: `py tools\install_firmware.py`
3. Open the sender GUI:
   - Windows: `run_gui.bat`
   - macOS: `run_gui.command`
4. Keep the Pico connected to the sender PC, enter your Wi-Fi credentials in
   the GUI, and click **Configure Pico**.
5. Reconnect the Pico to the receiver over USB, then click **Find on network**
   and connect from the sender.

## Usage

Connect the Pico to the receiver over USB. In the sender GUI click
**Connect**, then click inside the dark control area. Press `Escape` to stop
capture and release all keys and mouse buttons.

Credentials are transferred over USB during setup. HID sessions are currently
restricted only by LAN access: they are not encrypted or authenticated. Any
device able to reach the Pico on port `8765` can control the receiver. Use this
mode only on a trusted network and never expose that port to the Internet.

After configuration, CircuitPython's USB storage is disabled so the receiver
cannot read the stored credentials. A serial diagnostics console remains
available over physical USB. To erase and reconfigure the device, enter BOOTSEL
and install CircuitPython again with a clear filesystem.

## Tests

```sh
python -m unittest discover -s tests -v
```

---

## Español

Convierte una Raspberry Pi Pico W en teclado y ratón USB controlados por red
local. El PC receptor no necesita instalar software.

## Requisitos

- Raspberry Pi Pico W.
- Python 3.
- Cable USB de datos.

## Instalación

1. Conecta la Pico al PC manteniendo pulsado `BOOTSEL`.
2. Ejecuta:
   - macOS/Linux: `python3 tools/install_firmware.py`
   - Windows: `py tools\install_firmware.py`
3. Abre la GUI:
   - Windows: `run_gui.bat`
   - macOS: `run_gui.command`
4. Mantén la Pico conectada al PC emisor, introduce el SSID y la contraseña de
   tu red en la GUI y pulsa **Configurar Pico**.
5. Conecta la Pico al receptor por USB, pulsa **Buscar en red** y conecta
   desde el emisor.

## Uso

Conecta la Pico por USB al receptor. Desde la GUI del emisor pulsa
**Conectar**, haz clic en el área oscura y controla el receptor. Pulsa
`Escape` para liberar el teclado y el ratón.

Las credenciales se transfieren por USB durante la configuración. Las sesiones
HID no están cifradas ni autenticadas: cualquier dispositivo con acceso a la
Pico por la red local puede controlar el receptor. Usa este modo únicamente
en una red confiable y nunca expongas el puerto `8765` a Internet.

Después de configurar, se deshabilita el almacenamiento USB de CircuitPython
para que el receptor no pueda leer las credenciales. La consola serial queda
disponible por USB físico para diagnóstico. Para borrar y reconfigurar, entra
en BOOTSEL y vuelve a instalar CircuitPython con el sistema de archivos limpio.

## Pruebas

```sh
python -m unittest discover -s tests -v
```

