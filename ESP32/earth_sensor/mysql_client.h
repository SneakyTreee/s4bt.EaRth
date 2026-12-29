// Kleiner MySQL/MariaDB-Client fuer den EaRth-Sensor.
// Kann genau das, was der Sensor braucht: anmelden (mysql_native_password)
// und einen SQL-Befehl ohne Ergebnistabelle ausfuehren (INSERT).
// Keine Bibliothek noetig, laeuft ueber jeden Arduino-Client (WiFiClient).
#pragma once

#ifdef ARDUINO
#include <Arduino.h>
#include <Client.h>
#endif
#include <stdint.h>
#include <stdio.h>
#include <string.h>

namespace earth {

// SHA-1 ueber eine kurze Nachricht (hoechstens 183 Bytes).
inline void sha1(const uint8_t* msg, size_t len, uint8_t out[20]) {
  uint32_t h[5] = {0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0};
  uint8_t buf[256];
  size_t total = ((len + 8) / 64 + 1) * 64;
  memset(buf, 0, total);
  memcpy(buf, msg, len);
  buf[len] = 0x80;
  uint64_t bits = (uint64_t)len * 8;
  for (int i = 0; i < 8; i++) buf[total - 1 - i] = (uint8_t)(bits >> (8 * i));

  auto rol = [](uint32_t v, int n) { return (v << n) | (v >> (32 - n)); };
  for (size_t off = 0; off < total; off += 64) {
    uint32_t w[80];
    for (int i = 0; i < 16; i++) {
      const uint8_t* p = buf + off + i * 4;
      w[i] = ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) | ((uint32_t)p[2] << 8) | p[3];
    }
    for (int i = 16; i < 80; i++) w[i] = rol(w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16], 1);

    uint32_t a = h[0], b = h[1], c = h[2], d = h[3], e = h[4];
    for (int i = 0; i < 80; i++) {
      uint32_t f, k;
      if (i < 20) { f = (b & c) | (~b & d); k = 0x5A827999; }
      else if (i < 40) { f = b ^ c ^ d; k = 0x6ED9EBA1; }
      else if (i < 60) { f = (b & c) | (b & d) | (c & d); k = 0x8F1BBCDC; }
      else { f = b ^ c ^ d; k = 0xCA62C1D6; }
      uint32_t t = rol(a, 5) + f + e + k + w[i];
      e = d; d = c; c = rol(b, 30); b = a; a = t;
    }
    h[0] += a; h[1] += b; h[2] += c; h[3] += d; h[4] += e;
  }
  for (int i = 0; i < 5; i++) {
    out[i * 4] = (uint8_t)(h[i] >> 24);
    out[i * 4 + 1] = (uint8_t)(h[i] >> 16);
    out[i * 4 + 2] = (uint8_t)(h[i] >> 8);
    out[i * 4 + 3] = (uint8_t)h[i];
  }
}

class MySqlClient {
 public:
  explicit MySqlClient(Client& client) : c_(client) { err_[0] = '\0'; }

  // Verbindet und meldet sich an. Bei false steht der Grund in error().
  bool connect(const char* host, uint16_t port, const char* user,
               const char* password, const char* database) {
    if (strlen(user) > 64 || strlen(database) > 64 || strlen(password) > 128) {
      return fail("Benutzer, Passwort oder Datenbankname zu lang");
    }
    if (!c_.connect(host, port)) return fail("Server nicht erreichbar");

    // Begruessung des Servers: enthaelt den Zufallswert fuer die Anmeldung
    int n = readPacket();
    if (n < 0) return fail("Keine Antwort vom Server");
    if (pkt_[0] == 0xFF) return failFromServer(n);
    if (pkt_[0] != 10) return fail("Unbekanntes Protokoll");

    uint8_t salt[20];
    int p = 1;
    while (p < n && pkt_[p]) p++;  // Versionstext
    p += 1 + 4;                    // Ende des Textes, Verbindungsnummer
    if (p + 8 + 1 + 2 + 1 + 2 + 2 + 1 + 10 + 12 > n) return fail("Begruessung zu kurz");
    memcpy(salt, pkt_ + p, 8);
    p += 8 + 1 + 2 + 1 + 2 + 2 + 1 + 10;
    memcpy(salt + 8, pkt_ + p, 12);

    // Antwort: Faehigkeiten, Benutzer, Passwort-Pruefwert, Datenbank
    uint8_t out[256];
    int o = 0;
    const uint32_t caps = 0x00000001    // lange Passwoerter
                          | 0x00000008  // Datenbank gleich mit angeben
                          | 0x00000200  // Protokoll 4.1
                          | 0x00008000  // sichere Anmeldung
                          | 0x00080000; // Anmeldeverfahren mitschicken
    out[o++] = caps & 0xFF; out[o++] = (caps >> 8) & 0xFF;
    out[o++] = (caps >> 16) & 0xFF; out[o++] = (caps >> 24) & 0xFF;
    out[o++] = 0xFF; out[o++] = 0xFF; out[o++] = 0xFF; out[o++] = 0x00;  // max. Paketgroesse
    out[o++] = 45;                                                       // utf8mb4
    memset(out + o, 0, 23); o += 23;
    o += copyString(out + o, user);
    if (password[0]) {
      out[o++] = 20;
      scramble(password, salt, out + o);
      o += 20;
    } else {
      out[o++] = 0;
    }
    o += copyString(out + o, database);
    o += copyString(out + o, "mysql_native_password");
    if (!writePacket(out, o)) return fail("Senden fehlgeschlagen");

    n = readPacket();
    if (n < 0) return fail("Keine Antwort auf die Anmeldung");

    // Der Server kann ein anderes Anmeldeverfahren verlangen
    if (pkt_[0] == 0xFE) {
      const char* plugin = (const char*)pkt_ + 1;
      size_t nameLen = strnlen(plugin, n - 1);
      if (n < 2 || strcmp(plugin, "mysql_native_password") != 0 || (int)(1 + nameLen + 1 + 20) > n) {
        snprintf(err_, sizeof(err_), "Anmeldeverfahren %.40s wird nicht unterstuetzt",
                 n < 2 ? "(alt)" : plugin);
        c_.stop();
        return false;
      }
      memcpy(salt, pkt_ + 1 + nameLen + 1, 20);
      uint8_t token[20];
      int tokenLen = 0;
      if (password[0]) {
        scramble(password, salt, token);
        tokenLen = 20;
      }
      if (!writePacket(token, tokenLen)) return fail("Senden fehlgeschlagen");
      n = readPacket();
      if (n < 0) return fail("Keine Antwort auf die Anmeldung");
    }

    if (pkt_[0] == 0x00) return true;
    if (pkt_[0] == 0xFF) return failFromServer(n);
    return fail("Anmeldeverfahren des Benutzers wird nicht unterstuetzt");
  }

