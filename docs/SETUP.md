<div align="center">

# 🛠️ EaRth Setup

**From a box of parts to your first plant on the dashboard.**

![Time](https://img.shields.io/badge/time-about_1_hour-2ea44f?style=flat-square)
![Level](https://img.shields.io/badge/level-beginner-555?style=flat-square)
![Soldering](https://img.shields.io/badge/soldering-only_for_BME280-555?style=flat-square)

</div>

---

## 🧾 Before you start

| You need | |
| --- | --- |
| 🧠 ESP32 DevKit V1 + 🌱 capacitive soil sensor | [Hardware list](Hardware.md#1-needed) |
| 🔗 USB data cable + 🔌 5 V power supply | |
| 💻 A computer with Python 3.8+ and the [Arduino IDE](https://www.arduino.cc/en/software) | |
| 📶 A 2.4 GHz WiFi | The ESP32 can't use 5 GHz |

> [!NOTE]
> The firmware hasn't been tested on a real ESP32 yet. If the Arduino IDE shows an error, please [open an issue](https://github.com/SneakyTreee/s4bt.EaRth/issues) with the message.

## 🗺️ Steps

1. [Start the server](#1-start-the-server)
2. [Prepare the Arduino IDE](#2-prepare-the-arduino-ide)
3. [Wire the sensor](#3-wire-the-sensor)
4. [Flash the firmware](#4-flash-the-firmware)
5. [Connect it to your WiFi](#5-connect-it-to-your-wifi)
6. [Add your plant](#6-add-your-plant)
7. [Calibrate](#7-calibrate)

---

## 1. Start the server

The server needs a MySQL or MariaDB database. Load the tables and create the users described at the end of [`schema.sql`](../schema.sql), then:

```bash
git clone https://github.com/SneakyTreee/s4bt.EaRth.git
cd s4bt.EaRth
cp .env.example .env          # then fill in the database user
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python start.py
```

Open [`http://localhost:8080`](http://localhost:8080). From your phone, use the computer's IP instead of `localhost`, `hostname -I` shows it.

If a firewall is on, open the website port and the port sensors use to find the server:

```bash
sudo ufw allow 8080/tcp
sudo ufw allow 4210/udp
```

> [!TIP]
> No sensor yet? Send a fake reading and it shows up on the Manage page:
> ```bash
> curl -X POST http://localhost:8080/api/readings -d '{"device_id": "test-01", "soil_moisture_raw": 2400}'
> ```

---

## 2. Prepare the Arduino IDE

Only once per computer.

| | Where | What |
| :-: | --- | --- |
| 1 | *Tools → Board → Boards Manager* | Install **esp32** by Espressif |
| 2 | *Sketch → Include Library → Manage Libraries* | Install **WiFiManager** by tzapu |
| 3 | same | Install **Adafruit BME280 Library**, answer *Install all* |
| 4 | *Tools → Board* | Select **ESP32 Dev Module** |

You need the BME280 library even without a BME280, the firmware checks for one on its own.

---

## 3. Wire the sensor

| Soil sensor | → | ESP32 |
| --- | :-: | --- |
| VCC | → | 3.3V |
| GND | → | GND |
| AOUT | → | GPIO34 |

<details>
<summary>🌡️ <b>Optional: BME280</b></summary>
<br>

| BME280 | → | ESP32 |
| --- | :-: | --- |
| VCC | → | 3.3V |
| GND | → | GND |
| SDA | → | GPIO21 |
| SCL | → | GPIO22 |

</details>

---

## 4. Flash the firmware

1. Create a new sketch in the Arduino IDE and paste in all of [`sensor.c++`](sensor.c++). Don't change anything.
2. Plug in the ESP32 and click **Upload**.
3. Open the Serial Monitor at **115200** baud. It prints the sensor's ID:

```text
EaRth Sensor earth-3fa2c1
```

Every ESP32 gets its own ID from its chip, so you flash the same file onto every sensor.

---

## 5. Connect it to your WiFi

Only once per sensor. On first start the sensor opens its own hotspot.

1. On your phone, join the WiFi **`EaRth-Sensor-xxxxxx`**. The ending matches the sensor's ID.
2. The setup page opens by itself. If not, go to `192.168.4.1`.
3. Tap **Configure WiFi**, pick your WiFi and enter the password.
4. Leave **Server** empty, the sensor finds it on its own.
5. Save. The sensor connects and sends its first reading.

After that it measures right away on every start, also after a power cut.

> [!TIP]
> **New WiFi?** Hold the **BOOT** button for 3 seconds while the sensor is running. It forgets the WiFi and opens the hotspot again. Don't hold it while plugging in, that starts upload mode.

---

## 6. Add your plant

On `http://<your-computer>:8080/manage`:

1. Your sensor appears under **Connect a sensor → Sensors without a plant**.
2. Click **Use** to select it.
3. Enter a **Name** and, if you want, a **Location**.
4. Calibrate first (next step), then click **Add plant**.

---

## 7. Calibrate

Every sensor reads a bit differently. A high raw value means dry soil.

| | Do | Then click |
| :-: | --- | --- |
| 🏜️ | Put the sensor in **dry** soil and press the ESP32's **EN** button | **Use current** at *Raw when dry* |
| 💧 | **Water** the soil and press **EN** again | **Use current** at *Raw when wet* |
| 💾 | | **Save changes** |

Pressing EN restarts the sensor, which sends a fresh reading within a few seconds.

Without calibration EaRth uses 3200 for dry and 1500 for wet.

---

## 🎉 Done

Your plant is on the overview with its moisture and status. Readings arrive once an hour.

| Status | When |
| --- | --- |
| 🟢 Healthy | Between 20 % and 90 % |
| 🟠 Too dry | 20 % or less |
| 🔵 Too wet | 90 % or more |
| ⚪ Offline | No reading for 2.5 hours |

---

## 🩺 Something's wrong?

Watch the Serial Monitor, it says what the sensor is doing.

| Message | Fix |
| --- | --- |
| `Kein WLAN, neuer Versuch in einer Minute` | Wrong password or out of range. It keeps retrying. To re-enter the WiFi, hold BOOT for 3 s. |
| `Kein EaRth-Server gefunden` | Server not running, `4210/udp` blocked, or your router blocks broadcasts. Enter the server address in the hotspot under **Server**, e.g. `192.168.178.42:8080`. |
| `-> -1` | Server not reachable, check `8080/tcp` in the firewall. |
| `-> 400` | The reading arrived broken, flash the firmware again. |

More details and the full API: [Sensor.md](Sensor.md) (German).

<div align="center">
<br>

**What's next for EaRth?** → [Roadmap](ROADMAP.md)

<sub>[← Back to the README](../README.md)</sub>

</div>
