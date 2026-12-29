#!/usr/bin/env python3
"""Erzeugt ESP32/earth_sensor/secrets.h aus der .env des Projekts.

    python3 ESP32/make_secrets.py

Die Firmware liest ihre Zugangsdaten (WLAN und Datenbank) aus secrets.h.
Die Datei steht in .gitignore, genau wie die .env.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / ".env"
OUT_FILE = ROOT / "ESP32" / "earth_sensor" / "secrets.h"

TEXT_KEYS = ["WIFI_SSID", "WIFI_PASSWORD", "DB_HOST", "DB_DATABASE", "DB_USERNAME", "DB_PASSWORD"]
MAY_BE_EMPTY = {"WIFI_PASSWORD", "DB_PASSWORD"}


def read_env(path):
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key.strip()] = value
    return values


def c_string(value):
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main():
    if not ENV_FILE.exists():
        sys.exit(f"{ENV_FILE} fehlt")
    env = read_env(ENV_FILE)

    missing = [key for key in TEXT_KEYS + ["DB_PORT"]
               if key not in env or (not env[key] and key not in MAY_BE_EMPTY)]
    if missing:
        sys.exit("In der .env fehlt: " + ", ".join(missing))
    if not env["DB_PORT"].isdigit():
        sys.exit("DB_PORT muss eine Zahl sein")

    lines = ["// Erzeugt von ESP32/make_secrets.py aus der .env. Nicht einchecken.", "#pragma once", ""]
    for key in TEXT_KEYS:
        lines.append(f"#define {key} {c_string(env[key])}")
    lines.append(f"#define DB_PORT {int(env['DB_PORT'])}")
    OUT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{OUT_FILE.relative_to(ROOT)} geschrieben")


if __name__ == "__main__":
    main()
