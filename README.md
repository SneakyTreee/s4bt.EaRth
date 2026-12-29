<div align="center">

# 🌱 EaRth

**Soil moisture for every plant in your home, live in your browser.**

ESP32 sensors in your pots report to a small Python server on your network.<br>
No cloud, no account, no app.

![Status](https://img.shields.io/badge/status-in_development-f0ad4e?style=flat-square)
![Python](https://img.shields.io/badge/python-3.8+-3776AB?style=flat-square&logo=python&logoColor=white)
![ESP32](https://img.shields.io/badge/ESP32-Arduino-E7352C?style=flat-square&logo=espressif&logoColor=white)
![Database](https://img.shields.io/badge/database-MySQL_/_MariaDB-4479A1?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-555?style=flat-square)

[**Quick start**](#-quick-start) · [**Setup guide**](docs/SETUP.md) · [**Hardware**](docs/Hardware.md) · [**Roadmap**](docs/ROADMAP.md)

<br>

<img src="docs/images/overview.png" alt="EaRth overview page with four plant cards showing soil moisture, status and air readings" width="900">

</div>

---

## ✨ What it does

| | |
| --- | --- |
| 🌱 **Live soil moisture** | Every plant gets a card with its moisture, a status (Healthy, Too dry, Too wet, Offline) and the last reading. |
| 📡 **Sensors find the server** | Sensors locate `webserver.py` on your network by themselves. You never type an IP address. |
| 📶 **WiFi setup from your phone** | On first start each sensor opens a hotspot where you pick your WiFi. Once. |
| 🔁 **One firmware for all** | Every ESP32 runs the same code and gets its ID from its own chip, e.g. `earth-3fa2c1`. |
| 🎚️ **Calibrate in the browser** | Put the sensor in dry soil, click *Use current*, water, click again. Done. |
| 🌡️ **Air readings, optional** | Plug in a BME280 and temperature and humidity show up automatically. |
| 🔋 **Battery-friendly sensors** | The ESP32-C3 firmware measures once an hour and deep-sleeps in between. |
| 🪶 **Small server** | Plain Python with one dependency, the database driver. |

---

## 📸 Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/images/detail.png" alt="Plant detail page with a pot gauge, moisture trend chart and readings"></td>
    <td width="50%"><img src="docs/images/manage.png" alt="Manage page listing plants with their sensors and a form to add a plant with calibration"></td>
  </tr>
  <tr>
    <td align="center"><b>Plant detail</b><br><sub>Pot gauge, moisture trend and latest values</sub></td>
    <td align="center"><b>Manage</b><br><sub>Add plants, link sensors, calibrate</sub></td>
  </tr>
</table>

<details>
<summary>📱 <b>On your phone</b></summary>
<br>
<div align="center">
<img src="docs/images/mobile.png" alt="Overview page on a phone" width="300">
</div>
</details>

<sub>Screenshots show demo data.</sub>

---

## 🧭 How it works

```mermaid
flowchart LR
    subgraph Pot["🪴 In every pot"]
        S["Soil sensor"] -->|analog| E["ESP32"]
        B["BME280<br>(optional)"] -.->|I²C| E
    end
    E -->|"INSERT (ESP32-C3)"| D[("MySQL / MariaDB<br>readings, plants")]
    E -.->|"POST /api/readings"| W["🐍 webserver.py"]
    W <--> D
    W --> UI["🖥️ /overview<br>/plant/:id<br>/manage"]
```

1. **The sensor wakes up once an hour**, reads the soil and writes the raw value straight into the `readings` table. Then it switches everything off and deep-sleeps.
2. **The website** reads the newest reading of every sensor from the database and turns it into a percentage with that plant's calibration.
3. **Plants and calibration** live in the `plants` table and are edited on the Manage page.

Sensors without database access can still post to `/api/readings`; the older firmware in [`docs/sensor.c++`](docs/sensor.c++) finds the server by asking the network `EARTH?` over UDP.

<details>
<summary>✏️ <b>First concept sketch</b></summary>
<br>
<div align="center">
<img src="docs/s4bt.EaRth.png" alt="Hand-drawn data flow: plant, sensor, ESP32, Python script and host website" width="500">
</div>
</details>

---

## 🚀 Quick start

**1. Prepare the database** (MySQL or MariaDB). Create a database, load the tables and create the two users described at the end of [`schema.sql`](schema.sql):

```bash
sudo mysql -e "CREATE DATABASE IF NOT EXISTS plant"
sudo mysql plant < schema.sql
```

**2. Start the server.**

```bash
git clone https://github.com/SneakyTreee/s4bt.EaRth.git
cd s4bt.EaRth
cp .env.example .env          # then fill in the database user
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python start.py
```

**3. Open the dashboard** at [`http://localhost:8080`](http://localhost:8080). From other devices, use your computer's IP (`hostname -I`).

**4. Try it without hardware.** Send a fake reading:

```bash
curl -X POST http://localhost:8080/api/readings \
     -d '{"device_id": "test-01", "soil_moisture_raw": 2400}'
```

The sensor `test-01` now shows up under **Manage → Sensors without a plant**.

**5. Add real sensors.** For an ESP32-C3, follow [**ESP32/README.md**](ESP32/README.md): it measures once an hour, writes to the database and sleeps. For an ESP32 DevKit with the older always-on firmware, see the [**Setup guide**](docs/SETUP.md).

> [!TIP]
> With a firewall, open `8080/tcp` for the website and `4210/udp` so sensors can find the server:
> `sudo ufw allow 8080/tcp && sudo ufw allow 4210/udp`

---

## 🛒 Hardware

One sensor node per plant, about **15–25 €**:

| Part | Why |
| --- | --- |
| 🧠 ESP32 DevKit V1 | Reads the sensor and sends it over WiFi |
| 🌱 Capacitive soil moisture sensor | Measures the soil without corroding |
| 🔗 USB data cable + 🔌 5 V power supply | Flashing and power |
| 🌡️ BME280 *(optional)* | Air temperature and humidity |

👉 Full list with links, pitfalls and the parts for automatic watering: [**docs/Hardware.md**](docs/Hardware.md)

---

## 🗂️ Project structure

```text
s4bt.EaRth/
├── start.py            Starts the server
├── webserver.py        Website, JSON API and sensor discovery
├── db.py               Database access, settings from .env
├── schema.sql          Tables and database users
├── .env.example        Template for the .env
├── plantScan.py        Status texts
├── ESP32/              ESP32-C3 firmware (deep sleep, writes to the database)
├── getData.py, data.json, res.json, plants.json   Legacy files from before the database, no longer read
├── web/                Overview, detail and manage pages
└── docs/
    ├── Hardware.md     Shopping list
    ├── SETUP.md        Step-by-step setup guide
    ├── ROADMAP.md      To-do list of next features
    ├── Sensor.md       Adding sensors, calibration, API (German)
    ├── Project Plan.md Goals, wiring, roadmap
    └── sensor.c++      ESP32 firmware
```

The full API is in [Sensor.md](docs/Sensor.md#api-auf-einen-blick).

---

## 🗺️ Roadmap

| Version | Goal | Status |
| :-: | --- | :-: |
| **1** | Soil moisture on a web dashboard, any number of plants | 🟡 Software done, firmware not yet tested on hardware |
| **2** | Automatic watering with a pump and adjustable thresholds | ⚪ Planned |
| **3** | Notifications, history, OTA firmware updates | ⚪ Planned |
| **4** | Multiple pumps and watering zones | ⚪ Planned |
| **5** | Camera: leaf color, growth and wilting detection | ⚪ Idea |

👉 The full to-do list with every planned feature: [**docs/ROADMAP.md**](docs/ROADMAP.md)<br>
Wiring and watering logic: [**Project Plan**](docs/Project%20Plan.md)

---

## ⚠️ Security

> [!WARNING]
> EaRth has no login. Anyone on the same network can send readings and edit plants. Keep it on your home network and never forward its ports to the internet.

---

## 📜 License

Released under the **MIT License**. Use it, change it, share it with attribution.

<div align="center">
<br>

Made with 🌱 by **S4bt** · [SharkByte](https://s4bt.de)

<sub>Parts of the texts were created with the help of AI.</sub>

</div>
