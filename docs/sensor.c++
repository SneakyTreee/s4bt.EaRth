/*
  EaRth Sensor-Firmware

  Dieselbe Firmware für jeden Sensor, nichts anpassen.
  - Sensor-ID aus der MAC-Adresse, zum Beispiel earth-3fa2c1
  - Einrichtung nur ein einziges Mal: Hotspot "EaRth-Sensor-xxxxxx"
  - danach misst der Sensor nach jedem Einschalten sofort, ohne Einrichtung
  - findet den EaRth-Server im Netz selbst per UDP-Broadcast
  - schickt den Rohwert, die Kalibrierung passiert auf der Website
  - misst so oft, wie der Server sagt
  - BOOT-Taste im Betrieb 3 s halten: WLAN vergessen und neu einrichten

  Bibliotheken: WiFiManager (tzapu), Adafruit BME280 Library
  Board: ESP32 Dev Module
*/

#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <HTTPClient.h>
#include <Preferences.h>
#include <Wire.h>
#include <WiFiManager.h>
#include <Adafruit_BME280.h>

const int SOIL_PIN = 34;                  // Bodenfeuchtesensor, AO
const int BOOT_PIN = 0;                   // BOOT-Taste auf dem Board
const uint16_t DISCOVERY_PORT = 4210;
const uint32_t RETRY_MS = 60UL * 1000UL;  // Wartezeit, wenn WLAN oder Server fehlen
const uint32_t WIFI_TIMEOUT_MS = 15UL * 1000UL;
const uint32_t RESET_HOLD_MS = 3000;

const wifi_credential_t wifiCredentials[] = {
  {"Earth", "earth1234"},
  {"Earth2", "earth1234"},
  {nullptr, nullptr}
};

Preferences prefs;
Adafruit_BME280 bme;
bool hasBme = false;
char deviceId[16];
char serverUrl[96] = "";
uint32_t intervalMs = 300UL * 1000UL;     // der Server schickt bei jeder Messung den aktuellen Wert

void makeDeviceId() {
  uint64_t mac = ESP.getEfuseMac();
  snprintf(deviceId, sizeof(deviceId), "earth-%02x%02x%02x",
           (uint8_t)(mac >> 24), (uint8_t)(mac >> 32), (uint8_t)(mac >> 40));
}

// BOOT 3 s gedrückt halten: WLAN und Server vergessen, beim Neustart kommt die Einrichtung
void checkResetButton() {
  if (digitalRead(BOOT_PIN) != LOW) return;
  unsigned long start = millis();
  while (digitalRead(BOOT_PIN) == LOW) {
    if (millis() - start >= RESET_HOLD_MS) {
      Serial.println("WLAN und Server vergessen, starte die Einrichtung");
      WiFiManager wm;
      wm.resetSettings();
      prefs.clear();
      delay(500);
      ESP.restart();
    }
    delay(20);
  }
}

// wartet, reagiert dabei aber auf die BOOT-Taste
void waitFor(uint32_t ms) {
  unsigned long start = millis();
  while (millis() - start < ms) {
    checkResetButton();
    delay(50);
  }
}

// Einrichtung per Hotspot, läuft nur, solange der Sensor noch nicht eingerichtet ist
void runSetupPortal() {
  WiFiManager wm;
  String saved = prefs.getString("server", "");
  WiFiManagerParameter serverParam("server", "Server, leer lassen fuer automatisch", saved.c_str(), 64);
  wm.addParameter(&serverParam);
  wm.setConfigPortalTimeout(0);   // offen lassen, bis das WLAN eingerichtet ist

  char apName[32];
  snprintf(apName, sizeof(apName), "EaRth-Sensor-%s", deviceId + 6);
  Serial.printf("Einrichtung: mit dem WLAN %s verbinden\n", apName);

  if (!wm.startConfigPortal(apName)) {
    ESP.restart();
  }

  String entered = serverParam.getValue();
  entered.trim();
  prefs.putString("server", entered);
  prefs.putBool("ready", true);
  Serial.println("Eingerichtet");
}

// verbindet mit dem gespeicherten WLAN, öffnet nie die Einrichtung
bool connectWifi() {
  if (WiFi.status() == WL_CONNECTED) return true;
  Serial.println("Verbinde mit dem WLAN");
  WiFi.mode(WIFI_STA);
  WiFi.begin();
  unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < WIFI_TIMEOUT_MS) {
    checkResetButton();
    delay(100);
  }
  return WiFi.status() == WL_CONNECTED;
}

