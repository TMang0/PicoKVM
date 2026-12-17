# PicoKVM

Turns a Raspberry Pi Pico W into a USB keyboard and mouse controlled over a
local network. The receiver PC does not need any software.

## Requirements

- Raspberry Pi Pico W.
- Python 3 with Tkinter.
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

Credentials are transferred over USB during setup. HID traffic is encrypted
and authenticated on the local network. Do not expose port `8765` to the
Internet.

After configuration, CircuitPython's USB storage and serial console are
disabled so the receiver cannot read the stored credentials. To erase and
reconfigure the device, enter BOOTSEL and install CircuitPython again with a
clear filesystem.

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
- Python 3 con Tkinter.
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

Las credenciales se transfieren por USB durante la configuración. El tráfico
HID se cifra y autentica dentro de la red local. No expongas el puerto `8765`
a Internet.

Después de configurar, se deshabilitan el almacenamiento USB y la consola
serial de CircuitPython para que el receptor no pueda leer las credenciales.
Para borrar y reconfigurar, entra en BOOTSEL y vuelve a instalar CircuitPython
con el sistema de archivos limpio.

## Pruebas

```sh
python -m unittest discover -s tests -v
```

