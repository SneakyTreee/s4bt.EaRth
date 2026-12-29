-- EaRth: Datenbankschema fuer MySQL / MariaDB
--
-- Laden (Datenbankname wie DB_DATABASE in der .env):
--   mysql -h <DB_HOST> -u <DB_USERNAME> -p plant < schema.sql
--
-- Die Sensoren schreiben nur in `readings`. Die Website liest `readings`
-- und verwaltet `plants`.

-- Eine Zeile pro Messung. Die Sensoren haben keine Uhr, deshalb setzt die
-- Datenbank den Zeitpunkt selbst.
CREATE TABLE IF NOT EXISTS readings (
    id                BIGINT UNSIGNED   NOT NULL AUTO_INCREMENT,
    device_id         VARCHAR(64)       NOT NULL,              -- z. B. earth-3fa2c1
    soil_moisture_raw SMALLINT UNSIGNED NOT NULL,              -- ADC-Rohwert 0..4095, hoch = trocken
    soil_mv           SMALLINT UNSIGNED NULL,                  -- dieselbe Messung in Millivolt
    temperature       DECIMAL(4,1)      NULL,                  -- Grad C, nur mit BME280
    air_humidity      TINYINT UNSIGNED  NULL,                  -- Prozent, nur mit BME280
    rssi              SMALLINT          NULL,                  -- WLAN-Empfang des Sensors in dBm
    received_at       TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_readings_device_time (device_id, received_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Pflanzen mit ihrem Sensor und der Kalibrierung, wie bisher in plants.json.
CREATE TABLE IF NOT EXISTS plants (
    id         VARCHAR(80)       NOT NULL,                     -- Kurzname fuer die URL, z. B. farny
    name       VARCHAR(80)       NOT NULL,
    device_id  VARCHAR(64)       NULL,                         -- NULL = noch kein Sensor verknuepft
    location   VARCHAR(80)       NOT NULL DEFAULT '',
    raw_dry    SMALLINT UNSIGNED NOT NULL DEFAULT 3200,        -- Rohwert in trockener Erde
    raw_wet    SMALLINT UNSIGNED NOT NULL DEFAULT 1500,        -- Rohwert in nasser Erde
    created_at TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_plants_device (device_id)                    -- ein Sensor gehoert zu einer Pflanze
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Die neueste Messung jedes Sensors, fuer die Uebersicht der Website.
CREATE OR REPLACE VIEW latest_readings AS
SELECT r.*
FROM readings r
JOIN (SELECT MAX(id) AS id FROM readings GROUP BY device_id) newest ON newest.id = r.id;

-- Empfohlen: ein eigener Benutzer fuer die Sensoren, der nur Messungen
-- einfuegen darf. Sein Passwort steht in der Firmware jedes Sensors.
-- Als Administrator ausfuehren, Passwort ersetzen, und die Zugangsdaten
-- in der .env eintragen:
--
--   CREATE USER 'earth_sensor'@'%' IDENTIFIED BY 'hier-ein-passwort';
--   GRANT INSERT ON plant.readings TO 'earth_sensor'@'%';
