<div align="center">

# 🌱 EaRth

**Soil moisture for every plant in your home, live in your browser.**

ESP32 sensors in your pots report to a small Python server on your network.<br>
No cloud, no account, no app.

![Status](https://img.shields.io/badge/status-in_development-f0ad4e?style=flat-square)
![Python](https://img.shields.io/badge/python-3.8+-3776AB?style=flat-square&logo=python&logoColor=white)
![ESP32](https://img.shields.io/badge/ESP32-Arduino-E7352C?style=flat-square&logo=espressif&logoColor=white)
![Dependencies](https://img.shields.io/badge/dependencies-none-2ea44f?style=flat-square)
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
| 🪶 **Nothing to install** | The server is plain Python, standard library only. |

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
    E -->|"UDP: EARTH?"| W
    E -->|"POST /api/readings"| W["🐍 webserver.py"]
    W --> J[("plants.json<br>readings.json")]
    W --> UI["🖥️ /overview<br>/plant/:id<br>/manage"]
```

1. **The sensor reads the soil** and finds the server by asking the network `EARTH?` over UDP.
2. **The server answers** with its port, and the sensor posts its raw reading.
3. **The website** turns the raw value into a percentage with that plant's calibration.
4. **The server replies** with the time until the next reading, currently 5 minutes.

<details>
<summary>✏️ <b>First concept sketch</b></summary>
<br>
<div align="center">
<img src="docs/s4bt.EaRth.png" alt="Hand-drawn data flow: plant, sensor, ESP32, Python script and host website" width="500">
</div>
</details>

---

## 🚀 Quick start

**1. Start the server.** No `pip install` needed.

```bash
git clone https://github.com/SneakyTreee/s4bt.EaRth.git
cd s4bt.EaRth
python start.py
```

**2. Open the dashboard** at [`http://localhost:8080`](http://localhost:8080). From other devices, use your computer's IP (`hostname -I`).

**3. Try it without hardware.** Send a fake reading:

```bash
curl -X POST http://localhost:8080/api/readings \
     -d '{"device_id": "test-01", "soil_moisture_raw": 2400}'
```

The sensor `test-01` now shows up under **Manage → Sensors without a plant**.

**4. Add real sensors.** Flash [`docs/sensor.c++`](docs/sensor.c++) onto an ESP32 and follow the [**Setup guide**](docs/SETUP.md) for wiring, WiFi and calibration.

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
├── start.py            Starts plantScan.py and webserver.py together
├── webserver.py        Website, JSON API and sensor discovery
├── plantScan.py        Status texts, reads data.json for the first sensor
├── getData.py          Loads data.json
├── plants.json         Your plants and their calibration, back this up
├── data.json / res.json  Legacy input and output of plantScan.py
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
