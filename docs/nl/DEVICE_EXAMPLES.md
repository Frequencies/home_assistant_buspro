# HDL Buspro-voorbeelden voor apparaatconfiguratie
[🇧🇾 Беларуская](../be/DEVICE_EXAMPLES.md) | [🇩🇪 Deutsch](../de/DEVICE_EXAMPLES.md) | [🇬🇧 English](../en/DEVICE_EXAMPLES.md) | [🇪🇸 Español](../es/DEVICE_EXAMPLES.md) | [🇫🇷 Français](../fr/DEVICE_EXAMPLES.md) | [🇮🇹 Italiano](../it/DEVICE_EXAMPLES.md) | 🇳🇱 Nederlands | [🇳🇴 Norsk](../no/DEVICE_EXAMPLES.md) | [🇷🇺 Русский](../ru/DEVICE_EXAMPLES.md) | [🇺🇦 Українська](../uk/DEVICE_EXAMPLES.md)

---

Deze handleiding geeft UI- en YAML-voorbeelden voor elk apparaattype van de
HDL Buspro-integratie.

**Inhoudsopgave:**
- [Configuratieformaten](#configuration-formats)
- [Opdrachtbevestiging](#command-confirmation)
- [Relaisapparaten](#relay-devices)
- [Dimmerapparaten](#dimmer-devices)
- [Gordijn- en rolluikapparaten](#cover-devices)
- [Ventilatorapparaten](#fan-devices)
- [Klimaatapparaten](#climate-devices)
- [Sensorapparaten](#sensor-devices)
- [Binaire sensorapparaten](#binary-sensor-devices)
- [Complex voorbeeld met meerdere apparaten](#complex-multi-device-example)
- [Tips en best practices](#tips--best-practices)

---

<a id="configuration-formats"></a>

## Configuratieformaten

Voeg eerst de gateway toe via de UI (**Instellingen > Apparaten & diensten >
Integratie toevoegen > HDL Buspro**). Daarna kunt u apparaten op drie manieren
toevoegen:

- **UI** — **Configureren > Apparaat toevoegen**. Aanbevolen voor nieuwe apparaten.
- **Apparaatgerichte YAML** — een item `buspro: devices:` met `device_type` en
  `channels`. Het wordt precies zo ingesteld als een apparaat dat via de UI is
  toegevoegd, met dezelfde entiteit-ID's. Zie [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
- **Platform-YAML** (verouderd) — items `light:`, `switch:`, `sensor:` … met
  `platform: buspro`, één entiteit per item. Nodig voor de opties voor
  [opdrachtbevestiging](#command-confirmation).

Een kanaal met een lege naam (UI), of een kanaal dat ontbreekt of
`enabled: false` heeft (apparaatgerichte YAML), wordt als uitgeschakelde
entiteit aangemaakt.

Entiteit-ID's van UI-apparaten en apparaatgerichte apparaten hebben de vorm
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`, bijvoorbeeld
`switch.hdl_buspro_relay_1_10_1`. U kunt ze in Home Assistant hernoemen, of in
YAML per kanaal `object_id` instellen.

---

<a id="command-confirmation"></a>

## Opdrachtbevestiging

Met bevestiging ingeschakeld wacht een actie tot het apparaat op de opdracht
antwoordt. Komt er binnen `confirmation_timeout` geen antwoord, dan wordt de
opdracht opnieuw verzonden, tot maximaal `confirmation_retries` extra keren;
daarna mislukt de actie met een foutmelding en keert de entiteit terug naar de
laatste status die het apparaat meldde. Zonder bevestiging (de standaard) wordt
een opdracht één keer verzonden en toont Home Assistant direct de nieuwe
status. Zie de [README](../../README.md#command-confirmation) voor wat als
antwoord geldt.

De opties zijn beschikbaar voor platform-YAML-apparaten van het type `light`,
`switch`, `cover`, `fan` en `climate`.

### Voor een kritiek relais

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

### Voor meerdere kritieke apparaten

```yaml
# configuration.yaml
light:
  - platform: buspro
    devices:
      # Kritiek - wachten tot de dimmer bevestigt
      "1.5.1":
        name: "Main Ceiling Light"
        enable_confirmation: true

      # Niet kritiek - standaard, geen bevestiging
      "1.5.2":
        name: "Ambient Light"

cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Bedroom Curtains"
        enable_confirmation: true
        confirmation_timeout: 10.0  # Langer voor mechanische apparaten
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

### Configuratieparameters

| Parameter | Type | Standaard | Bereik | Doel |
|-----------|------|---------|-------|---------|
| `enable_confirmation` | boolean | `false` | `true`/`false` | Bevestiging in-/uitschakelen |
| `confirmation_timeout` | float | `5.0` | 0,1-60 seconden | Wachttijd voor elk antwoord |
| `confirmation_retries` | integer | `3` | 0-10 | Extra pogingen na de eerste |

### Aanbevelingen per apparaattype

| Apparaattype | Time-out | Herhalingen | Opmerkingen |
|------------|---------|---------|-------|
| Relais/schakelaar | 5,0 s | 3 | Snel elektronisch apparaat |
| Lamp/dimmer | 5,0 s | 3 | Snel elektronisch apparaat |
| Ventilator | 5,0 s | 3 | Snel elektronisch apparaat |
| Rolluik/gordijn | 10,0 s | 2 | Mechanisch apparaat, langzamer |
| Klimaat-AC | 5,0 s | 3 | Elektronisch apparaat |
| Vloerverwarming | 5,0 s | 3 | Leest de status vóór elke wijziging |

---

<a id="relay-devices"></a>

## Relaisapparaten

Relaiskanalen zijn aan/uit-uitgangen voor verlichting, ventilatoren en andere
belastingen. Elk kanaal wordt een `switch`-entiteit.

**Ondersteunde modellen:**
- `HDL-MR0410.431` - 4 relaiskanalen
- `HDL-MR0810.432` - 8 relaiskanalen
- `HDL-MR1210.433` - 12 relaiskanalen
- `HDL-MR1610.433` - 16 relaiskanalen
- HDL-relaisvarianten voor hoog vermogen en hoge stroom (MR0416, MR0816, MR1216, MR1616, MR0420C, enz.)

### Voorbeeld van configuratie via de UI

**Stappen:**
1. Ga naar **Instellingen > Apparaten & diensten > HDL Buspro > Configureren**
2. Kies **Apparaat toevoegen**
3. Apparaattype: **Relais**
4. Apparaatnaam: "Living Room Lights", Buspro-adres: `1.10`,
   model: **HDL-MR0410.431**
5. Geef de kanalen een naam:
   - Kanaal 1: "Ceiling Light"
   - Kanaal 2: "Table Lamp"
   - Kanaal 3: "Wall Sconce"
   - Kanaal 4: leeg laten (uitgeschakeld)
6. Selecteer **Verzenden**

**Resultaat:**
- `switch.hdl_buspro_relay_1_10_1` ("Ceiling Light")
- `switch.hdl_buspro_relay_1_10_2` ("Table Lamp")
- `switch.hdl_buspro_relay_1_10_3` ("Wall Sconce")
- `switch.hdl_buspro_relay_1_10_4` (uitgeschakeld)

### Voorbeeld van YAML-configuratie

**Apparaatgericht:**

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
      # kanaal 4 staat niet in de lijst en is dus uitgeschakeld
```

**Platform-YAML:**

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

**Platform-YAML met bevestiging:**

```yaml
# configuration.yaml
switch:
  - platform: buspro
    devices:
      # Kritiek apparaat - bevestiging inschakelen
      "1.10.1":
        name: "Living Room Ceiling Light"
        object_id: "ceiling_light"
        enable_confirmation: true

      # Niet kritiek - standaard, geen bevestiging
      "1.10.2":
        name: "Living Room Table Lamp"
        object_id: "table_lamp"

      # Langere time-out voor een onbetrouwbare bus
      "1.10.3":
        name: "Living Room Wall Sconce"
        object_id: "wall_sconce"
        enable_confirmation: true
        confirmation_timeout: 10.0
        confirmation_retries: 5
```

---

<a id="dimmer-devices"></a>

## Dimmerapparaten

Dimmerkanalen stellen een helderheid van 0-100 % in. Elk kanaal wordt een
`light`-entiteit.

**Ondersteunde modellen:**
- `HDL-MD0206.432` - 2 dimmerkanalen
- `HDL-MD0403.432` - 4 dimmerkanalen
- `HDL-MD0602.432` - 6 dimmerkanalen
- HDL-faseafsnijdimmers (MDT0203, MDT04015, MDT06015, enz.)
- `HDL-MDLED0605.432` - 6 dimmerkanalen met diagnose en kanaalinstellingen
- `HDL-MHIOU.432`, `HDL-MHIOU-II.432` - gemengde modules: kanalen 1-2 zijn dimmers
  (`light`), kanalen 3-12 relais (`switch`); apparaattype
  **Gemengde dimmer-/relaismodule**

### Voorbeeld van configuratie via de UI

**Stappen:**
1. Ga naar **Instellingen > Apparaten & diensten > HDL Buspro > Configureren**
2. Kies **Apparaat toevoegen**
3. Apparaattype: **Dimmer**
4. Apparaatnaam: "Bedroom Dimmers", Buspro-adres: `1.5`,
   model: **HDL-MD0602.432**
5. Geef de kanalen een naam:
   - Kanaal 1: "Main Light"
   - Kanaal 2: "Bedside Left"
   - Kanaal 3: "Bedside Right"
   - Kanalen 4-6: leeg laten (uitgeschakeld)
6. Selecteer **Verzenden**

**Resultaat:**
- `light.hdl_buspro_dimmer_1_5_1` ("Main Light")
- `light.hdl_buspro_dimmer_1_5_2` ("Bedside Left")
- `light.hdl_buspro_dimmer_1_5_3` ("Bedside Right")
- `light.hdl_buspro_dimmer_1_5_4` tot en met `_6` (uitgeschakeld)

### Voorbeeld van YAML-configuratie

**Apparaatgericht:**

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
          enabled: false        # uitgeschakeld, ook al heeft het een naam
```

**Platform-YAML:**

```yaml
# configuration.yaml
light:
  - platform: buspro
    running_time: 1           # standaardovergang, seconden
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

### Kleurlampen (RGB / RGBW)

Groepeer drie (RGB) of vier (RGBW) kanalen van een dimmer die één gekleurde
ledstrip aansturen. De groep wordt één `light` met een kleurkiezer; de kanalen
hebben geen eigen lamp meer.

**UI:** vul in de kanaalstap van de dimmer **Kleurgroepen (RGB / RGBW)** in met
de kanalen in de volgorde rood, groen, blauw (en wit). Voor een
`HDL-MDLED0605.432` op `1.40` met een RGBW-strip op de kanalen 1-4:

- Kleurgroepen: `1, 2, 3, 4`

**Resultaat:**
- `light.hdl_buspro_color_light_1_40_1_2_3_4` ("Kitchen RGBW", RGBW-kleur)
- `light.hdl_buspro_dimmer_1_40_5` en `_6` (gewone dimmerkanalen)

Scheid meerdere groepen met `;`, bijv. `1, 2, 3; 4, 5, 6` voor twee RGB-strips.

**Apparaatgericht:**

```yaml
buspro:
  devices:
    - address: "1.40"
      name: "Kitchen"
      model: "HDL-MDLED0605.432"
      device_type: "dimmer"
      color_groups:
        - channels: [1, 2, 3, 4]   # rood, groen, blauw, wit
          name: "Under cabinet"
```

Een ongeldige groep (verkeerde grootte, onbekend of dubbel gebruikt kanaal)
wordt overgeslagen met een waarschuwing in het log.

---

<a id="cover-devices"></a>

## Gordijn- en rolluikapparaten

Gordijn- en rolluikkanalen sturen gemotoriseerde gordijnen, jaloezieën en
rolluiken aan (openen, sluiten, stoppen; geen positie).

**Ondersteunde modellen:**
- `HDL-MW02.431` - 2 gordijn-/rolluikkanalen
- `HDL-MWM45.431` - Gordijn-/rolluikuitgangen (voer het aantal kanalen in)

### Voorbeeld van configuratie via de UI

**Stappen:**
1. Ga naar **Instellingen > Apparaten & diensten > HDL Buspro > Configureren**
2. Kies **Apparaat toevoegen**
3. Apparaattype: **Gordijn-/rolluikregelaar**
4. Apparaatnaam: "Living Room Blinds", Buspro-adres: `2.10`,
   model: **HDL-MW02.431**
5. Geef de kanalen een naam:
   - Kanaal 1: "Windows"
   - Kanaal 2: "Patio Door"
6. Selecteer **Verzenden**

**Resultaat:**
- `cover.hdl_buspro_cover_2_10_1` ("Windows")
- `cover.hdl_buspro_cover_2_10_2` ("Patio Door")

### Voorbeeld van YAML-configuratie

**Apparaatgericht:**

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

**Platform-YAML:**

```yaml
# configuration.yaml
cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Living Room Windows"
      "2.10.2":
        name: "Patio Door"
        invert: true            # openen en sluiten omwisselen
```

---

<a id="fan-devices"></a>

## Ventilatorapparaten

Ventilatoruitgangen zijn dimmer- of relaiskanalen die een ventilator aansturen.
Een uitgang met variabele snelheid stelt de snelheid in procenten in; een
aan/uit-uitgang schakelt alleen.

**Ondersteunde modellen:**
- `HDL Buspro Variable-speed Fan Output` - generieke uitgang met variabele snelheid
- `HDL Buspro On/Off Fan Output` - generieke aan/uit-uitgang

### Voorbeeld van configuratie via de UI

**Stappen:**
1. Ga naar **Instellingen > Apparaten & diensten > HDL Buspro > Configureren**
2. Kies **Apparaat toevoegen**
3. Apparaattype: **Ventilatoruitgang**
4. Apparaatnaam: "Bathroom Exhaust Fan", Buspro-adres: `3.5`,
   model: **HDL Buspro Variable-speed Fan Output**, aantal kanalen: `1`
5. Geef kanaal 1 een naam: "Main Fan"
6. Selecteer **Verzenden**

**Resultaat:**
- `fan.hdl_buspro_fan_3_5_1` ("Main Fan", snelheid in procenten)

### Voorbeeld van YAML-configuratie

**Apparaatgericht:**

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

**Platform-YAML:**

```yaml
# configuration.yaml
fan:
  - platform: buspro
    devices:
      "3.5.1":
        name: "Bathroom Exhaust Fan"
      "3.5.2":
        name: "Kitchen Hood"
        dimmable: false         # alleen aan/uit
```

---

<a id="climate-devices"></a>

## Klimaatapparaten

Klimaatapparaten bedienen AC-panelen en vloerverwarming.

**Ondersteunde modellen:**
- `HDL-MFH04.432` - 4 vloerverwarmingskanalen
- `HDL-MFH06.432` - 6 vloerverwarmingskanalen
- `HDL-M/HVAC8.1` - AC-klimaatregeling
- `HDL-MPED4.431` - AC-klimaatregeling
- `HDL Buspro AC Controller` - generiek AC-profiel

### Voorbeeld van configuratie via de UI - AC-unit

**Stappen:**
1. Ga naar **Instellingen > Apparaten & diensten > HDL Buspro > Configureren**
2. Kies **Apparaat toevoegen**
3. Apparaattype: **Airconditioning-regelaar**
4. Apparaatnaam: "Living Room AC", Buspro-adres: `3.1`,
   model: **HDL-M/HVAC8.1**
5. Behoud de voorgestelde naam van de mogelijkheid **Klimaat**
6. Selecteer **Verzenden**

**Resultaat:**
- `climate.hdl_buspro_ac_3_1_climate` (doeltemperatuur, koelen, aan/uit)

### Voorbeeld van configuratie via de UI - vloerverwarming

**Stappen:**
1. Apparaattype: **Vloerverwarmingsmodule**
2. Apparaatnaam: "Master Bedroom Floor Heating", Buspro-adres: `4.2`,
   model: **HDL-MFH06.432**
3. Geef kanaal 1 de naam "Zone 1" en kanaal 2 de naam "Zone 2"; laat 3-6 leeg
4. Selecteer **Verzenden**

**Resultaat:**
- `climate.hdl_buspro_floor_heating_4_2_1` ("Zone 1")
- `climate.hdl_buspro_floor_heating_4_2_2` ("Zone 2")
- `climate.hdl_buspro_floor_heating_4_2_3` tot en met `_6` (uitgeschakeld)

### Voorbeeld van YAML-configuratie

**Apparaatgericht:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "3.1"
      name: "Living Room AC"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"
      # geen channels: de klimaatmogelijkheid krijgt een standaardnaam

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

**Platform-YAML:**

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
        relay_address: "1.6.4"    # verwarmingsrelais, toont verwarmen / inactief
        min_temp: 15
        max_temp: 30
```

---

<a id="sensor-devices"></a>

## Sensorapparaten

Multisensoren melden temperatuur, verlichtingssterkte, luchtvochtigheid en
beweging; sommige hebben ook twee droge contacten.

**Ondersteunde modellen:**
- `HDL-MSP02.4C` - Temperatuur, verlichtingssterkte, beweging
- `HDL-MSP07M.4C` - Temperatuur, verlichtingssterkte, luchtvochtigheid, beweging, 2 contacten
- `HDL-MS08M.4C` - Temperatuur, verlichtingssterkte, beweging
- `HDL-MS12M.4C` - Temperatuur, verlichtingssterkte, luchtvochtigheid, beweging, 2 contacten
- `HDL-MCLog.431` - Logicacontroller (alleen-lezen diagnose)
- Temperatuursensoren in panelen (MPTL, MP2B, MP4B, MPL8, enz.)

### Voorbeeld van configuratie via de UI

**Stappen:**
1. Ga naar **Instellingen > Apparaten & diensten > HDL Buspro > Configureren**
2. Kies **Apparaat toevoegen**
3. Apparaattype: **Multisensor / paneelsensor**
4. Apparaatnaam: "Living Room Sensor", Buspro-adres: `2.5`,
   model: **HDL-MSP07M.4C**
5. Behoud of wijzig de voorgestelde namen van de mogelijkheden; maak een naam
   leeg om die mogelijkheid uit te schakelen
6. Selecteer **Verzenden**

**Resultaat:**
- `sensor.hdl_buspro_multisensor_2_5_temperature`
- `sensor.hdl_buspro_multisensor_2_5_illuminance`
- `sensor.hdl_buspro_multisensor_2_5_humidity`
- `binary_sensor.hdl_buspro_multisensor_2_5_motion`
- `binary_sensor.hdl_buspro_multisensor_2_5_dry_contact_1` en `_2`

### Voorbeeld van YAML-configuratie

**Apparaatgericht:**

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
      # dry_contact_2 staat niet in de lijst en is dus uitgeschakeld
```

**Entiteitgericht:**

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

**Platform-YAML:**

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

## Binaire sensorapparaten

Droogcontactmodules melden aan/uit-ingangen, zoals deur- en raamcontacten.

**Ondersteunde modellen:**
- `HDL-MS04.432` - 4 droogcontactkanalen
- `HDL-MS24.232` - 24 droogcontactkanalen
- Multisensoren met ingebouwde contacten (MSP07M, MS12M, zie
  [Sensorapparaten](#sensor-devices))
- `HDL Buspro Universal Switch` - universele schakelaaringangen (apparaattype
  **Universele schakelaaringangen**)

### Voorbeeld van configuratie via de UI

**Stappen:**
1. Ga naar **Instellingen > Apparaten & diensten > HDL Buspro > Configureren**
2. Kies **Apparaat toevoegen**
3. Apparaattype: **Droogcontactmodule**
4. Apparaatnaam: "Door & Window Sensors", Buspro-adres: `1.20`,
   model: **HDL-MS04.432**
5. Geef de kanalen een naam:
   - Kanaal 1: "Front Door"
   - Kanaal 2: "Garage Door"
   - Kanaal 3: "Living Room Window"
   - Kanaal 4: leeg laten (uitgeschakeld)
6. Selecteer **Verzenden**

**Resultaat:**
- `binary_sensor.hdl_buspro_dry_contact_1_20_1` ("Front Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_2` ("Garage Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_3` ("Living Room Window")
- `binary_sensor.hdl_buspro_dry_contact_1_20_4` (uitgeschakeld)

### Voorbeeld van YAML-configuratie

**Apparaatgericht:**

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
        - number: 5            # nummer van de universele schakelaar (1-64)
          name: "Night Mode"
```

**Platform-YAML:**

```yaml
# configuration.yaml
binary_sensor:
  - platform: buspro
    devices:
      - address: "1.20.1"       # subnet.device.contact
        name: "Front Door"
        type: dry_contact
        device_class: door
      - address: "1.21.5"       # subnet.device.schakelaarnummer
        name: "Night Mode"
        type: universal_switch
```

---

<a id="complex-multi-device-example"></a>

## Complex voorbeeld met meerdere apparaten

Een volledige apparaatgerichte configuratie met verschillende apparaattypen. De
gateway wordt via de UI toegevoegd.

```yaml
# configuration.yaml
buspro:
  devices:
    # Relaismodule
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

    # Dimmermodule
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

    # Gordijnen
    - address: "2.10"
      name: "Blinds"
      model: "HDL-MW02.431"
      device_type: "cover"
      channels:
        - number: 1
          name: "Living Room"
        - number: 2
          name: "Patio"

    # AC-paneel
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

    # Droge contacten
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

## Tips en best practices

### Algemene configuratie

1. **Gebruik de UI voor nieuwe apparaten** - Daarvoor is geen YAML nodig, en u
   kunt later kanalen hernoemen, in- of uitschakelen en het model wijzigen.

2. **Gebruik apparaatgerichte YAML voor configuratie in versiebeheer** - Die
   maakt dezelfde entiteiten aan als de UI. Start Home Assistant opnieuw na het
   bewerken van YAML. Als een adres ook via de UI is toegevoegd, wordt de
   UI-definitie gebruikt.

3. **Adresformaat** - Apparaatadressen hebben de vorm `subnet.device`
   (bijvoorbeeld `1.5`, `2.10`); platform-YAML voor afzonderlijke kanalen
   gebruikt `subnet.device.channel`.

4. **Kanaalnummering** - Kanalen worden genummerd vanaf 1. Een lege naam (UI),
   of een ontbrekend kanaal of `enabled: false` (apparaatgerichte YAML), maakt
   een uitgeschakelde entiteit aan.

5. **Apparaatnamen** - Gebruik beschrijvende namen op basis van de locatie
   (bijvoorbeeld "Living Room Lights" in plaats van "Relays"). Zo zijn
   automatiseringen en scènes makkelijker te begrijpen.

6. **Object-ID's** - In YAML is `object_id` optioneel. Het bepaalt het
   slug-deel van de entiteit-ID; zonder `object_id` maakt de integratie er zelf
   een (`hdl_buspro_<type>_<subnet>_<device>_<channel>`).

7. **Unieke ID's** - Stel `unique_id` alleen in als u de registeridentiteit van
   een bestaande entiteit wilt behouden, bijvoorbeeld wanneer u die uit een
   andere configuratie overzet.

### Best practices voor opdrachtbevestiging

8. **Begin voorzichtig** - Laat bevestiging uitgeschakeld (standaard) en schakel
   die alleen in waar nodig:
   - Kritieke automatiseringsapparaten (noodstops, hoofdvoeding)
   - Apparaten op een onbetrouwbare bus
   - Verwarmings- en klimaatapparaten waarbij de status ertoe doet

9. **Houd de bus in de gaten** - Vaak mislukte bevestigingen wijzen op problemen
   met de bus of de gateway. Overweeg:
   - `confirmation_timeout` te verhogen (standaard 5,0 s)
   - `confirmation_retries` te verhogen (standaard 3)
   - Storingen op de bus te onderzoeken
   - De voeding en bedrading van het apparaat te controleren

10. **Vertraging** - Met bevestiging is de actie pas klaar wanneer het apparaat
    antwoordt, meestal binnen een fractie van een seconde. Automatiseringen die
    op de actie wachten, wachten net zo lang.

11. **Overwegingen per apparaattype**:
    - **Mechanische apparaten** (rolluiken, gordijnen): gebruik een langere
      time-out (10 s) en minder herhalingen (2)
    - **Elektronische apparaten** (relais, lampen): de standaardwaarden werken
      goed (5 s, 3 herhalingen)
    - **Vloerverwarming**: elke wijziging leest eerst de huidige status, dus
      houd de standaard 5 s of meer aan

12. **Bevestiging testen**:
    - Schakel het eerst in op één niet-kritiek apparaat
    - Controleer of acties slagen
    - Controleer het Home Assistant-logboek op "did not confirm"-fouten
    - Schakel het daarna in op meer apparaten

13. **Probleemoplossing**:
    - **"did not confirm"-fouten**: controleer de voeding van het apparaat en de
      bus; verhoog de time-out of het aantal herhalingen
    - **Acties te traag**: schakel bevestiging uit op niet-kritieke apparaten
    - **Verloren opdrachten zonder foutmelding**: schakel bevestiging in om een
      foutmelding te krijgen wanneer een apparaat niet antwoordt

Meer over de YAML-formaten vindt u in [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
