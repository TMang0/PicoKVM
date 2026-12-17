#!/usr/bin/env python3
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path


PROJECT = Path(__file__).resolve().parent.parent
UF2_URL = (
    "https://downloads.circuitpython.org/bin/raspberry_pi_pico_w/en_US/"
    "adafruit-circuitpython-raspberry_pi_pico_w-en_US-11.0.0.uf2"
)


def boot_volume():
    windows = windows_volume("RPI-RP2")
    if windows is not None:
        return windows
    candidates = [Path("/Volumes/RPI-RP2"), Path("/media/RPI-RP2"), Path("/mnt/RPI-RP2")]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def circuitpy_volume():
    windows = windows_volume("CIRCUITPY")
    if windows is not None:
        return windows
    candidates = [Path("/Volumes/CIRCUITPY"), Path("/media/CIRCUITPY"), Path("/mnt/CIRCUITPY")]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def windows_volume(label):
    if sys.platform != "win32":
        return None
    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "(Get-Volume -FileSystemLabel '{}').DriveLetter".format(label),
        ],
        text=True,
        capture_output=True,
    )
    drive = result.stdout.strip()
    if result.returncode == 0 and len(drive) == 1:
        return Path("{}:\\".format(drive))
    return None


def main():
    destination = boot_volume()
    destination = circuitpy_volume() if destination is None else None
    if destination is None:
        boot = boot_volume()
        if boot is None:
            raise SystemExit(
                "La Pico no está en modo BOOTSEL ni aparece como CIRCUITPY. "
                "Mantén BOOTSEL al conectarla."
            )
        cache = PROJECT / "downloads"
        cache.mkdir(exist_ok=True)
        uf2 = cache / Path(UF2_URL).name
        if not uf2.exists():
            print("Descargando CircuitPython 11.0.0…")
            urllib.request.urlretrieve(UF2_URL, uf2)
        print("Copiando firmware a {}…".format(boot))
        shutil.copyfile(uf2, boot / uf2.name)
        print("Esperando a que la Pico reinicie…")
        for _ in range(40):
            destination = circuitpy_volume()
            if destination is not None:
                break
            time.sleep(1)
        else:
            raise SystemExit("No apareció CIRCUITPY. Desconecta y vuelve a conectar la Pico.")
    print("Instalando PicoKVM…")
    for source in (PROJECT / "firmware").iterdir():
        if source.is_file():
            shutil.copyfile(source, destination / source.name)
    print("Instalación terminada.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)