// Server-Adresse aus der Einrichtung, sonst per Broadcast suchen
bool findServer() {
  String manual = prefs.getString("server", "");
  if (manual.length() > 0) {
    if (!manual.startsWith("http://")) manual = "http://" + manual;
    if (manual.endsWith("/")) manual.remove(manual.length() - 1);
    if (manual.substring(7).indexOf(':') < 0) manual += ":8080";
    snprintf(serverUrl, sizeof(serverUrl), "%s/api/readings", manual.c_str());
    return true;
  }

  WiFiUDP udp;
  if (!udp.begin(DISCOVERY_PORT)) return false;
  for (int attempt = 0; attempt < 3; attempt++) {
    udp.beginPacket(IPAddress(255, 255, 255, 255), DISCOVERY_PORT);
    udp.print("EARTH?");
    udp.endPacket();

    unsigned long start = millis();
    while (millis() - start < 1500) {
      if (udp.parsePacket() > 0) {
        char reply[32] = {0};
        udp.read(reply, sizeof(reply) - 1);
        if (strncmp(reply, "EARTH ", 6) == 0) {
          int port = atoi(reply + 6);
          snprintf(serverUrl, sizeof(serverUrl), "http://%s:%d/api/readings",
                   udp.remoteIP().toString().c_str(), port);
          udp.stop();
          Serial.printf("Server gefunden: %s\n", serverUrl);
          return true;
        }
      }
      delay(10);
    }
  }
  udp.stop();
  return false;
}

int readSoilRaw() {
  long sum = 0;
  for (int i = 0; i < 16; i++) {
    sum += analogRead(SOIL_PIN);
    delay(10);
  }
  return sum / 16;
}

bool sendReading() {
  char body[192];
  int len = snprintf(body, sizeof(body), "{\"device_id\":\"%s\",\"soil_moisture_raw\":%d",
                     deviceId, readSoilRaw());
  if (hasBme) {
    float temperature = bme.readTemperature();
    float humidity = bme.readHumidity();
    if (!isnan(temperature)) len += snprintf(body + len, sizeof(body) - len, ",\"temperature\":%.1f", temperature);
    if (!isnan(humidity)) len += snprintf(body + len, sizeof(body) - len, ",\"air_humidity\":%.0f", humidity);
  }
  snprintf(body + len, sizeof(body) - len, "}");

  HTTPClient http;
  http.setTimeout(5000);
  if (!http.begin(serverUrl)) return false;
  http.addHeader("Content-Type", "application/json");
  int status = http.POST((uint8_t*)body, strlen(body));
  Serial.printf("%s -> %d\n", body, status);

  if (status == 201) {
    // Antwort: {"ok": true, "interval": 300}
    String answer = http.getString();
    int at = answer.indexOf("\"interval\":");
    if (at >= 0) {
      long seconds = answer.substring(at + 11).toInt();
      if (seconds < 60) seconds = 60;
      if (seconds > 3600) seconds = 3600;
      intervalMs = seconds * 1000UL;
    }
  }
  http.end();
  return status == 201;
}

// läuft einmal pro Einschalten
void setup() {
  Serial.begin(115200);
  delay(100);
  makeDeviceId();
  Serial.printf("\nEaRth Sensor %s\n", deviceId);

  pinMode(BOOT_PIN, INPUT_PULLUP);
  analogReadResolution(12);
  prefs.begin("earth", false);

  Wire.begin();
  hasBme = bme.begin(0x76) || bme.begin(0x77);

  if (!prefs.getBool("ready", false)) {
    runSetupPortal();
  }
}

// misst, schickt und wartet, immer wieder
void loop() {
  bool sent = false;

  if (connectWifi()) {
    sent = (serverUrl[0] != '\0' || findServer()) && sendReading();
    if (!sent) {
      // Server neu gestartet oder umgezogen: neu suchen und noch einmal senden
      serverUrl[0] = '\0';
      sent = findServer() && sendReading();
    }
    if (!sent) Serial.println("Kein EaRth-Server gefunden");
  } else {
    Serial.println("Kein WLAN, neuer Versuch in einer Minute");
  }

  waitFor(sent ? intervalMs : RETRY_MS);
}
