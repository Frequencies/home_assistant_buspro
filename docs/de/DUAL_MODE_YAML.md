# Dual-Mode-YAML-Konfiguration

[🇧🇾 Беларуская](../be/DUAL_MODE_YAML.md) | 🇩🇪 Deutsch | [🇬🇧 English](../en/DUAL_MODE_YAML.md) | [🇪🇸 Español](../es/DUAL_MODE_YAML.md) | [🇫🇷 Français](../fr/DUAL_MODE_YAML.md) | [🇮🇹 Italiano](../it/DUAL_MODE_YAML.md) | [🇳🇱 Nederlands](../nl/DUAL_MODE_YAML.md) | [🇳🇴 Norsk](../no/DUAL_MODE_YAML.md) | [🇷🇺 Русский](../ru/DUAL_MODE_YAML.md) | [🇺🇦 Українська](../uk/DUAL_MODE_YAML.md)

---

Der Abschnitt `buspro:` in `configuration.yaml` listet physische Geräte unter
`devices:` in zwei Formaten auf:

1. **Entitätszentriert** - ein Gerät mit einer Liste von `entities`
   (Sensorwerte, Bewegung, Trockenkontakte eines Multisensors oder Panels)
2. **Gerätezentriert** - ein Gerät mit einem `device_type` und seinen
   `channels`, eingerichtet genau wie ein in der UI hinzugefügtes Gerät

Sie können **eines der Formate oder beide** in derselben Liste verwenden. Fügen
Sie zuerst das Gateway in der UI hinzu (**Einstellungen > Geräte & Dienste >
Integration hinzufügen > HDL Buspro**); die Geräte werden darüber eingerichtet.
Starten Sie Home Assistant nach einer Änderung am YAML neu.

