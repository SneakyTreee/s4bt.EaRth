# Neue Sensoren hinzufügen

Diese Anleitung zeigt, wie du einen weiteren ESP32 mit Bodenfeuchtesensor ins EaRth Plant Monitor einbindest. Alles läuft im lokalen Netzwerk, es braucht keinen Account und keine Cloud.

**Kurz gesagt:** Jeder Sensor bekommt exakt dieselbe Firmware. WLAN richtest du einmal per Handy ein, alles andere machst du auf der Website: Pflanze anlegen, Sensor auswählen, kalibrieren.

## So funktioniert es

```text
ESP32 im Topf ──"EARTH?" per UDP-Broadcast──▶ webserver.py antwortet mit seinem Port
              ──POST /api/readings (Rohwert)──▶ readings.json
                                                   │
           Manage-Seite: Pflanze ↔ Sensor, Kalibrierung ──▶ plants.json
                                                   │
                                      /overview und /plant/<id>
```

- **Sensor-ID:** wird aus der MAC-Adresse des ESP32 gebildet, zum Beispiel `earth-3fa2c1`. Jeder Chip hat eine andere, deshalb braucht der Code keine Anpassung.
- **WLAN:** beim ersten Start öffnet der Sensor einen eigenen Hotspot. Dort wählst du dein WLAN aus, der Sensor merkt es sich.
- **Server:** der Sensor findet den Rechner mit `webserver.py` selbst per UDP-Broadcast. Eine IP-Adresse musst du nirgends eintragen.
- **Kalibrierung:** der Sensor schickt nur den Rohwert. Auf der Website trägst du ein, welcher Rohwert „trocken“ und welcher „nass“ ist, und der Server rechnet daraus die Prozent.
- **Einrichtung nur einmal:** nach dem ersten Einrichten misst der Sensor nach jedem Einschalten sofort. Die Einrichtung kommt nicht wieder, auch nicht nach einem Stromausfall oder wenn das WLAN kurz weg ist.
- **Messintervall:** der Server sagt dem Sensor bei jeder Messung, wie lange er bis zur nächsten warten soll, im Moment 5 Minuten. Der ESP32 bleibt dazwischen an und mit dem WLAN verbunden, er braucht deshalb Strom über USB.

## 1. Server starten

```bash
python start.py
```

Der Server lauscht auf Port `8080` (Website und Messungen) und `4210/udp` (Sensorsuche). Falls eine Firewall aktiv ist, gib beide Ports frei:

```bash
sudo ufw allow 8080/tcp
sudo ufw allow 4210/udp
```

## 2. Arduino IDE vorbereiten

Das musst du nur einmal machen.

1. **Boardpaket:** in der Arduino IDE unter _Werkzeuge → Board → Boardverwalter_ nach `esp32` von Espressif suchen und installieren.
2. **Bibliotheken:** unter _Sketch → Bibliothek einbinden → Bibliotheken verwalten_ diese beiden installieren und die Frage nach Abhängigkeiten mit _Alle installieren_ beantworten:
   - `WiFiManager` von tzapu
   - `Adafruit BME280 Library` von Adafruit
3. **Board:** unter _Werkzeuge → Board_ `ESP32 Dev Module` auswählen.

Die BME280-Bibliothek brauchst du auch, wenn kein BME280 angeschlossen ist. Die Firmware erkennt selbst, ob einer da ist.

## 3. Verkabelung

Wie in der Haupt-README:

| Bauteil            | Pin | ESP32  |
| ------------------ | --- | ------ |
| Bodenfeuchtesensor | VCC | 3.3V   |
|                    | GND | GND    |
|                    | AO  | GPIO34 |
| BME280, optional   | VCC | 3.3V   |
|                    | GND | GND    |
|                    | SDA | GPIO21 |
|                    | SCL | GPIO22 |

## 4. Firmware

Den Code aus [`sersor.c++`](sersor.c++) unverändert auf jeden Sensor laden. In der Arduino IDE dazu einen neuen Sketch anlegen, den Inhalt der Datei hineinkopieren und speichern.

Hochladen mit _Sketch → Hochladen_. Danach den seriellen Monitor auf `115200` Baud öffnen. Dort steht die Sensor-ID, zum Beispiel `EaRth Sensor earth-3fa2c1`.

## 5. WLAN einrichten

Das machst du nur einmal pro Sensor. Beim ersten Start kennt er noch kein WLAN und öffnet den Hotspot.

1. Mit dem Handy das WLAN `EaRth-Sensor-xxxxxx` verbinden. Die Endung sind die letzten sechs Zeichen der Sensor-ID.
2. Die Einrichtungsseite öffnet sich von selbst. Falls nicht, im Browser `192.168.4.1` aufrufen.
3. _Configure WiFi_ wählen, dein Heim-WLAN aussuchen und das Passwort eingeben.
4. Das Feld **Server** leer lassen. Der Sensor sucht den Server dann selbst.
5. Speichern. Der Sensor verbindet sich und schickt seine erste Messung.

Der Hotspot bleibt offen, bis das WLAN eingerichtet ist. Danach startet der Sensor nach jedem Einschalten direkt mit dem Messen. Ist das WLAN einmal nicht erreichbar, versucht er es jede Minute erneut, ohne die Einrichtung wieder zu öffnen.

**WLAN wechseln:** im laufenden Betrieb die BOOT-Taste 3 Sekunden gedrückt halten. Der Sensor vergisst WLAN und Server, startet neu und öffnet wieder den Hotspot. BOOT nicht schon beim Einschalten gedrückt halten, sonst startet der ESP32 im Upload-Modus.

## 6. Pflanze anlegen und Sensor verknüpfen

