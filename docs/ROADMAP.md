<div align="center">

# ✅ EaRth Roadmap

**The to-do list: what's done, what's next, what's coming.**

![Next](https://img.shields.io/badge/next-hardware_test-2ea44f?style=flat-square)
![Open](https://img.shields.io/badge/open-27_tasks-f0ad4e?style=flat-square)
![Ideas](https://img.shields.io/badge/ideas-welcome-8250df?style=flat-square)

Want to build one instead? → [**Setup guide**](SETUP.md)

</div>

---

## 📊 Progress

| Milestone | Progress | |
| --- | --- | --: |
| 🌱 [**v1** Monitoring](#-v1--monitoring) | `▓▓▓▓▓▓▓▓░░` | 10 / 13 |
| 🔋 [**v2** Smarter sensors](#-v2--smarter-sensors) | `░░░░░░░░░░` | 0 / 5 |
| 💧 [**v3** Automatic watering](#-v3--automatic-watering) | `░░░░░░░░░░` | 0 / 6 |
| 🏠 [**v4** More plants, more control](#-v4--more-plants-more-control) | `░░░░░░░░░░` | 0 / 4 |

<sub>`S` a few hours · `M` a weekend · `L` several weekends · 🔥 next up</sub>

---

## 🌱 v1 · Monitoring

- [x] Dashboard with overview, plant detail and manage pages
- [x] Works on phones
- [x] JSON API for plants, sensors and readings
- [x] Sensors find the server by UDP broadcast
- [x] WiFi setup through a hotspot, once per sensor
- [x] Same firmware for every sensor, ID from the chip
- [x] Calibration on the website
- [x] Optional BME280 for temperature and humidity
- [x] Status per plant: Healthy, Too dry, Too wet, Offline
- [x] Hardware list and setup guide
- [ ] 🔥 **Test the firmware on a real ESP32** `S`
  - [ ] Compiles in the Arduino IDE
  - [ ] Finds the server without an IP address
  - [ ] Runs 48 hours and reconnects after a WiFi drop
  - [ ] Photo of the build in the README
- [ ] 🔥 **Keep the moisture history on the server** `M`
  - [ ] Trend chart survives a page reload
  - [ ] 24 h / 7 d / 30 d view on the plant page
  - [ ] File size capped
- [ ] 🔥 **One way in for all sensors** `S`
  - [ ] `plant-01` posts to `/api/readings` like the others
  - [ ] Remove `data.json`, `res.json`, `getData.py` and the `plantScan.py` loop

---

## 🔋 v2 · Smarter sensors

- [ ] **Battery mode** with deep sleep and a battery level on the card `M`
- [ ] **Notifications** when a plant is too dry, too wet or offline (e.g. [ntfy](https://ntfy.sh), Telegram) `M`
- [ ] **Thresholds per plant** instead of 20 % / 90 % for all, with presets for succulents, tropicals and herbs `S`
- [ ] **ESP32-C3 support** with pin settings per board `S`
- [ ] **OLED display** on the sensor showing moisture and WiFi `S`

---

## 💧 v3 · Automatic watering

- [ ] **Pump control** through a logic-level MOSFET `M`
- [ ] **Watering rule**: too dry → pump a few seconds → wait 30 min → measure again `S`
- [ ] **Safety**: maximum pump time, cooldown, stop when the tank is empty `M`
- [ ] **Water now** button on the plant page `S`
- [ ] **Watering log** and *last watered* on the card `S`
- [ ] **Tank empty** status and notification `S`

---

## 🏠 v4 · More plants, more control

- [ ] **Multiple pumps and zones** from one ESP32 `L`
- [ ] **Firmware updates over WiFi** for all sensors at once `M`
- [ ] **Login** for the manage page and a key per sensor `M`
- [ ] **Home Assistant and MQTT** `M`

---

## 💡 Ideas

Not planned yet. [Open an issue](https://github.com/SneakyTreee/s4bt.EaRth/issues) if you want one of these.

- 📷 Camera for growth timelapses and wilting detection
- 🌙 Dark mode
- 📦 3D-printed case
- ☀️ Solar charging
- 📊 Grafana dashboards
- 🌍 Weather forecast for outdoor plants

---

<div align="center">

**Got an idea or found a bug?** [Open an issue](https://github.com/SneakyTreee/s4bt.EaRth/issues)

<sub>[← Back to the README](../README.md)</sub>

</div>
