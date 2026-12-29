/*
  EaRth Sensor-Firmware fuer den ESP32-C3

  Ablauf: aufwachen -> Bodenfeuchte messen -> per WLAN in die Datenbank
  schreiben (Tabelle readings, siehe schema.sql) -> alles abschalten ->
  Deep Sleep bis zur naechsten Messung (SLEEP_MINUTES).

  Zugangsdaten: stehen in secrets.h. Die Datei wird aus der .env des
  Projekts erzeugt:   python3 ESP32/make_secrets.py

  Board:  ESP32C3 Dev Module, "USB CDC On Boot: Enabled"
  Bibliotheken: keine zusaetzlichen

  Neu flashen: Im Deep Sleep ist der USB-Anschluss aus. Reset-Taste druecken,
  danach bleibt der Sensor 10 Sekunden wach (Upload-Fenster). Alternativ BOOT
  gedrueckt halten und dabei Reset druecken.
*/
#include <Arduino.h>
#include <WiFi.h>
#include <driver/gpio.h>
#include <esp_sleep.h>

#include "mysql_client.h"
#include "secrets.h"

// ------------------------------------------------------------ Einstellungen
const int PIN_SENSOR = 4;  // Signal des Bodenfeuchtesensors (AO)

// Versorgung des Sensors ueber einen GPIO statt ueber den 3,3-V-Pin: dann
// bekommt er nur waehrend der Messung Strom. Dazu Sensor-VCC an diesen Pin
// stecken (zum Beispiel 5) und die Nummer hier eintragen. -1 = Sensor haengt
// dauerhaft an 3,3 V und verbraucht auch im Schlaf Strom.
const int PIN_SENSOR_POWER = -1;

// Abstand zwischen zwei Messungen. Zum Testen kleiner stellen, z. B. 1.
const uint32_t SLEEP_MINUTES = 60;
const uint32_t RETRY_MINUTES = 5;        // nach einem Fehler frueher wieder versuchen ...
const uint8_t MAX_FAST_RETRIES = 3;      // ... aber hoechstens so oft hintereinander
const uint32_t WIFI_TIMEOUT_MS = 20000;
// Kleine ESP32-C3-Boards kommen mit voller Sendeleistung oft nicht ins WLAN
// (Anmeldung bricht ab). Mit reduzierter Leistung klappt es zuverlaessig.
const wifi_power_t WIFI_TX_POWER = WIFI_POWER_8_5dBm;
const uint32_t SENSOR_SETTLE_MS = 500;   // Sensor braucht nach dem Einschalten kurz
const uint32_t UPLOAD_WINDOW_MS = 10000; // Wachzeit nach Reset, zum Flashen

// ------------------------------------- ueberlebt den Deep Sleep (RTC-Speicher)
RTC_DATA_ATTR uint32_t wakeCount = 0;
RTC_DATA_ATTR uint8_t failsInARow = 0;

char deviceId[16];

struct Reading {
  int raw;  // 12-Bit-Rohwert, damit rechnet die Website
  int mv;   // dieselbe Messung in Millivolt
};

// ------------------------------------------------------------------ Sensor
Reading readSensor() {
  if (PIN_SENSOR_POWER >= 0) {
    pinMode(PIN_SENSOR_POWER, OUTPUT);
    digitalWrite(PIN_SENSOR_POWER, HIGH);
    delay(SENSOR_SETTLE_MS);
  }
  analogReadResolution(12);
  analogSetPinAttenuation(PIN_SENSOR, ADC_11db);

  long raw = 0, mv = 0;
  for (int i = 0; i < 64; i++) {
    raw += analogRead(PIN_SENSOR);
    mv += analogReadMilliVolts(PIN_SENSOR);
    delay(1);
  }
  if (PIN_SENSOR_POWER >= 0) digitalWrite(PIN_SENSOR_POWER, LOW);
  return {(int)(raw / 64), (int)(mv / 64)};
}

