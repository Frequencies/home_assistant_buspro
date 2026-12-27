# Eksempler på enhetskonfigurasjon for HDL Buspro
[🇧🇾 Беларуская](../be/DEVICE_EXAMPLES.md) | [🇩🇪 Deutsch](../de/DEVICE_EXAMPLES.md) | [🇬🇧 English](../en/DEVICE_EXAMPLES.md) | [🇪🇸 Español](../es/DEVICE_EXAMPLES.md) | [🇫🇷 Français](../fr/DEVICE_EXAMPLES.md) | [🇮🇹 Italiano](../it/DEVICE_EXAMPLES.md) | [🇳🇱 Nederlands](../nl/DEVICE_EXAMPLES.md) | 🇳🇴 Norsk | [🇷🇺 Русский](../ru/DEVICE_EXAMPLES.md) | [🇺🇦 Українська](../uk/DEVICE_EXAMPLES.md)

---

Denne veiledningen gir eksempler for grensesnittet og YAML for hver enhetstype
i HDL Buspro-integrasjonen.

**Innholdsfortegnelse:**
- [Konfigurasjonsformater](#configuration-formats)
- [Kommandobekreftelse](#command-confirmation)
- [Reléenheter](#relay-devices)
- [Dimmerenheter](#dimmer-devices)
- [Gardinenheter](#cover-devices)
- [Vifteenheter](#fan-devices)
- [Klimaenheter](#climate-devices)
- [Sensorenheter](#sensor-devices)
- [Binære sensorenheter](#binary-sensor-devices)
- [Komplekst eksempel med flere enheter](#complex-multi-device-example)
- [Tips og beste praksis](#tips--best-practices)

---

<a id="configuration-formats"></a>

## Konfigurasjonsformater

Legg først til gatewayen i grensesnittet (**Innstillinger > Enheter og tjenester > Legg til
integrasjon > HDL Buspro**). Deretter kan enheter legges til på tre måter:

- **Grensesnittet** — **Konfigurer > Legg til enhet**. Anbefalt for nye enheter.
- **Enhetssentrert YAML** — en `buspro: devices:`-oppføring med `device_type` og
  `channels`. Den settes opp akkurat som en enhet lagt til i grensesnittet, med
  de samme entitets-ID-ene. Se [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
- **Plattform-YAML** (eldre) — `light:`-, `switch:`-, `sensor:`-oppføringer … med
  `platform: buspro`, én entitet per oppføring. Trengs for alternativene for
  [kommandobekreftelse](#command-confirmation).

En kanal med tomt navn (grensesnittet), eller som mangler eller har
`enabled: false` (enhetssentrert YAML), opprettes som en deaktivert entitet.

Entitets-ID-er for enheter fra grensesnittet og enhetssentrert YAML er
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`, for eksempel
`switch.hdl_buspro_relay_1_10_1`. Du kan gi dem nye navn i Home Assistant, eller
angi `object_id` per kanal i YAML.

---

<a id="command-confirmation"></a>

## Kommandobekreftelse

Med bekreftelse slått på venter en handling til enheten svarer på kommandoen.
Kommer det ikke noe svar innen `confirmation_timeout`, sendes kommandoen på
nytt, opptil `confirmation_retries` ganger til. Deretter mislykkes handlingen
med en feil, og entiteten går tilbake til den siste tilstanden enheten
rapporterte. Uten bekreftelse (standard) sendes en kommando én gang, og Home
Assistant viser den nye tilstanden med en gang. Se [README](../../README.md#command-confirmation)
for hva som regnes som et svar.

Alternativene er tilgjengelige for plattform-YAML-enhetene `light`, `switch`,
`cover`, `fan` og `climate`.

### For et kritisk relé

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

### For flere kritiske enheter

```yaml
# configuration.yaml
light:
  - platform: buspro
    devices:
      # Kritisk - vent til dimmeren bekrefter
      "1.5.1":
        name: "Main Ceiling Light"
        enable_confirmation: true

      # Ikke kritisk - standard, ingen bekreftelse
      "1.5.2":
        name: "Ambient Light"

cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Bedroom Curtains"
        enable_confirmation: true
        confirmation_timeout: 10.0  # Lengre for mekaniske enheter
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

### Konfigurasjonsparametere

| Parameter | Type | Standard | Område | Formål |
|-----------|------|---------|-------|---------|
| `enable_confirmation` | boolsk | `false` | `true`/`false` | Slå bekreftelse på/av |
| `confirmation_timeout` | flyttall | `5.0` | 0.1-60 sekunder | Ventetid for hvert svar |
| `confirmation_retries` | heltall | `3` | 0-10 | Ekstra forsøk etter det første |

### Anbefalinger per enhetstype

| Enhetstype | Tidsavbrudd | Forsøk | Merknader |
|------------|---------|---------|-------|
| Relé/bryter | 5.0s | 3 | Rask elektronisk enhet |
| Lys/dimmer | 5.0s | 3 | Rask elektronisk enhet |
| Vifte | 5.0s | 3 | Rask elektronisk enhet |
| Gardin/persienne | 10.0s | 2 | Mekanisk enhet, tregere |
| Klima AC | 5.0s | 3 | Elektronisk enhet |
| Gulvvarme | 5.0s | 3 | Leser statusen før hver endring |

---

<a id="relay-devices"></a>

## Reléenheter

Relékanaler er på/av-utganger for belysning, vifter og andre laster. Hver
kanal blir en `switch`-entitet.

**Støttede modeller:**
- `HDL-MR0410.431` - 4 relékanaler
- `HDL-MR0810.432` - 8 relékanaler
- `HDL-MR1210.433` - 12 relékanaler
- `HDL-MR1610.433` - 16 relékanaler
- HDL-reléer for høy effekt og høy strøm (MR0416, MR0816, MR1216, MR1616, MR0420C osv.)

### Eksempel på konfigurasjon i grensesnittet

**Trinn:**
1. Gå til **Innstillinger > Enheter og tjenester > HDL Buspro > Konfigurer**
2. Velg **Legg til enhet**
3. Enhetstype: **Rele**
4. Enhetsnavn: "Living Room Lights", Buspro-adresse: `1.10`,
   modell: **HDL-MR0410.431**
5. Gi kanalene navn:
   - Kanal 1: "Ceiling Light"
   - Kanal 2: "Table Lamp"
   - Kanal 3: "Wall Sconce"
   - Kanal 4: la stå tom (deaktivert)
6. Velg **Send inn**

**Resultat:**
- `switch.hdl_buspro_relay_1_10_1` ("Ceiling Light")
- `switch.hdl_buspro_relay_1_10_2` ("Table Lamp")
- `switch.hdl_buspro_relay_1_10_3` ("Wall Sconce")
- `switch.hdl_buspro_relay_1_10_4` (deaktivert)

### Eksempel på YAML-konfigurasjon

**Enhetssentrert:**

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
      # kanal 4 er ikke oppført, så den er deaktivert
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

**Plattform-YAML med bekreftelse:**

```yaml
# configuration.yaml
switch:
  - platform: buspro
    devices:
      # Kritisk enhet - slå på bekreftelse
      "1.10.1":
        name: "Living Room Ceiling Light"
        object_id: "ceiling_light"
        enable_confirmation: true

      # Ikke kritisk - standard, ingen bekreftelse
      "1.10.2":
        name: "Living Room Table Lamp"
        object_id: "table_lamp"

      # Lengre tidsavbrudd for en upålitelig buss
      "1.10.3":
        name: "Living Room Wall Sconce"
        object_id: "wall_sconce"
        enable_confirmation: true
        confirmation_timeout: 10.0
        confirmation_retries: 5
```

---

<a id="dimmer-devices"></a>

## Dimmerenheter

Dimmerkanaler stiller inn en lysstyrke på 0-100 %. Hver kanal blir en
`light`-entitet.

**Støttede modeller:**
- `HDL-MD0206.432` - 2 dimmerkanaler
- `HDL-MD0403.432` - 4 dimmerkanaler
- `HDL-MD0602.432` - 6 dimmerkanaler
- HDL-dimmere med bakkantstyring (MDT0203, MDT04015, MDT06015 osv.)
- `HDL-MDLED0605.432` - 6 dimmerkanaler med diagnostikk og kanalinnstillinger
- `HDL-MHIOU.432`, `HDL-MHIOU-II.432` - blandede moduler: kanal 1-2 er dimmere
  (`light`), kanal 3-12 er releer (`switch`); enhetstype
  **Blandet dimmer-/relémodul**

### Eksempel på konfigurasjon i grensesnittet

**Trinn:**
1. Gå til **Innstillinger > Enheter og tjenester > HDL Buspro > Konfigurer**
2. Velg **Legg til enhet**
3. Enhetstype: **Dimmer**
4. Enhetsnavn: "Bedroom Dimmers", Buspro-adresse: `1.5`,
   modell: **HDL-MD0602.432**
5. Gi kanalene navn:
   - Kanal 1: "Main Light"
   - Kanal 2: "Bedside Left"
   - Kanal 3: "Bedside Right"
   - Kanal 4-6: la stå tomme (deaktivert)
6. Velg **Send inn**

**Resultat:**
- `light.hdl_buspro_dimmer_1_5_1` ("Main Light")
- `light.hdl_buspro_dimmer_1_5_2` ("Bedside Left")
- `light.hdl_buspro_dimmer_1_5_3` ("Bedside Right")
- `light.hdl_buspro_dimmer_1_5_4` til `_6` (deaktivert)

### Eksempel på YAML-konfigurasjon

**Enhetssentrert:**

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
          enabled: false        # deaktivert selv om den har et navn
```

**Plattform-YAML:**

```yaml
# configuration.yaml
light:
  - platform: buspro
    running_time: 1           # standard overgang, sekunder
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

### Fargelys (RGB / RGBW)

Grupper tre (RGB) eller fire (RGBW) kanaler på en dimmer som styrer én farget
LED-stripe. Gruppen blir ett `light` med fargevelger; kanalene har ikke lenger
sitt eget lys.

**UI:** fyll ut **Fargegrupper (RGB / RGBW)** i kanaltrinnet for dimmeren med
kanalene i rekkefølgen rød, grønn, blå (og hvit). For en `HDL-MDLED0605.432` på
`1.40` med en RGBW-stripe på kanal 1-4:

- Fargegrupper: `1, 2, 3, 4`

**Resultat:**
- `light.hdl_buspro_color_light_1_40_1_2_3_4` ("Kitchen RGBW", RGBW-farge)
- `light.hdl_buspro_dimmer_1_40_5` og `_6` (vanlige dimmerkanaler)

Skill flere grupper med `;`, f.eks. `1, 2, 3; 4, 5, 6` for to RGB-striper.

**Enhetssentrert:**

```yaml
buspro:
  devices:
    - address: "1.40"
      name: "Kitchen"
      model: "HDL-MDLED0605.432"
      device_type: "dimmer"
      color_groups:
        - channels: [1, 2, 3, 4]   # rød, grønn, blå, hvit
          name: "Under cabinet"
```

En ugyldig gruppe (feil størrelse, ukjent eller gjenbrukt kanal) hoppes over med
en advarsel i loggen.

---

<a id="cover-devices"></a>

## Gardinenheter

Gardinkanaler styrer motoriserte gardiner, persienner og rullesjalusier (åpne,
lukke, stoppe; ingen posisjon).

**Støttede modeller:**
- `HDL-MW02.431` - 2 gardinkanaler
- `HDL-MWM45.431` - Gardinutganger (skriv inn antall kanaler)

### Eksempel på konfigurasjon i grensesnittet

**Trinn:**
1. Gå til **Innstillinger > Enheter og tjenester > HDL Buspro > Konfigurer**
2. Velg **Legg til enhet**
3. Enhetstype: **Gardin-/rulleskoddstyring**
4. Enhetsnavn: "Living Room Blinds", Buspro-adresse: `2.10`,
   modell: **HDL-MW02.431**
5. Gi kanalene navn:
   - Kanal 1: "Windows"
   - Kanal 2: "Patio Door"
6. Velg **Send inn**

**Resultat:**
- `cover.hdl_buspro_cover_2_10_1` ("Windows")
- `cover.hdl_buspro_cover_2_10_2` ("Patio Door")

### Eksempel på YAML-konfigurasjon

**Enhetssentrert:**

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
        invert: true            # bytt om åpne og lukke
```

---

<a id="fan-devices"></a>

## Vifteenheter

Vifteutganger er dimmer- eller relékanaler som driver en vifte. En utgang med
variabel hastighet stiller inn hastigheten i prosent; en på/av-utgang bare slår
av og på.

**Støttede modeller:**
- `HDL Buspro Variable-speed Fan Output` - generisk utgang med variabel hastighet
- `HDL Buspro On/Off Fan Output` - generisk på/av-utgang

### Eksempel på konfigurasjon i grensesnittet

**Trinn:**
1. Gå til **Innstillinger > Enheter og tjenester > HDL Buspro > Konfigurer**
2. Velg **Legg til enhet**
3. Enhetstype: **Vifteutgang**
4. Enhetsnavn: "Bathroom Exhaust Fan", Buspro-adresse: `3.5`,
   modell: **HDL Buspro Variable-speed Fan Output**, antall kanaler: `1`
5. Gi kanal 1 navnet "Main Fan"
6. Velg **Send inn**

**Resultat:**
- `fan.hdl_buspro_fan_3_5_1` ("Main Fan", hastighet i prosent)

### Eksempel på YAML-konfigurasjon

**Enhetssentrert:**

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
        dimmable: false         # bare på/av
```

---

<a id="climate-devices"></a>

## Klimaenheter

Klimaenheter styrer AC-paneler og gulvvarme.

**Støttede modeller:**
- `HDL-MFH04.432` - 4 gulvvarmekanaler
- `HDL-MFH06.432` - 6 gulvvarmekanaler
- `HDL-M/HVAC8.1` - AC-klimastyring
- `HDL-MPED4.431` - AC-klimastyring
- `HDL Buspro AC Controller` - generisk AC-profil

### Eksempel på konfigurasjon i grensesnittet - AC-enhet

**Trinn:**
1. Gå til **Innstillinger > Enheter og tjenester > HDL Buspro > Konfigurer**
2. Velg **Legg til enhet**
3. Enhetstype: **Klimaanleggstyring**
4. Enhetsnavn: "Living Room AC", Buspro-adresse: `3.1`,
   modell: **HDL-M/HVAC8.1**
5. Behold det foreslåtte navnet for funksjonen **Klima**
6. Velg **Send inn**

**Resultat:**
- `climate.hdl_buspro_ac_3_1_climate` (måltemperatur, kjøling, på/av)

### Eksempel på konfigurasjon i grensesnittet - gulvvarme

**Trinn:**
1. Enhetstype: **Gulvvarmemodul**
2. Enhetsnavn: "Master Bedroom Floor Heating", Buspro-adresse: `4.2`,
   modell: **HDL-MFH06.432**
3. Gi kanal 1 navnet "Zone 1" og kanal 2 navnet "Zone 2"; la 3-6 stå tomme
4. Velg **Send inn**

**Resultat:**
- `climate.hdl_buspro_floor_heating_4_2_1` ("Zone 1")
- `climate.hdl_buspro_floor_heating_4_2_2` ("Zone 2")
- `climate.hdl_buspro_floor_heating_4_2_3` til `_6` (deaktivert)

### Eksempel på YAML-konfigurasjon

**Enhetssentrert:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "3.1"
      name: "Living Room AC"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"
      # ingen kanaler: klimafunksjonen opprettes med et standardnavn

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
        relay_address: "1.6.4"    # varmerelé, viser oppvarming / inaktiv
        min_temp: 15
        max_temp: 30
```

---

<a id="sensor-devices"></a>

## Sensorenheter

Multisensorer rapporterer temperatur, belysningsstyrke, luftfuktighet og
bevegelse; noen har også to tørrkontakter.

**Støttede modeller:**
- `HDL-MSP02.4C` - Temperatur, belysningsstyrke, bevegelse
- `HDL-MSP07M.4C` - Temperatur, belysningsstyrke, luftfuktighet, bevegelse, 2 kontakter
- `HDL-MS08M.4C` - Temperatur, belysningsstyrke, bevegelse
- `HDL-MS12M.4C` - Temperatur, belysningsstyrke, luftfuktighet, bevegelse, 2 kontakter
- `HDL-MCLog.431` - Logikkontroller (diagnostikk, kun lesing)
- Temperatursensorer i paneler (MPTL, MP2B, MP4B, MPL8 osv.)

### Eksempel på konfigurasjon i grensesnittet

**Trinn:**
1. Gå til **Innstillinger > Enheter og tjenester > HDL Buspro > Konfigurer**
2. Velg **Legg til enhet**
3. Enhetstype: **Multisensor / panelsensor**
4. Enhetsnavn: "Living Room Sensor", Buspro-adresse: `2.5`,
   modell: **HDL-MSP07M.4C**
5. Behold eller endre de foreslåtte navnene på funksjonene; tøm et navn for å
   deaktivere funksjonen
6. Velg **Send inn**

**Resultat:**
- `sensor.hdl_buspro_multisensor_2_5_temperature`
- `sensor.hdl_buspro_multisensor_2_5_illuminance`
- `sensor.hdl_buspro_multisensor_2_5_humidity`
- `binary_sensor.hdl_buspro_multisensor_2_5_motion`
- `binary_sensor.hdl_buspro_multisensor_2_5_dry_contact_1` og `_2`

### Eksempel på YAML-konfigurasjon

**Enhetssentrert:**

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
      # dry_contact_2 er ikke oppført, så den er deaktivert
```

**Entitetssentrert:**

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

## Binære sensorenheter

Tørrkontaktmoduler rapporterer på/av-innganger, for eksempel dør- og
vinduskontakter.

**Støttede modeller:**
- `HDL-MS04.432` - 4 tørrkontaktkanaler
- `HDL-MS24.232` - 24 tørrkontaktkanaler
- Multisensorer med innebygde kontakter (MSP07M, MS12M, se
  [Sensorenheter](#sensor-devices))
- `HDL Buspro Universal Switch` - universalbryterinnganger (enhetstype
  **Universalbryterinngang**)

### Eksempel på konfigurasjon i grensesnittet

**Trinn:**
1. Gå til **Innstillinger > Enheter og tjenester > HDL Buspro > Konfigurer**
2. Velg **Legg til enhet**
3. Enhetstype: **Tørrkontaktmodul**
4. Enhetsnavn: "Door & Window Sensors", Buspro-adresse: `1.20`,
   modell: **HDL-MS04.432**
5. Gi kanalene navn:
   - Kanal 1: "Front Door"
   - Kanal 2: "Garage Door"
   - Kanal 3: "Living Room Window"
   - Kanal 4: la stå tom (deaktivert)
6. Velg **Send inn**

**Resultat:**
- `binary_sensor.hdl_buspro_dry_contact_1_20_1` ("Front Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_2` ("Garage Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_3` ("Living Room Window")
- `binary_sensor.hdl_buspro_dry_contact_1_20_4` (deaktivert)

### Eksempel på YAML-konfigurasjon

**Enhetssentrert:**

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
        - number: 5            # universalbryternummer (1-64)
          name: "Night Mode"
```

**Plattform-YAML:**

```yaml
# configuration.yaml
binary_sensor:
  - platform: buspro
    devices:
      - address: "1.20.1"       # subnet.device.kontakt
        name: "Front Door"
        type: dry_contact
        device_class: door
      - address: "1.21.5"       # subnet.device.bryternummer
        name: "Night Mode"
        type: universal_switch
```

---

<a id="complex-multi-device-example"></a>

## Komplekst eksempel med flere enheter

En fullstendig enhetssentrert konfigurasjon med flere enhetstyper. Gatewayen
legges til i grensesnittet.

```yaml
# configuration.yaml
buspro:
  devices:
    # Relémodul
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

    # Gardiner
    - address: "2.10"
      name: "Blinds"
      model: "HDL-MW02.431"
      device_type: "cover"
      channels:
        - number: 1
          name: "Living Room"
        - number: 2
          name: "Patio"

    # AC-panel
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

    # Tørrkontakter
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

## Tips og beste praksis

### Generell konfigurasjon

1. **Bruk grensesnittet for nye enheter** - Det trenger ingen YAML, og du kan
   senere gi kanaler nye navn, slå dem på eller av og endre modell.

2. **Bruk enhetssentrert YAML for konfigurasjon i versjonskontroll** - Den
   oppretter de samme entitetene som grensesnittet. Start Home Assistant på nytt
   etter endringer i YAML. Hvis en adresse også er lagt til i grensesnittet,
   brukes definisjonen fra grensesnittet.

3. **Adresseformat** - Enhetsadresser er `subnet.device` (for eksempel
   `1.5`, `2.10`); plattform-YAML for enkeltkanaler bruker
   `subnet.device.channel`.

4. **Kanalnummerering** - Kanalene nummereres fra 1. Et tomt navn
   (grensesnittet), eller en kanal som mangler eller har `enabled: false`
   (enhetssentrert YAML), oppretter en deaktivert entitet.

5. **Enhetsnavn** - Bruk beskrivende navn basert på plassering (for eksempel
   "Living Room Lights" i stedet for "Relays"). Det gjør automatiseringer og
   scener lettere å forstå.

6. **Objekt-ID-er** - I YAML er `object_id` valgfri. Den angir delen av
   entitets-ID-en etter domenet; uten den lager integrasjonen en selv
   (`hdl_buspro_<type>_<subnet>_<device>_<channel>`).

7. **Unike ID-er** - Angi `unique_id` bare hvis du må beholde registeridentiteten
   til en eksisterende entitet, for eksempel når du flytter den fra en annen
   konfigurasjon.

### Beste praksis for kommandobekreftelse

8. **Start forsiktig** - La bekreftelse være av (standard), og slå den bare på
   der det trengs:
   - Kritiske automatiseringsenheter (nødstopp, hovedstrøm)
   - Enheter på en upålitelig buss
   - Varme- og klimaenheter der tilstanden betyr noe

9. **Overvåk bussen** - Hyppige bekreftelsesfeil tyder på problemer med bussen
   eller gatewayen. Vurder å:
   - Øke `confirmation_timeout` (standard 5.0 s)
   - Øke `confirmation_retries` (standard 3)
   - Undersøke forstyrrelser på bussen
   - Kontrollere strømforsyning og kabling til enheten

10. **Forsinkelse** - Med bekreftelse er handlingen ferdig først når enheten
    svarer, vanligvis innen en brøkdel av et sekund. Automatiseringer som venter
    på handlingen, venter like lenge.

11. **Hensyn per enhetstype**:
    - **Mekaniske enheter** (gardiner, persienner): bruk lengre tidsavbrudd
      (10 s) og færre forsøk (2)
    - **Elektroniske enheter** (releer, lys): standardverdiene fungerer godt
      (5 s, 3 forsøk)
    - **Gulvvarme**: hver endring leser først gjeldende status, så bruk
      standardverdien 5 s eller mer

12. **Teste bekreftelse**:
    - Slå den først på for én enhet som ikke er kritisk
    - Kontroller at handlingene lykkes
    - Se etter "did not confirm"-feil i Home Assistant-loggen
    - Slå den deretter på for flere enheter

13. **Feilsøking**:
    - **"did not confirm"-feil**: kontroller strømmen til enheten og bussen;
      øk tidsavbruddet eller antall forsøk
    - **Handlinger for trege**: slå av bekreftelse for enheter som ikke er
      kritiske
    - **Tapte kommandoer uten feil**: slå på bekreftelse for å få en feil
      når en enhet ikke svarer

Mer om YAML-formatene finner du i [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