Plattform-Einträge wie `light:` mit `platform: buspro` sind ein drittes, älteres
Format; siehe die [README](../../README.md#platform-configuration).

## Entitätszentriertes Format

Definieren Sie die Entitäten eines Sensorgeräts einzeln. Nur Sensor- und binäre
Sensorwerte werden unterstützt.

### Eigenschaften

- Ein Eintrag pro Gerät, mit einer Liste seiner Entitäten
- Jede Entität braucht `type`, `name` und `object_id` (den Slug der Entitäts-ID)
- Entitätstypen: `temperature`, `illuminance`, `humidity`, `motion`,
  `dry_contact_1`, `dry_contact_2`
- `profile` wird aus dem Modell übernommen, wenn es fehlt
- Die Entitäten werden im Geräteregister unter dem Gerät gruppiert

### Beispiel

```yaml
buspro:
  devices:
    - address: "2.10"
      name: "Kitchen Sensor"
      model: "HDL-MSP02.4C"
      entities:
        - type: temperature
          name: "Kitchen Temperature"
          object_id: "hdl_sensor_temp_air_kitchen_ceiling"
        - type: illuminance
          name: "Kitchen Illuminance"
          object_id: "hdl_sensor_illuminance_kitchen_ceiling"
        - type: motion
          name: "Kitchen Motion"
          object_id: "hdl_sensor_motion_kitchen_ceiling"
```

Optionale Entitätsschlüssel: `unique_id`, `device_class`, `unit_of_measurement`,
`scan_interval` (Sekunden, `0` = keine Abfrage) und `offset` (wird zur
Temperatur addiert).

## Gerätezentriertes Format

Definieren Sie ein vollständiges Gerät mit seinen Kanälen. Es erstellt dieselben
Entitäten, mit denselben Entitäts- und Unique-IDs, wie das Hinzufügen des Geräts
unter **Konfigurieren > Gerät hinzufügen**.

### Eigenschaften

- Ein Eintrag pro physischem Modul, alle Kanäle zusammen
- Funktioniert für jeden Gerätetyp und jedes Modell im Katalog
- Kanäle, die nicht aufgeführt sind oder `enabled: false` haben, werden als
  deaktivierte Entitäten erstellt
- Wird dieselbe Adresse auch in der UI hinzugefügt, gilt die UI-Definition, und
  eine Warnung wird protokolliert

### Beispiel

```yaml
buspro:
  devices:
    # Relaismodul mit 8 Kanälen
    - address: "2.4"
      name: "Bathroom Relay"
      model: "HDL-MR0810.432"
      device_type: "relay"
      channels:
        - number: 1
          name: "Main Light"
          object_id: "hdl_switch_light_bathroom_main"
        - number: 2
          name: "Exhaust Fan"
          object_id: "hdl_switch_fan_bathroom_exhaust"
        - number: 3
          name: "Spare"
          enabled: false

    # Dimmermodul mit 6 Kanälen
    - address: "2.5"
      name: "Guestroom Dimmers"
      model: "HDL-MD0602.432"
      device_type: "dimmer"
      channels:
        - number: 1
          name: "Bra Okno"
          object_id: "hdl_light_guestroom_bra_window"
        - number: 2
          name: "Bra Dver"
          object_id: "hdl_light_guestroom_bra_door"
```

Dies erstellt `switch.hdl_switch_light_bathroom_main`,
`switch.hdl_switch_fan_bathroom_exhaust`, `light.hdl_light_guestroom_bra_window`
und `light.hdl_light_guestroom_bra_door`. Die übrigen Kanäle sind deaktivierte
Entitäten mit den Namen `switch.hdl_buspro_relay_2_4_3` … und
`light.hdl_buspro_dimmer_2_5_3` ….

## Details zum gerätezentrierten Kanalformat

### Pflichtfelder

```yaml
address: "2.5"                    # Geräteadresse (subnet.device)
name: "Device Name"               # Lesbarer Gerätename
model: "HDL-MD0602.432"           # Modell aus dem Katalog (siehe README)
device_type: "dimmer"             # Muss zum Gerätetyp des Modells passen
```

### Optionale Felder

```yaml
channels:                         # Ohne channels: jeder Kanal, benannt als
                                  # "<Gerätename> <Kanal>"
  - number: 1                     # Kanalnummer (1-N) oder Funktionsname
    name: "Channel Name"          # Entitätsname; Pflicht für einen aufgeführten Kanal
    enabled: true                 # false erstellt eine deaktivierte Entität
    object_id: "hdl_light_guestroom_bra_window"   # Slug der Entitäts-ID
    unique_id: "buspro-2.5-dimmer-1"              # Identität im Register
```

Ohne `object_id` lautet die Entitäts-ID
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`; ohne
`unique_id` lautet sie `buspro-<address>-<device_type>-<channel>`, genau wie bei
einem in der UI hinzugefügten Gerät.

Kanalnummern:
- Module mit fester Kanalanzahl (Relais, Dimmer, Trockenkontakte,
  Fußbodenheizung, `HDL-MW02.431`): `1` bis zur Kanalanzahl des Modells.
- Modelle mit konfigurierbarer Ausgangsanzahl (`HDL-MWM45.431`, die generischen
  Lüfterausgänge, `HDL Buspro Universal Switch`): Nur die aufgeführten Nummern
  (1-64) werden erstellt.
- Multisensoren und Klimaanlagensteuerungen verwenden Funktionsnamen:
  `temperature`, `illuminance`, `humidity`, `motion`, `dry_contact_1`,
  `dry_contact_2` und `climate` für Klimaanlagensteuerungen.

## Unterstützte Gerätetypen

**Beleuchtung:**
- `relay` - Ein/Aus-Ausgänge (`switch`-Entitäten)
- `dimmer` - Dimmbare Leuchten, 0-100 % (`light`-Entitäten)
- `mixed_output` - Module mit Dimmer- und Relaiskanälen, etwa
  `HDL-MHIOU.432`; jeder Kanal erhält die Plattform seiner Art

**Sensoren & Eingänge:**
- `dry_contact` - Binäre Sensoren (Tür-/Fensterkontakte)
- `multisensor` - Temperatur, Beleuchtungsstärke, Luftfeuchtigkeit, Bewegung und Trockenkontakte
- `universal_switch` - Zustände von Universalschaltern als binäre Sensoren

**Klima & HLK:**
- `floor_heating` - Fußbodenheizungskanäle
- `ac` - Klimaanlagensteuerungen

**Motorisiert:**
- `cover` - Vorhänge, Jalousien und Rollläden (öffnen, schließen, stoppen)
- `fan` - Lüfterausgänge (Drehzahl in Prozent oder Ein/Aus)

Das Modell muss zum Gerätetyp gehören; die
[Modelltabelle in der README](../../README.md#supported-models) listet die Modelle auf.

## Beide Ansätze kombinieren

Sie können beide Formate in derselben Liste verwenden, solange jede Adresse nur
einmal definiert ist:

```yaml
buspro:
  devices:
    # Entitätszentriert: Multisensor
    - address: "2.10"
      name: "Kitchen Sensor"
      model: "HDL-MSP02.4C"
      entities:
        - type: temperature
          name: "Kitchen Temperature"
          object_id: "hdl_sensor_temp_air_kitchen_ceiling"

    # Gerätezentriert: Relais mit Kanälen
    - address: "2.4"
      name: "Bathroom Relay"
      model: "HDL-MR0810.432"
      device_type: "relay"
      channels:
        - number: 1
          name: "Main Light"
          object_id: "hdl_switch_light_bathroom_main"
```

**Wichtig:** Definieren Sie jede Adresse nur einmal. Kommt sie mehrmals vor,
wird eine Warnung protokolliert: Entitätszentrierte Einträge werden alle
eingerichtet, von gerätezentrierten Einträgen nur der letzte. Definieren Sie
dasselbe physische Gerät nicht in beiden Formaten, nicht in YAML und in der UI
und nicht in gerätezentriertem YAML und in Plattform-Einträgen, denn das erzeugt
doppelte Entitäten (nur eine Adresse, die auch in der UI hinzugefügt wurde, wird
in YAML übersprungen).

## Gruppierung im Geräteregister

Beide Formate gruppieren die Entitäten im Geräteregister von Home Assistant
unter ihrem physischen Gerät:

- Geräte werden über ihre Adresse identifiziert (z. B. `2.5`), die als
  Seriennummer angezeigt wird
- Alle Kanäle und Entitäten einer Adresse gehören zu diesem Gerät
- Gerätename und Modell stammen aus dem YAML-Eintrag

### Beispiel für die Hierarchie im Geräteregister

```
Device: Guestroom Dimmers (2.5)
├── Entity: Bra Okno (channel 1) [light]
└── Entity: Bra Dver (channel 2) [light]

Device: Bathroom Relay (2.4)
├── Entity: Main Light (channel 1) [switch]
└── Entity: Exhaust Fan (channel 2) [switch]
```

## Die Konfiguration auf Dateien aufteilen

Home Assistant kann YAML-Listen aus einem Ordner zusammenführen. Jede Datei in
`buspro_devices/` enthält eine Liste von Geräten in einem der beiden Formate:

```yaml
# configuration.yaml
buspro:
  devices: !include_dir_merge_list buspro_devices/
```

```
buspro_devices/
├── bathroom.yaml      # - address: "2.4" ... device_type: "relay"
├── guestroom.yaml     # - address: "2.5" ... device_type: "dimmer"
└── kitchen.yaml       # - address: "2.10" ... entities: ...
```

## Best Practices

### Für das entitätszentrierte Format:
- Verwenden Sie es für Sensorwerte, wenn Sie einzelne Entitäten auswählen und
  deren `device_class`, Einheit oder Offset festlegen möchten
- Wählen Sie `object_id`-Werte, die Sie behalten wollen; sie werden zu den
  Entitäts-IDs

### Für das gerätezentrierte Format:
- Verwenden Sie es für Ausgangsmodule (Relais, Dimmer, Jalousien, Lüfter, Klima)
  und für Konfiguration in der Versionsverwaltung
- Führen Sie nur die Kanäle auf, die Sie verwenden; die übrigen werden
  deaktiviert erstellt
- Legen Sie eine Datei pro Raum oder Gerätegruppe an

### Für beide:
- Definieren Sie eine Adresse nicht in beiden Formaten oder in YAML und in der UI
- Neue Geräte lassen sich am einfachsten in der UI hinzufügen; verwenden Sie
  YAML, wenn Sie die Konfiguration in Dateien haben möchten
