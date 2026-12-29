import json
import re
import socket
import threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote, urlparse

import db
import plantScan


BASE_DIR = Path(__file__).parent
WEB_DIR = BASE_DIR / "web"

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

# sensors that post to /api/readings sleep this long, they read it from the answer to every reading
SENSOR_INTERVAL_S = 3600

# sensors broadcast "EARTH?" on this port and the server answers "EARTH <http port>"
DISCOVERY_PORT = 4210

# one lock for every read-modify-write of the plants table
lock = threading.Lock()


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


def clean_reading(body):
    """the columns of a posted reading, returns (values, None) or (None, (field, message))"""
    values = {}
    for column in db.READING_COLUMNS:
        value = body.get(column)
        if column == "soil_moisture_raw" and value is None:
            value = body.get("soil_raw")
        if value in ("", None):
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None, (column, "Send a number")
        values[column] = value if column == "temperature" else round(value)
    raw = values.get("soil_moisture_raw")
    if raw is None or not 0 <= raw <= RAW_MAX:
        return None, ("soil_moisture_raw", f"Include soil_moisture_raw between 0 and {RAW_MAX}")
    return values, None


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

    def guarded(self, handler):
        """runs a request and answers database trouble with a clear error instead of a dropped connection"""
        try:
            handler()
        except db.Error as error:
            print(f"Database error: {error}")
            self.send_error_json(503, "The database is not reachable")
        except Exception as error:
            self.send_error_json(500, str(error))

    # ===== methods =====
    def do_GET(self):
        self.guarded(self.handle_get)

    def do_POST(self):
        self.guarded(self.handle_post)

    def do_PUT(self):
        self.guarded(self.handle_put)

    def do_DELETE(self):
        self.guarded(self.handle_delete)

    def handle_get(self):
        path, plant_id = self.route()

        if path in PAGES:
            self.send_file(PAGES[path], "text/html; charset=utf-8")

        elif re.fullmatch(r"/plant/[^/]+", path):
            self.send_file("detail.html", "text/html; charset=utf-8")

        elif path in STATIC:
            self.send_file(*STATIC[path])

        elif path == "/api/plants":
            readings = db.latest_readings()
            self.send_json(200, [plant_view(plant, readings) for plant in db.plants()])

        elif path.startswith("/api/plants/") and plant_id is not None:
            plant = next((p for p in db.plants() if p["id"] == plant_id), None)
            if plant is None:
                self.send_error_json(404, "Plant not found")
            else:
                self.send_json(200, plant_view(plant, db.latest_readings()))

        elif path == "/api/sensors":
            linked = {p["device_id"]: p["id"] for p in db.plants() if p["device_id"]}
            sensors = [
                {
                    "device_id": device,
                    "received_at": reading.get("received_at"),
                    "raw": reading.get("soil_moisture_raw", reading.get("soil_raw")),
                    "plant_id": linked.get(device),
                }
                for device, reading in sorted(db.latest_readings().items())
            ]
            self.send_json(200, sensors)

        else:
            self.send_error_json(404, "Not found")

    def handle_post(self):
        path, _ = self.route()

        try:
            body = self.read_body()
        except ValueError as e:
            return self.send_error_json(400, str(e))

        if path == "/api/plants":
            with lock:
                plants = db.plants()
                fields, error = clean_plant(body, plants)
                if error:
                    return self.send_field_error(error)
                plant = {"id": unique_id(fields["name"], plants), **fields}
                db.add_plant(plant)
            self.send_json(201, plant)

        elif path == "/api/readings":
            # sensors without database access post here, the ESP32-C3 firmware inserts into the table itself
            if not isinstance(body, dict):
                return self.send_error_json(400, "Send the reading as a JSON object")
            device = str(body.get("device_id") or body.get("device-id") or "").strip()
            if not device or len(device) > FIELD_LIMITS["device_id"]:
                return self.send_error_json(400, "Include the sensor's device_id", "device_id")
            values, error = clean_reading(body)
            if error:
                return self.send_error_json(400, error[1], error[0])
            db.add_reading(device, values)
            self.send_json(201, {"ok": True, "interval": SENSOR_INTERVAL_S})

        else:
            self.send_error_json(404, "Not found")

    def handle_put(self):
        path, plant_id = self.route()
        if plant_id is None or not path.startswith("/api/plants/"):
            return self.send_error_json(404, "Not found")

        try:
            body = self.read_body()
        except ValueError as e:
            return self.send_error_json(400, str(e))

        with lock:
            plants = db.plants()
            plant = next((p for p in plants if p["id"] == plant_id), None)
            if plant is None:
                return self.send_error_json(404, "Plant not found")
            fields, error = clean_plant(body, plants, plant_id)
            if error:
                return self.send_field_error(error)
            db.update_plant(plant_id, fields)
            plant.update(fields)
        self.send_json(200, plant)

    def handle_delete(self):
        path, plant_id = self.route()
        if plant_id is None:
            return self.send_error_json(404, "Not found")

        if path.startswith("/api/sensors/"):
            # forget a sensor that is not linked to a plant, it comes back with its next reading
            device = plant_id
            if any(p["device_id"] == device for p in db.plants()):
                return self.send_error_json(409, "Unlink the sensor from its plant first")
            if not db.delete_readings(device):
                return self.send_error_json(404, "Sensor not found")
            return self.send_json(204)

        if not db.delete_plant(plant_id):
            return self.send_error_json(404, "Plant not found")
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
    try:
        db.plants()
    except db.Error as error:
        print(f"Database not reachable yet, check .env and schema.sql: {error}")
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
