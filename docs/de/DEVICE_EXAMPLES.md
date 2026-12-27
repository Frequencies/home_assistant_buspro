# HDL Buspro Gerätekonfigurationsbeispiele
[🇧🇾 Беларуская](../be/DEVICE_EXAMPLES.md) | 🇩🇪 Deutsch | [🇬🇧 English](../en/DEVICE_EXAMPLES.md) | [🇪🇸 Español](../es/DEVICE_EXAMPLES.md) | [🇫🇷 Français](../fr/DEVICE_EXAMPLES.md) | [🇮🇹 Italiano](../it/DEVICE_EXAMPLES.md) | [🇳🇱 Nederlands](../nl/DEVICE_EXAMPLES.md) | [🇳🇴 Norsk](../no/DEVICE_EXAMPLES.md) | [🇷🇺 Русский](../ru/DEVICE_EXAMPLES.md) | [🇺🇦 Українська](../uk/DEVICE_EXAMPLES.md)

---

Diese Anleitung enthält UI- und YAML-Beispiele für jeden Gerätetyp der HDL
Buspro-Integration.

**Inhaltsverzeichnis:**
- [Konfigurationsformate](#configuration-formats)
- [Befehlsbestätigung](#command-confirmation)
- [Relaisgeräte](#relay-devices)
- [Dimmergeräte](#dimmer-devices)
- [Jalousie- und Rollladengeräte](#cover-devices)
- [Lüftergeräte](#fan-devices)
- [Klimageräte](#climate-devices)
- [Sensorgeräte](#sensor-devices)
- [Binäre Sensorgeräte](#binary-sensor-devices)
- [Komplexes Beispiel mit mehreren Geräten](#complex-multi-device-example)
- [Tipps & Best Practices](#tips--best-practices)

---

<a id="configuration-formats"></a>

## Konfigurationsformate

Fügen Sie zuerst das Gateway in der UI hinzu (**Einstellungen > Geräte & Dienste >
Integration hinzufügen > HDL Buspro**). Danach lassen sich Geräte auf drei Arten
hinzufügen:

- **UI** — **Konfigurieren > Gerät hinzufügen**. Empfohlen für neue Geräte.
- **Gerätezentriertes YAML** — ein Eintrag unter `buspro: devices:` mit
  `device_type` und `channels`. Er wird genauso eingerichtet wie ein in der UI
  hinzugefügtes Gerät, mit denselben Entitäts-IDs. Siehe
  [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
- **Plattform-YAML** (Legacy) — Einträge `light:`, `switch:`, `sensor:` … mit
  `platform: buspro`, eine Entität pro Eintrag. Wird für die Optionen der
  [Befehlsbestätigung](#command-confirmation) benötigt.

Ein Kanal mit leerem Namen (UI) oder ein Kanal, der fehlt oder
`enabled: false` hat (gerätezentriertes YAML), wird als deaktivierte Entität
erstellt.

Die Entitäts-IDs von UI- und gerätezentrierten Geräten lauten
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`, zum Beispiel
`switch.hdl_buspro_relay_1_10_1`. Sie können sie in Home Assistant umbenennen
oder in YAML pro Kanal `object_id` setzen.

---

<a id="command-confirmation"></a>

## Befehlsbestätigung

Mit aktivierter Bestätigung wartet eine Aktion, bis das Gerät auf den Befehl
antwortet. Kommt innerhalb von `confirmation_timeout` keine Antwort, wird der
Befehl erneut gesendet, bis zu `confirmation_retries` weitere Male. Danach
schlägt die Aktion mit einem Fehler fehl, und die Entität kehrt zum letzten vom
Gerät gemeldeten Zustand zurück. Ohne Bestätigung (Standard) wird ein Befehl
einmal gesendet, und Home Assistant zeigt den neuen Zustand sofort an. Was als
Antwort gilt, steht in der [README](../../README.md#command-confirmation).

Die Optionen sind für Plattform-YAML-Geräte vom Typ `light`, `switch`, `cover`,
`fan` und `climate` verfügbar.

### Für ein kritisches Relais

```yaml
# configuration.yaml
switch:
  - platform: buspro
    devices:
      "1.10.1":
        name: "Emergency Stop Relay"
        enable_confirmation: true
        confirmation_timeout: 5.0
        confirmation_retries: 3
```

### Für mehrere kritische Geräte

```yaml
# configuration.yaml
light:
  - platform: buspro
    devices:
      # Kritisch - auf die Bestätigung des Dimmers warten
      "1.5.1":
        name: "Main Ceiling Light"
        enable_confirmation: true

      # Unkritisch - Standard, keine Bestätigung
      "1.5.2":
        name: "Ambient Light"

cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Bedroom Curtains"
        enable_confirmation: true
        confirmation_timeout: 10.0  # Länger für mechanische Geräte
        confirmation_retries: 2

climate:
  - platform: buspro
    devices:
      - address: "3.1"
        name: "Living Room AC"
        type: ac
        enable_confirmation: true
        confirmation_timeout: 5.0
        confirmation_retries: 3
```

### Konfigurationsparameter

| Parameter | Typ | Standard | Bereich | Zweck |
|-----------|------|---------|-------|---------|
| `enable_confirmation` | boolean | `false` | `true`/`false` | Bestätigung aktivieren/deaktivieren |
| `confirmation_timeout` | float | `5.0` | 0.1-60 Sekunden | Wartezeit für jede Antwort |
| `confirmation_retries` | integer | `3` | 0-10 | Zusätzliche Versuche nach dem ersten |

### Empfehlungen nach Gerätetyp

| Gerätetyp | Timeout | Wiederholungen | Hinweise |
|------------|---------|---------|-------|
| Relais/Schalter | 5.0s | 3 | Schnelles elektronisches Gerät |
| Licht/Dimmer | 5.0s | 3 | Schnelles elektronisches Gerät |
| Lüfter | 5.0s | 3 | Schnelles elektronisches Gerät |
| Jalousie/Vorhang | 10.0s | 2 | Mechanisches Gerät, langsamer |
| Klimaanlage | 5.0s | 3 | Elektronisches Gerät |
| Fußbodenheizung | 5.0s | 3 | Liest vor jeder Änderung den Status |

---

<a id="relay-devices"></a>

## Relaisgeräte

Relaiskanäle sind Ein/Aus-Ausgänge für Beleuchtung, Lüfter und andere Lasten.
Jeder Kanal wird zu einer `switch`-Entität.

**Unterstützte Modelle:**
- `HDL-MR0410.431` - 4 Relaiskanäle
- `HDL-MR0810.432` - 8 Relaiskanäle
- `HDL-MR1210.433` - 12 Relaiskanäle
- `HDL-MR1610.433` - 16 Relaiskanäle
- HDL-Relaisvarianten für hohe Leistung und hohe Ströme (MR0416, MR0816, MR1216, MR1616, MR0420C usw.)

### Beispiel für die UI-Konfiguration

**Schritte:**
1. **Einstellungen > Geräte & Dienste > HDL Buspro > Konfigurieren** öffnen
2. **Gerät hinzufügen** wählen
3. Gerätetyp: **Relais**
4. Name: "Living Room Lights", Buspro-Adresse: `1.10`,
   Modell: **HDL-MR0410.431**
5. Kanäle benennen:
   - Kanal 1: "Ceiling Light"
   - Kanal 2: "Table Lamp"
   - Kanal 3: "Wall Sconce"
   - Kanal 4: leer lassen (deaktiviert)
6. **Absenden** wählen

**Ergebnis:**
- `switch.hdl_buspro_relay_1_10_1` ("Ceiling Light")
- `switch.hdl_buspro_relay_1_10_2` ("Table Lamp")
- `switch.hdl_buspro_relay_1_10_3` ("Wall Sconce")
- `switch.hdl_buspro_relay_1_10_4` (deaktiviert)

### Beispiel für die YAML-Konfiguration

**Gerätezentriert:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "1.10"
      name: "Living Room Lights"
      model: "HDL-MR0410.431"
      device_type: "relay"
      channels:
        - number: 1
          name: "Ceiling Light"
        - number: 2
          name: "Table Lamp"
        - number: 3
          name: "Wall Sconce"
          object_id: "wall_sconce"   # switch.wall_sconce
      # Kanal 4 ist nicht aufgeführt und daher deaktiviert
```

**Plattform-YAML:**

```yaml
# configuration.yaml
switch:
  - platform: buspro
    devices:
      "1.10.1":
        name: "Living Room Ceiling Light"
        object_id: "ceiling_light"
      "1.10.2":
        name: "Living Room Table Lamp"
        object_id: "table_lamp"
      "1.10.3":
        name: "Living Room Wall Sconce"
        object_id: "wall_sconce"
```

**Plattform-YAML mit Bestätigung:**

```yaml
# configuration.yaml
switch:
  - platform: buspro
    devices:
      # Kritisches Gerät - Bestätigung aktivieren
      "1.10.1":
        name: "Living Room Ceiling Light"
        object_id: "ceiling_light"
        enable_confirmation: true

      # Unkritisch - Standard, keine Bestätigung
      "1.10.2":
        name: "Living Room Table Lamp"
        object_id: "table_lamp"

      # Längerer Timeout für einen unzuverlässigen Bus
      "1.10.3":
        name: "Living Room Wall Sconce"
        object_id: "wall_sconce"
        enable_confirmation: true
        confirmation_timeout: 10.0
        confirmation_retries: 5
```

---

<a id="dimmer-devices"></a>

## Dimmergeräte

Dimmerkanäle stellen eine Helligkeit von 0-100 % ein. Jeder Kanal wird zu einer
`light`-Entität.

**Unterstützte Modelle:**
- `HDL-MD0206.432` - 2 Dimmerkanäle
- `HDL-MD0403.432` - 4 Dimmerkanäle
- `HDL-MD0602.432` - 6 Dimmerkanäle
- HDL-Phasenabschnittdimmer (MDT0203, MDT04015, MDT06015 usw.)
- `HDL-MDLED0605.432` - 6 Dimmerkanäle mit Diagnose und Kanaleinstellungen
- `HDL-MHIOU.432`, `HDL-MHIOU-II.432` - gemischte Module: Kanäle 1-2 sind Dimmer
  (`light`), Kanäle 3-12 Relais (`switch`); Gerätetyp
  **Gemischtes Dimmer-/Relais-Modul**

### Beispiel für die UI-Konfiguration

**Schritte:**
1. **Einstellungen > Geräte & Dienste > HDL Buspro > Konfigurieren** öffnen
2. **Gerät hinzufügen** wählen
3. Gerätetyp: **Dimmer**
4. Name: "Bedroom Dimmers", Buspro-Adresse: `1.5`,
   Modell: **HDL-MD0602.432**
5. Kanäle benennen:
   - Kanal 1: "Main Light"
   - Kanal 2: "Bedside Left"
   - Kanal 3: "Bedside Right"
   - Kanäle 4-6: leer lassen (deaktiviert)
6. **Absenden** wählen

**Ergebnis:**
- `light.hdl_buspro_dimmer_1_5_1` ("Main Light")
- `light.hdl_buspro_dimmer_1_5_2` ("Bedside Left")
- `light.hdl_buspro_dimmer_1_5_3` ("Bedside Right")
- `light.hdl_buspro_dimmer_1_5_4` bis `_6` (deaktiviert)

### Beispiel für die YAML-Konfiguration

**Gerätezentriert:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "1.5"
      name: "Bedroom Dimmers"
      model: "HDL-MD0602.432"
      device_type: "dimmer"
      channels:
        - number: 1
          name: "Main Light"
          object_id: "hdl_dimmer_main"
        - number: 2
          name: "Bedside Left"
          object_id: "hdl_dimmer_left"
        - number: 3
          name: "Bedside Right"
          object_id: "hdl_dimmer_right"
        - number: 4
          name: "Spare"
          enabled: false        # deaktiviert, obwohl er einen Namen hat
```

**Plattform-YAML:**

```yaml
# configuration.yaml
light:
  - platform: buspro
    running_time: 1           # Standard-Übergangszeit, Sekunden
    devices:
      "1.5.1":
        name: "Bedroom Main Light"
      "1.5.2":
        name: "Bedroom Bedside Left"
      "1.5.3":
        name: "Bedroom Bedside Right"
        running_time: 0
```

<a id="colour-lights"></a>

### Farblichter (RGB / RGBW)

Fassen Sie drei (RGB) oder vier (RGBW) Kanäle eines Dimmers zusammen, die einen
farbigen LED-Streifen ansteuern. Die Gruppe wird zu einem `light` mit
Farbwähler; ihre Kanäle haben kein eigenes Licht mehr.

**UI:** Füllen Sie im Kanalschritt des Dimmers **Farbgruppen (RGB / RGBW)** mit
den Kanälen in der Reihenfolge Rot, Grün, Blau (und Weiß) aus. Für ein
`HDL-MDLED0605.432` an `1.40` mit einem RGBW-Streifen an den Kanälen 1-4:

- Farbgruppen: `1, 2, 3, 4`

**Ergebnis:**
- `light.hdl_buspro_color_light_1_40_1_2_3_4` ("Kitchen RGBW", RGBW-Farbe)
- `light.hdl_buspro_dimmer_1_40_5` und `_6` (normale Dimmerkanäle)

Mehrere Gruppen werden mit `;` getrennt, z. B. `1, 2, 3; 4, 5, 6` für zwei
RGB-Streifen.

**Gerätezentriert:**

```yaml
buspro:
  devices:
    - address: "1.40"
      name: "Kitchen"
      model: "HDL-MDLED0605.432"
      device_type: "dimmer"
      color_groups:
        - channels: [1, 2, 3, 4]   # Rot, Grün, Blau, Weiß
          name: "Under cabinet"
```

Eine ungültige Gruppe (falsche Größe, unbekannter oder doppelt verwendeter
Kanal) wird mit einer Warnung im Log übersprungen.

---

<a id="cover-devices"></a>

## Jalousie- und Rollladengeräte

Jalousiekanäle steuern motorisierte Vorhänge, Jalousien und Rollläden (öffnen,
schließen, stoppen; keine Position).

**Unterstützte Modelle:**
- `HDL-MW02.431` - 2 Vorhang-/Jalousiekanäle
- `HDL-MWM45.431` - Vorhang-/Jalousieausgänge (Anzahl der Kanäle eingeben)

### Beispiel für die UI-Konfiguration

**Schritte:**
1. **Einstellungen > Geräte & Dienste > HDL Buspro > Konfigurieren** öffnen
2. **Gerät hinzufügen** wählen
3. Gerätetyp: **Jalousie-/Rollladensteuerung**
4. Name: "Living Room Blinds", Buspro-Adresse: `2.10`,
   Modell: **HDL-MW02.431**
5. Kanäle benennen:
   - Kanal 1: "Windows"
   - Kanal 2: "Patio Door"
6. **Absenden** wählen

**Ergebnis:**
- `cover.hdl_buspro_cover_2_10_1` ("Windows")
- `cover.hdl_buspro_cover_2_10_2` ("Patio Door")

### Beispiel für die YAML-Konfiguration

**Gerätezentriert:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "2.10"
      name: "Living Room Blinds"
      model: "HDL-MW02.431"
      device_type: "cover"
      channels:
        - number: 1
          name: "Windows"
          object_id: "hdl_cover_windows"
        - number: 2
          name: "Patio Door"
          object_id: "hdl_cover_patio"
```

**Plattform-YAML:**

```yaml
# configuration.yaml
cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Living Room Windows"
      "2.10.2":
        name: "Patio Door"
        invert: true            # Öffnen und Schließen vertauschen
```

---

<a id="fan-devices"></a>

## Lüftergeräte

Lüfterausgänge sind Dimmer- oder Relaiskanäle, die einen Lüfter ansteuern. Ein
Ausgang mit variabler Drehzahl stellt die Drehzahl in Prozent ein; ein
Ein/Aus-Ausgang schaltet nur.

**Unterstützte Modelle:**
- `HDL Buspro Variable-speed Fan Output` - generischer Ausgang mit variabler Drehzahl
- `HDL Buspro On/Off Fan Output` - generischer Ein/Aus-Ausgang

### Beispiel für die UI-Konfiguration

**Schritte:**
1. **Einstellungen > Geräte & Dienste > HDL Buspro > Konfigurieren** öffnen
2. **Gerät hinzufügen** wählen
3. Gerätetyp: **Lüfterausgang**
4. Name: "Bathroom Exhaust Fan", Buspro-Adresse: `3.5`,
   Modell: **HDL Buspro Variable-speed Fan Output**, Anzahl der Kanäle: `1`
5. Kanal 1 benennen: "Main Fan"
6. **Absenden** wählen

**Ergebnis:**
- `fan.hdl_buspro_fan_3_5_1` ("Main Fan", Drehzahl in Prozent)

### Beispiel für die YAML-Konfiguration

**Gerätezentriert:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "3.5"
      name: "Bathroom Exhaust Fan"
      model: "HDL Buspro Variable-speed Fan Output"
      device_type: "fan"
      channels:
        - number: 1
          name: "Main Fan"
          object_id: "hdl_fan_exhaust"
```

**Plattform-YAML:**

```yaml
# configuration.yaml
fan:
  - platform: buspro
    devices:
      "3.5.1":
        name: "Bathroom Exhaust Fan"
      "3.5.2":
        name: "Kitchen Hood"
        dimmable: false         # nur Ein/Aus
```

---

<a id="climate-devices"></a>

## Klimageräte

Klimageräte steuern Klimapanels und Fußbodenheizungen.

**Unterstützte Modelle:**
- `HDL-MFH04.432` - 4 Fußbodenheizungskanäle
- `HDL-MFH06.432` - 6 Fußbodenheizungskanäle
- `HDL-M/HVAC8.1` - Klimasteuerung
- `HDL-MPED4.431` - Klimasteuerung
- `HDL Buspro AC Controller` - generisches Klimaanlagenprofil

### Beispiel für die UI-Konfiguration - Klimaanlage

**Schritte:**
1. **Einstellungen > Geräte & Dienste > HDL Buspro > Konfigurieren** öffnen
2. **Gerät hinzufügen** wählen
3. Gerätetyp: **Klimaanlagesteuerung**
4. Name: "Living Room AC", Buspro-Adresse: `3.1`,
   Modell: **HDL-M/HVAC8.1**
5. Den vorgeschlagenen Namen der Funktion **Klima** beibehalten
6. **Absenden** wählen

**Ergebnis:**
- `climate.hdl_buspro_ac_3_1_climate` (Solltemperatur, Kühlen, Ein/Aus)

### Beispiel für die UI-Konfiguration - Fußbodenheizung

**Schritte:**
1. Gerätetyp: **Fußbodenheizungsmodul**
2. Name: "Master Bedroom Floor Heating", Buspro-Adresse: `4.2`,
   Modell: **HDL-MFH06.432**
3. Kanal 1 "Zone 1" und Kanal 2 "Zone 2" nennen; 3-6 leer lassen
4. **Absenden** wählen

**Ergebnis:**
- `climate.hdl_buspro_floor_heating_4_2_1` ("Zone 1")
- `climate.hdl_buspro_floor_heating_4_2_2` ("Zone 2")
- `climate.hdl_buspro_floor_heating_4_2_3` bis `_6` (deaktiviert)

### Beispiel für die YAML-Konfiguration

**Gerätezentriert:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "3.1"
      name: "Living Room AC"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"
      # keine channels: die Klimafunktion wird mit einem Standardnamen erstellt

    - address: "4.2"
      name: "Master Bedroom Floor Heating"
      model: "HDL-MFH06.432"
      device_type: "floor_heating"
      channels:
        - number: 1
          name: "Zone 1"
        - number: 2
          name: "Zone 2"
```

**Plattform-YAML:**

```yaml
# configuration.yaml
climate:
  - platform: buspro
    devices:
      - address: "3.1"
        name: "Living Room AC"
        type: ac
      - address: "4.3"
        name: "Bathroom Floor"
        type: floor_heating
        preset_modes: [home, away, sleep]
        relay_address: "1.6.4"    # Heizungsrelais, zeigt Heizen / Leerlauf
        min_temp: 15
        max_temp: 30
```

---

<a id="sensor-devices"></a>

## Sensorgeräte

Multisensoren melden Temperatur, Beleuchtungsstärke, Luftfeuchtigkeit und
Bewegung; manche haben zusätzlich zwei Trockenkontakte.

**Unterstützte Modelle:**
- `HDL-MSP02.4C` - Temperatur, Beleuchtungsstärke, Bewegung
- `HDL-MSP07M.4C` - Temperatur, Beleuchtungsstärke, Luftfeuchtigkeit, Bewegung, 2 Kontakte
- `HDL-MS08M.4C` - Temperatur, Beleuchtungsstärke, Bewegung
- `HDL-MS12M.4C` - Temperatur, Beleuchtungsstärke, Luftfeuchtigkeit, Bewegung, 2 Kontakte
- `HDL-MCLog.431` - Logiksteuerung (Diagnose, nur lesbar)
- Panel-Temperatursensoren (MPTL, MP2B, MP4B, MPL8 usw.)

### Beispiel für die UI-Konfiguration

**Schritte:**
1. **Einstellungen > Geräte & Dienste > HDL Buspro > Konfigurieren** öffnen
2. **Gerät hinzufügen** wählen
3. Gerätetyp: **Multisensor / Panelsensor**
4. Name: "Living Room Sensor", Buspro-Adresse: `2.5`,
   Modell: **HDL-MSP07M.4C**
5. Die vorgeschlagenen Funktionsnamen beibehalten oder ändern; einen Namen
   leeren, um die Funktion zu deaktivieren
6. **Absenden** wählen

**Ergebnis:**
- `sensor.hdl_buspro_multisensor_2_5_temperature`
- `sensor.hdl_buspro_multisensor_2_5_illuminance`
- `sensor.hdl_buspro_multisensor_2_5_humidity`
- `binary_sensor.hdl_buspro_multisensor_2_5_motion`
- `binary_sensor.hdl_buspro_multisensor_2_5_dry_contact_1` und `_2`

### Beispiel für die YAML-Konfiguration

**Gerätezentriert:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "2.5"
      name: "Living Room Sensor"
      model: "HDL-MSP07M.4C"
      device_type: "multisensor"
      channels:
        - number: temperature
          name: "Temperature"
        - number: illuminance
          name: "Illuminance"
        - number: humidity
          name: "Humidity"
        - number: motion
          name: "Motion"
        - number: dry_contact_1
          name: "Door Contact"
      # dry_contact_2 ist nicht aufgeführt und daher deaktiviert
```

**Entitätszentriert:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "2.5"
      name: "Living Room Sensor"
      model: "HDL-MSP07M.4C"
      entities:
        - type: temperature
          name: "Temperature"
          object_id: "hdl_temp_living_room"
        - type: illuminance
          name: "Illuminance"
          object_id: "hdl_lux_living_room"
        - type: humidity
          name: "Humidity"
          object_id: "hdl_humidity_living_room"
        - type: motion
          name: "Motion"
          object_id: "hdl_motion_living_room"
        - type: dry_contact_1
          name: "Door Contact"
          object_id: "hdl_door_contact"
        - type: dry_contact_2
          name: "Window Contact"
          object_id: "hdl_window_contact"
```

**Plattform-YAML:**

```yaml
# configuration.yaml
sensor:
  - platform: buspro
    devices:
      - address: "2.5"
        name: "Living Room Temperature"
        type: temperature
        device: sensors_in_one
        object_id: "hdl_temp_living_room"
      - address: "2.5"
        name: "Living Room Light Level"
        type: illuminance
        device: sensors_in_one
      - address: "2.5"
        name: "Living Room Humidity"
        type: humidity
        device: sensors_in_one

binary_sensor:
  - platform: buspro
    devices:
      - address: "2.5"
        name: "Living Room Motion"
        type: motion
        device: sensors_in_one
      - address: "2.5"
        name: "Door Contact"
        type: dry_contact_1
        device: sensors_in_one
      - address: "2.5"
        name: "Window Contact"
        type: dry_contact_2
        device: sensors_in_one
```

---

<a id="binary-sensor-devices"></a>

## Binäre Sensorgeräte

Trockenkontaktmodule melden Ein/Aus-Eingänge, etwa Tür- und Fensterkontakte.

**Unterstützte Modelle:**
- `HDL-MS04.432` - 4 Trockenkontaktkanäle
- `HDL-MS24.232` - 24 Trockenkontaktkanäle
- Multisensoren mit integrierten Kontakten (MSP07M, MS12M, siehe
  [Sensorgeräte](#sensor-devices))
- `HDL Buspro Universal Switch` - Universalschalter-Eingänge (Gerätetyp
  **Universalschalter-Eingänge**)

### Beispiel für die UI-Konfiguration

**Schritte:**
1. **Einstellungen > Geräte & Dienste > HDL Buspro > Konfigurieren** öffnen
2. **Gerät hinzufügen** wählen
3. Gerätetyp: **Trockenkontaktmodul**
4. Name: "Door & Window Sensors", Buspro-Adresse: `1.20`,
   Modell: **HDL-MS04.432**
5. Kanäle benennen:
   - Kanal 1: "Front Door"
   - Kanal 2: "Garage Door"
   - Kanal 3: "Living Room Window"
   - Kanal 4: leer lassen (deaktiviert)
6. **Absenden** wählen

**Ergebnis:**
- `binary_sensor.hdl_buspro_dry_contact_1_20_1` ("Front Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_2` ("Garage Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_3` ("Living Room Window")
- `binary_sensor.hdl_buspro_dry_contact_1_20_4` (deaktiviert)

### Beispiel für die YAML-Konfiguration

**Gerätezentriert:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "1.20"
      name: "Door & Window Sensors"
      model: "HDL-MS04.432"
      device_type: "dry_contact"
      channels:
        - number: 1
          name: "Front Door"
          object_id: "hdl_door_front"
        - number: 2
          name: "Garage Door"
          object_id: "hdl_door_garage"
        - number: 3
          name: "Living Room Window"
          object_id: "hdl_window_living_room"

    - address: "1.21"
      name: "Scene Switches"
      model: "HDL Buspro Universal Switch"
      device_type: "universal_switch"
      channels:
        - number: 5            # Nummer des Universalschalters (1-64)
          name: "Night Mode"
```

**Plattform-YAML:**

```yaml
# configuration.yaml
binary_sensor:
  - platform: buspro
    devices:
      - address: "1.20.1"       # subnet.device.Kontakt
        name: "Front Door"
        type: dry_contact
        device_class: door
      - address: "1.21.5"       # subnet.device.Schalternummer
        name: "Night Mode"
        type: universal_switch
```

---

<a id="complex-multi-device-example"></a>

## Komplexes Beispiel mit mehreren Geräten

Eine vollständige gerätezentrierte Konfiguration mit mehreren Gerätetypen. Das
Gateway wird in der UI hinzugefügt.

```yaml
# configuration.yaml
buspro:
  devices:
    # Relaismodul
    - address: "1.10"
      name: "Living Room Lights"
      model: "HDL-MR0410.431"
      device_type: "relay"
      channels:
        - number: 1
          name: "Ceiling Light"
        - number: 2
          name: "Table Lamp"
        - number: 3
          name: "Wall Sconce"

    # Dimmermodul
    - address: "1.5"
      name: "Bedroom Dimmers"
      model: "HDL-MD0602.432"
      device_type: "dimmer"
      channels:
        - number: 1
          name: "Main Light"
        - number: 2
          name: "Bedside Left"
        - number: 3
          name: "Bedside Right"

    # Vorhänge
    - address: "2.10"
      name: "Blinds"
      model: "HDL-MW02.431"
      device_type: "cover"
      channels:
        - number: 1
          name: "Living Room"
        - number: 2
          name: "Patio"

    # Klimapanel
    - address: "3.1"
      name: "AC Unit"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"

    # Multisensor
    - address: "2.5"
      name: "Living Room Sensor"
      model: "HDL-MSP07M.4C"
      device_type: "multisensor"
      channels:
        - number: temperature
          name: "Temperature"
        - number: illuminance
          name: "Illuminance"
        - number: humidity
          name: "Humidity"
        - number: motion
          name: "Motion"

    # Trockenkontakte
    - address: "1.20"
      name: "Door Sensors"
      model: "HDL-MS04.432"
      device_type: "dry_contact"
      channels:
        - number: 1
          name: "Front Door"
        - number: 2
          name: "Garage Door"
```

---

<a id="tips--best-practices"></a>

## Tipps & Best Practices

### Allgemeine Konfiguration

1. **Die UI für neue Geräte verwenden** - Sie braucht kein YAML, und Sie können
   Kanäle später umbenennen, aktivieren oder deaktivieren und das Modell ändern.

2. **Gerätezentriertes YAML für Konfiguration in der Versionsverwaltung
   verwenden** - Es erstellt dieselben Entitäten wie die UI. Starten Sie Home
   Assistant nach dem Bearbeiten von YAML neu. Wird eine Adresse auch in der UI
   hinzugefügt, gilt die UI-Definition.

3. **Adressformat** - Geräteadressen lauten `subnet.device` (zum Beispiel
   `1.5`, `2.10`); Plattform-YAML für einzelne Kanäle verwendet
   `subnet.device.channel`.

4. **Kanalnummerierung** - Kanäle werden ab 1 nummeriert. Ein leerer Name (UI)
   oder ein fehlender Kanal bzw. `enabled: false` (gerätezentriertes YAML)
   erstellt eine deaktivierte Entität.

5. **Gerätenamen** - Verwenden Sie aussagekräftige, ortsbezogene Namen (zum
   Beispiel "Living Room Lights" statt "Relays"). So sind Automatisierungen und
   Szenen leichter zu verstehen.

6. **Object-IDs** - In YAML ist `object_id` optional. Es legt den Slug der
   Entitäts-ID fest; ohne `object_id` erzeugt die Integration einen
   (`hdl_buspro_<type>_<subnet>_<device>_<channel>`).

7. **Unique-IDs** - Setzen Sie `unique_id` nur, wenn Sie die Registeridentität
   einer bestehenden Entität behalten müssen, zum Beispiel beim Übernehmen aus
   einer anderen Konfiguration.

### Best Practices für die Befehlsbestätigung

8. **Zurückhaltend beginnen** - Lassen Sie die Bestätigung deaktiviert
   (Standard) und aktivieren Sie sie nur, wo nötig:
   - Kritische Automatisierungsgeräte (Not-Aus, Hauptstromversorgung)
   - Geräte an einem unzuverlässigen Bus
   - Heizungs- und Klimageräte, bei denen der Zustand wichtig ist

9. **Den Bus überwachen** - Häufige Bestätigungsfehler deuten auf Probleme mit
   dem Bus oder dem Gateway hin. Mögliche Schritte:
   - `confirmation_timeout` erhöhen (Standard 5.0 s)
   - `confirmation_retries` erhöhen (Standard 3)
   - Störungen auf dem Bus untersuchen
   - Stromversorgung und Verkabelung der Geräte prüfen

10. **Latenz** - Mit Bestätigung ist die Aktion erst beendet, wenn das Gerät
    antwortet, meist innerhalb von Sekundenbruchteilen. Automatisierungen, die
    auf die Aktion warten, warten ebenso lange.

11. **Hinweise nach Gerätetyp**:
    - **Mechanische Geräte** (Jalousien, Vorhänge): einen längeren Timeout
      (10 s) und weniger Wiederholungen (2) verwenden
    - **Elektronische Geräte** (Relais, Lichter): die Standardwerte passen gut
      (5 s, 3 Wiederholungen)
    - **Fußbodenheizung**: Jede Änderung liest zuerst den aktuellen Status,
      daher den Standardwert von 5 s oder mehr zulassen

12. **Bestätigung testen**:
    - Zuerst an einem unkritischen Gerät aktivieren
    - Prüfen, ob die Aktionen erfolgreich sind
    - Im Home-Assistant-Log nach Fehlern "did not confirm" suchen
    - Dann an weiteren Geräten aktivieren

13. **Fehlerbehebung**:
    - **Fehler "did not confirm"**: Stromversorgung der Geräte und den Bus
      prüfen; Timeout oder Wiederholungen erhöhen
    - **Aktionen zu langsam**: Bestätigung an unkritischen Geräten deaktivieren
    - **Verlorene Befehle ohne Fehler**: Bestätigung aktivieren, um einen Fehler
      zu erhalten, wenn ein Gerät nicht antwortet

Mehr zu den YAML-Formaten finden Sie in [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