Ab hier alles auf der Website, `http://<IP-des-Rechners>:8080/manage`. Die IP zeigt `hostname -I`.

1. Unter **Connect a sensor → Sensors without a plant** erscheint der neue Sensor, sobald seine erste Messung angekommen ist.
2. Auf **Use** klicken. Das wählt den Sensor im Formular aus.
3. **Name** und optional **Location** eingeben.
4. Kalibrieren, siehe nächster Abschnitt, und **Add plant** klicken.
5. Auf `/overview` erscheint die Pflanze mit ihren Werten.

Eine Pflanze kannst du auch ohne Sensor anlegen und den Sensor später unter **Edit** auswählen. Ein Sensor gehört immer nur zu einer Pflanze.

## 7. Kalibrieren

Jeder kapazitive Sensor liefert etwas andere Rohwerte. Hoher Rohwert bedeutet trockene Erde. Kalibriert wird im Formular unter **Calibration**:

1. Sensor in trockene Erde stecken und am Board die Reset-Taste (EN) drücken. Der Sensor misst nach dem Start sofort, nach ein paar Sekunden zeigt das Formular unter _Current raw value_ die frische Messung. Bei **Raw when dry** auf **Use current** klicken.
2. Erde gießen, wieder Reset drücken, bei **Raw when wet** auf **Use current** klicken.
3. **Save changes** klicken.

Die Prozentwerte rechnet der Server bei jeder Anzeige neu aus. Eine geänderte Kalibrierung gilt also sofort, auch für die letzte Messung. Ohne Kalibrierung gelten 3200 für trocken und 1500 für nass.

## Zustand auf der Übersicht

| Bodenfeuchte                  | Zustand |
| ----------------------------- | ------- |
| 20 % oder weniger             | Too dry |
| zwischen 20 und 90 %          | Healthy |
| 90 % oder mehr                | Too wet |
| keine Messung seit 30 Minuten | Offline |

## Fehlersuche

Im seriellen Monitor siehst du, was der Sensor macht.

| Meldung                                 | Ursache und Lösung                                                                                                                                                                                            |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Kein WLAN, neuer Versuch in einer Minute` | Passwort falsch oder WLAN außer Reichweite. Der Sensor versucht es von selbst weiter. Neu einrichten mit BOOT 3 s halten |
| `Kein EaRth-Server gefunden`            | Server läuft nicht, die Firewall blockt `4210/udp`, oder der Router lässt keine Broadcasts zwischen Geräten durch. Dann im Hotspot unter **Server** die Adresse eintragen, zum Beispiel `192.168.178.42:8080` |
| `-> -1`                                 | Server nicht erreichbar, Firewall für `8080/tcp` prüfen                                                                                                                                                       |
| `-> 400`                                | Die Messung kam kaputt an. Firmware neu hochladen                                                                                                                                                             |
| Sensor taucht nicht auf der Website auf | Seite neu laden. Erscheint er unter einer anderen ID, wurde er mit einem anderen ESP32 verwechselt, die ID steht im seriellen Monitor                                                                         |

Einen Sensor, den du nicht mehr brauchst, entfernst du unter **Sensors without a plant** mit **Forget**. Schickt er wieder eine Messung, taucht er erneut auf.

## Hinweise

- **Gleiche Firmware, eigene ID.** Die ID hängt am Chip. Tauschst du einen ESP32 aus, bekommt der neue eine neue ID. Wähle sie dann unter **Edit** bei der Pflanze aus.
- **plant-01.** Der erste Sensor kommt noch über den alten Weg: `plantScan.py` liest `data.json` und schreibt `res.json`. Das funktioniert weiter wie bisher.
- **Sicherheit.** Es gibt keine Anmeldung. Jeder im selben Netzwerk kann Messungen schicken und Pflanzen bearbeiten. Die Ports nicht ins Internet freigeben.
- **Dateien.** `plants.json` enthält deine Pflanzen und die Kalibrierung und gehört gesichert. `readings.json` enthält nur die letzten Messungen und steht in `.gitignore`.
- **Ungetestet auf Hardware.** Die Gegenstelle auf dem Server ist getestet, der Sketch selbst wurde noch nicht kompiliert und nicht auf einem echten ESP32 ausprobiert. Meldet die Arduino IDE einen Fehler, schick ihn mir.

## API auf einen Blick

| Methode    | Pfad                | Zweck                                                                  |
| ---------- | ------------------- | ---------------------------------------------------------------------- |
| UDP `4210` | `EARTH?`            | Server suchen, Antwort `EARTH <port>`                                  |
| `POST`     | `/api/readings`     | Messung speichern, Antwort enthält `interval` in Sekunden              |
| `GET`      | `/api/sensors`      | Alle Sensoren mit letztem Rohwert und verknüpfter Pflanze              |
| `DELETE`   | `/api/sensors/<id>` | Nicht verknüpften Sensor vergessen                                     |
| `GET`      | `/api/plants`       | Alle Pflanzen mit ihrer letzten Messung                                |
| `GET`      | `/api/plants/<id>`  | Eine Pflanze mit ihrer letzten Messung                                 |
| `POST`     | `/api/plants`       | Pflanze anlegen, `name`, `device_id`, `location`, `raw_dry`, `raw_wet` |
| `PUT`      | `/api/plants/<id>`  | Pflanze ändern                                                         |
| `DELETE`   | `/api/plants/<id>`  | Pflanze löschen                                                        |

Messungen von Hand, ohne Firmware, gehen weiterhin, zum Beispiel zum Testen:

```bash
curl -X POST http://localhost:8080/api/readings -d '{"device_id": "test-01", "soil_moisture_raw": 2400}'
```
