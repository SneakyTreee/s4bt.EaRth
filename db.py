"""MySQL / MariaDB access for webserver.py, tables from schema.sql.

The connection settings come from .env next to this file. Variables set in
the environment win over the file, so a service can pass them in directly.
"""
import os
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import pymysql
import pymysql.cursors

Error = pymysql.MySQLError

ENV_FILE = Path(__file__).parent / ".env"
READING_COLUMNS = ("soil_moisture_raw", "soil_mv", "temperature", "air_humidity", "rssi")


def load_env(path=ENV_FILE):
    values = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            values[key.strip()] = value
    values.update({key: value for key, value in os.environ.items() if key.startswith("DB_")})
    return values


@contextmanager
def connect():
    env = load_env()
    connection = pymysql.connect(
        host=env.get("DB_HOST", "127.0.0.1"),
        port=int(env.get("DB_PORT") or 3306),
        user=env.get("DB_USERNAME", ""),
        password=env.get("DB_PASSWORD", ""),
        database=env.get("DB_DATABASE", "plant"),
        charset="utf8mb4",
        connect_timeout=5,
        autocommit=True,
        cursorclass=pymysql.cursors.DictCursor,
    )
    try:
        with connection.cursor() as cursor:
            yield cursor
    finally:
        connection.close()


def plants():
    with connect() as cursor:
        cursor.execute("SELECT id, name, device_id, location, raw_dry, raw_wet FROM plants ORDER BY created_at, id")
        rows = cursor.fetchall()
    for row in rows:
        row["device_id"] = row["device_id"] or ""
    return rows


def add_plant(plant):
    with connect() as cursor:
        cursor.execute(
            "INSERT INTO plants (id, name, device_id, location, raw_dry, raw_wet) VALUES (%s, %s, %s, %s, %s, %s)",
            (plant["id"], plant["name"], plant["device_id"] or None, plant["location"],
             plant["raw_dry"], plant["raw_wet"]),
        )


def update_plant(plant_id, fields):
    with connect() as cursor:
        cursor.execute(
            "UPDATE plants SET name = %s, device_id = %s, location = %s, raw_dry = %s, raw_wet = %s WHERE id = %s",
            (fields["name"], fields["device_id"] or None, fields["location"],
             fields["raw_dry"], fields["raw_wet"], plant_id),
        )


def delete_plant(plant_id):
    with connect() as cursor:
        return cursor.execute("DELETE FROM plants WHERE id = %s", (plant_id,)) > 0


def latest_readings():
    """the newest reading of every sensor, by device_id"""
    with connect() as cursor:
        cursor.execute(
            "SELECT device_id, soil_moisture_raw, soil_mv, temperature, air_humidity, rssi, "
            "UNIX_TIMESTAMP(received_at) AS received_ts FROM latest_readings"
        )
        rows = cursor.fetchall()

    readings = {}
    for row in rows:
        received = datetime.fromtimestamp(int(row.pop("received_ts")), timezone.utc)
        reading = {key: value for key, value in row.items() if value is not None}
        if "temperature" in reading:
            reading["temperature"] = float(reading["temperature"])
        reading["received_at"] = received.isoformat(timespec="seconds")
        readings[row["device_id"]] = reading
    return readings


def add_reading(device_id, values):
    """values holds the columns from READING_COLUMNS, missing ones stay empty"""
    with connect() as cursor:
        cursor.execute(
            "INSERT INTO readings (device_id, soil_moisture_raw, soil_mv, temperature, air_humidity, rssi) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (device_id, *(values.get(column) for column in READING_COLUMNS)),
        )


def delete_readings(device_id):
    with connect() as cursor:
        return cursor.execute("DELETE FROM readings WHERE device_id = %s", (device_id,)) > 0
