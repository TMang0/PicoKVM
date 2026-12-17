import json
import os
import secrets
from pathlib import Path


CONFIG_PATH = Path.home() / ".picokvm.json"


def load():
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as file:
            config = json.load(file)
    except (OSError, json.JSONDecodeError):
        config = {}
    if not isinstance(config.get("token"), str) or len(config["token"]) < 24:
        config["token"] = secrets.token_hex(24)
    if not isinstance(config.get("host"), str):
        config["host"] = "192.168.4.1"
    return config


def save(config):
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = CONFIG_PATH.with_suffix(".tmp")
    with temporary_path.open("w", encoding="utf-8") as file:
        json.dump(config, file, indent=2)
        file.write("\n")
    os.chmod(temporary_path, 0o600)
    temporary_path.replace(CONFIG_PATH)

