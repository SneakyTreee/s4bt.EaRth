# EaRth sensor for the ESP32-C3

Measures the soil once an hour, writes the reading into the database and
deep-sleeps in between.

## Wiring

| Soil sensor | ESP32-C3 |
| --- | --- |
| VCC | 3.3V |
| GND | GND |
| AOUT | GPIO4 |

To save more power, connect the sensor's VCC to a free GPIO instead and set
`PIN_SENSOR_POWER` in the sketch. The sensor then only gets power while
measuring.

## Flash

1. Fill in `WIFI_SSID`, `WIFI_PASSWORD` and the `DB_` values in the `.env`
   of the project. Use the database user that may only insert readings, see
   the end of [`schema.sql`](../schema.sql).
2. Create the firmware's settings from it:
   ```bash
   python3 ESP32/make_secrets.py
   ```
3. Open `ESP32/earth_sensor` in the Arduino IDE. Board **ESP32C3 Dev Module**,
   **USB CDC On Boot: Enabled**. No extra libraries.
4. Upload. The Serial Monitor (115200 baud) prints the sensor's ID and whether
   the reading reached the database.

Run step 2 and upload again whenever the `.env` changes.

## Good to know

- **Flashing again.** USB is off during deep sleep. Press the reset button,
  the sensor then stays awake for 10 seconds. Or hold BOOT while pressing reset.
- **Interval.** `SLEEP_MINUTES` in the sketch, 60 by default. After a failed
  attempt the sensor retries after 5 minutes, at most three times in a row.
- **WiFi.** Small ESP32-C3 boards often fail to join at full transmit power.
  The sketch uses a reduced power (`WIFI_TX_POWER`); raise it if your board
  has a proper antenna and needs more range.
- **Database login.** The firmware supports `mysql_native_password`, the
  default on MariaDB. On MySQL 8 create the sensor user with that method.
- **Calibration** happens on the website's Manage page from the raw value.

## What the Serial Monitor says

| Message | Meaning |
| --- | --- |
| `In die Datenbank geschrieben` | The reading is stored |
| `Kein WLAN` | Wrong WiFi name or password, or out of range. Only 2.4 GHz works |
| `Datenbank: Server nicht erreichbar` | Wrong `DB_HOST`/`DB_PORT`, or the database only listens on localhost (`bind-address`) |
| `Datenbank: Server 1045: Access denied` | User or password don't match the database |
| `Datenbank: Server 1142: INSERT command denied` | The user lacks `INSERT` on `readings` |
| `Datenbank: Server 1146: Table ... doesn't exist` | `schema.sql` has not been loaded |
