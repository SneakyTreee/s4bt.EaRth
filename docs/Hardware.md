<div align="center">

# 🛒 EaRth Hardware

**Everything you need to build a plant sensor, from the first reading to automatic watering.**

![Core per plant](https://img.shields.io/badge/core_per_plant-15%E2%80%9325_%E2%82%AC-2ea44f?style=flat-square)
![Board](https://img.shields.io/badge/board-ESP32_DevKit_V1-E7352C?style=flat-square&logo=espressif&logoColor=white)
![Power](https://img.shields.io/badge/power-USB_5_V-555?style=flat-square)
![Shop](https://img.shields.io/badge/links-Amazon.de-FF9900?style=flat-square)

[Needed](#1-needed) · [Optional](#2-optional) · [Later](#3-later) · [Costs](#costs) · [Checklist](#checklist-for-the-first-plant)

</div>

---

## How it fits together

```mermaid
flowchart LR
    S["🌱 Soil sensor"] -->|"analog, GPIO34"| E["ESP32"]
    B["🌡️ BME280 (optional)"] -.->|"I²C, GPIO21/22"| E
    P["🔌 USB power"] --> E
    E -->|"WiFi, POST /api/readings"| W["webserver.py"]
    W --> D["📊 /overview"]
```

Each plant gets its own sensor node: one ESP32 with one soil sensor. All nodes report to one server on your network.

> [!NOTE]
> Links are Amazon.de searches, so they keep working when a listing disappears. Prices are rough estimates in euros. Read the **Watch out** column before you order, cheap listings often sell the wrong part under the right name.

---

## 1. Needed

The minimum for one plant with today's firmware ([`sensor.c++`](sensor.c++)). Buy one set per plant.

| | Part | Qty | Approx. | Watch out |
| :-: | --- | :-: | --: | --- |
| 🧠 | [**ESP32 DevKit V1** (ESP32-WROOM-32)](https://www.amazon.de/s?k=ESP32+DevKit+V1+WROOM-32) | 1 | 6–9 € | Pick the "ESP32 Dev Module" kind the firmware targets, not an ESP32-S2/S3/C3. Multipacks of 3 are cheaper per board. |
| 🌱 | [**Capacitive soil moisture sensor** v1.2 / v2.0](https://www.amazon.de/s?k=kapazitiver+Bodenfeuchtesensor+v1.2) | 1 | 2–4 € | Capacitive, not the two-pronged resistive fork, which corrodes. |
| 🔗 | [**USB data cable**](https://www.amazon.de/s?k=Micro+USB+Datenkabel) | 1 | 3–5 € | Micro-USB or USB-C depending on your board. Charge-only cables won't show up in the Arduino IDE. |
| 🔌 | [**USB power supply**, 5 V 1 A](https://www.amazon.de/s?k=USB+Netzteil+5V+1A) | 1 | 5–8 € | Powers the node through the same cable. |
| 🧵 | [**Jumper wires**, female-to-female](https://www.amazon.de/s?k=Jumper+Kabel+female+female) | 3 | 1 € | Only if the sensor's cable doesn't end in 3 separate Dupont plugs. A 40-pack covers many plants. |

> [!IMPORTANT]
> Today's firmware keeps WiFi connected between readings, so the node needs USB power. A battery would last only a few days, see [battery power](#battery-instead-of-usb-power).

> [!TIP]
> The electronics on the top end of the soil sensor aren't waterproof. Push it into the soil only up to the line, and seal the top edge with heat shrink or clear nail polish.

Wiring is in [Sensor.md](Sensor.md#3-verkabelung).

---

## 2. Optional

<details>
<summary><b>🌡️ Air temperature and humidity</b> · BME280, +5–8 €</summary>
<br>

The firmware detects a BME280 on its own and then also sends temperature and air humidity.

| Part | Qty | Approx. | Watch out |
| --- | :-: | --: | --- |
| [**BME280** breakout, I²C, 3.3 V](https://www.amazon.de/s?k=BME280+I2C+3.3V) | 1 | 5–8 € | Many listings ship a **BMP280**, which has no humidity sensor. The chip should be square with the vent hole on the side. The firmware looks for address `0x76` or `0x77`. Needs 4 jumper wires. |

</details>

<details>
<summary><b>🔋 Battery instead of USB power</b> · needs a firmware change</summary>
<br>

<a id="battery-instead-of-usb-power"></a>

Running on battery needs a firmware change: the ESP32 has to deep-sleep between readings and switch the soil sensor off. Then a battery lasts weeks to months. These are estimates, measure your own build.

The DevKit V1 is a poor battery board because its USB chip and voltage regulator draw power even while the ESP32 sleeps. Use a board made for batteries instead. It **replaces** the DevKit and the USB power supply.

| Part | Qty | Approx. | Watch out |
| --- | :-: | --: | --- |
| [**ESP32 board with charger**, e.g. FireBeetle 2 ESP32-E or LOLIN D32](https://www.amazon.de/s?k=FireBeetle+ESP32-E) | 1 | 8–15 € | Charges the battery over USB and has a battery plug. |
| [**LiPo battery** 3.7 V, 1000–2500 mAh, JST-PH 2.0](https://www.amazon.de/s?k=LiPo+Akku+3.7V+2000mAh+JST+PH2.0) | 1 | 8–15 € | Prefer cells with a protection circuit. |

> [!CAUTION]
> Check the battery plug's polarity against your board with a multimeter before plugging it in. Manufacturers wire red and black differently, and a reversed battery kills the board.

</details>

<details>
<summary><b>🖥️ Server that runs all the time</b> · Raspberry Pi, 35–80 €</summary>
<br>

`webserver.py` and `plantScan.py` need a computer on the same network that is running whenever you want readings. Your PC works for testing.

| Part | Qty | Approx. | Watch out |
| --- | :-: | --: | --- |
| [**Raspberry Pi Zero 2 W** or Pi 4](https://www.amazon.de/s?k=Raspberry+Pi+Zero+2+W) | 1 | 20–60 € | Any Pi with WiFi or Ethernet that runs Python 3. |
| [**microSD card**, 16–32 GB](https://www.amazon.de/s?k=microSD+32GB+A1) | 1 | 6–10 € | For the Pi's operating system. |
| [**Pi power supply**](https://www.amazon.de/s?k=Raspberry+Pi+Netzteil) | 1 | 8–12 € | Official supply recommended, cheap ones cause random reboots. |

</details>

<details>
<summary><b>📦 Enclosure</b> · keeps the ESP32 dry next to the pot</summary>
<br>

| Part | Qty | Approx. | Watch out |
| --- | :-: | --: | --- |
| [**ABS project box**](https://www.amazon.de/s?k=ABS+Projektbox+Geh%C3%A4use) | 1 | 4–8 € | Fits a DevKit at roughly 70 × 40 mm inside or bigger. |
| [**Cable glands**, M12](https://www.amazon.de/s?k=Kabelverschraubung+M12) | 2 | 1–2 € | Seal the holes for the sensor cable and USB. |
| [**M3 screw kit**](https://www.amazon.de/s?k=M3+Schrauben+Set) | 1 | 6–10 € | To mount the board inside the box. |
| [**M3 heat-set inserts**](https://www.amazon.de/s?k=M3+Gewindeeinsatz+einschmelzen) | 1 pack | 5–8 € | Only for a 3D-printed case. |

</details>

<details>
<summary><b>🧰 Supplies</b> · small stuff for a clean build</summary>
<br>

| Part | Approx. | Used for |
| --- | --: | --- |
| [Heat shrink tubing kit](https://www.amazon.de/s?k=Schrumpfschlauch+Set) | 6–8 € | Insulating solder joints, sealing the sensor top |
| [Zip ties](https://www.amazon.de/s?k=Kabelbinder) | 3–4 € | Cable management |
| [Double-sided foam tape](https://www.amazon.de/s?k=doppelseitiges+Klebeband+Schaum) | 4–5 € | Mounting boards without screws |
| [Electrical tape](https://www.amazon.de/s?k=Isolierband) | 2–3 € | Quick fixes |

</details>

<details>
<summary><b>🔧 Tools</b></summary>
<br>

| Tool | Priority | Needed for |
| --- | :-: | --- |
| [Soldering iron and solder](https://www.amazon.de/s?k=L%C3%B6tstation+Set) | ⭐⭐⭐ | BME280 and OLED usually come with loose header pins |
| [Multimeter](https://www.amazon.de/s?k=Digital+Multimeter) | ⭐⭐⭐ | Battery polarity, pump circuit, power supplies |
| [Wire cutter and stripper](https://www.amazon.de/s?k=Abisolierzange) | ⭐⭐ | Cutting and stripping wires |
| [Precision screwdriver set](https://www.amazon.de/s?k=Feinmechaniker+Schraubendreher+Set) | ⭐ | Enclosure and terminal blocks |
| [Breadboard, 830 points](https://www.amazon.de/s?k=Breadboard+830) | ⭐ | Prototyping only |

> [!TIP]
> The ESP32 DevKit is too wide for a single breadboard, it covers every hole on one side. Put it across two breadboards side by side, or skip the breadboard and use jumper wires directly.

</details>

---

## 3. Later

From the [project plan](Project%20Plan.md), versions 2 and up. The firmware doesn't drive any of this yet.

<details>
<summary><b>💧 Automatic watering</b> · per plant, +20–30 €</summary>
<br>

| Part | Qty | Approx. | Watch out |
| --- | :-: | --: | --- |
| [**Mini submersible pump**, 3–5 V](https://www.amazon.de/s?k=Mini+Wasserpumpe+5V+Tauchpumpe) | 1 | 2–4 € | Usually sold in packs with tubing. Never run it dry. |
| [**Logic-level MOSFET module**](https://www.amazon.de/s?k=D4184+MOSFET+Modul) | 1 | 2–4 € | Pick a **D4184** or **AO3400** module. One per pump, a relay isn't needed for 5 V pumps. |
| [**Flyback diode** 1N5819 or 1N4007](https://www.amazon.de/s?k=1N5819+Diode) | 1 | <1 € | Across the pump terminals, protects the MOSFET from voltage spikes. Skip it if your module already has one. |
| [**Silicone tube**, matching the pump](https://www.amazon.de/s?k=Silikonschlauch+4mm) | 1 m | 3–5 € | Check the pump outlet, it's usually 4–5 mm inside. |
| [**Water container**, 1–2 L](https://www.amazon.de/s?k=Wasserbeh%C3%A4lter+Kunststoff+2L) | 1 | 3–5 € | Anything with a lid works. |
| [**Float switch**](https://www.amazon.de/s?k=Schwimmerschalter+vertikal) | 1 | 2–4 € | Detects an empty tank. More reliable than the striped PCB water level sensors, which corrode. |
| [**5 V 2 A power supply**](https://www.amazon.de/s?k=Netzteil+5V+2A) | 1 | 6–10 € | Replaces the 1 A supply once a pump is attached. |
| [**Terminal blocks**](https://www.amazon.de/s?k=Schraubklemmen+Leiterplatte) | 1 pack | 4–6 € | Screw connections for the pump wires. |
| [**DC barrel jack adapter**](https://www.amazon.de/s?k=DC+Hohlstecker+Adapter+Schraubklemme) | 1 | 2–3 € | Only if your 5 V supply has a barrel plug instead of USB. |

> [!WARNING]
> Never power the pump from an ESP32 pin, always switch it through the MOSFET. Avoid the common **IRF520** module, it doesn't switch fully on the ESP32's 3.3 V output. ESP32 and pump share the supply's ground.

</details>

<details>
<summary><b>📺 Display and buttons</b></summary>
<br>

| Part | Qty | Approx. | Watch out |
| --- | :-: | --: | --- |
| [**0.96" OLED**, SSD1306, I²C](https://www.amazon.de/s?k=SSD1306+0.96+OLED+I2C) | 1 | 3–6 € | Get the 4-pin I²C version, not the 7-pin SPI one. Shares GPIO21/22 with the BME280 without conflict (address `0x3C`). |
| [**Push button**, momentary](https://www.amazon.de/s?k=Taster+Momentan+12mm) | 1 | 1–2 € | Manual watering. |
| [**5 mm LED kit** with resistors](https://www.amazon.de/s?k=5mm+LED+Set+Widerst%C3%A4nde) | 1 pack | 5–7 € | Status lights. Always use a resistor, around 220 Ω on 3.3 V. |

</details>

<details>
<summary><b>📷 Camera</b> · machine vision, version 5</summary>
<br>

| Part | Qty | Approx. | Watch out |
| --- | :-: | --: | --- |
| [**ESP32-CAM** with programmer board](https://www.amazon.de/s?k=ESP32-CAM+MB) | 1 | 8–12 € | Buy it with the "MB" USB board, the bare ESP32-CAM has no USB port. |
| [**microSD card**](https://www.amazon.de/s?k=microSD+32GB+A1) | 1 | 6–10 € | For storing photos. The ESP32-CAM reads cards up to 32 GB. |

</details>

---

## Costs

| Build | Per plant | Once |
| --- | --: | --: |
| 🟢 **Core** sensor node | 15–25 € | |
| 🟡 + BME280 | +5–8 € | |
| 🟡 + Enclosure | +10–15 € | |
| 🟡 Battery instead of USB | 16–30 € instead of DevKit + PSU | |
| 🟡 Raspberry Pi server | | 35–80 € |
| 🔵 + Automatic watering | +20–30 € | |

---

## Checklist for the first plant

- [ ] ESP32 DevKit V1
- [ ] Capacitive soil moisture sensor
- [ ] USB data cable
- [ ] USB power supply
- [ ] Female-to-female jumper wires, if the sensor cable needs them

<div align="center">
<sub>Next step: <a href="SETUP.md">set up the sensor</a> 🌱</sub>
</div>