  // Fuehrt einen Befehl ohne Ergebnistabelle aus (INSERT, UPDATE ...).
  bool execute(const char* sql) {
    size_t len = strlen(sql);
    uint8_t out[400];
    if (len + 1 > sizeof(out)) {
      snprintf(err_, sizeof(err_), "SQL-Befehl zu lang");
      return false;
    }
    out[0] = 0x03;  // COM_QUERY
    memcpy(out + 1, sql, len);
    seq_ = 0;
    if (!writePacket(out, len + 1)) return fail("Senden fehlgeschlagen");
    int n = readPacket();
    if (n < 0) return fail("Keine Antwort auf den Befehl");
    if (pkt_[0] == 0x00) return true;
    if (pkt_[0] == 0xFF) {
      serverError(n);
      return false;
    }
    snprintf(err_, sizeof(err_), "Unerwartete Antwort auf den Befehl");
    return false;
  }

  void close() {
    if (c_.connected()) {
      const uint8_t quit = 0x01;  // COM_QUIT
      seq_ = 0;
      writePacket(&quit, 1);
    }
    c_.stop();
  }

  const char* error() const { return err_; }

 private:
  static const uint32_t kTimeoutMs = 8000;

  Client& c_;
  uint8_t seq_ = 0;
  char err_[112];
  uint8_t pkt_[512];

  static int copyString(uint8_t* dst, const char* s) {
    size_t len = strlen(s) + 1;
    memcpy(dst, s, len);
    return (int)len;
  }

  // SHA1(passwort) XOR SHA1(zufallswert + SHA1(SHA1(passwort)))
  static void scramble(const char* password, const uint8_t salt[20], uint8_t out[20]) {
    uint8_t h1[20], h2[20], h3[20], buf[40];
    sha1((const uint8_t*)password, strlen(password), h1);
    sha1(h1, 20, h2);
    memcpy(buf, salt, 20);
    memcpy(buf + 20, h2, 20);
    sha1(buf, 40, h3);
    for (int i = 0; i < 20; i++) out[i] = h1[i] ^ h3[i];
  }

  bool fail(const char* message) {
    snprintf(err_, sizeof(err_), "%s", message);
    c_.stop();
    return false;
  }

  // Fehlerpaket des Servers: 0xFF, Nummer (2 Bytes), "#" + 5 Zeichen, Text
  void serverError(int n) {
    int code = n >= 3 ? (pkt_[1] | (pkt_[2] << 8)) : 0;
    int text = (n > 9 && pkt_[3] == '#') ? 9 : 3;
    int len = n > text ? n - text : 0;
    snprintf(err_, sizeof(err_), "Server %d: %.*s", code, len, (const char*)pkt_ + text);
  }

  bool failFromServer(int n) {
    serverError(n);
    c_.stop();
    return false;
  }

  bool readExact(uint8_t* dst, size_t n) {
    uint32_t start = millis();
    while (n > 0) {
      if (c_.available() > 0) {
        int got = dst ? c_.read(dst, n) : c_.read();
        if (got < 0) return false;
        if (!dst) got = 1;
        if (dst) dst += got;
        n -= got;
        continue;
      }
      if (!c_.connected()) return false;
      if (millis() - start > kTimeoutMs) return false;
      delay(1);
    }
    return true;
  }

  // Liest ein Paket nach pkt_. Liefert die Laenge der Nutzdaten oder -1.
  // Was nicht in pkt_ passt, wird gelesen und verworfen.
  int readPacket() {
    uint8_t head[4];
    if (!readExact(head, 4)) return -1;
    size_t len = head[0] | (head[1] << 8) | ((size_t)head[2] << 16);
    seq_ = head[3] + 1;
    size_t keep = len < sizeof(pkt_) - 1 ? len : sizeof(pkt_) - 1;
    if (len == 0) return -1;
    if (!readExact(pkt_, keep)) return -1;
    if (len > keep && !readExact(nullptr, len - keep)) return -1;
    pkt_[keep] = 0;
    return (int)keep;
  }

  bool writePacket(const uint8_t* payload, size_t len) {
    uint8_t frame[4 + 400];
    if (len > sizeof(frame) - 4) return false;
    frame[0] = len & 0xFF;
    frame[1] = (len >> 8) & 0xFF;
    frame[2] = (len >> 16) & 0xFF;
    frame[3] = seq_++;
    if (len) memcpy(frame + 4, payload, len);
    return c_.write(frame, len + 4) == len + 4;
  }
};

}  // namespace earth