// --------------------------------------------------------- WLAN und Datenbank
// Dieselbe ID wie bei den anderen EaRth-Sensoren: earth-<letzte 3 MAC-Bytes>
void makeDeviceId() {
  uint64_t mac = ESP.getEfuseMac();
  snprintf(deviceId, sizeof(deviceId), "earth-%02x%02x%02x",
           (uint8_t)(mac >> 24), (uint8_t)(mac >> 32), (uint8_t)(mac >> 40));
}

bool connectWifi() {
  WiFi.persistent(false);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  WiFi.setTxPower(WIFI_TX_POWER);
  uint32_t start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < WIFI_TIMEOUT_MS) delay(50);
  return WiFi.status() == WL_CONNECTED;
}

bool writeToDatabase(const Reading& reading) {
  WiFiClient tcp;
  tcp.setTimeout(8000);
  earth::MySqlClient db(tcp);
  if (!db.connect(DB_HOST, DB_PORT, DB_USERNAME, DB_PASSWORD, DB_DATABASE)) {
    Serial.printf("Datenbank: %s\n", db.error());
    return false;
  }
  char sql[200];
  snprintf(sql, sizeof(sql),
           "INSERT INTO readings (device_id, soil_moisture_raw, soil_mv, rssi) "
           "VALUES ('%s', %d, %d, %d)",
           deviceId, reading.raw, reading.mv, (int)WiFi.RSSI());
  bool ok = db.execute(sql);
  if (!ok) Serial.printf("Datenbank: %s\n", db.error());
  db.close();
  return ok;
}

// ------------------------------------------------------------------- Schlaf
// Trennt einen Pin komplett ab: kein Ausgang, kein Eingang, keine Pull-Widerstaende.
void pinOff(int pin) {
  if (pin < 0) return;
  gpio_config_t off = {};
  off.pin_bit_mask = 1ULL << pin;
  off.mode = GPIO_MODE_DISABLE;
  off.pull_up_en = GPIO_PULLUP_DISABLE;
  off.pull_down_en = GPIO_PULLDOWN_DISABLE;
  off.intr_type = GPIO_INTR_DISABLE;
  gpio_config(&off);
}

void sleepFor(uint32_t minutes) {
  Serial.printf("Schlafe %u Minuten\n", (unsigned)minutes);
  Serial.flush();

  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);
  pinOff(PIN_SENSOR);
  pinOff(PIN_SENSOR_POWER);

  esp_sleep_enable_timer_wakeup((uint64_t)minutes * 60ULL * 1000000ULL);
  esp_deep_sleep_start();
}

// --------------------------------------------------------------------- Ablauf
// Laeuft bei jedem Aufwachen einmal komplett durch und endet im Deep Sleep.
void setup() {
  bool fromSleep = esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_TIMER;
  Serial.begin(115200);
  makeDeviceId();
  wakeCount++;

  // Erst messen, dann das WLAN einschalten: der Funk stoert die Messung.
  Reading reading = readSensor();
  Serial.printf("\nEaRth Sensor %s, Messung %u: Rohwert %d, %d mV\n",
                deviceId, (unsigned)wakeCount, reading.raw, reading.mv);

  const char* error = nullptr;
  if (!connectWifi()) error = "Kein WLAN";
  else if (!writeToDatabase(reading)) error = "DB-Fehler";
  Serial.println(error ? error : "In die Datenbank geschrieben");

  // Nach einem Fehler frueher wieder versuchen, aber nicht endlos: sonst
  // leert ein ausgeschalteter Server die Batterie.
  uint32_t minutes = SLEEP_MINUTES;
  if (error && failsInARow < MAX_FAST_RETRIES) {
    failsInARow++;
    if (RETRY_MINUTES < minutes) minutes = RETRY_MINUTES;
  } else if (!error) {
    failsInARow = 0;
  }

  if (!fromSleep) {
    Serial.println("Upload-Fenster: 10 Sekunden wach");
    delay(UPLOAD_WINDOW_MS);
  }
  sleepFor(minutes);
}

void loop() {}
