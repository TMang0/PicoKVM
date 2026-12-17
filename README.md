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
4. Join `PicoKVM-Setup` using password `picokvm-setup`.
5. Enter your Wi-Fi credentials in the GUI and click **Configure Pico**.
6. Return to your Wi-Fi, click **Find on network**, and connect.

## Usage

Connect the Pico to the receiver over USB. In the sender GUI click
**Connect**, then click inside the dark control area. Press `Escape` to stop
capture and release all keys and mouse buttons.

Do not expose port `8765` to the Internet. The initial authentication is
intended for trusted local networks.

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
4. Únete a `PicoKVM-Setup` usando la contraseña `picokvm-setup`.
5. Introduce el SSID y la contraseña de tu red en la GUI y pulsa
   **Configurar Pico**.
6. Vuelve a tu red, pulsa **Buscar en red** y conecta.

## Uso

Conecta la Pico por USB al receptor. Desde la GUI del emisor pulsa
**Conectar**, haz clic en el área oscura y controla el receptor. Pulsa
`Escape` para liberar el teclado y el ratón.

No expongas el puerto `8765` a Internet. La autenticación inicial está pensada
para redes locales de confianza.

## Pruebas

```sh
python -m unittest discover -s tests -v
```

