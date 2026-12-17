import json
import os
import secrets
import subprocess
import sys
from pathlib import Path


CONFIG_PATH = Path.home() / ".picokvm.json"


def load():
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as file:
            config = json.load(file)
    except (OSError, json.JSONDecodeError):
        config = {}
    if not isinstance(config.get("token"), str) or len(config["token"]) != 64:
        config["token"] = secrets.token_hex(32)
    if not isinstance(config.get("host"), str):
        config["host"] = "192.168.4.1"
    return config


def save(config):
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = CONFIG_PATH.with_suffix(".tmp")
    with temporary_path.open("w", encoding="utf-8") as file:
        json.dump(config, file, indent=2)
        file.write("\n")
    secure_permissions(temporary_path)
    temporary_path.replace(CONFIG_PATH)
    secure_permissions(CONFIG_PATH)


def secure_permissions(path):
    if sys.platform == "win32":
        username = os.environ.get("USERNAME")
        if not username:
            raise OSError("No se pudo identificar al usuario de Windows")
        result = subprocess.run(
            [
                "icacls",
                str(path),
                "/inheritance:r",
                "/grant:r",
                "{}:F".format(username),
            ],
            text=True,
            capture_output=True,
        )
        if result.returncode != 0:
            raise OSError("No se pudieron proteger los permisos del archivo")
        return
    os.chmod(path, 0o600)

