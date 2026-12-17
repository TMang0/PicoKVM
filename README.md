# PicoKVM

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

