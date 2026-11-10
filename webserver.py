import json
import os
import re
import socket
import threading
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote, urlparse

import plantScan


BASE_DIR = Path(__file__).parent
WEB_DIR = BASE_DIR / "web"
RES_FILE = BASE_DIR / "res.json"
DATA_FILE = BASE_DIR / "data.json"
PLANTS_FILE = BASE_DIR / "plants.json"
READINGS_FILE = BASE_DIR / "readings.json"

PAGES = {
    "/": "overview.html",
    "/overview": "overview.html",
    "/manage": "manage.html",
}

STATIC = {
    "/static/base.css": ("base.css", "text/css; charset=utf-8"),
    "/static/common.js": ("common.js", "text/javascript; charset=utf-8"),
}

MAX_BODY = 64 * 1024
FIELD_LIMITS = {"name": 80, "device_id": 64, "location": 80}

# calibration for a capacitive sensor on the ESP32's 12-bit ADC, a high raw value is dry soil
DEFAULT_CALIBRATION = {"raw_dry": 3200, "raw_wet": 1500}
RAW_MAX = 4095

# sensors sleep this long between readings, they read it from the answer to every reading
SENSOR_INTERVAL_S = 300

# sensors broadcast "EARTH?" on this port and the server answers "EARTH <http port>"
DISCOVERY_PORT = 4210

# one lock for every read-modify-write of plants.json and readings.json
lock = threading.Lock()


def read_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)
    os.replace(tmp, path)


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def slugify(name):
    name = name.lower()
    for umlaut, plain in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        name = name.replace(umlaut, plain)
    return re.sub(r"[^a-z0-9]+", "-", name).strip("-") or "plant"


def unique_id(name, plants):
    base = slugify(name)
    taken = {plant["id"] for plant in plants}
    candidate, n = base, 2
    while candidate in taken:
        candidate, n = f"{base}-{n}", n + 1
    return candidate


def load_plants():
    """plants.json, seeded with the plant from data.json on first start"""
    if not PLANTS_FILE.exists():
        data = read_json(DATA_FILE, {})
        plants = []
        if data.get("plant_name"):
            plants.append({
                "id": slugify(data["plant_name"]),
                "name": data["plant_name"],
                "device_id": data.get("device-id", ""),
                "location": "",
                **DEFAULT_CALIBRATION,
            })
        write_json(PLANTS_FILE, plants)
    return read_json(PLANTS_FILE, [])


def sensor_readings():
    """latest reading per sensor: posted readings plus the one plantScan.py writes to res.json"""
    readings = dict(read_json(READINGS_FILE, {}))
    res = read_json(RES_FILE, None)
    if isinstance(res, dict) and res.get("device_id"):
        res = dict(res)
        res["received_at"] = datetime.fromtimestamp(RES_FILE.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")
        current = readings.get(res["device_id"])
        if not current or current.get("received_at", "") < res["received_at"]:
            readings[res["device_id"]] = res
    return readings


def moisture_percent(raw, plant):
    dry, wet = plant["raw_dry"], plant["raw_wet"]
    if dry == wet:
        return None
    return round(max(0.0, min(100.0, (raw - dry) / (wet - dry) * 100)))


def plant_view(plant, readings):
    plant = {**DEFAULT_CALIBRATION, **plant}
    reading = readings.get(plant["device_id"]) if plant.get("device_id") else None
    if reading:
        reading = dict(reading)
        raw = reading.get("soil_moisture_raw", reading.get("soil_raw"))
        percent = reading.get("soil_moisture", reading.get("soil_percent"))

        # sensors with the EaRth firmware only send the raw value, the website holds their calibration
        if percent is None and isinstance(raw, (int, float)):
            percent = moisture_percent(raw, plant)
            reading["soil_moisture"] = percent
            reading["calibrated"] = True

        if not reading.get("text"):
            if isinstance(percent, (int, float)):
                reading["text"] = plantScan.status_text_percent(plant["name"], percent)
            elif isinstance(raw, (int, float)):
                reading["text"] = plantScan.status_text(plant["name"], raw)
    return {"plant": plant, "reading": reading}


def clean_plant(body, plants, current_id=None):
    """returns (fields, None) or (None, (field, message))"""
    if not isinstance(body, dict):
        return None, (None, "Send the plant as a JSON object")

    fields = {key: str(body.get(key) or "").strip() for key in FIELD_LIMITS}
    if not fields["name"]:
        return None, ("name", "Enter a name for the plant")
    for key, limit in FIELD_LIMITS.items():
        if len(fields[key]) > limit:
            return None, (key, f"Keep this under {limit} characters")

    if fields["device_id"]:
        for plant in plants:
            if plant["device_id"] == fields["device_id"] and plant["id"] != current_id:
                return None, ("device_id", f"Sensor {fields['device_id']} is already linked to {plant['name']}")

    # an edit without calibration values keeps the plant's current ones
    current = next((p for p in plants if p["id"] == current_id), {})
    for key, default in DEFAULT_CALIBRATION.items():
        default = current.get(key, default)
        value = body.get(key, default)
        if value in ("", None):
            value = default
        try:
            value = int(value)
        except (TypeError, ValueError):
            return None, (key, "Enter a whole number")
        if not 0 <= value <= RAW_MAX:
            return None, (key, f"Use a value between 0 and {RAW_MAX}")
        fields[key] = value
    if fields["raw_dry"] == fields["raw_wet"]:
        return None, ("raw_wet", "Dry and wet need different values")
    return fields, None


class PlantHandler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        pass

    # ===== helpers =====
    def send_json(self, status, data=None):
        body = b"" if data is None else json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        if data is not None:
            self.send_header("Content-type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status, message, field=None):
        self.send_json(status, {"error": message, "field": field})

    def send_file(self, name, content_type):
        body = (WEB_DIR / name).read_bytes()
        self.send_response(200)
        self.send_header("Content-type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def read_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            raise ValueError("Request is too large")
        try:
            return json.loads(self.rfile.read(length) or b"null")
        except json.JSONDecodeError:
            raise ValueError("Send valid JSON")

    def route(self):
        path = urlparse(self.path).path.rstrip("/") or "/"
        match = re.fullmatch(r"/api/(?:plants|sensors)/([^/]+)", path)
        return path, unquote(match.group(1)) if match else None

    def send_field_error(self, error):
        field, message = error
        self.send_error_json(409 if field == "device_id" else 400, message, field)

    # ===== methods =====
    def do_GET(self):
        path, plant_id = self.route()

        try:
            if path in PAGES:
                self.send_file(PAGES[path], "text/html; charset=utf-8")

            elif re.fullmatch(r"/plant/[^/]+", path):
                self.send_file("detail.html", "text/html; charset=utf-8")

            elif path in STATIC:
                self.send_file(*STATIC[path])

            elif path == "/api/plants":
                readings = sensor_readings()
                self.send_json(200, [plant_view(plant, readings) for plant in load_plants()])

            elif path.startswith("/api/plants/") and plant_id is not None:
                plant = next((p for p in load_plants() if p["id"] == plant_id), None)
                if plant is None:
                    self.send_error_json(404, "Plant not found")
                else:
                    self.send_json(200, plant_view(plant, sensor_readings()))

            elif path == "/api/sensors":
                linked = {p["device_id"]: p["id"] for p in load_plants() if p["device_id"]}
                sensors = [
                    {
                        "device_id": device,
                        "received_at": reading.get("received_at"),
                        "raw": reading.get("soil_moisture_raw", reading.get("soil_raw")),
                        "plant_id": linked.get(device),
                    }
                    for device, reading in sorted(sensor_readings().items())
                ]
                self.send_json(200, sensors)

            elif path == "/api/data":
                # the single-plant feed from before, kept for anything still reading it
                self.send_json(200, read_json(RES_FILE, {"error": "res.json missing"}))

            else:
                self.send_error_json(404, "Not found")

        except Exception as e:
            self.send_error_json(500, str(e))

    def do_POST(self):
        path, _ = self.route()

        try:
            body = self.read_body()
        except ValueError as e:
            return self.send_error_json(400, str(e))

        if path == "/api/plants":
            with lock:
                plants = load_plants()
                fields, error = clean_plant(body, plants)
                if error:
                    return self.send_field_error(error)
                plant = {"id": unique_id(fields["name"], plants), **fields}
                plants.append(plant)
                write_json(PLANTS_FILE, plants)
            self.send_json(201, plant)

        elif path == "/api/readings":
            # sensors post here, with device_id or device-id like data.json
            if not isinstance(body, dict):
                return self.send_error_json(400, "Send the reading as a JSON object")
            device = str(body.get("device_id") or body.get("device-id") or "").strip()
            if not device or len(device) > FIELD_LIMITS["device_id"]:
                return self.send_error_json(400, "Include the sensor's device_id", "device_id")
            with lock:
                readings = read_json(READINGS_FILE, {})
                readings[device] = {**body, "device_id": device, "received_at": now_iso()}
                write_json(READINGS_FILE, readings)
            self.send_json(201, {"ok": True, "interval": SENSOR_INTERVAL_S})

        else:
            self.send_error_json(404, "Not found")

    def do_PUT(self):
        path, plant_id = self.route()
        if plant_id is None or not path.startswith("/api/plants/"):
            return self.send_error_json(404, "Not found")

        try:
            body = self.read_body()
        except ValueError as e:
            return self.send_error_json(400, str(e))

        with lock:
            plants = load_plants()
            plant = next((p for p in plants if p["id"] == plant_id), None)
            if plant is None:
                return self.send_error_json(404, "Plant not found")
            fields, error = clean_plant(body, plants, plant_id)
            if error:
                return self.send_field_error(error)
            plant.update(fields)
            write_json(PLANTS_FILE, plants)
        self.send_json(200, plant)

    def do_DELETE(self):
        path, plant_id = self.route()
        if plant_id is None:
            return self.send_error_json(404, "Not found")

        if path.startswith("/api/sensors/"):
            # forget a sensor that is not linked to a plant, it comes back with its next reading
            device = plant_id
            if any(p["device_id"] == device for p in load_plants()):
                return self.send_error_json(409, "Unlink the sensor from its plant first")
            with lock:
                readings = read_json(READINGS_FILE, {})
                if device not in readings:
                    return self.send_error_json(404, "Sensor not found")
                del readings[device]
                write_json(READINGS_FILE, readings)
            return self.send_json(204)

        with lock:
            plants = load_plants()
            remaining = [p for p in plants if p["id"] != plant_id]
            if len(remaining) == len(plants):
                return self.send_error_json(404, "Plant not found")
            write_json(PLANTS_FILE, remaining)
        self.send_json(204)


def answer_discovery(http_port):
    """lets sensors on the network find this server without a configured address"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("", DISCOVERY_PORT))
    except OSError as error:
        print(f"Sensor discovery off, UDP port {DISCOVERY_PORT} is not free: {error}")
        return
    while True:
        try:
            data, address = sock.recvfrom(64)
            if data.strip() == b"EARTH?":
                sock.sendto(f"EARTH {http_port}".encode(), address)
        except OSError:
            pass


def run(port=8080):
    load_plants()
    threading.Thread(target=answer_discovery, args=(port,), daemon=True).start()
    server = ThreadingHTTPServer(("0.0.0.0", port), PlantHandler)
    print(f"🌱 EaRth Plant Monitor running: http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        server.shutdown()


if __name__ == "__main__":
    run()
